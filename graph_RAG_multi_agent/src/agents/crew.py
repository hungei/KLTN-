"""
CrewAI Workflow theo mô hình Workload-Aware Recommendation.

Pipeline:
  1. WorkloadProfile phân tích ngay khi nhận request (rule-based, không tốn API call)
  2. Task 1 (Proposer A): Đề xuất bộ cấu hình hiệu năng cao nhất thỏa Hard Constraints
  3. Task 2 (Proposer B): Đề xuất bộ cấu hình P/P tốt nhất thỏa Hard Constraints
  4. Task 3 (Critic): Đánh giá hệ thống, phân loại CRITICAL/WARNING/NOTE (không tự nâng cấp)
  5. Task 4 (Refiner): Chọn winner dựa trên workload scoring, xuất báo cáo trung thực
"""

import asyncio
import os
import re
from typing import Optional, Any

from crewai import Task, Crew, Process
from dotenv import load_dotenv

from src.agents.definition import (
    create_candidate_proposer,
    create_performance_proposer,
    create_value_proposer,
    create_system_evaluator_critic,
    create_workload_aware_refiner,
)
from src.agents.memory import agent_memory
from src.services.workload_analyzer import (
    analyze_workload,
    get_critic_rules_for_profile,
    is_vague_pc_request,
    format_clarification_advisory,
)

from src.database.cypher_queries import get_component_by_name

load_dotenv()


from src.agents.nodes.helpers import (
    _reconcile_markdown_prices,
    _get_clean_price,
    validate_and_repair_build,
    render_deterministic_markdown_table,
)



import time
import logging
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type

logger = logging.getLogger(__name__)

def is_rate_limit_error(exception: Exception) -> bool:
    """Kiểm tra xem lỗi ngoại lệ có phải là 429 Resource Exhausted / Rate Limit không."""
    err_str = str(exception).lower()
    return "429" in err_str or "resource_exhausted" in err_str or "quota exceeded" in err_str or "rate limit" in err_str

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=3, min=3, max=15),
    retry=retry_if_exception_type(Exception),
    before_sleep=lambda retry_state: logger.warning(
        f"[CREWAI BACKOFF] Chạm ngưỡng giới hạn TPM (429). Tự động nghỉ {retry_state.next_action.sleep}s trước khi thử lại lượt {retry_state.attempt_number}..."
    )
)
def run_crew_safely(crew_instance, inputs: Optional[dict] = None):
    """Bọc lệnh kickoff() của CrewAI để tự động ngủ chờ khi dính lỗi 429 thay vì crash ngay."""
    res = crew_instance.kickoff(inputs=inputs) if inputs else crew_instance.kickoff()
    try:
        metrics = getattr(crew_instance, "usage_metrics", None)
        if metrics:
            p_tok = getattr(metrics, "prompt_tokens", 0) or 0
            c_tok = getattr(metrics, "completion_tokens", 0) or 0
            t_tok = getattr(metrics, "total_tokens", 0) or (p_tok + c_tok)
            # Đơn giá niêm yết Gemini Flash ($0.075/1M Input, $0.30/1M Output), tỷ giá 25.500 VND/USD
            cost_usd = (p_tok * 0.075 + c_tok * 0.300) / 1_000_000
            cost_vnd = cost_usd * 25500
            print(f"\n[TOKEN_AUDITOR] Input Tokens: {p_tok:,} | Output Tokens: {c_tok:,} | Total: {t_tok:,} | Ước tính chi phí: ${cost_usd:.5f} USD (~{cost_vnd:,.1f} VNĐ)")
    except Exception as e:
        logger.debug(f"[TOKEN_AUDITOR] Lỗi đọc usage_metrics: {e}")
    return res


async def run_graphrag_crew(
    user_question: str,
    product_name: Optional[str] = None,
    budget_vnd: Optional[int] = None,
    session_id: str = "default",
    llm: Optional[Any] = None
) -> str:
    """
    Thực thi hệ thống Multi-Agent theo mô hình Workload-Aware Recommendation.

    Luồng:
    'Phân tích Workload → Đề xuất 2 bộ ứng viên (Hard Constraints) → Đánh giá hệ thống
    (CRITICAL/WARNING only) → Chọn tối ưu theo Workload Scoring → Báo cáo trung thực'
    """
    # Ghi nhận tin nhắn người dùng vào memory
    agent_memory.add_message(session_id, role="user", content=user_question)

    # -----------------------------------------------------------------------
    # Bước 0a: Kiểm tra làm rõ thông tin nếu yêu cầu quá mơ hồ / thiếu dữ kiện cốt lõi
    # -----------------------------------------------------------------------
    if is_vague_pc_request(user_question, budget_vnd=budget_vnd):
        clarification_text = format_clarification_advisory()
        agent_memory.add_message(session_id, role="assistant", content=clarification_text)
        return clarification_text

    # -----------------------------------------------------------------------
    # Bước 0b: Phân tích Workload TRƯỚC KHI tạo agent (không tốn API call)
    # -----------------------------------------------------------------------
    profile = analyze_workload(user_question, budget_vnd=budget_vnd)
    if not profile.is_feasible and profile.feasibility_info:
        from src.services.workload_analyzer import (
            format_infeasible_budget_advisory,
            build_infeasible_budget_options,
        )
        from src.database.cypher_queries import get_reference_minimum_viable_build
        ref_build = get_reference_minimum_viable_build(profile.workload_type)
        advisory_output = format_infeasible_budget_advisory(profile.feasibility_info, reference_build=ref_build)
        advisory_options = build_infeasible_budget_options(profile.feasibility_info, original_query=user_question)
        agent_memory.set_pending_options(
            session_id,
            prompt_summary=f"Ngân sách {int(profile.feasibility_info.get('budget_vnd') or 0):,} VND chưa đủ cho yêu cầu hiện tại",
            options=advisory_options,
        )
        agent_memory.add_message(session_id, role="assistant", content=advisory_output)
        return advisory_output

    profile_text = profile.to_prompt_text()
    critic_rules = get_critic_rules_for_profile(profile)

    # -----------------------------------------------------------------------
    # Bước 1: Tạo 4 Agents
    # -----------------------------------------------------------------------
    perf_proposer = create_performance_proposer(llm=llm)
    value_proposer = create_value_proposer(llm=llm)
    critic = create_system_evaluator_critic(llm=llm)
    refiner = create_workload_aware_refiner(llm=llm)

    # -----------------------------------------------------------------------
    # Bước 2: Task 1 — Proposer A (Senior Hardware Performance Architect)
    # -----------------------------------------------------------------------
    propose_perf_task = Task(
        description=(
            f"**YÊU CẦU NGƯỜI DÙNG**: '{user_question}'\n\n"
            f"{profile_text}\n\n"
            f"## NHIỆM VỤ CỦA BẠN (Senior Hardware Performance Architect - Proposer A):\n"
            f"Đề xuất dàn PC tối ưu hiệu năng thô cao nhất theo Workload trong phạm vi ngân sách trần quy định.\n\n"
            f"**BỘ QUY TẮC RÀNG BUỘC KỸ THUẬT & NGÂN SÁCH (HARDWARE LOGIC MATRIX):**\n"
            f"1. RÀNG BUỘC SỐ LƯỢNG & TÍNH ĐỘC NHẤT (CARDINALITY):\n"
            f"   - Bo mạch chủ (Mainboard): Số lượng LUÔN LUÔN = 1. Nghiêm cấm lỗi nhân bản linh kiện (2 x Mainboard).\n"
            f"   - Vi xử lý (CPU): Số lượng LUÔN LUÔN = 1.\n"
            f"   - Ổ cứng SSD: Tối thiểu 1 ổ SSD NVMe (M.2) để cài hệ điều hành. Phân loại chuẩn: Dùng SSD người dùng phổ thông (Kingston NV2, Lexar NM800/NM790, Samsung, WD Blue SN580), TUYỆT ĐỐI KHÔNG chọn SSD chuyên dụng lưu trữ NAS/Server (WD Red SN700, Seagate IronWolf).\n"
            f"2. CẤU HÌNH RAM THEO TÁC VỤ:\n"
            f"   - PC Gaming hoặc Đồ họa: BẮT BUỘC sử dụng Dual Channel (2 hoặc 4 thanh, ví dụ: 2x8GB, 2x16GB) để tối ưu băng thông và FPS. Tuyệt đối không chọn 1 thanh đơn lẻ.\n"
            f"   - PC Văn phòng ngân sách hẹp (< 8 triệu): Có thể chấp nhận 1 thanh 8GB hoặc 1 thanh 16GB.\n"
            f"   - Mainboard & RAM: Đúng chuẩn bộ nhớ (Mainboard DDR4 chỉ nhận RAM DDR4; Mainboard DDR5 chỉ nhận RAM DDR5).\n"
            f"3. CÔNG THỨC NGUỒN (PSU) & CÂN ĐỐI CÔNG SUẤT:\n"
            f"   - Công suất nguồn tối thiểu >= (TDP CPU + TDP GPU + 100W phụ tải khác) * 1.25\n"
            f"   - Đảm bảo cân đối: Không dùng nguồn quá lớn (750W - 850W Gold) cho các cấu hình tiêu thụ dưới 300W (như i3/i5 non-K đi cùng card RTX 3050/4060).\n"
            f"4. TỐI ƯU THEO TỪNG NHU CẦU & TRƯỜNG HỢP CHUYÊN BIỆT (P/P RULES):\n"
            f"   - PC Văn phòng thuần túy: Ưu tiên CPU có iGPU (non-F, AMD dòng G). TUYỆT ĐỐI KHÔNG đề xuất VGA rời. Vỏ case gọn gàng, tản khí êm ái, không RGB.\n"
            f"   - PC Gaming: GPU chiếm 40% - 50% tổng ngân sách. Gaming 2K (1440p) tối thiểu RTX 4060 Ti, RX 6750 GRE hoặc RTX 4070 trở lên (VRAM >= 12GB).\n"
            f"   - PC Giả lập Android nhiều tab (Nox, LDPlayer, Memu): CPU nhiều nhân/luồng và RAM tối thiểu 32GB (8-15 tab) hoặc 64GB (20-30+ tab); GPU chỉ cần tầm trung 6-8GB VRAM (GTX 1660S / RTX 3060 / RTX 4060), không dồn tiền GPU làm thiếu CPU/RAM. SSD NVMe tốc độ cao IOPS và TBW lớn.\n"
            f"   - PC Trí tuệ nhân tạo (AI / Deep Learning / LLM / Stable Diffusion): BẮT BUỘC dùng GPU NVIDIA (CUDA/Tensor Core), VRAM tối thiểu 12GB (train >= 16GB), RAM hệ thống tối thiểu gấp đôi VRAM GPU.\n"
            f"   - PC Thiết kế Đồ họa & Dựng hình: 2D/Video ưu tiên CPU Intel non-F (có iGPU cho QuickSync) và RAM >= 32GB; Render 3D ưu tiên GPU NVIDIA RTX VRAM >= 12GB và CPU nhiều nhân thực.\n"
            f"5. ĐỒNG BỘ NGÂN SÁCH TRẦN (ABSOLUTE HARD CEILING):\n"
            f"   - Ngân sách trần quy định: {profile.budget_vnd:,} VND là TRẦN CỐ ĐỊNH (Hard Ceiling).\n"
            f"   - Tổng giá tất cả linh kiện BẮT BUỘC: Total_Price <= {profile.budget_vnd:,} VND.\n"
            f"6. 100% linh kiện và đơn giá phải được tra cứu từ Knowledge Graph thông qua tool (Zero Hallucination)."
        ),
        expected_output=(
            "Bộ Cấu Hình A (Raw Performance Tối Đa) gồm đầy đủ linh kiện: CPU, Mainboard (duy nhất 1), RAM (Dual-Channel nếu Gaming/Đồ họa), "
            "GPU (hoặc iGPU nếu văn phòng), SSD NVMe phổ thông (không dùng NAS SSD), PSU cân đối theo công thức, Case, Cooler "
            "(tên chính xác trong Knowledge Graph + thông số + giá từng món). "
            "Tổng giá số học chính xác <= Ngân sách trần. Giải thích ngắn gọn tối ưu hiệu năng."
        ),
        agent=perf_proposer
    )

    # -----------------------------------------------------------------------
    # Bước 3: Task 2 — Proposer B (Price-to-Performance & Value Specialist)
    # -----------------------------------------------------------------------
    propose_value_task = Task(
        description=(
            f"**YÊU CẦU NGƯỜI DÙNG**: '{user_question}'\n\n"
            f"{profile_text}\n\n"
            f"## NHIỆM VỤ CỦA BẠN (Price-to-Performance (P/P) & Value Specialist - Proposer B):\n"
            f"Đề xuất dàn PC đạt ngưỡng đủ dùng tối ưu (Adequacy Floor), cân đối giữa chi phí và độ nhạy tác vụ để không bị nghẽn hiệu năng.\n\n"
            f"**BỘ QUY TẮC RÀNG BUỘC KỸ THUẬT & P/P (HARDWARE & VALUE MATRIX):**\n"
            f"1. RÀNG BUỘC SỐ LƯỢNG & TÍNH ĐỘC NHẤT:\n"
            f"   - Mainboard: DUY NHẤT 1 bo mạch chủ (nghiêm cấm nhân bản 2 x Mainboard).\n"
            f"   - CPU: DUY NHẤT 1 vi xử lý.\n"
            f"   - SSD: Chọn SSD M.2 NVMe người dùng phổ thông (WD Blue SN580, Kingston NV2, Samsung, Lexar). TUYỆT ĐỐI KHÔNG chọn SSD hệ thống mạng NAS/Server (WD Red SN700, Seagate IronWolf).\n"
            f"2. CẤU HÌNH RAM THEO TÁC VỤ:\n"
            f"   - Gaming hoặc Đồ họa: BẮT BUỘC Dual Channel (2x8GB, 2x16GB) để tối ưu băng thông. Không chọn 1 thanh đơn lẻ.\n"
            f"   - Văn phòng < 8 triệu: Có thể chấp nhận 1 thanh 8GB hoặc 1 thanh 16GB.\n"
            f"   - Kiểm soát giá RAM DDR4 không bị đội lên ngang bằng hoặc cao hơn DDR5 cao cấp.\n"
            f"3. CÔNG THỨC NGUỒN CÂN ĐỐI & CHUẨN AN TOÀN:\n"
            f"   - PSU >= (TDP CPU + TDP GPU + 100W) * 1.25. Cấu hình >= 20 triệu bắt buộc dùng nguồn 80 Plus Bronze/Gold an toàn.\n"
            f"4. TỐI ƯU CHI PHÍ THỰC TẾ (P/P) & BẢO ĐẢM HIỆU NĂNG TÁC VỤ:\n"
            f"   - Máy văn phòng thuần túy: Ưu tiên iGPU, TUYỆT ĐỐI KHÔNG VGA rời. Vỏ case gọn, tản khí êm, không RGB.\n"
            f"   - Gaming 1080p: CPU xung đơn nhân cao, GPU tối thiểu GTX 1650 / RX 6600 / RTX 3050 / RTX 4060.\n"
            f"   - Giả lập Android: Ưu tiên CPU 8-16 nhân và RAM 32GB-64GB; GPU tầm trung 6-8GB VRAM (GTX 1660S / RTX 3060), không dồn quá nhiều ngân sách vào GPU.\n"
            f"   - AI / Deep Learning: BẮT BUỘC GPU NVIDIA, VRAM >= 12GB, RAM hệ thống >= 2x VRAM.\n"
            f"   - Đồ họa / Dựng hình / Stream: Tốc độ render project và encode video tỷ lệ thuận với GPU đời mới (NVENC Gen 8 / AV1), giáp tản VRM bo mạch chủ và độ an toàn của nguồn. TUYỆT ĐỐI KHÔNG tự ý giữ lại khoản tiền dôi dư > 10% ngân sách nếu hệ thống vẫn đang dùng Mainboard không giáp tản VRM, Nguồn giá rẻ non-80 Plus hoặc GPU thế hệ cũ. TUYỆT ĐỐI KHÔNG sinh lời khuyên khách hàng giữ tiền mua phụ kiện bên ngoài (màn hình, chuột, phím, bàn ghế).\n"
            f"   - TẬN DỤNG NGÂN SÁCH HIỆU QUẢ: Tận dụng từ 90% - 100% ngân sách trần ({profile.budget_vnd:,} VND) để tối đa hóa phần cứng, tránh để thừa ngân sách lớn làm giảm hiệu năng thực tế của dàn máy.\n"
            f"5. Bắt buộc tra cứu thông số/đơn giá thực tế từ Knowledge Graph qua tools (Zero Hallucination)."
        ),
        expected_output=(
            "Bộ Cấu Hình B (Chuẩn Ngưỡng Đủ Dùng Tối Ưu - Adequacy Floor) gồm đầy đủ linh kiện: "
            "CPU, Mainboard (duy nhất 1), RAM (Dual-Channel nếu Gaming/Đồ họa), GPU (hoặc iGPU), SSD NVMe phổ thông, PSU cân đối, Case, Cooler "
            "(tên chính xác trong Knowledge Graph + thông số + giá từng món). "
            "Tổng giá số học chính xác. Tuyệt đối không khuyên khách mua phụ kiện bên ngoài (màn hình, bàn ghế); tập trung 100% vào việc tối ưu thùng máy 8 linh kiện."
        ),
        agent=value_proposer
    )

    # -----------------------------------------------------------------------
    # Bước 4: Task 3 — Critic (Hardware Reliability & Bottleneck Auditor)
    # -----------------------------------------------------------------------
    critique_task = Task(
        description=(
            f"**WORKLOAD**: {profile.workload_label} | **NGÂN SÁCH TRẦN CỐ ĐỊNH**: {profile.budget_vnd:,} VND\n\n"
            f"{critic_rules}\n\n"
            f"## NHIỆM VỤ CỦA BẠN (Advanced Hardware Reliability & Power Auditor - Critic):\n"
            f"Độc lập kiểm toán toàn diện lỗi kỹ thuật, phân tích nguy cơ sốc điện (Transient Spikes), "
            f"chuẩn nguồn, và nghẽn cổ chai thích ứng theo từng thể loại phần mềm.\n\n"
            f"**HỆ THỐNG KIỂM TOÁN MỞ RỘNG (AUDIT PROTOCOL):**\n"
            f"1. KIỂM TOÁN SỐ LƯỢNG & RÀNG BUỘC PHẦN CỨNG:\n"
            f"   - 🔴 CRITICAL: Mainboard số lượng > 1 (lỗi nhân bản 2 x Mainboard), CPU > 1.\n"
            f"   - CONDITIONAL MEMORY AUDIT: Ngân sách < 15M dùng 1 thanh RAM: 🔵 NOTE (hợp lệ Tier 1). Ngân sách >= 15M chơi Gaming/Đồ họa/Stream dùng 1 thanh: 🔴 CRITICAL.\n"
            f"   - 🔴 CRITICAL: Socket CPU != Socket Mainboard, lệch chuẩn RAM (DDR4 vs DDR5).\n"
            f"   - 🔴 CRITICAL: Vỏ Micro-ATX (M-ATX) lắp Bo mạch chủ ATX (không vừa vật lý).\n"
            f"   - 🟡 WARNING: Dùng SSD chuyên dụng mạng NAS/Server (WD Red SN700, Seagate IronWolf) cho cấu hình người dùng phổ thông thay vì SSD desktop phổ thông (WD Blue SN580, Kingston NV2, Samsung 980).\n"
            f"   - 🟡 WARNING: Dàn máy < 300W (như i3/i5 non-K + RTX 3050/4060) dùng nguồn quá lớn 750W-850W Gold gây lãng phí chi phí P/P.\n"
            f"2. KIỂM TOÁN CÔNG SUẤT VÀ CHẤT LƯỢNG NGUỒN (PSU QUALITY AUDIT):\n"
            f"   - Công thức chuẩn: P_PSU >= (TDP CPU + TDP GPU + 100W) * 1.25 (với iGPU: hệ số 1.20, tối thiểu 350W).\n"
            f"   - 🔴 CRITICAL: Ngân sách >= 20 triệu hoặc cấu hình ăn điện tải nặng nhưng chọn Nguồn giá rẻ không có chứng nhận 80 Plus.\n"
            f"   - 🔴 CRITICAL: P_PSU < (TDP_CPU + TDP_GPU) * 1.15 hoặc dùng GPU > 300W với nguồn dưới 750W.\n"
            f"   - 🟡 WARNING: P_PSU < P_Chuan.\n"
            f"   - 🟢 PASS: P_PSU >= P_Chuan.\n\n"
            f"3. KIỂM TOÁN NHIỆT ĐỘ & VRM:\n"
            f"   - 🔴 CRITICAL: CPU từ i5-13500 trở lên hoặc TDP >= 125W dùng tản mini rẻ tiền < 500k hoặc lắp trên bo mạch chủ H-series / B-series cấp thấp không heatsink tản VRM kim loại.\n"
            f"4. KIỂM TOÁN BẪY TIẾT KIỆM NGHẼN NGÂN SÁCH (SURPLUS AUDIT):\n"
            f"   - 🔴 CRITICAL: Ngân sách >= 25 triệu nhưng để dư > 15% (dư > 3.5 triệu) trong khi GPU vẫn ở thế hệ cũ và linh kiện phụ ở mức cơ bản (Lãng phí ngân sách khách hàng, bóp nghẽn hiệu năng).\n"
            f"5. KIỂM TOÁN TÁC VỤ & TRƯỜNG HỢP CHUYÊN BIỆT:\n"
            f"   - Máy Văn phòng thuần túy: Gắn cờ đỏ 🔴 nếu đề xuất VGA rời khi CPU đã có iGPU.\n"
            f"   - Gaming 2K: Báo 🔴 nếu GPU có VRAM < 12GB hoặc hiệu năng dưới mức RTX 4060 Ti / RX 6750 GRE.\n"
            f"   - Giả lập Android: Báo 🔴 nếu CPU < 8 nhân hoặc RAM < 32GB (hoặc RAM < 64GB khi ngân sách cao); báo 🔴 nếu dồn tiền GPU > 40% ngân sách.\n"
            f"   - AI / Deep Learning: Báo 🔴 nếu GPU không phải NVIDIA (AMD/Intel Arc); báo 🔴 nếu VRAM < 12GB; báo 🔴 nếu RAM hệ thống < 2x VRAM GPU.\n"
            f"   - Đồ họa / Dựng hình: Báo 🟡 nếu Intel CPU dòng F (thiếu QuickSync cho Video) hoặc RAM < 32GB; Render 3D báo 🔴 nếu GPU non-RTX hoặc VRAM < 12GB.\n"
            f"   - 🔴 CRITICAL VƯỢT TRẦN NGÂN SÁCH: Cấu hình có tổng giá > {profile.budget_vnd:,} VND.\n\n"
            f"**Format báo cáo BẮT BUỘC:**\n"
            f"```\n"
            f"=== BÁO CÁO KIỂM TOÁN BỘ A (Hiệu năng) ===\n"
            f"- Đánh giá tương thích Socket/RAM/Khe M.2, Kích thước, Tản nhiệt & VRM Bo mạch chủ\n"
            f"- Đánh giá nguồn PSU & Khả năng chịu tải đỉnh\n"
            f"- Đánh giá Bottleneck theo thể loại phần mềm\n"
            f"🔴 CRITICAL: [...]\n"
            f"🟡 WARNING: [...]\n"
            f"🔵 NOTE: [...]\n\n"
            f"=== BÁO CÁO KIỂM TOÁN BỘ B (Chi phí P/P) ===\n"
            f"- Đánh giá tương thích Socket/RAM/Khe M.2, Kích thước, Tản nhiệt & VRM Bo mạch chủ\n"
            f"- Đánh giá nguồn PSU & Khả năng chịu tải đỉnh\n"
            f"- Đánh giá Bottleneck theo thể loại phần mềm\n"
            f"🔴 CRITICAL: [...]\n"
            f"🟡 WARNING: [...]\n"
            f"🔵 NOTE: [...]\n\n"
            f"=== TỔNG KẾT RỦI RO KỸ THUẬT ===\n"
            f"(Khẳng định rõ bộ nào đủ tiêu chuẩn tin cậy để vận hành lâu dài, tuyệt đối không tự ý thay linh kiện)\n"
            f"```"
        ),
        expected_output=(
            "Báo cáo kiểm toán kỹ thuật khắt khe phân loại CRITICAL/WARNING/NOTE cho cả 2 bộ cấu hình A và B. "
            "Kiểm tra đầy đủ số lượng Mainboard=1, RAM Dual-Channel, chuẩn RAM DDR4/DDR5, kích thước Case/Main, "
            "công suất nguồn theo công thức, phân loại SSD phổ thông vs NAS, và không tự ý can thiệp đổi linh kiện."
        ),
        agent=critic,
        context=[propose_perf_task, propose_value_task]
    )

    # -----------------------------------------------------------------------
    # -----------------------------------------------------------------------
    # Bước 5: Task 4 — Refiner (Chief Technology Advisor & Final Arbiter)
    # -----------------------------------------------------------------------
    refine_task = Task(
        description=(
            f"**WORKLOAD**: {profile.workload_label} | **TRẦN NGÂN SÁCH (HARD CEILING)**: {profile.budget_vnd:,} VND\n\n"
            f"**SCORING WEIGHTS:**\n"
            f"- GPU Performance: {profile.scoring.gpu_performance:.0%}\n"
            f"- CPU Performance: {profile.scoring.cpu_performance:.0%}\n"
            f"- RAM Capacity: {profile.scoring.ram_capacity:.0%}\n"
            f"- Storage Speed: {profile.scoring.storage_speed:.0%}\n"
            f"- System Balance (no bottleneck): {profile.scoring.system_balance:.0%}\n"
            f"- Value for Money: {profile.scoring.value_for_money:.0%}\n\n"
            f"## NHIỆM VỤ CỦA BẠN (Chief Technology Advisor & Final Arbiter - Refiner):\n"
            f"Đưa ra phán quyết tối hậu, xử lý dứt điểm các cảnh báo nguồn điện và nghẽn cổ chai mở rộng từ Critic, "
            f"thực hiện Reinvestment Protocol nếu dư > 10% ngân sách, đảm bảo cấu hình 8 linh kiện đạt chuẩn an toàn điện áp và hiệu năng thực tế.\n\n"
            f"**GIAO THỨC TÁI PHÂN BỔ NGÂN SÁCH DÔI DƯ (REINVESTMENT PROTOCOL):**\n"
            f"Nếu cấu hình được chọn để dư > 10% ngân sách (ví dụ: dư trên 3 triệu ở phân khúc 30 triệu):\n"
            f"BẮT BUỘC tái đầu tư số tiền dư đó vào dàn máy theo thứ tự ưu tiên:\n"
            f"   1. Nâng cấp Bo mạch chủ lên dòng có giáp tản nhôm VRM dày dặn (MSI MAG B760M MORTAR, ASRock B760M Pro RS, ASUS TUF GAMING).\n"
            f"   2. Nâng cấp Bộ nguồn lên chuẩn 80 Plus Bronze/Gold công suất thực (Cooler Master MWE 750W Bronze V2, MSI MAG A650BN, Corsair RM750e).\n"
            f"   3. Nâng cấp GPU lên thế hệ mới vượt trội (như RTX 4060 Ti 8GB/16GB hoặc RX 7700 XT 12GB) để tăng tốc độ preview/export video thực tế.\n"
            f"   4. Nâng cấp Tản nhiệt khí lên tháp đôi 6 ống đồng lớn (Cooler Master Hyper 620S, Deepcool AK620) để giải nhiệt triệt để cho CPU tải render liên tục.\n\n"
            f"**INSTRUCTIONS VỀ TỰ ĐỘNG KHẮC PHỤC LỖI (AUTO-REMEDIATION RULES):**\n"
            f"1. SỬA LỖI TẢN NHIỆT & VRM CHO CPU ĂN ĐIỆN CAO:\n"
            f"   - Nếu Critic báo lỗi Tản nhiệt yếu hoặc Mainboard yếu gánh CPU từ i5-13500 trở lên hoặc TDP >= 125W:\n"
            f"     + Phương án A (Nếu ngân sách cho phép): Nâng Mainboard lên dòng có heatsink tản nhiệt dày (như MSI MAG B760M MORTAR / TUF GAMING B760M) và nâng Tản nhiệt lên tản tháp đôi 6 ống đồng (Cooler Master Hyper 620S) hoặc tản nước AIO 240/360mm.\n"
            f"     + Phương án B (Nếu ngân sách eo hẹp/chạm trần): HẠ CPU từ dòng K (i5-14600K) xuống dòng thường mát hơn (i5-13400F hoặc i5-14400F - TDP 65W). Dùng khoản tiền chênh lệch ~3 triệu đồng này để bù cho Mainboard chất lượng tốt và Tản nhiệt tháp chuẩn mực.\n\n"
            f"2. QUY TẮC CẮM RAM (RAM SELECTION & DUAL-CHANNEL):\n"
            f"   - PC Gaming hoặc Đồ họa: BẮT BUỘC sử dụng Dual Channel (2 thanh, ví dụ 2 x 8GB hoặc 2 x 16GB) để tối ưu băng thông và FPS.\n"
            f"   - PC Văn phòng ngân sách hẹp (< 8 triệu): Giữ nguyên 1 thanh đơn lẻ, TUYỆT ĐỐI KHÔNG tự ý nhân đôi làm đội giá.\n"
            f"   - Kit đôi đóng gói sẵn đã có 2 thanh thì KHÔNG thêm tiền tố '2 x ' tránh nhân đôi giá.\n\n"
            f"3. RÀNG BUỘC SỐ LƯỢNG & Ổ CỨNG:\n"
            f"   - Bo mạch chủ (Mainboard): DUY NHẤT 1 bo mạch chủ (nghiêm cấm 2 x Mainboard).\n"
            f"   - Vi xử lý (CPU): DUY NHẤT 1 CPU.\n"
            f"   - Ổ cứng: Phải chọn SSD NVMe phổ thông (WD Blue SN580, Kingston NV2, Samsung, Lexar). TUYỆT ĐỐI KHÔNG chọn SSD hệ thống mạng NAS/Server (WD Red SN700, Seagate IronWolf).\n\n"
            f"4. NGUỒN (PSU) & CÂN ĐỐI:\n"
            f"   - Công suất nguồn tối thiểu >= (TDP CPU + TDP GPU + 100W) * 1.25\n"
            f"   - Cân đối công suất: Cấu hình tiêu thụ < 300W dùng nguồn 500W-600W, không lãng phí 750W-850W Gold.\n\n"
            f"5. TRIỆT TIÊU ẢO GIÁC DỮ LIỆU (ZERO RAG/ENTITY MISMATCH):\n"
            f"   - Tên sản phẩm hiển thị trong bảng Markdown, SKU, và đoạn phân tích Điểm mạnh/Hạn chế PHẢI LẤY NGUYÊN BẢN từ trường `ten_san_pham` trả về của CSDL Neo4j.\n"
            f"   - Tuyệt đối không tự ý viết lại hoặc tráo đổi tên gọi linh kiện.\n\n"
            f"6. KIỂM SOÁT SỐ HỌC NGÂN SÁCH TRẦN (HARD CEILING):\n"
            f"   - Mọi thay đổi linh kiện để bù đắp nguồn/CPU/tản nhiệt PHẢI bảo đảm: Tổng cộng = Tổng chính xác của từng dòng đơn giá trong bảng 8 linh kiện, và Tổng giá BẮT BUỘC <= {profile.budget_vnd:,} VND.\n\n"
            f"7. XUẤT KẾT QUẢ CUỐI CÙNG:\n"
            f"   - Xuất bảng Markdown hoàn thiện đủ linh kiện kèm giá tiền thực tế:\n"
            f"| Linh kiện | Mã & Tên sản phẩm | Đơn giá (VNĐ) | Lý do lựa chọn & Khắc phục rủi ro |\n"
            f"| :--- | :--- | :--- | :--- |\n"
            f"| **CPU** | ... | ... VND | ... |\n"
            f"| **Mainboard** | ... | ... VND | ... |\n"
            f"| **RAM** | ... | ... VND | ... |\n"
            f"| **GPU** | ... | ... VND | ... |\n"
            f"| **SSD/Storage** | ... | ... VND | ... |\n"
            f"| **PSU** | ... | ... VND | ... |\n"
            f"| **Case** | ... | ... VND | ... |\n"
            f"| **Cooler** | ... | ... VND | ... |\n"
            f"| **TỔNG CỘNG** | **Toàn bộ cấu hình hoàn chỉnh** | **[TỔNG_CỘNG_CHÍNH_XÁC] VND** | **Đạt chuẩn kỹ thuật & tối ưu ngân sách** |\n\n"
            f"8. ĐÁNH GIÁ CHUYÊN MÔN THEO ĐÚNG TÁC VỤ '{profile.workload_label.upper()}':\n"
            f"   - Phân tích năng lực thực tế của linh kiện chủ lực ({profile.primary_bottleneck_component}) đối với yêu cầu '{profile.workload_label}'.\n"
            f"   - Nêu rõ công suất nguồn thực tế, mức headroom an toàn (%) và khả năng chịu tải đỉnh.\n"
            f"   - Đánh giá băng thông bộ nhớ RAM (Single hay Dual-Channel) và tốc độ phản hồi của SSD NVMe.\n"
            f"   - Bắt buộc gọi validate_pc_compatibility_tool để xác minh phương án cuối cùng pass 100% không còn lỗi."
        ),
        expected_output=(
            "Báo cáo tư vấn PC hoàn chỉnh của Chuyên gia tư vấn trưởng gồm:\n"
            "1. Phán quyết lựa chọn và phương án khắc phục triệt để các cảnh báo nguồn và nghẽn từ Critic.\n"
            "2. Bảng Markdown 4 cột chuẩn định dạng gồm đủ 8 linh kiện: Linh kiện | Mã & Tên sản phẩm | Đơn giá (VNĐ) | Lý do lựa chọn & Khắc phục rủi ro.\n"
            "3. Dòng TỔNG CỘNG số học chính xác tuyệt đối (<= Budget).\n"
            f"4. Mục 'Phân tích an toàn điện năng & Tránh nghẽn' kèm đánh giá chuyên sâu cho tác vụ {profile.workload_label}."
        ),
        agent=refiner,
        context=[propose_perf_task, propose_value_task, critique_task]
    )

    # -----------------------------------------------------------------------
    # Bước 6: Tạo Crew và thực thi
    # -----------------------------------------------------------------------
    crew = Crew(
        agents=[perf_proposer, value_proposer, critic, refiner],
        tasks=[propose_perf_task, propose_value_task, critique_task, refine_task],
        process=Process.sequential,
        verbose=True
    )

    result = await asyncio.to_thread(run_crew_safely, crew)
    final_output = str(result)

    # 1. Bóc tách 8 linh kiện từ kết quả cuối cùng để chạy kiểm toán tiền định
    extracted_build = {}
    cat_keys = {
        "cpu": "CPU", "vi xử lý": "CPU", "processor": "CPU",
        "mainboard": "Mainboard", "bo mạch chủ": "Mainboard", "main": "Mainboard",
        "ram": "RAM", "bộ nhớ": "RAM",
        "gpu": "GPU", "vga": "GPU", "card màn hình": "GPU", "card đồ họa": "GPU",
        "ssd": "Storage", "storage": "Storage", "ổ cứng": "Storage",
        "psu": "PSU", "nguồn": "PSU", "nguon": "PSU",
        "case": "Case", "vỏ máy": "Case", "vỏ case": "Case", "thùng máy": "Case",
        "cooler": "Cooler", "tản nhiệt": "Cooler", "tan nhiet": "Cooler",
    }
    for line in final_output.split("\n"):
        line_clean = line.strip()
        if "|" in line_clean and not any(h in line_clean.lower() for h in ["tổng cộng", "tong cong", "---", "đơn giá", "stt |", "| stt"]):
            cols = [c.strip() for c in line_clean.split("|")[1:-1]]
            if len(cols) >= 2:
                found_cat = None
                name_val = ""
                for idx, col in enumerate(cols):
                    col_low = col.lower()
                    for k, standard_cat in cat_keys.items():
                        if k in col_low:
                            found_cat = standard_cat
                            if idx + 1 < len(cols):
                                name_val = cols[idx + 1]
                            break
                    if found_cat:
                        break

                if found_cat and found_cat not in extracted_build and name_val:
                    clean_name = re.sub(r'^\*+|\*+$', '', name_val).strip()
                    extracted_build[found_cat] = clean_name

    # 2. Fallback: Trích xuất từ bullet points hoặc text nếu bảng Markdown không nhận đủ 5 món
    if len(extracted_build) < 5:
        for line in final_output.split("\n"):
            line_c = line.strip()
            m_bullet = re.search(r'(?:[-*•]|\d+\.)\s*\*{0,2}(cpu|mainboard|main|bo mạch|ram|bộ nhớ|gpu|vga|card|storage|ssd|ổ cứng|psu|nguồn|case|vỏ|cooler|tản)\*{0,2}\s*[:\-]\s*(.+)', line_c, re.IGNORECASE)
            if m_bullet:
                c_raw = m_bullet.group(1).lower()
                val_raw = m_bullet.group(2).strip()
                val_clean = re.sub(r'\(.*?\)|[-–]\s*[\d.,]+\s*(?:vnd|đ).*$', '', val_raw).strip()
                val_clean = re.sub(r'^\*+|\*+$', '', val_clean).strip()
                for k, std_cat in cat_keys.items():
                    if k in c_raw:
                        if std_cat not in extracted_build and val_clean:
                            extracted_build[std_cat] = val_clean
                        break

    # Nếu trích xuất đủ linh kiện (>= 4 món), chạy validate_and_repair_build và thay thế bảng bằng render_deterministic_markdown_table
    effective_ceiling = profile.budget_vnd if (profile.budget_vnd and profile.budget_vnd > 0) else 25_000_000
    if len(extracted_build) >= 4:
        repaired_build = validate_and_repair_build(extracted_build, effective_ceiling)
        table_md, actual_tot = render_deterministic_markdown_table(repaired_build, effective_ceiling)
        # Lưu vào build_context của memory để các lượt chat tiếp theo kế thừa hoàn hảo
        agent_memory.update_build_context(session_id, repaired_build)
        # Loại bỏ 100% các dòng Markdown table do LLM tự vẽ để triệt tiêu trôi dạt dữ liệu
        non_table_lines = [
            line for line in final_output.split("\n")
            if not (line.strip().startswith("|") and line.strip().endswith("|"))
        ]
        llm_technical_review = "\n".join(non_table_lines).strip()
        final_output = f"{table_md}\n\n{llm_technical_review}"
    else:
        final_output = _reconcile_markdown_prices(final_output, budget_vnd=effective_ceiling)

    # Ghi nhận kết quả vào memory
    agent_memory.add_message(session_id, role="assistant", content=final_output)

    return final_output


def run_graphrag_crew_sync(
    user_question: str,
    product_name: Optional[str] = None,
    budget_vnd: Optional[int] = None,
    session_id: str = "default",
    llm: Optional[Any] = None
) -> str:
    """
    Phiên bản đồng bộ (Synchronous) phục vụ cho CLI script hoặc test đơn lẻ.
    """
    import asyncio
    return asyncio.run(run_graphrag_crew(
        user_question=user_question,
        product_name=product_name,
        budget_vnd=budget_vnd,
        session_id=session_id,
        llm=llm
    ))
