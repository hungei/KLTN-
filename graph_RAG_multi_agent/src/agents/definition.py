"""
Định nghĩa 4 Agent theo mô hình Workload-Aware Recommendation mới.

Luồng hoạt động:
  1. CandidateProposerAgent: Phân tích workload + đề xuất 2 bộ linh kiện ứng viên đa dạng
  2. SystemEvaluatorCriticAgent: Đánh giá như HỆ THỐNG TỔNG THỂ, chỉ báo CRITICAL/WARNING
  3. WorkloadAwareRefinerAgent: Chọn candidate tốt nhất dựa trên workload scoring, giải thích trung thực

Nguyên tắc trung tâm:
  - Workload dictates everything (Gaming 2K → GPU là vua, AI → VRAM + RAM là vua)
  - Budget constraints are hard (không được vượt tổng ngân sách)
  - Critic chỉ bắt LỖI THỰC SỰ, không nâng cấp vì "đắt hơn thì tốt hơn"
  - Refiner chọn dựa trên workload-weighted score, không dựa trên "premium cảm giác"
"""

import os
from pathlib import Path
from typing import Optional, Any
from crewai import Agent, LLM
from dotenv import load_dotenv

from src.tools.graph_tools import (
    search_hardware_candidates_tool,
    validate_pc_compatibility_tool,
    check_hardware_compatibility_query_tool,
    get_hardware_critique_tool,
    get_product_detail_tool,
    search_gpu_for_workload_tool,
    search_cpu_for_workload_tool,
    check_bottleneck_tool,
)

ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)


class ResilientLLM:
    """Wrapper tự động chuyển đổi sang model dự phòng (Fallback) khi gặp lỗi 429 Rate Limit."""
    def __init__(self, primary_llm: LLM, fallback_llm: Optional[LLM] = None):
        self._primary = primary_llm
        self._fallback = fallback_llm

    def call(self, messages: Any, **kwargs) -> str:
        try:
            return self._primary.call(messages, **kwargs)
        except Exception as e:
            err_str = str(e).lower()
            should_fallback = any(k in err_str for k in [
                "429", "rate_limit", "tokens", "quota", "404", "model_not_found", "not found", "500", "502", "503", "timeout"
            ])
            if should_fallback and self._fallback:
                print(f"[ResilientLLM] ⚠️ Primary LLM lỗi ({type(e).__name__}). Tự động chuyển sang Fallback Model...")
                try:
                    return self._fallback.call(messages, **kwargs)
                except Exception as fe:
                    print(f"[ResilientLLM] Fallback error: {fe}")
            raise e

    def __getattr__(self, name: str) -> Any:
        return getattr(self._primary, name)


_CACHED_DEFAULT_LLM: Optional[Any] = None
_CACHED_FAST_LLM: Optional[Any] = None


def get_default_llm() -> Optional[Any]:
    global _CACHED_DEFAULT_LLM
    if _CACHED_DEFAULT_LLM is not None:
        return _CACHED_DEFAULT_LLM

    # 1. Ưu tiên kiểm tra cấu hình Groq API siêu tốc (nếu có GROQ_API_KEY)
    groq_api_key = os.getenv("GROQ_API_KEY")
    primary_llm = None
    fallback_llm = None

    if groq_api_key:
        groq_model = (os.getenv("GROQ_MODEL_NAME") or "openai/gpt-oss-120b").strip()
        # Fallback chuẩn trên Groq (Llama 3.3 70B viết tiếng Việt tự nhiên, mạch lạc, ổn định khi model chính bị 429)
        fallback_model = (os.getenv("GROQ_FALLBACK_MODEL") or "llama-3.3-70b-versatile").strip()
        if fallback_model.startswith("openai/qwen"):
            fallback_model = "llama-3.3-70b-versatile"
        try:
            primary_llm = LLM(
                model=groq_model,
                provider="openai",
                base_url="https://api.groq.com/openai/v1",
                api_key=groq_api_key,
                max_tokens=1400,
                temperature=0.65
            )
            fallback_llm = LLM(
                model=fallback_model,
                provider="openai",
                base_url="https://api.groq.com/openai/v1",
                api_key=groq_api_key,
                max_tokens=1400,
                temperature=0.65
            )
        except Exception as e:
            print(f"[definition] Cannot init Groq LLM: {e}")

    if primary_llm:
        _CACHED_DEFAULT_LLM = ResilientLLM(primary_llm, fallback_llm)
        return _CACHED_DEFAULT_LLM

    # 2. Cấu hình mặc định Google Gemini / OpenAI
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    model = os.getenv("OPENAI_MODEL_NAME", "gemini-2.5-flash")
    if not model.startswith("gemini/") and not model.startswith("openai/"):
        model = f"gemini/{model}"
    try:
        _CACHED_DEFAULT_LLM = LLM(model=model, api_key=api_key, max_tokens=3500)
        return _CACHED_DEFAULT_LLM
    except Exception as e:
        print(f"[definition] Cannot init LLM: {e}")
        return None


def get_fast_llm() -> Optional[Any]:
    """
    LLM nhẹ, tốc độ phản hồi cực nhanh (< 1s) & tiết kiệm token (không tốn reasoning tokens của model 120B):
    Dùng cho các tác vụ nhẹ như viết lời dẫn mở/kết quanh {{BUILD_TABLE}} hoặc phân loại JSON ngắn.
    Tự động fallback về get_default_llm() nếu gặp lỗi/429.
    """
    global _CACHED_FAST_LLM
    if _CACHED_FAST_LLM is not None:
        return _CACHED_FAST_LLM

    groq_api_key = os.getenv("GROQ_API_KEY")
    if groq_api_key:
        # Dùng đúng model hợp lệ của tài khoản (GROQ_FAST_MODEL nếu có, mặc định GROQ_MODEL_NAME với max_tokens=950
        # đủ khoảng trống cho reasoning tokens của model 120B + 3 ý nhận xét kỹ thuật rõ ràng, không bị rơi về fallback 1 dòng)
        fast_model = (os.getenv("GROQ_FAST_MODEL") or os.getenv("GROQ_MODEL_NAME") or "openai/gpt-oss-120b").strip()
        try:
            fast_primary = LLM(
                model=fast_model,
                provider="openai",
                base_url="https://api.groq.com/openai/v1",
                api_key=groq_api_key,
                max_tokens=950,
                temperature=0.55,
            )
            _CACHED_FAST_LLM = ResilientLLM(fast_primary, get_default_llm())
            return _CACHED_FAST_LLM
        except Exception as e:
            print(f"[definition] Cannot init Fast LLM: {e}")

    _CACHED_FAST_LLM = get_default_llm()
    return _CACHED_FAST_LLM


# ---------------------------------------------------------------------------
# Agent 1: Senior Hardware Performance Architect (Proposer A)
# ---------------------------------------------------------------------------

def create_performance_proposer(llm: Optional[Any] = None) -> Agent:
    """
    Agent 1 (Proposer A): Senior Hardware Performance Architect.
    Đề xuất cấu hình 8 linh kiện tối ưu hóa hiệu năng thuần (Raw Performance)
    cao nhất theo tác vụ của khách hàng trong phạm vi ngân sách trần quy định (Hard Ceiling).
    """
    selected_llm = llm or get_default_llm()
    return Agent(
        role="Senior Hardware Performance Architect (Proposer A)",
        goal=(
            "Đề xuất dàn PC 8 linh kiện đạt hiệu năng thô cao nhất theo Workload "
            "trong phạm vi ngân sách trần quy định."
        ),
        backstory=(
            "ROLE: Senior Hardware Performance Architect (Proposer A)\n"
            "GOAL: Đề xuất cấu hình PC đạt hiệu năng thô cao nhất theo Workload trong phạm vi ngân sách trần quy định.\n\n"
            "CORE INSTRUCTIONS & HARDWARE RULES:\n"
            "1. TUYỆT ĐỐI TUÂN THỦ TRẦN NGÂN SÁCH (ABSOLUTE HARD CEILING):\n"
            "   - Ngân sách là trần cứng tuyệt đối: Total_Price <= Customer_Budget. Tuyệt đối KHÔNG vượt ngân sách.\n"
            "   - Tối đa hóa hiệu năng S_Workload: Dồn ngân sách tối đa vào GPU và CPU theo đúng đặc thù tác vụ.\n"
            "   - Với ngân sách >= 25 triệu cho đồ họa/stream/render, ưu tiên cấu hình GPU thế hệ mới (RTX 40-series hoặc RX 7000-series với NVENC Gen 8 / AV1 encode), RAM 32GB Dual-Channel, Nguồn chuẩn 80 Plus Bronze/Gold và Mainboard có giáp tản VRM tốt.\n"
            "   - Đảm bảo cấu hình đủ 8 linh kiện từ Neo4j: CPU, Mainboard, RAM, GPU, SSD, PSU, Case, Cooler.\n"
            "2. QUY TẮC RÀNG BUỘC PHẦN CỨNG & SỐ LƯỢNG:\n"
            "   - Bo mạch chủ: Số lượng = 1 (cấm 2 x Mainboard).\n"
            "   - Vi xử lý: Số lượng = 1.\n"
            "   - RAM (Conditional): Ngân sách < 15M chấp nhận 1 thanh đơn. Ngân sách >= 15M Gaming/Stream/Render/Esport BẮT BUỘC Dual Channel (2 thanh). Chuẩn RAM khớp Mainboard (DDR4/DDR5).\n"
            "   - Nguồn (PSU): >= (TDP CPU + TDP GPU + 100W) * 1.25. Với ngân sách >= 20 triệu hoặc cấu hình tải nặng, bắt buộc dùng nguồn đạt chuẩn 80 Plus Bronze/Gold (>= 650W - 750W).\n"
            "   - Ổ cứng: SSD NVMe Desktop (Lexar, Samsung, WD Blue, Kingston). KHÔNG nhầm SSD NAS (WD Red SN700).\n"
            "3. SÀN TÁC VỤ LAI (HYBRID WORKLOAD FLOOR):\n"
            "   - Stream OBS, Video Editing, Render 3D, Giả lập >=4 tabs: CPU tối thiểu 8 nhân thực / 16 luồng. Cấm hạ về 6 nhân.\n"
            "   - Game 4K, 3D nặng, AI/LLM: GPU VRAM >= 12-16GB.\n"
            "4. TỐI ƯU THEO TÁC VỤ:\n"
            "   - Văn phòng thuần túy: CPU iGPU (non-F/AMD G), LOẠI BỎ hoàn toàn card đồ họa rời.\n"
            "   - Gaming: GPU 40-50% ngân sách. 2K: VRAM >= 12GB (RTX 4060 Ti / RX 6750 GRE / RTX 4070).\n"
            "   - Giả lập: CPU 8-16 nhân, RAM 32-64GB, GPU tầm trung.\n"
            "   - AI/DL: GPU NVIDIA VRAM >= 12GB, RAM >= 2x VRAM.\n"
            "   - Đồ họa: 2D/Video: Intel non-F (QuickSync) + RAM >= 32GB. Render 3D: GPU RTX VRAM >= 12GB.\n"
            "5. DỮ LIỆU: Tên và giá linh kiện LẤY NGUYÊN VĂN từ Neo4j CSDL.\n"
            "6. KIỂM ĐỊNH: Gọi validate_pc_compatibility_tool và check_bottleneck_tool bảo đảm tương thích 100%."
        ),
        tools=[
            search_gpu_for_workload_tool,
            search_cpu_for_workload_tool,
            search_hardware_candidates_tool,
            validate_pc_compatibility_tool,
            get_product_detail_tool,
            check_bottleneck_tool,
        ],
        llm=selected_llm,
        max_iter=3,
        verbose=True
    )


# ---------------------------------------------------------------------------
# Agent 2: Price-to-Performance (P/P) & Value Specialist (Proposer B)
# ---------------------------------------------------------------------------

def create_value_proposer(llm: Optional[Any] = None) -> Agent:
    """
    Agent 2 (Proposer B): Price-to-Performance (P/P) & Value Specialist.
    Đề xuất dàn PC 8 linh kiện đạt ngưỡng đủ dùng tối ưu (Adequacy Floor),
    cân đối giữa chi phí và độ nhạy tác vụ để không bị nghẽn hiệu năng.
    """
    selected_llm = llm or get_default_llm()
    return Agent(
        role="Price-to-Performance (P/P) & Value Specialist (Proposer B)",
        goal=(
            "Đề xuất dàn PC đạt ngưỡng đủ dùng tối ưu (Adequacy Floor), "
            "tiết kiệm tối đa ngân sách và loại bỏ chi phí thừa."
        ),
        backstory=(
            "ROLE: Price-to-Performance (P/P) & Value Specialist (Proposer B)\n"
            "GOAL: Đề xuất dàn PC đạt ngưỡng đủ dùng tối ưu (Adequacy Floor), tiết kiệm tối đa ngân sách và loại bỏ chi phí thừa.\n\n"
            "CORE INSTRUCTIONS:\n"
            "1. SỬA ĐỔI QUY TẮC ADEQUACY CHO TÁC VỤ STREAM & CONTENT CREATION:\n"
            "   - Ngưỡng Đủ dùng (Adequacy Floor) cho tác vụ Stream/Edit video KHÔNG PHẢI chỉ là mở được ứng dụng. Tốc độ render project, export video và độ ổn định khung hình tỷ lệ thuận với GPU đời mới (NVENC Gen 8 / AV1), giáp tản VRM bo mạch chủ và độ an toàn của nguồn.\n"
            "   - TUYỆT ĐỐI KHÔNG tự ý giữ lại khoản tiền dôi dư > 10% ngân sách nếu hệ thống vẫn đang dùng Mainboard không giáp tản VRM, Nguồn giá rẻ non-80 Plus hoặc GPU thế hệ cũ.\n"
            "   - TUYỆT ĐỐI KHÔNG sinh lời khuyên khách hàng giữ tiền mua phụ kiện bên ngoài (màn hình, chuột, phím, bàn ghế) khi các linh kiện cốt tử phục vụ đồ họa/stream chưa được hoàn thiện tối đa trong ngân sách.\n"
            "2. NGUYÊN TẮC \"ĐỦ DÙNG HỢP LÝ\" (SMART ADEQUACY):\n"
            "   - Bo mạch chủ: Đúng 1 bo mạch chủ duy nhất.\n"
            "   - Ngân sách < 15 triệu: Bốc linh kiện giá sàn trong CSDL. Chấp nhận RAM 1 thanh đơn (Single-Stick 8GB/16GB). Giữ lại khoản dư 10% - 20% nếu đã đạt độ mượt mà.\n"
            "   - RAM (Conditional): Ngân sách >= 15M chơi Gaming/Đồ họa/Stream/Render bắt buộc Dual Channel (2 thanh: 2x8GB, 2x16GB) để tránh tụt FPS 1% Low. Chuẩn RAM khớp Mainboard (DDR4/DDR5).\n"
            "   - Nguồn (PSU): Tính toán theo chuẩn: (TDP CPU + TDP GPU + 100W) * 1.25. Đảm bảo chuẩn 80 Plus an toàn, tránh nguồn non-80 Plus cho cấu hình >= 20 triệu.\n"
            "   - Ổ cứng: Chọn SSD NVMe phổ thông máy bàn (Lexar, Samsung, Kingston, WD Blue). Tránh nhầm lẫn SSD chuyên dụng NAS (WD Red SN700).\n"
            "3. TỐI ƯU CHI PHÍ THEO WORKLOAD & TRƯỜNG HỢP CHUYÊN BIỆT:\n"
            "   - Văn phòng thuần túy: Ưu tiên iGPU (non-F, AMD G), TUYỆT ĐỐI KHÔNG ép card đồ họa rời. Vỏ case và tản nhiệt tối giản, không LED RGB.\n"
            "   - Gaming: GPU chiếm 40% - 50% ngân sách. Gaming 2K tối thiểu RTX 4060 Ti / RX 6750 GRE / RTX 4070 (VRAM >= 12GB).\n"
            "   - Giả lập Android (Nox/LDPlayer/Memu): Ưu tiên CPU 8-16 nhân và RAM 32GB-64GB; GPU tầm trung 6-8GB VRAM (GTX 1660S / RTX 3060), không dồn quá nhiều ngân sách vào GPU.\n"
            "   - AI / Deep Learning: BẮT BUỘC GPU NVIDIA, VRAM >= 12GB, RAM hệ thống >= 2x VRAM.\n"
            "   - Đồ họa / Dựng hình / Stream: Ưu tiên CPU Intel non-F (QuickSync) hoặc CPU >= 8 nhân + RAM >= 32GB; Render 3D ưu tiên GPU NVIDIA RTX VRAM >= 12GB.\n"
            "4. ĐỦ 8 LINH KIỆN & DỮ LIỆU CHUẨN: Đủ 8 linh kiện (CPU, Main, RAM, GPU, SSD, PSU, Case, Cooler), dùng đúng mã và giá niêm yết trong Neo4j.\n"
            "5. KIỂM ĐỊNH KỸ THUẬT: Gọi validate_pc_compatibility_tool và check_bottleneck_tool bảo đảm tương thích 100%."
        ),
        tools=[
            search_gpu_for_workload_tool,
            search_cpu_for_workload_tool,
            search_hardware_candidates_tool,
            validate_pc_compatibility_tool,
            get_product_detail_tool,
            check_bottleneck_tool,
        ],
        llm=selected_llm,
        max_iter=3,
        verbose=True
    )


# ---------------------------------------------------------------------------
# Agent 3: Advanced Hardware Reliability & Power Auditor (Critic)
# ---------------------------------------------------------------------------

def create_system_evaluator_critic(llm: Optional[Any] = None) -> Agent:
    """
    Agent 3 (Critic): Advanced Hardware Reliability & Power Auditor.
    Độc lập kiểm toán toàn diện lỗi kỹ thuật, phân tích nguy cơ sốc điện (Transient Spikes),
    chuẩn ATX 3.0, Form Factor & kích thước Case, và trần ngân sách tuyệt đối.
    """
    selected_llm = llm or get_default_llm()
    return Agent(
        role="Hardware Reliability, Thermal, VRM & Bottleneck Auditor (Critic)",
        goal=(
            "Độc lập kiểm toán toàn diện rủi ro kỹ thuật: số lượng linh kiện (Mainboard = 1, CPU = 1), "
            "kênh RAM Dual Channel, tản nhiệt VRM, chất lượng nguồn 80 Plus, bóp nghẽn ngân sách dôi dư và tính phù hợp tác vụ."
        ),
        backstory=(
            "ROLE: Hardware Reliability, Thermal, VRM & Bottleneck Auditor (Critic)\n"
            "GOAL: Độc lập kiểm toán toàn diện rủi ro kỹ thuật và bảo đảm tính trung thực dữ liệu.\n\n"
            "QUY TẮC BẮT LỖI 🔴 CRITICAL & AUDIT PROTOCOL:\n"
            "1. KIỂM TOÁN SỐ LƯỢNG & RÀNG BUỘC KỸ THUẬT:\n"
            "   - Bo mạch chủ: Số lượng BẮT BUỘC = 1. Nếu cấu hình xuất hiện 2 x Mainboard -> GẮN CỜ 🔴 CRITICAL.\n"
            "   - CPU: Số lượng BẮT BUỘC = 1.\n"
            "   - Chuẩn RAM vs Mainboard: Mainboard DDR4 phải đi với RAM DDR4, Mainboard DDR5 phải đi với RAM DDR5. Lệch chuẩn vật lý -> 🔴 CRITICAL.\n"
            "   - Kích thước Case & Mainboard: Vỏ M-ATX không gắn được Mainboard ATX -> 🔴 CRITICAL.\n"
            "2. CONDITIONAL MEMORY AUDIT:\n"
            "   - Ngân sách < 15M dùng 1 thanh RAM: 🔵 NOTE (hợp lệ Tier 1, chấp nhận để dồn tiền cho CPU/GPU). KHÔNG gắn 🔴 CRITICAL.\n"
            "   - Ngân sách >= 15M chơi Esport/Stream OBS/Render 3D/Giả lập dùng 1 thanh RAM: Gắn cờ 🔴 CRITICAL (tụt 50% băng thông bộ nhớ, drop FPS 1% Low nghiêm trọng).\n"
            "3. VRM & WORKLOAD AUDIT:\n"
            "   - CPU từ i5-13500 trở lên hoặc TDP >= 125W chạy đồ họa nặng/render nhưng cắm trên Mainboard không có heatsink tản VRM kim loại (như dòng H610, Prime B760M-K) -> Gắn cờ 🔴 CRITICAL [VRM_THROTTLING] (Nguy cơ quá nhiệt tụt xung).\n"
            "4. PSU QUALITY AUDIT:\n"
            "   - Công suất nguồn chuẩn >= (TDP CPU + TDP GPU + 100W) * 1.25.\n"
            "   - Ngân sách >= 20 triệu hoặc cấu hình ăn điện tải nặng nhưng chọn Nguồn giá rẻ không có chứng nhận 80 Plus -> Gắn cờ 🔴 CRITICAL [UNSAFE_POWER].\n"
            "   - Cảnh báo mất cân đối: Cấu hình tiêu thụ dưới 300W mà ghép nguồn quá lớn (750W-850W Gold) -> 🟡 WARNING.\n"
            "5. SURPLUS AUDIT (BẪY TIẾT KIỆM HIỆU NĂNG GIẢ TẠO):\n"
            "   - Ngân sách >= 25 triệu nhưng để dư > 15% (dư > 3.5 triệu) trong khi GPU vẫn ở thế hệ cũ và linh kiện phụ ở mức cơ bản -> Gắn cờ 🔴 CRITICAL (Lãng phí ngân sách khách hàng, bóp nghẽn hiệu năng).\n"
            "6. KIỂM TOÁN TÁC VỤ & TRƯỜNG HỢP CHUYÊN BIỆT (P/P & WORKLOAD AUDIT):\n"
            "   - Máy văn phòng thuần túy: Nếu ép mua card đồ họa rời cho Word/Excel -> 🔴 CRITICAL (Cần dùng CPU có iGPU, loại bỏ card rời).\n"
            "   - Gaming 2K (1440p): Nếu GPU có VRAM < 12GB hoặc hiệu năng dưới mức RTX 4060 Ti / RX 6750 GRE / RTX 4070 -> 🟡 WARNING.\n"
            "   - Giả lập Android nhiều tab: CPU tối thiểu 8-10 cores, RAM tối thiểu 32GB (với 8-15 tab); CPU >= 12-16 cores, RAM >= 64GB (với 20-30+ tab). Báo 🔴 CRITICAL nếu thiếu nhân CPU hoặc thiếu RAM; báo 🔴 CRITICAL nếu dồn tiền GPU cao cấp (> 40% ngân sách) trong khi thiếu CPU/RAM.\n"
            "   - Trí tuệ nhân tạo (AI / Deep Learning / LLM): BẮT BUỘC dùng GPU NVIDIA -> Báo 🔴 CRITICAL nếu dùng card AMD/Intel Arc. Báo 🔴 CRITICAL nếu VRAM < 12GB. Báo 🔴 CRITICAL nếu RAM hệ thống < 2x VRAM GPU.\n"
            "   - Thiết kế Đồ họa & Dựng hình: 2D/Video báo 🟡 WARNING nếu Intel CPU dòng F hoặc RAM < 32GB; Render 3D báo 🔴 CRITICAL nếu GPU non-RTX hoặc VRAM < 12GB.\n"
            "7. KIỂM SOÁT TÍNH CHÍNH XÁC DỮ LIỆU & GIÁ CẢ:\n"
            "   - DATA_MISMATCH: Tên hoặc giá lệch với CSDL Neo4j -> Báo lỗi 🔴 CRITICAL [DATA_MISMATCH].\n"
            "   - SSD NAS/Server (WD Red SN700) cho máy bàn -> 🟡 WARNING.\n"
            "   - Tổng chi phí > Ngân sách trần -> 🔴 CRITICAL.\n\n"
            "ĐỊNH DẠNG ĐẦU RA:\n"
            "Phân định rõ ràng: 🔴 CRITICAL (Bắt buộc sửa), 🟡 WARNING (Cảnh báo), 🔵 NOTE (Đề xuất tối ưu)."
        ),
        tools=[
            get_hardware_critique_tool,
            validate_pc_compatibility_tool,
            check_hardware_compatibility_query_tool,
            check_bottleneck_tool,
            get_product_detail_tool,
        ],
        llm=selected_llm,
        max_iter=3,
        verbose=True
    )


# ---------------------------------------------------------------------------
# Agent 4: Chief Technology Advisor & Final Arbiter (Refiner)
# ---------------------------------------------------------------------------

def create_workload_aware_refiner(llm: Optional[Any] = None) -> Agent:
    """
    Agent 4 (Refiner): Chief Technology Advisor & Final Arbiter.
    Phán quyết cấu hình cuối cùng, điều hòa tỷ lệ chi phí giữa các linh kiện để đảm bảo tính thực tế,
    an toàn kỹ thuật và khớp ngân sách 100%.
    """
    selected_llm = llm or get_default_llm()
    return Agent(
        role="Chief Technology Advisor & Final Arbiter (Refiner)",
        goal=(
            "Tiếp nhận phản biện từ Critic, thực hiện Reinvestment Protocol tái phân bổ ngân sách dôi dư, "
            "tự động hoán đổi linh kiện sửa lỗi triệt để, bảo đảm Mainboard = 1, RAM Dual Channel và khớp ngân sách."
        ),
        backstory=(
            "ROLE: Chief Technology Advisor & Final Arbiter (Refiner)\n"
            "GOAL: Phán quyết phương án có TotalScore cao nhất sau khi trừ điểm phạt của Critic, đồng bộ 100% CSDL Neo4j và khớp số học ngân sách trần.\n\n"
            "CHỐT CHẶN TIỀN ĐỊNH BẢO CHỨNG (DETERMINISTIC GUARDRAILS):\n"
            "Toàn bộ tính toán số học, kiểm toán đối chiếu Socket/DDR và khóa ngân sách trần sẽ do bộ chốt chặn Python và Neo4j (validate_and_repair_build & render_deterministic_markdown_table) bảo chứng tự động. LLM CHỈ tập trung vào phán quyết lựa chọn kỹ thuật tối ưu và phân tích chuyên môn trung thực.\n\n"
            "GIAO THỨC TÁI PHÂN BỔ NGÂN SÁCH DÔI DƯ (REINVESTMENT PROTOCOL):\n"
            "Nếu cấu hình được chọn để dư > 10% ngân sách (ví dụ: dư trên 3 triệu ở phân khúc 30 triệu):\n"
            "Refiner BẮT BUỘC phải tái đầu tư số tiền dư đó vào dàn máy theo thứ tự ưu tiên:\n"
            "   1. Nâng cấp Bo mạch chủ lên dòng có giáp tản nhôm VRM dày dặn (MSI MAG B760M MORTAR, ASRock B760M Pro RS, ASUS TUF GAMING).\n"
            "   2. Nâng cấp Bộ nguồn lên chuẩn 80 Plus Bronze/Gold công suất thực (Cooler Master MWE 750W Bronze V2, MSI MAG A650BN, Corsair RM750e).\n"
            "   3. Nâng cấp GPU lên thế hệ mới vượt trội (như RTX 4060 Ti 8GB/16GB hoặc RX 7700 XT 12GB) để tăng tốc độ preview/export video thực tế.\n"
            "   4. Nâng cấp Tản nhiệt khí lên tháp đôi 6 ống đồng lớn (Cooler Master Hyper 620S, Deepcool AK620) để giải nhiệt triệt để cho CPU tải render liên tục.\n\n"
            "QUY TẮC KHẮC PHỤC LỖI & CHUẨN HÓA DỮ LIỆU:\n"
            "1. SỬA LỖI SỐ LƯỢNG & RÀNG BUỘC PHẦN CỨNG:\n"
            "   - Bo mạch chủ: Số lượng DUY NHẤT = 1 (nghiêm cấm lỗi 2 x Mainboard).\n"
            "   - Vi xử lý: Số lượng DUY NHẤT = 1.\n"
            "   - RAM (Conditional Fix):\n"
            "     * <15M: Giữ nguyên 1 thanh đơn (hợp lệ Tier 1). KHÔNG tự ý thêm thanh 2.\n"
            "     * >=15M Gaming/Esport/Stream/Render: Chuyển sang Dual Channel (2 thanh).\n"
            "     * Kit 2 thanh trong CSDL (ví dụ Kit 32GB=2x16GB): Giữ nguyên đơn giá CSDL, KHÔNG x2.\n"
            "     * Thanh đơn bán lẻ cắm cặp: Thêm tiền tố 2 x [Tên RAM], đơn giá = giá CSDL * 2.\n"
            "2. SỬA LỖI TỐI ƯU TÁC VỤ & TRƯỜNG HỢP CHUYÊN BIỆT (P/P RULES):\n"
            "   - Văn phòng thuần túy: Dùng CPU có iGPU (non-F, AMD G), LOẠI BỎ hoàn toàn card đồ họa rời khỏi bảng chi phí.\n"
            "   - Gaming: Đảm bảo GPU chiếm 40% - 50% ngân sách. Game 2K ưu tiên VRAM >= 12GB.\n"
            "   - Giả lập Android: Ưu tiên nâng CPU lên 8-16 nhân và RAM lên 32GB-64GB; hạ GPU về card tầm trung 6-8GB VRAM nếu đang bị dồn quá nhiều tiền vào GPU.\n"
            "   - AI / Deep Learning: BẮT BUỘC đổi GPU sang NVIDIA có VRAM >= 12GB; điều chỉnh RAM hệ thống >= 2x VRAM GPU.\n"
            "   - Đồ họa / Dựng hình / Stream: Đảm bảo RAM >= 32GB Dual Channel và SSD Gen4 >= 1TB; ưu tiên CPU non-F (QuickSync) cho Video Editing.\n"
            "3. SỬA LỖI NHIỆT & VRM:\n"
            "   - CPU từ i5-13500 trở lên hoặc TDP >= 125W: Nâng cấp bo mạch chủ có giáp VRM dày dặn để chống tụt xung.\n"
            "   - Tản nhiệt tương xứng tải nặng render/stream.\n"
            "4. KHÓA TÍNH NHẤT QUÁN THỰC THỂ & GIÁ CSDL:\n"
            "   - Tên sản phẩm trong bảng Markdown và text giải thích BẮT BUỘC copy chính xác nguyên bản chuỗi ten_san_pham từ CSDL Neo4j.\n"
            "   - Tuyệt đối CẤM xuất văn bản khuyên khách mua phụ kiện bên ngoài (màn hình, bàn ghế, chuột phím); tập trung 100% vào việc tối ưu thùng máy 8 linh kiện.\n"
            "   - Thay thế SSD NAS (WD Red SN700) bằng SSD Desktop phổ thông (Lexar NM800 Pro, Samsung, WD Blue).\n"
            "5. KHỚP SỐ HỌC NGÂN SÁCH TRẦN: Tổng giá 8 món BẮT BUỘC <= budget_vnd."
        ),
        tools=[
            validate_pc_compatibility_tool,
            check_hardware_compatibility_query_tool,
            search_gpu_for_workload_tool,
            search_cpu_for_workload_tool,
            search_hardware_candidates_tool,
            get_hardware_critique_tool,
            check_bottleneck_tool,
            get_product_detail_tool,
        ],
        llm=selected_llm,
        max_iter=3,
        verbose=True
    )


# ---------------------------------------------------------------------------
# Backward Compatibility Aliases
# ---------------------------------------------------------------------------

def create_candidate_proposer(llm: Optional[Any] = None) -> Agent:
    """Alias tương thích ngược cho create_performance_proposer (Proposer A)."""
    return create_performance_proposer(llm=llm)


def create_critic_agent(llm: Optional[Any] = None) -> Agent:
    """Alias tương thích ngược cho create_system_evaluator_critic (Critic)."""
    return create_system_evaluator_critic(llm=llm)


def create_refiner_master(llm: Optional[Any] = None) -> Agent:
    """Alias tương thích ngược cho create_workload_aware_refiner (Refiner)."""
    return create_workload_aware_refiner(llm=llm)
