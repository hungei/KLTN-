from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any


# ---------------------------------------------------------------------------
# Data Structures
# ---------------------------------------------------------------------------

@dataclass
class ParsedRequirement:
    """Yêu cầu người dùng sau khi bóc tách đa chiều."""
    raw_query: str
    max_budget_vnd: Optional[int] = None
    has_explicit_budget: bool = False
    primary_intent: str = "general"               # gaming, content_creation, ai_ml, office, general
    workload_type: str = "gaming_1080p"
    workload_label: str = "Gaming 1080p"
    target_resolution: Optional[str] = None       # 1080p, 2k, 4k
    target_fps: Optional[str] = None              # 60fps, 144fps+, competitive
    target_apps: List[str] = field(default_factory=list)
    multitasking_heavy: bool = False
    storage_min_gb: int = 500
    future_upgrade_intent: bool = False
    special_notes: List[str] = field(default_factory=list)


@dataclass
class ComponentSensitivity:
    """
    Độ nhạy cảm của từng danh mục linh kiện đối với workload (thang điểm 1-10).
    Linh kiện có độ nhạy cao sẽ được ưu tiên đầu tư khi có ngân sách dư.
    """
    gpu: float = 5.0
    cpu: float = 5.0
    ram: float = 5.0
    storage: float = 5.0
    mainboard: float = 5.0
    psu: float = 5.0
    cooler: float = 5.0


@dataclass
class AdequacyFloor:
    """
    Ngưỡng 'ĐỦ DÙNG' tối thiểu để đáp ứng mượt mà nhu cầu của người dùng.
    Dưới ngưỡng này -> Không đạt yêu cầu.
    Đạt ngưỡng này -> Đã hoàn thành nhiệm vụ cơ bản; các nâng cấp tiếp theo
    phải được đánh giá dựa trên Marginal Benefit.
    """
    vram_min_gb: int = 0
    ram_min_gb: int = 16
    cpu_cores_min: int = 4
    require_dedicated_gpu: bool = True
    storage_min_gb: int = 500
    psu_min_w: int = 500
    psu_headroom_pct: float = 0.15
    require_vrm_heatsink: bool = False
    require_nvenc: bool = False
    require_nvenc_av1: bool = False
    require_80_plus_psu: bool = False
    require_dual_channel: bool = False


@dataclass
class ArchetypeStrategy:
    """Chiến lược cho 1 Archetype cấu hình."""
    name: str                       # value, balanced, performance, upgrade
    label: str
    description: str
    target_spending_ratio: float    # Tỷ lệ chi tiêu dự kiến so với Max Budget (ví dụ: Value: 0.65 - 0.85)
    component_weights: Dict[str, float]


@dataclass
class BudgetAllocation:
    """Phân bổ ngân sách tham chiếu (VND) — giữ để tương thích ngược."""
    gpu: int = 0
    cpu: int = 0
    mainboard: int = 0
    ram: int = 0
    psu: int = 0
    storage: int = 0
    cooler: int = 0
    case: int = 0


@dataclass
class HardConstraints:
    """Các ràng buộc kỹ thuật cứng (Hard Constraints) PHẢI thỏa mãn."""
    vram_min_gb: int = 0
    ram_min_gb: int = 16
    cpu_cores_min: int = 4
    psu_headroom_pct: float = 0.20
    require_dedicated_gpu: bool = True
    storage_min_gb: int = 500
    require_vrm_heatsink: bool = False
    require_nvenc: bool = False
    require_nvenc_av1: bool = False
    require_80_plus_psu: bool = False
    require_dual_channel: bool = False


@dataclass
class ScoringWeights:
    """Trọng số đánh giá tổng thể (tổng = 1.0)."""
    gpu_performance: float = 0.35
    cpu_performance: float = 0.25
    ram_capacity: float = 0.10
    storage_speed: float = 0.05
    system_balance: float = 0.15
    value_for_money: float = 0.10


class WorkloadProfile(dict):
    """Toàn bộ thông tin ngữ cảnh và tiêu chí đánh giá PC Build. Kế thừa dict để vừa là dict vừa có attribute access."""
    def __init__(
        self,
        workload_type: str = "gaming_1080p",
        workload_label: str = "Gaming 1080p",
        budget_vnd: int = 25_000_000,
        has_explicit_budget: bool = False,
        parsed_req: Optional[ParsedRequirement] = None,
        sensitivities: Optional[ComponentSensitivity] = None,
        adequacy_floor: Optional[AdequacyFloor] = None,
        archetypes: Optional[List[ArchetypeStrategy]] = None,
        allocation: Optional[BudgetAllocation] = None,
        constraints: Optional[HardConstraints] = None,
        scoring: Optional[ScoringWeights] = None,
        rationale: str = "",
        primary_bottleneck_component: str = "GPU",
        dynamic_profile: Optional[Dict[str, Any]] = None,
        is_feasible: bool = True,
        feasibility_info: Optional[Dict[str, Any]] = None,
        compute_pool: int = 0,
        foundation_floor: int = 0,
        foundation_breakdown: Optional[Dict[str, Any]] = None,
        **kwargs: Any
    ):
        super().__init__()
        self.workload_type = workload_type
        self.workload_label = workload_label
        self.budget_vnd = budget_vnd
        self.has_explicit_budget = has_explicit_budget
        self.parsed_req = parsed_req if parsed_req is not None else ParsedRequirement("")
        self.sensitivities = sensitivities if sensitivities is not None else ComponentSensitivity()
        self.adequacy_floor = adequacy_floor if adequacy_floor is not None else AdequacyFloor()
        self.archetypes = archetypes if archetypes is not None else []
        self.allocation = allocation if allocation is not None else BudgetAllocation()
        self.constraints = constraints if constraints is not None else HardConstraints()
        self.scoring = scoring if scoring is not None else ScoringWeights()
        self.rationale = rationale
        self.primary_bottleneck_component = primary_bottleneck_component
        self.dynamic_profile = dynamic_profile
        self.is_feasible = is_feasible
        self.feasibility_info = feasibility_info
        self.compute_pool = compute_pool
        self.foundation_floor = foundation_floor
        self.foundation_breakdown = foundation_breakdown

        for k, v in kwargs.items():
            self[k] = v

    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError:
            raise AttributeError(f"'WorkloadProfile' object has no attribute '{name}'")

    def __setattr__(self, name: str, value: Any) -> None:
        self[name] = value

    def __delattr__(self, name: str) -> None:
        try:
            del self[name]
        except KeyError:
            raise AttributeError(f"'WorkloadProfile' object has no attribute '{name}'")

    def to_prompt_text(self) -> str:
        """Xuất WorkloadProfile thành văn bản giải thích logic cho LLM/Prompt."""
        c = self.constraints
        s = self.scoring
        fl = self.adequacy_floor
        lines = [
            f"## WORKLOAD PROFILE & REASONING GUIDELINES",
            f"- Mục đích & Tác vụ: **{self.workload_label}**",
            f"- Ngân sách tối đa (Hard Ceiling): **{self.budget_vnd:,} VND** {'(Do người dùng chỉ định)' if self.has_explicit_budget else '(Mức ước tính tham chiếu)'}",
            f"- Thành phần trọng tâm: **{self.primary_bottleneck_component}**",
            f"",
            f"### QUY TẮC RÀNG BUỘC KỸ THUẬT (HARDWARE LOGIC MATRIX):",
            f"  1. Bo mạch chủ (Mainboard): Số lượng LUÔN LUÔN = 1 (Nghiêm cấm lỗi 2 x Mainboard).",
            f"  2. Vi xử lý (CPU): Số lượng LUÔN LUÔN = 1.",
            f"  3. Cấu hình RAM theo phân tầng ngân sách & tác vụ:",
            f"     - Tier 1 (< 15 triệu): Chấp nhận RAM 1 thanh đơn (Single-Stick 8GB/16GB) để bảo vệ ngân sách mua CPU và GPU rời. Không ép nhân đôi giá RAM. Cho phép dùng tản stock (0đ) nếu CPU TDP <= 65W.",
            f"     - Tier 2-3 (>= 15 triệu): BẮT BUỘC sử dụng Dual Channel (2 thanh, ví dụ 2x8GB, 2x16GB) nếu tác vụ có Gaming Esport (LMHT, CS2, FO4, Valorant) để chống sụt khung hình 1% Low FPS, hoặc khi có Stream OBS / Render 3D / Giả lập.",
            f"     - Chuẩn RAM phải khớp với Mainboard (DDR4 đi với Mainboard D4, DDR5 đi với Mainboard D5).",
            f"  4. Công suất nguồn (PSU):",
            f"     - Công thức chuẩn: Công suất nguồn >= (TDP CPU + TDP GPU + 100W) * 1.25.",
            f"     - Cân đối: Không dùng nguồn công suất quá lớn (như 750W - 850W Gold) cho các dàn máy phổ thông tiêu thụ dưới 300W (như i5-13400F + RTX 4060).",
            f"  5. Tương thích kích thước:",
            f"     - Vỏ Micro-ATX chỉ lắp được Mainboard M-ATX hoặc ITX (không gắn được Mainboard ATX).",
            f"",
            f"### TỐI ƯU CHI PHÍ THEO TỪNG MỤC ĐÍCH SỬ DỤNG (P/P RULES):",
            f"  - Máy văn phòng thuần túy: Ưu tiên CPU có sẵn iGPU (non-F, AMD G). Tuyệt đối KHÔNG ép mua card rời (như GTX 1650) khi chỉ dùng Word/Excel/kế toán. Vỏ case và tản nhiệt tối giản, không lãng phí RGB.",
            f"  - Máy Gaming: 40% - 50% ngân sách dành cho GPU. Game 2K (1440p) tối thiểu RTX 4060 Ti / RX 6750 GRE / RTX 4070 (khuyến khích VRAM >= 12GB).",
            f"  - Máy chạy giả lập Android nhiều tab (NoxPlayer, LDPlayer, Memu):",
            f"    + Ưu tiên phần cứng: Số lượng nhân/luồng CPU và Dung lượng RAM là quan trọng nhất; GPU chỉ cần ở mức vừa đủ (VRAM 6-8GB như GTX 1660S, RTX 3060 12GB, RTX 4060). Tuyệt đối không dồn ngân sách vào GPU cao cấp mà để thiếu RAM/CPU.",
            f"    + Ước tính tài nguyên: 1-2 nhân CPU và 2-3GB RAM/tab.",
            f"      * 8 - 15 tab: CPU tối thiểu 8-10 nhân (Core i5 13400/14400 hoặc Ryzen 7 5700X), RAM tối thiểu 32GB Dual Channel.",
            f"      * 20 - 30+ tab: CPU tối thiểu 12-16 nhân (Core i7 hoặc Ryzen 9), RAM tối thiểu 64GB (khuyến nghị Mainboard 4 khe để nâng lên 128GB).",
            f"    + Lưu trữ: Bắt buộc SSD NVMe có tốc độ đọc/ghi ngẫu nhiên (IOPS) cao và độ bền TBW lớn để gánh việc ghi đè liên tục từ nhiều máy ảo.",
            f"  - Máy chạy Trí tuệ nhân tạo (AI / Deep Learning / LLM / Stable Diffusion):",
            f"    + Yêu cầu bắt buộc về GPU: BẮT BUỘC dùng GPU NVIDIA để tận dụng hệ sinh thái CUDA Core và Tensor Core. Tránh chọn GPU AMD hay Intel Arc (trừ khi dùng ROCm chuyên biệt).",
            f"    + Dung lượng VRAM (quan trọng hơn xung nhịp khi nạp model):",
            f"      * Học tập / Mô hình cơ bản: Tối thiểu 12GB VRAM (RTX 3060 12GB hoặc RTX 4060 Ti 16GB).",
            f"      * Huấn luyện (Train model) / Mô hình lớn: Tối thiểu 16GB - 24GB VRAM (RTX 4070 Ti Super 16GB, RTX 3090 24GB hoặc RTX 4090 24GB).",
            f"    + RAM hệ thống: Tối thiểu phải gấp đôi dung lượng VRAM của GPU (ví dụ GPU 16GB VRAM -> RAM hệ thống tối thiểu 32GB, khuyến nghị 64GB).",
            f"  - Máy Thiết kế Đồ họa & Dựng hình (Graphic Design / 3D / Video Editing):",
            f"    + Dựng hình 2D / Edit Video (Photoshop, Premiere Pro, After Effects): Ưu tiên CPU có hiệu năng đơn nhân cao. Với Intel, ưu tiên dòng CPU non-F (có iGPU) để tận dụng công nghệ Intel QuickSync tăng tốc render và timeline preview mượt mà; RAM tối thiểu 32GB bus cao.",
            f"    + Render 3D kiến trúc / Hoạt hình (Blender, Cinema4D, V-Ray, Unreal Engine): Render bằng CPU cần CPU càng nhiều nhân thực càng tốt; Render bằng GPU ưu tiên GPU NVIDIA dòng RTX có nhiều nhân RT Core và VRAM tối thiểu 12GB để tránh lỗi thiếu bộ nhớ khi nạp khung cảnh chi tiết. SSD NVMe Gen4 tối thiểu 1TB.",
            f"",
            f"### KIỂM SOÁT TÍNH CHÍNH XÁC VỀ DỮ LIỆU & GIÁ CẢ (SANITY CHECK):",
            f"  - Phân khúc SSD: Tuyệt đối không nhầm lẫn giữa SSD người dùng phổ thông (WD Blue, Kingston, Lexar, Samsung) và SSD chuyên dụng NAS/Server (WD Red SN700, Seagate IronWolf). Không gán đơn giá thấp của SSD phổ thông cho ổ NAS 2TB.",
            f"  - Kiểm soát giá RAM: Cập nhật đúng mặt bằng giá giữa DDR4 và DDR5, tránh định giá kit RAM DDR4 32GB ngang hoặc cao hơn DDR5 cao cấp.",
            f"",
            f"### Ngưỡng 'ĐỦ DÙNG' (Adequacy Floor):",
            f"  - GPU VRAM tối thiểu: {fl.vram_min_gb} GB {'(Bắt buộc GPU rời)' if fl.require_dedicated_gpu else '(iGPU chấp nhận được)'}",
            f"  - RAM hệ thống tối thiểu: {fl.ram_min_gb} GB",
            f"  - CPU nhân tối thiểu: {fl.cpu_cores_min} Cores",
            f"  - Nguồn tối thiểu: {fl.psu_min_w}W (Dư tải tối thiểu {int(fl.psu_headroom_pct*100)}%)",
            f"",
            f"### Phân tích ngữ cảnh:",
            f"  {self.rationale}",
        ]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Requirement Parser Implementation
# ---------------------------------------------------------------------------

_APP_SIGNATURES: Dict[str, List[str]] = {
    "cs2": ["cs2", "cs:go", "csgo", "counter strike", "counter-strike"],
    "valorant": ["valorant", "valo"],
    "cyberpunk": ["cyberpunk", "cyberpunk 2077", "cp2077"],
    "gta_v": ["gta", "gta v", "gta 5", "fivem"],
    "lol": ["lol", "league of legends", "liên minh"],
    "black_myth_wukong": ["wukong", "black myth", "ngộ không"],
    "premiere": ["premiere", "pr", "dựng phim", "edit video", "chỉnh video"],
    "after_effects": ["after effects", "ae", "motion graphic", "vfx"],
    "davinci": ["davinci", "davinci resolve"],
    "blender": ["blender", "render 3d", "3d render", "maya", "3ds max", "3dsmax", "cinema 4d", "cinema4d", "vray", "v-ray", "unreal engine", "unreal"],
    "autocad": ["autocad", "cad"],
    "revit": ["revit"],
    "sketchup": ["sketchup", "su"],
    "solidworks": ["solidworks"],
    "photoshop": ["photoshop", "pts", "ps"],
    "nox": ["nox", "noxplayer", "ldplayer", "memu", "memuplay", "bluestacks", "giả lập", "chạy nox", "cày tab", "nhiều tab", "máy ảo"],
    "docker": ["docker", "k8s", "kubernetes", "container"],
    "ollama": ["ollama"],
    "comfyui": ["comfyui", "stable diffusion", "sdxl", "forge"],
    "pytorch": ["pytorch", "tensorflow", "ai", "deep learning", "machine learning", "train model", "llm", "học sâu", "huấn luyện"],
    "obs": ["obs", "stream", "streaming", "live stream", "phát trực tiếp"],
    "office": ["word", "excel", "office", "văn phòng", "kế toán", "tin học"],
}


def _extract_budget(text: str) -> Optional[int]:
    """Trích xuất ngân sách tối đa từ câu hỏi (chỉ dùng khi Caller/Router chưa truyền sẵn budget_vnd)."""
    from src.agents.nodes.helpers import parse_vietnamese_budget
    extracted = parse_vietnamese_budget(text)
    if extracted and extracted > 0:
        return extracted

    q = text.lower()

    # Pattern 1: X triệu / X tr / X m / X million / X củ / X củ khoai
    m = re.search(r'(?<![a-zA-Z0-9])(\d+(?:[.,]\d+)?)\s*(?:củ(?:\s*khoai)?\b|triệu|tr\b|triệu đồng|million|m vnd|(?<=\s)m\b)', q)
    if m:
        amount_str = m.group(1).replace(',', '.')
        try:
            return int(float(amount_str) * 1_000_000)
        except ValueError:
            pass

    # Pattern 2: số lớn trực tiếp (>= 3,000,000)
    m = re.search(r'(\d{1,3}(?:[.,]\d{3})+)', q)
    if m:
        amount_str = m.group(1).replace(',', '').replace('.', '')
        try:
            val = int(amount_str)
            if val >= 3_000_000:
                return val
        except ValueError:
            pass

    # Pattern 3: số đứng sau từ khóa ngữ cảnh về PC/ngân sách (e.g. "bộ PC 15", "dàn pc 20", "tầm 15", "khoảng 15", "máy 12")
    m = re.search(r'(?:bộ\s+pc|dàn\s+pc|dàn\s+máy|máy\s+tính|máy|cấu\s+hình|ngân\s+sách|tầm|khoảng|giá)\s+(\d{1,3})\b', q)
    if m:
        try:
            val = int(m.group(1))
            if 5 <= val <= 200:
                return val * 1_000_000
        except ValueError:
            pass

    return None


def parse_user_requirements(user_query: str, explicit_budget: Optional[int] = None) -> ParsedRequirement:
    """
    Chuyển đổi yêu cầu tự nhiên của người dùng thành ParsedRequirement có cấu trúc.
    Không tự suy diễn các yêu cầu không có căn cứ.
    """
    q = user_query.lower()
    # Ưu tiên 1: Tôn trọng explicit_budget đã phân giải từ Semantic Router / Caller trước;
    # chỉ parse từ chuỗi câu hỏi khi chưa có explicit_budget.
    if explicit_budget and explicit_budget > 0:
        budget = explicit_budget
    else:
        extracted_b = _extract_budget(user_query)
        budget = extracted_b if (extracted_b and extracted_b > 0) else None
    has_explicit_budget = budget is not None

    # Phát hiện các ứng dụng/tựa game được chỉ định cụ thể
    detected_apps = []
    for app_id, keywords in _APP_SIGNATURES.items():
        for kw in keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', q):
                detected_apps.append(app_id)
                break

    # Phát hiện độ phân giải
    target_res = None
    if any(k in q for k in ["4k", "2160p", "uhd"]):
        target_res = "4k"
    elif any(k in q for k in ["2k", "1440p", "wqhd", "qhd"]):
        target_res = "2k"
    elif any(k in q for k in ["1080p", "full hd", "fhd", "1080"]):
        target_res = "1080p"

    # Phát hiện FPS / tần số quét
    target_fps = None
    if any(k in q for k in ["144hz", "165hz", "240hz", "fps cao", "high fps", "mượt mà"]):
        target_fps = "144fps+"
    elif any(k in q for k in ["60fps", "60hz", "chuẩn"]):
        target_fps = "60fps"

    # Multitasking
    multitasking_heavy = any(k in q for k in [
        "đa nhiệm", "multitask", "stream", "streaming", "obs", "chạy nhiều tab",
        "mở nhiều ứng dụng", "vừa chơi vừa", "chạy máy ảo", "vmware", "nox", "giả lập"
    ])

    # Dung lượng lưu trữ tối thiểu
    storage_min = 500
    if any(k in q for k in ["2tb", "2000gb", "2048gb"]):
        storage_min = 2000
    elif any(k in q for k in ["1tb", "1000gb", "1024gb"]):
        storage_min = 1000

    # Nhu cầu nâng cấp tương lai
    future_upgrade = any(k in q for k in [
        "nâng cấp", "lâu dài", "bền lâu", "future proof", "am5", "dài hạn", "sau này đổi"
    ])

    # Xác định Primary Intent & Workload Type dựa trên tín hiệu thực tế
    primary_intent = "general"
    workload_type = "gaming_1080p"
    workload_label = "Gaming 1080p"

    is_emulator = any(a in detected_apps for a in ["nox"]) or any(k in q for k in ["giả lập", "gia lap", "nox", "ldplayer", "memu", "bluestacks", "cày tab", "máy ảo", "chạy tab", "tab nox", "tab ld", "tab giả lập"])
    is_ai = any(a in detected_apps for a in ["pytorch", "comfyui", "ollama"]) or any(k in q for k in ["machine learning", "deep learning", "llm", "học máy", "stable diffusion", "train model", "huấn luyện", "học sâu", "sdxl"]) or bool(re.search(r"\bai\b", q))
    is_autocad_2d = ("autocad" in q or "bản vẽ" in q) and any(w in q for w in ["2d", "văn phòng", "không chơi game", "tuyệt đối không chơi game", "không card"])
    q_no_gpu_phrase = re.sub(
        r"\b(?:card|cạc|nhân|chip|vga|gpu)\s+(?:đồ\s+họa|do\s+hoa)\b|\b(?:đồ\s+họa|do\s+hoa)\s+(?:tích\s+hợp|rời|nvidia|amd|intel)\b",
        " ",
        q,
    )
    is_content = (any(a in detected_apps for a in ["premiere", "after_effects", "davinci", "blender", "autocad", "revit", "sketchup", "solidworks", "photoshop", "capcut", "illustrator", "lightroom"]) or any(k in q_no_gpu_phrase for k in ["edit video", "dựng video", "dung video", "dựng phim", "dung phim", "capcut", "premiere", "davinci", "after effects", "after effect", "render", "render 3d", "3d", "photoshop", "lightroom", "thiết kế", "thiet ke", "đồ họa", "do hoa", "kiến trúc", "autocad", "sketchup", "solidworks", "làm nhạc", "fl studio"])) and not is_autocad_2d
    is_office = (any(a in detected_apps for a in ["office", "coding"]) or any(k in q for k in ["văn phòng", "van phong", "lập trình", "lap trinh", "học tập", "hoc tap", "code", "web dev", "kế toán", "ke toan", "excel", "word", "thu ngân", "bán hàng"]) or is_autocad_2d)
    is_gaming = any(a in detected_apps for a in ["cyberpunk", "cs2", "valorant", "gta_v", "lol", "black_myth_wukong"]) or any(k in q for k in ["game", "gaming", "chơi game", "choi game", "fps", "esport", "esports", "liên minh", "lien minh", "fo4", "fifa", "pubg"])

    if is_emulator:
        primary_intent = "emulator"
        workload_type = "emulator_multitab"
        workload_label = "Giả lập Android nhiều tab (NoxPlayer/LDPlayer)"
    elif is_ai:
        primary_intent = "ai_ml"
        workload_type = "ai_ml"
        workload_label = "Trí tuệ nhân tạo (AI / Deep Learning / LLM / Stable Diffusion)"
    elif is_content:
        primary_intent = "content_creation"
        workload_type = "content_creation"
        workload_label = "Thiết kế Đồ họa & Dựng hình (Graphic Design / 3D / Video Editing)"
    elif is_office and not is_gaming:
        primary_intent = "office"
        workload_type = "office_productivity"
        workload_label = "Văn phòng / Kế toán / Lập trình / Học tập"
    elif is_gaming:
        primary_intent = "gaming"
        if target_res == "4k":
            workload_type = "gaming_4k"
            workload_label = "Gaming 4K UHD"
        elif target_res == "2k":
            workload_type = "gaming_2k"
            workload_label = "Gaming 2K / 1440p"
        else:
            workload_type = "gaming_1080p"
            workload_label = "Gaming 1080p Full HD"
    elif is_office:
        primary_intent = "office"
        workload_type = "office_productivity"
        workload_label = "Văn phòng / Kế toán / Lập trình / Học tập"
    else:
        # Mặc định theo độ phân giải nếu có, hoặc general gaming 1080p
        if target_res == "4k":
            workload_type = "gaming_4k"
            workload_label = "Giải trí & Gaming 4K"
        elif target_res == "2k":
            workload_type = "gaming_2k"
            workload_label = "Đa nhiệm & Gaming 2K"
        else:
            workload_type = "gaming_1080p"
            workload_label = "Đa dụng / Gaming 1080p"

    # Ghi nhận ghi chú đặc biệt
    special_notes = []
    if "không rgb" in q or "non-rgb" in q or "không led" in q:
        special_notes.append("Ưu tiên linh kiện tối giản, không RGB")
    if "trắng" in q or "white" in q:
        special_notes.append("Tone màu trắng (nếu khả dụng)")
    if "nhỏ gọn" in q or "itx" in q or "matx" in q:
        special_notes.append("Form factor nhỏ gọn (M-ATX hoặc ITX)")

    return ParsedRequirement(
        raw_query=user_query,
        max_budget_vnd=budget,
        has_explicit_budget=has_explicit_budget,
        primary_intent=primary_intent,
        workload_type=workload_type,
        workload_label=workload_label,
        target_resolution=target_res,
        target_fps=target_fps,
        target_apps=detected_apps,
        multitasking_heavy=multitasking_heavy,
        storage_min_gb=storage_min,
        future_upgrade_intent=future_upgrade,
        special_notes=special_notes,
    )


# ---------------------------------------------------------------------------
# Adequacy Floor & Sensitivity Engine
# ---------------------------------------------------------------------------

def _build_adequacy_floor(req: ParsedRequirement, budget: int, dyn_floor: Optional[Dict[str, Any]] = None) -> AdequacyFloor:
    """Xác định ngưỡng ĐỦ DÙNG tối thiểu phù hợp với workload và khả thi trong ngân sách theo 3 Tiers & Hàm MAX."""
    wt = req.workload_type
    q_low = req.raw_query.lower()
    m_tab = re.search(r'(\d+)\s*(?:tab|máy ảo|acc|nick|cửa sổ|giả lập)', q_low)
    tab_count = int(m_tab.group(1)) if m_tab else 0

    is_3d_render = any(k in q_low for k in ["render 3d", "3d render", "blender", "cinema4d", "cinema 4d", "v-ray", "vray", "unreal", "3ds max", "3dsmax", "maya", "scene nặng"])
    is_streaming = any(k in q_low for k in ["stream", "streaming", "obs", "live"])
    is_emulator_multi = (tab_count >= 4) or (wt == "emulator_multitab")
    is_ai_task = (wt == "ai_ml") or any(k in q_low for k in ["deep learning", "machine learning", "llm", "stable diffusion", "train model"]) or bool(re.search(r"\bai\b", q_low))

    if wt == "office_productivity":
        base_floor = AdequacyFloor(
            vram_min_gb=0,
            ram_min_gb=8 if budget < 10_000_000 else 16,
            cpu_cores_min=4,
            require_dedicated_gpu=False,
            storage_min_gb=req.storage_min_gb,
            psu_min_w=500,
            psu_headroom_pct=0.15,
        )
    elif wt == "gaming_4k":
        base_floor = AdequacyFloor(
            vram_min_gb=16 if budget >= 35_000_000 else 12,
            ram_min_gb=16 if budget < 35_000_000 else 32,
            cpu_cores_min=8 if (is_streaming or is_3d_render) else 6,
            require_dedicated_gpu=True,
            storage_min_gb=req.storage_min_gb,
            psu_min_w=750,
            psu_headroom_pct=0.20,
        )
    elif wt == "gaming_2k":
        base_floor = AdequacyFloor(
            vram_min_gb=12 if (is_3d_render or budget >= 25_000_000) else 8,
            ram_min_gb=16 if budget < 30_000_000 else 32,
            cpu_cores_min=8 if (is_streaming or is_3d_render) else 6,
            require_dedicated_gpu=True,
            storage_min_gb=req.storage_min_gb,
            psu_min_w=650,
            psu_headroom_pct=0.15,
        )
    elif wt == "gaming_1080p":
        base_floor = AdequacyFloor(
            vram_min_gb=4 if budget < 12_000_000 else 8,
            ram_min_gb=8 if budget < 12_000_000 else 16,
            cpu_cores_min=8 if (is_streaming or is_3d_render) else (4 if budget < 15_000_000 else 6),
            require_dedicated_gpu=True,
            storage_min_gb=req.storage_min_gb,
            psu_min_w=500,
            psu_headroom_pct=0.15,
        )
    elif wt == "emulator_multitab":
        is_large_scale = (tab_count >= 18) or (budget >= 28_000_000)
        base_floor = AdequacyFloor(
            vram_min_gb=6,
            ram_min_gb=64 if is_large_scale else 32,
            cpu_cores_min=12 if is_large_scale else 8,
            require_dedicated_gpu=True,
            storage_min_gb=max(req.storage_min_gb, 1000),
            psu_min_w=650 if is_large_scale else 550,
            psu_headroom_pct=0.15,
        )
    elif wt == "ai_ml":
        if budget >= 35_000_000:
            is_train_or_large = any(k in q_low for k in ["train lớn", "huấn luyện lớn", "mô hình lớn", "llm lớn", "70b", "fine-tune"]) or budget >= 45_000_000
            req_vram = 16 if is_train_or_large else 12
            req_ram = 64 if is_train_or_large else 32
        elif budget >= 20_000_000:
            req_vram = 12
            req_ram = 32
        else:
            req_vram = 8
            req_ram = 16
        base_floor = AdequacyFloor(
            vram_min_gb=req_vram,
            ram_min_gb=req_ram,
            cpu_cores_min=6 if budget < 30_000_000 else 8,
            require_dedicated_gpu=True,
            storage_min_gb=max(req.storage_min_gb, 1000),
            psu_min_w=750 if (budget >= 35_000_000 and req_vram >= 16) else 650,
            psu_headroom_pct=0.20,
        )
    elif wt == "content_creation":
        is_3d = is_3d_render or any(a in req.target_apps for a in ["blender"])
        base_floor = AdequacyFloor(
            vram_min_gb=12 if is_3d else 8,
            ram_min_gb=32,
            cpu_cores_min=8 if is_3d else 6,
            require_dedicated_gpu=True,
            storage_min_gb=max(req.storage_min_gb, 1000),
            psu_min_w=650 if is_3d else 600,
            psu_headroom_pct=0.15,
        )
    else:  # office_productivity
        base_floor = AdequacyFloor(
            vram_min_gb=0,
            ram_min_gb=8 if budget < 10_000_000 else 16,
            cpu_cores_min=4,
            require_dedicated_gpu=False,
            storage_min_gb=req.storage_min_gb,
            psu_min_w=500,
            psu_headroom_pct=0.15,
        )

    # -------------------------------------------------------------------------
    # SÀN PHẦN CỨNG TÁC VỤ LAI (HYBRID WORKLOAD SÀN THEO HÀM MAX):
    # -------------------------------------------------------------------------
    # Khi phát hiện tác vụ chứa yếu tố Đồ họa nặng / Stream OBS / Render 3D / Giả lập đa nhiệm / Hybrid:
    has_heavy_graphics_or_stream = (
        is_3d_render or is_streaming or is_emulator_multi or (wt == "content_creation")
        or any(k in q_low for k in ["stream", "obs", "render", "edit video", "dựng video", "premiere", "after effect", "davinci", "blender"])
        or (req.multitasking_heavy and budget >= 15_000_000)
    )

    if has_heavy_graphics_or_stream:
        # CPU: Tối thiểu 8 nhân thực khi ngân sách >= 30 triệu; phân khúc <= 28 triệu chấp nhận 6 nhân / 12 luồng mạnh mẽ (7500F, 7600, 12400F)
        req_cores = 8 if budget >= 30_000_000 else 6
        base_floor.cpu_cores_min = max(base_floor.cpu_cores_min, req_cores)

        # min_ram_gb = max(ram_yeu_cau) -> Tối thiểu 32GB nếu ngân sách >= 20 triệu (hoặc 16GB nếu ngân sách thấp hơn)
        if budget >= 20_000_000:
            base_floor.ram_min_gb = max(base_floor.ram_min_gb, 32)
        elif budget >= 15_000_000:
            base_floor.ram_min_gb = max(base_floor.ram_min_gb, 16)

        # Bắt buộc kênh đôi
        base_floor.require_dual_channel = True

        # Ưu tiên phần cứng: AV1 / NVENC Gen 8
        base_floor.require_nvenc = True
        base_floor.require_nvenc_av1 = True

        # Tiêu chuẩn bo mạch: Bắt buộc Mainboard có heatsink tản nhiệt VRM bằng nhôm cho phân khúc cao
        if budget >= 28_000_000:
            base_floor.require_vrm_heatsink = True

        # Tiêu chuẩn nguồn: Tối thiểu chuẩn 80 Plus Bronze / Gold với P_PSU danh định an toàn
        base_floor.require_80_plus_psu = True
        base_floor.psu_headroom_pct = max(base_floor.psu_headroom_pct, 0.20)
        base_floor.psu_min_w = max(base_floor.psu_min_w, 750 if budget >= 35_000_000 else 600)

    # Nếu tác vụ Game 4K, 3D Scene nặng hoặc AI/LLM: GPU tối thiểu VRAM >= 12GB - 16GB
    if (wt == "gaming_4k") or is_3d_render or is_ai_task or any(k in q_low for k in ["scene nặng", "mô hình lớn", "llm"]):
        min_target_vram = 16 if (budget >= 42_000_000 and (wt == "gaming_4k" or is_ai_task)) else 12
        base_floor.vram_min_gb = max(base_floor.vram_min_gb, min_target_vram)

    # Với tác vụ văn phòng / học tập nhẹ: Gán require_discrete_gpu = False để ưu tiên dùng iGPU tích hợp sẵn trong CPU
    is_office_task = (wt == "office_productivity") or (
        any(k in q_low for k in ["văn phòng", "van phong", "kế toán", "ke toan", "word", "excel", "học tập", "hoc tap"])
        and not (is_streaming or is_3d_render or has_heavy_graphics_or_stream or any(k in q_low for k in ["game", "gaming", "đồ họa", "render"]))
    )
    if is_office_task:
        base_floor.require_dedicated_gpu = False
        base_floor.vram_min_gb = 0

    # Tier 1 (< 15 triệu): Chấp nhận RAM 1 thanh đơn (Single-Stick 8GB/16GB) để bảo vệ ngân sách mua CPU và GPU rời
    if budget < 15_000_000:
        base_floor.ram_min_gb = min(base_floor.ram_min_gb, 16)
        if not is_streaming and not is_3d_render:
            base_floor.require_dual_channel = False

    if dyn_floor:
        return AdequacyFloor(
            vram_min_gb=max(base_floor.vram_min_gb, dyn_floor.get("min_vram_gb", 0)),
            ram_min_gb=max(base_floor.ram_min_gb, dyn_floor.get("min_ram_gb", 16)),
            cpu_cores_min=max(base_floor.cpu_cores_min, dyn_floor.get("min_cpu_cores", 4)),
            require_dedicated_gpu=base_floor.require_dedicated_gpu and dyn_floor.get("require_discrete_gpu", True),
            storage_min_gb=max(base_floor.storage_min_gb, req.storage_min_gb),
            psu_min_w=max(base_floor.psu_min_w, dyn_floor.get("min_psu_w", 500)),
            psu_headroom_pct=max(base_floor.psu_headroom_pct, dyn_floor.get("psu_headroom_pct", 0.15)),
            require_vrm_heatsink=base_floor.require_vrm_heatsink or dyn_floor.get("require_vrm_heatsink", False),
            require_nvenc=base_floor.require_nvenc or dyn_floor.get("require_nvenc", False),
            require_nvenc_av1=base_floor.require_nvenc_av1 or dyn_floor.get("require_nvenc_av1", False),
            require_80_plus_psu=base_floor.require_80_plus_psu or dyn_floor.get("require_80_plus_psu", False),
            require_dual_channel=base_floor.require_dual_channel or dyn_floor.get("force_dual_channel", False),
        )

    return base_floor


def _build_sensitivities(req: ParsedRequirement) -> ComponentSensitivity:
    """Xác định mức độ nhạy cảm của các thành phần đối với workload."""
    wt = req.workload_type
    if wt == "gaming_4k":
        return ComponentSensitivity(gpu=9.5, cpu=5.0, ram=6.0, storage=4.0, mainboard=5.0, psu=7.5, cooler=5.0)
    elif wt == "gaming_2k":
        return ComponentSensitivity(gpu=8.5, cpu=6.5, ram=6.0, storage=4.5, mainboard=5.5, psu=6.5, cooler=5.5)
    elif wt == "gaming_1080p":
        return ComponentSensitivity(gpu=7.0, cpu=7.5, ram=6.5, storage=4.5, mainboard=5.5, psu=6.0, cooler=5.0)
    elif wt == "emulator_multitab":
        # Giả lập: CPU nhiều nhân và RAM dồi dào là nòng cốt tối cao, GPU chỉ cần vừa vặn
        return ComponentSensitivity(gpu=5.0, cpu=9.5, ram=9.5, storage=8.5, mainboard=7.5, psu=6.5, cooler=7.0)
    elif wt == "ai_ml":
        # AI: GPU NVIDIA VRAM và Tensor Core là số 1, RAM hệ thống gấp đôi VRAM
        return ComponentSensitivity(gpu=10.0, cpu=6.0, ram=8.5, storage=7.0, mainboard=6.0, psu=7.5, cooler=6.5)
    elif wt == "content_creation":
        is_3d = any(k in req.raw_query.lower() for k in ["render 3d", "3d render", "blender", "cinema4d", "v-ray", "unreal", "3ds max"])
        if is_3d:
            return ComponentSensitivity(gpu=9.0, cpu=9.0, ram=8.5, storage=8.0, mainboard=7.0, psu=7.0, cooler=7.5)
        else:
            return ComponentSensitivity(gpu=6.5, cpu=9.0, ram=8.5, storage=8.5, mainboard=6.5, psu=6.5, cooler=7.0)
    else:  # office_productivity
        return ComponentSensitivity(gpu=2.0, cpu=8.5, ram=7.0, storage=7.5, mainboard=5.0, psu=5.0, cooler=4.0)


def _build_archetypes(req: ParsedRequirement, budget: int) -> List[ArchetypeStrategy]:
    """
    Thiết lập 4 trường phái cấu hình linh hoạt, thích ứng động theo:
    1. Sàn giá thực tế trong kho linh kiện Neo4j (Case >= 829k, Main >= 1.49tr, Cooler >= 320k, RAM >= 1.89tr).
    2. Yêu cầu tản nhiệt và VRM khi CPU ăn điện lớn (dòng K / TDP >= 125W / ngân sách >= 28M).
    3. Tác vụ lai (Hybrid Workload: Game 4K/2K kết hợp Render 3D / Stream / Ảo hóa).
    """
    wt = req.workload_type
    q_low = req.raw_query.lower()

    # Nhận diện tác vụ lai (Hybrid: Game + 3D Render / Stream / Video Editing)
    is_3d_render = any(k in q_low for k in ["render 3d", "3d render", "blender", "cinema4d", "cinema 4d", "v-ray", "vray", "unreal", "3ds max", "3dsmax", "maya"])
    is_streaming = any(k in q_low for k in ["stream", "streaming", "obs", "live"])
    is_hybrid = is_3d_render or is_streaming or req.multitasking_heavy or any(k in q_low for k in ["vừa chơi vừa", "vừa game vừa", "đa nhiệm"])

    is_low_budget = budget < 15_000_000
    is_high_budget = budget >= 28_000_000
    is_tier3_high = budget >= 35_000_000  # Tier 3: Cho phép nâng Case và Tản nước AIO 360mm

    # 1. Value / Cost-Effective (tối ưu chi phí nhưng vẫn đảm bảo tận dụng hiệu quả ngân sách)
    # 1. Value / Cost-Effective (tối ưu chi phí nhưng vẫn đảm bảo tận dụng hiệu quả ngân sách)
    value_ratio = 1.00 if budget < 15_000_000 else (0.92 if budget >= 20_000_000 else 0.90)

    # A. Tác vụ Văn phòng / Kế toán / Lập trình thuần (office_productivity):
    # KHÔNG DÙNG CARD RỜI (GPU = 0đ) ở mọi phân khúc ngân sách.
    # Dồn ngân sách tối đa cho: CPU có iGPU mạnh, RAM lớn (16-32GB), SSD NVMe tốc độ cao (500GB-1TB)
    if wt == "office_productivity":
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí (Value-Focused)", "Chi phí tối thiểu, vận hành mượt mà mọi tác vụ văn phòng/kế toán", value_ratio, {"gpu": 0.00, "cpu": 0.38, "mainboard": 0.18, "ram": 0.18, "psu": 0.08, "storage": 0.10, "cooler": 0.04, "case": 0.04}),
            ArchetypeStrategy("balanced", "Cân Bằng Toàn Diện (Balanced)", "CPU Core i5 đa nhân, RAM 16-32GB, SSD NVMe 500GB-1TB siêu tốc", 0.90, {"gpu": 0.00, "cpu": 0.38, "mainboard": 0.18, "ram": 0.18, "psu": 0.08, "storage": 0.10, "cooler": 0.04, "case": 0.04}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa (Performance-Focused)", "CPU Core i5/i7 mạnh nhất phục vụ file Excel nặng, compile code", 1.00, {"gpu": 0.00, "cpu": 0.44, "mainboard": 0.16, "ram": 0.18, "psu": 0.07, "storage": 0.09, "cooler": 0.03, "case": 0.03}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp (Upgrade-Oriented)", "Nền tảng bo mạch tốt, nguồn 550W chuẩn, dễ nâng cấp sau này", 0.90, {"gpu": 0.00, "cpu": 0.34, "mainboard": 0.21, "ram": 0.18, "psu": 0.10, "storage": 0.09, "cooler": 0.04, "case": 0.04}),
        ]

    # B. Phân khúc Ngân Sách Tiết Kiệm (< 15 triệu cho Gaming / Đồ họa):
    if is_low_budget:
        # Tier 1 Gaming/Đồ họa phổ thông < 15M: Cơ chế "Bảo vệ linh kiện nền"
        # Sàn linh kiện nền = 5.800.000 VNĐ (Mainboard 1.49tr + Nguồn 500W 750k + Case 829k + Tản 199-349k + SSD 1.59tr + RAM 900k)
        BASE_FLOOR_VND = 5_800_000  # Sàn linh kiện phụ cứng
        cpu_gpu_pool = max(budget - BASE_FLOOR_VND, int(budget * 0.42))  # Quỹ còn lại cho CPU+GPU
        gpu_ratio = round(cpu_gpu_pool * 0.56 / budget, 3)
        cpu_ratio = round(cpu_gpu_pool * 0.44 / budget, 3)
        mb_ratio = round(1_490_000 / budget, 3)
        psu_ratio = round(750_000 / budget, 3)
        case_ratio = round(829_000 / budget, 3)
        cooler_ratio = round(300_000 / budget, 3)
        ssd_ratio = round(890_000 / budget, 3)
        ram_ratio = round(900_000 / budget, 3)
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí Tier 1 (Bảo vệ linh kiện nền)", "Khóa sàn linh kiện phụ 5.8tr, dồn tối đa ngân sách còn lại cho CPU+GPU rời", 1.00, {"gpu": gpu_ratio, "cpu": cpu_ratio, "mainboard": mb_ratio, "ram": ram_ratio, "psu": psu_ratio, "storage": ssd_ratio, "cooler": cooler_ratio, "case": case_ratio}),
            ArchetypeStrategy("balanced", "Cân Bằng Tier 1 (Balanced)", "Tỉ lệ hài hòa giữa CPU và GPU rời trong ngân sách eo hẹp, RAM 1 thanh hợp lý", 1.00, {"gpu": gpu_ratio, "cpu": cpu_ratio, "mainboard": mb_ratio, "ram": ram_ratio, "psu": psu_ratio, "storage": ssd_ratio, "cooler": cooler_ratio, "case": case_ratio}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa Tier 1 (GPU-Focused)", "Dồn tối đa quỹ CPU+GPU vào GPU, hi sinh tản về stock nếu CPU TDP <= 65W", 1.00, {"gpu": round(cpu_gpu_pool * 0.62 / budget, 3), "cpu": round(cpu_gpu_pool * 0.38 / budget, 3), "mainboard": mb_ratio, "ram": ram_ratio, "psu": psu_ratio, "storage": ssd_ratio, "cooler": 0.0, "case": case_ratio}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp Tier 1 (CPU+PSU)", "Đầu tư CPU và Nguồn chuẩn để nâng cấp card đồ họa sau, giữ sàn linh kiện phụ", 1.00, {"gpu": round(cpu_gpu_pool * 0.48 / budget, 3), "cpu": round(cpu_gpu_pool * 0.52 / budget, 3), "mainboard": mb_ratio, "ram": ram_ratio, "psu": round(1_000_000 / budget, 3), "storage": ssd_ratio, "cooler": cooler_ratio, "case": case_ratio}),
        ]

    # C. Tác vụ Lai (Hybrid Workload: Game 4K/2K + Render 3D / Stream):
    if (wt in ("gaming_4k", "gaming_2k") and is_hybrid) or (wt == "content_creation" and is_hybrid):
        cooler_pct = 0.05 if is_high_budget else 0.035
        case_pct = 0.04
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí (Value-Focused)", "Cân đối GPU VRAM cao và CPU >= 8 nhân cho render 3D với chi phí hợp lý", value_ratio, {"gpu": 0.40, "cpu": 0.24, "mainboard": 0.11, "ram": 0.13, "psu": 0.06, "storage": 0.07, "cooler": cooler_pct, "case": case_pct}),
            ArchetypeStrategy("balanced", "Cân Bằng Toàn Diện (Balanced)", "CPU 8-16 nhân thực song hành cùng GPU VRAM lớn, tản nhiệt và VRM vững vàng", 0.95, {"gpu": 0.42, "cpu": 0.24, "mainboard": 0.11, "ram": 0.13, "psu": 0.06, "storage": 0.07, "cooler": cooler_pct, "case": case_pct}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa (Performance-Focused)", "Tối đa sức mạnh GPU cho render/game 4K nhưng giữ CPU tối thiểu 8 nhân", 1.00, {"gpu": 0.44, "cpu": 0.22, "mainboard": 0.11, "ram": 0.13, "psu": 0.06, "storage": 0.07, "cooler": cooler_pct, "case": case_pct}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp (Upgrade-Oriented)", "Nền tảng bo mạch VRM cao cấp, RAM DDR5 32GB và nguồn lớn", 0.95, {"gpu": 0.36, "cpu": 0.25, "mainboard": 0.14, "ram": 0.13, "psu": 0.07, "storage": 0.07, "cooler": cooler_pct, "case": case_pct}),
        ]

    # D. Tác vụ Chuyên Biệt Tiêu Chuẩn (>= 15 triệu):
    cooler_mid_high = 0.06 if is_tier3_high else (0.04 if is_high_budget else 0.025)
    case_mid_high = 0.06 if is_tier3_high else (0.035 if is_high_budget else 0.02)

    if wt in ("gaming_4k", "gaming_2k"):
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí (Value-Focused)", "Đáp ứng đủ ngưỡng chơi game mượt mà, giữ lại ngân sách dôi dư", value_ratio, {"gpu": 0.48, "cpu": 0.18, "mainboard": 0.10, "ram": 0.09, "psu": 0.07, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("balanced", "Cân Bằng Toàn Diện (Balanced)", "Cân bằng tối ưu giữa CPU và GPU, không nghẽn cổ chai, linh kiện bền bỉ", 0.95, {"gpu": 0.50, "cpu": 0.18, "mainboard": 0.10, "ram": 0.09, "psu": 0.06, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa (Performance-Focused)", "Tối đa hóa sức mạnh GPU trong giới hạn ngân sách", 1.00, {"gpu": 0.54, "cpu": 0.16, "mainboard": 0.09, "ram": 0.08, "psu": 0.06, "storage": 0.03, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp (Upgrade-Oriented)", "Đầu tư nền tảng Mainboard, RAM DDR5 và Nguồn chuẩn cao để dễ nâng cấp", 0.95, {"gpu": 0.42, "cpu": 0.20, "mainboard": 0.13, "ram": 0.10, "psu": 0.08, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
        ]
    elif wt == "gaming_1080p":
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí (Value-Focused)", "Đạt chuẩn 1080p mượt mà với chi phí tiết kiệm nhất", value_ratio, {"gpu": 0.40, "cpu": 0.22, "mainboard": 0.12, "ram": 0.10, "psu": 0.07, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("balanced", "Cân Bằng Toàn Diện (Balanced)", "Tỉ lệ CPU/GPU lý tưởng cho game 1080p, tối đa độ ổn định", 0.95, {"gpu": 0.44, "cpu": 0.20, "mainboard": 0.11, "ram": 0.10, "psu": 0.06, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa (Performance-Focused)", "Ưu tiên FPS cao nhất có thể trong ngân sách", 1.00, {"gpu": 0.47, "cpu": 0.19, "mainboard": 0.10, "ram": 0.09, "psu": 0.06, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp (Upgrade-Oriented)", "Ưu tiên nền tảng socket mới (AM5/DDR5) để nâng cấp GPU sau", 0.95, {"gpu": 0.35, "cpu": 0.24, "mainboard": 0.14, "ram": 0.11, "psu": 0.08, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
        ]
    elif wt == "emulator_multitab":
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí (Value-Focused)", "CPU 8-10 nhân, RAM 32GB Dual Channel và GPU 6-8GB vừa vặn cho 8-15 tab", value_ratio, {"gpu": 0.22, "cpu": 0.35, "mainboard": 0.11, "ram": 0.17, "psu": 0.05, "storage": 0.05, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("balanced", "Cân Bằng Toàn Diện (Balanced)", "CPU 10-12 nhân, RAM 32-64GB, SSD IOPS cao, chạy mượt mà nhiều tab", 0.95, {"gpu": 0.24, "cpu": 0.34, "mainboard": 0.11, "ram": 0.17, "psu": 0.05, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa (Performance-Focused)", "Tối đa hóa CPU 12-16 nhân và RAM 64GB cho 20-30+ tab", 1.00, {"gpu": 0.25, "cpu": 0.35, "mainboard": 0.11, "ram": 0.17, "psu": 0.05, "storage": 0.03, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp (Upgrade-Oriented)", "Mainboard 4 khe RAM để nâng lên 128GB, nguồn dư tải lâu dài", 0.95, {"gpu": 0.20, "cpu": 0.32, "mainboard": 0.15, "ram": 0.17, "psu": 0.07, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
        ]
    elif wt == "content_creation":
        # Dựng video / Đồ họa: Cần RAM 32GB (15%), SSD NVMe 1TB (8%), CPU mạnh (25%) và GPU NVIDIA RTX (38%)
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí (Value-Focused)", "CPU 6-8 nhân, 32GB RAM và SSD 1TB NVMe phục vụ mượt mà dựng phim", value_ratio, {"gpu": 0.36, "cpu": 0.25, "mainboard": 0.10, "ram": 0.15, "psu": 0.05, "storage": 0.08, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("balanced", "Cân Bằng Toàn Diện (Balanced)", "Cân đối giữa CPU Intel/AMD đa nhân, GPU NVIDIA RTX, RAM 32GB và SSD NVMe", 0.95, {"gpu": 0.38, "cpu": 0.24, "mainboard": 0.10, "ram": 0.15, "psu": 0.05, "storage": 0.08, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa (Performance-Focused)", "Tối đa hóa GPU NVIDIA CUDA và CPU xung cao cho preview timeline 4K", 1.00, {"gpu": 0.40, "cpu": 0.24, "mainboard": 0.09, "ram": 0.15, "psu": 0.05, "storage": 0.07, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp (Upgrade-Oriented)", "Bo mạch mở rộng, nguồn chuẩn cao để dễ nâng cấp thêm RAM/SSD sau này", 0.95, {"gpu": 0.34, "cpu": 0.25, "mainboard": 0.13, "ram": 0.15, "psu": 0.06, "storage": 0.07, "cooler": cooler_mid_high, "case": case_mid_high}),
        ]
    elif wt == "ai_ml":
        ai_gpu_b = 0.52 if budget >= 28_000_000 else 0.46
        ai_cpu_b = 0.17 if budget >= 28_000_000 else 0.20
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí (Value-Focused)", "Đạt chuẩn VRAM và RAM cho tác vụ với ngân sách hợp lý", value_ratio, {"gpu": ai_gpu_b - 0.02, "cpu": ai_cpu_b + 0.01, "mainboard": 0.08, "ram": 0.14, "psu": 0.05, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("balanced", "Cân Bằng Toàn Diện (Balanced)", "Cân đối giữa CPU nhiều nhân, GPU NVIDIA RTX và RAM lớn", 0.95, {"gpu": ai_gpu_b, "cpu": ai_cpu_b, "mainboard": 0.08, "ram": 0.14, "psu": 0.05, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa (Performance-Focused)", "Tối đa hóa GPU VRAM và Tensor Core trong ngân sách", 1.00, {"gpu": min(0.55, ai_gpu_b + 0.03), "cpu": ai_cpu_b - 0.02, "mainboard": 0.07, "ram": 0.14, "psu": 0.05, "storage": 0.03, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp (Upgrade-Oriented)", "Nền tảng bo mạch mở rộng, nguồn dư dả để gắn thêm GPU/RAM sau này", 0.95, {"gpu": ai_gpu_b - 0.06, "cpu": ai_cpu_b + 0.02, "mainboard": 0.12, "ram": 0.14, "psu": 0.06, "storage": 0.03, "cooler": cooler_mid_high, "case": case_mid_high}),
        ]
    else:  # fallback general
        return [
            ArchetypeStrategy("value", "Tối ưu Chi Phí (Value-Focused)", "Chi phí tối thiểu nhưng vận hành mượt mà", value_ratio, {"gpu": 0.40, "cpu": 0.22, "mainboard": 0.12, "ram": 0.10, "psu": 0.07, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("balanced", "Cân Bằng Toàn Diện (Balanced)", "Cân đối toàn diện mọi thành phần", 0.95, {"gpu": 0.44, "cpu": 0.20, "mainboard": 0.11, "ram": 0.10, "psu": 0.06, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("performance", "Hiệu Năng Tối Đa (Performance-Focused)", "Tối đa hiệu năng nòng cốt", 1.00, {"gpu": 0.47, "cpu": 0.19, "mainboard": 0.10, "ram": 0.09, "psu": 0.06, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
            ArchetypeStrategy("upgrade", "Định Hướng Nâng Cấp (Upgrade-Oriented)", "Nền tảng tốt cho tương lai", 0.95, {"gpu": 0.35, "cpu": 0.24, "mainboard": 0.14, "ram": 0.11, "psu": 0.08, "storage": 0.04, "cooler": cooler_mid_high, "case": case_mid_high}),
        ]



def _build_scoring_weights(req: Optional[ParsedRequirement] = None, dyn_weights: Optional[Dict[str, float]] = None) -> ScoringWeights:
    """Xác định trọng số đánh giá phù hợp với bản chất workload."""
    if dyn_weights:
        return ScoringWeights(
            gpu_performance=dyn_weights.get("w_gpu", 0.35),
            cpu_performance=dyn_weights.get("w_cpu", 0.25),
            ram_capacity=dyn_weights.get("w_ram", 0.15),
            storage_speed=dyn_weights.get("w_ssd", 0.10),
            system_balance=dyn_weights.get("w_bal", 0.10),
            value_for_money=dyn_weights.get("w_val", 0.05),
        )
    wt = req.workload_type if req else "gaming_1080p"
    if wt == "gaming_4k":
        return ScoringWeights(gpu_performance=0.52, cpu_performance=0.12, ram_capacity=0.06, storage_speed=0.04, system_balance=0.16, value_for_money=0.10)
    elif wt == "gaming_2k":
        return ScoringWeights(gpu_performance=0.45, cpu_performance=0.15, ram_capacity=0.06, storage_speed=0.04, system_balance=0.18, value_for_money=0.12)
    elif wt == "gaming_1080p":
        return ScoringWeights(gpu_performance=0.36, cpu_performance=0.22, ram_capacity=0.08, storage_speed=0.06, system_balance=0.14, value_for_money=0.14)
    elif wt == "emulator_multitab":
        return ScoringWeights(cpu_performance=0.35, ram_capacity=0.30, gpu_performance=0.15, storage_speed=0.10, system_balance=0.10, value_for_money=0.00)
    elif wt == "ai_ml":
        return ScoringWeights(gpu_performance=0.42, cpu_performance=0.16, ram_capacity=0.22, storage_speed=0.08, system_balance=0.08, value_for_money=0.04)
    elif wt == "content_creation":
        return ScoringWeights(gpu_performance=0.28, cpu_performance=0.30, ram_capacity=0.18, storage_speed=0.10, system_balance=0.08, value_for_money=0.06)
    else:  # office_productivity
        return ScoringWeights(gpu_performance=0.05, cpu_performance=0.35, ram_capacity=0.18, storage_speed=0.18, system_balance=0.10, value_for_money=0.14)


# ---------------------------------------------------------------------------
# Main Public Interface & Budget Feasibility Engine
# ---------------------------------------------------------------------------

MIN_VIABLE_BUDGET_FLOORS: Dict[str, Dict[str, Any]] = {
    "gaming_4k": {
        "min_budget": 30_000_000,
        "required_hardware": "Card màn hình rời VRAM ≥ 12GB (từ RTX 4070 trở lên) + CPU 8 nhân",
        "description": "chơi game ở độ phân giải 4K UHD"
    },
    "gaming_2k": {
        "min_budget": 18_000_000,
        "required_hardware": "Card màn hình rời VRAM ≥ 12GB (từ RTX 4060 Ti / RX 6750 GRE / RTX 4070 trở lên) + CPU 6 nhân + RAM Dual Channel",
        "description": "chơi game mượt mà ở độ phân giải 2K (1440p)"
    },
    "gaming_1080p": {
        "min_budget": 10_500_000,
        "required_hardware": "Card màn hình rời (tối thiểu GTX 1650 / RX 6600 / RTX 3050 / RTX 4060) + CPU 4-6 nhân + RAM Dual Channel 16GB",
        "description": "chơi game mượt mà ở độ phân giải 1080p Full HD"
    },
    "emulator_multitab": {
        "min_budget": 12_500_000,
        "required_hardware": "CPU đa nhân (tối thiểu 8-10 nhân) + RAM ≥ 32GB Dual Channel + SSD NVMe TBW cao + GPU 6-8GB VRAM (GTX 1660S / RTX 3060 / 4060)",
        "description": "chạy giả lập Android nhiều tab (NoxPlayer, LDPlayer, Memu)"
    },
    "ai_ml": {
        "min_budget": 20_000_000,
        "required_hardware": "GPU NVIDIA VRAM lớn ≥ 12GB (từ RTX 3060 12GB trở lên) + RAM hệ thống ≥ 32GB (gấp đôi VRAM)",
        "description": "tác vụ Trí tuệ Nhân tạo (AI), Deep Learning, LLM & Stable Diffusion"
    },
    "content_creation": {
        "min_budget": 14_000_000,
        "required_hardware": "GPU NVIDIA RTX có RT Core / CUDA + CPU đa nhân mạnh mẽ + RAM ≥ 32GB Dual Channel + SSD NVMe Gen4 ≥ 1TB",
        "description": "dựng phim, biên tập video và Render 3D đồ họa"
    },
    "office_productivity": {
        "min_budget": 7_500_000,
        "required_hardware": "CPU có đồ họa tích hợp iGPU (dòng non-F, AMD G) + RAM 8-16GB + SSD NVMe (không card rời)",
        "description": "tác vụ văn phòng, kế toán và học tập"
    },
}


def check_workload_budget_feasibility(
    user_question: str,
    budget_vnd: Optional[int] = None,
    ignore_fixed_components: bool = False,
    relax_workload_floor: bool = False,
) -> Dict[str, Any]:
    """
    Kiểm tra xem ngân sách người dùng đưa ra có đạt mức sàn tối thiểu khả thi để đảm bảo tác vụ hay không.
    Ngăn chặn tuyệt đối việc sinh ra cấu hình chắp vá hoặc không đạt yêu cầu thực tế của khách hàng.
    Hỗ trợ cờ `ignore_fixed_components` (khi khách chọn bỏ linh kiện cố định để đổi sang linh kiện cân bằng)
    và `relax_workload_floor` (khi khách chốt cứng ngân sách thấp hơn sàn workload và đồng ý hạ yêu cầu).
    """
    req = parse_user_requirements(user_question, explicit_budget=budget_vnd)
    user_budget = req.max_budget_vnd if req.max_budget_vnd and req.max_budget_vnd > 0 else (budget_vnd if budget_vnd and budget_vnd > 0 else None)

    # Nếu người dùng không chỉ định ngân sách cụ thể, coi là khả thi (sẽ dùng ngân sách tham chiếu mặc định)
    if not user_budget or not req.has_explicit_budget:
        return {
            "is_feasible": True,
            "workload_type": req.workload_type,
            "workload_label": req.workload_label,
            "budget_vnd": user_budget,
            "min_budget": 0,
            "shortage": 0,
        }

    floor = MIN_VIABLE_BUDGET_FLOORS.get(req.workload_type, MIN_VIABLE_BUDGET_FLOORS["gaming_1080p"])
    min_budget = floor["min_budget"]

    # Nếu người dùng đã có sẵn linh kiện quan trọng (GPU/CPU/nguồn) và chỉ build các linh kiện còn lại:
    # Hạ sàn ngân sách tối thiểu (vì không phải mua mới toàn bộ linh kiện đắt tiền nhất)
    has_owned = any(k in user_question.lower() for k in [
        "đã có", "có sẵn", "còn lại", "tận dụng", "đang dùng", "đang xài", "sở hữu"
    ])
    if has_owned:
        min_budget = int(min_budget * 0.40)

    if not relax_workload_floor and user_budget < min_budget:
        shortage = min_budget - user_budget
        return {
            "is_feasible": False,
            "workload_type": req.workload_type,
            "workload_label": req.workload_label,
            "budget_vnd": user_budget,
            "min_budget": min_budget,
            "shortage": shortage,
            "required_hardware": floor["required_hardware"],
            "description": floor["description"],
        }

    # Kiểm tra tính khả thi theo LINH KIỆN CỐ ĐỊNH bằng Graph-Verified MVB Solver trực tiếp trên Neo4j
    # (thay thế hoàn toàn các hệ số nhân cứng * 2.4 / * 1.65 — đảm bảo con số gợi ý nâng ngân sách CHẮC CHẮN build được 100%!)
    if not has_owned and not ignore_fixed_components:
        try:
            from src.agents.nodes.deep_lane_nodes import (
                resolve_fixed_components_from_neo4j,
                solve_verified_minimum_build,
            )
            fixed_map_raw = resolve_fixed_components_from_neo4j(user_question) or {}
            if fixed_map_raw:
                fixed_names = {cat: info["name"] for cat, info in fixed_map_raw.items() if info.get("name")}
                mvb = solve_verified_minimum_build(fixed_names, workload_type=req.workload_type)
                if mvb and mvb.get("total_price", 0) > 0:
                    verified_min = int(mvb["min_budget_rounded"])
                    exact_mvb_price = int(mvb["total_price"])
                    if user_budget < exact_mvb_price:
                        # Chọn linh kiện cố định đắt nhất để giải thích rõ với khách
                        anchor_cat, anchor_info = max(
                            fixed_map_raw.items(),
                            key=lambda kv: int(kv[1].get("price_vnd") or 0),
                        )
                        f_name = anchor_info.get("name", "")
                        f_price = int(anchor_info.get("price_vnd") or 0)
                        return {
                            "is_feasible": False,
                            "infeasible_reason": "fixed_component_budget_insufficient",
                            "fixed_category": anchor_cat,
                            "fixed_component_name": f_name,
                            "fixed_component_price": f_price,
                            "verified_mvb_price": exact_mvb_price,
                            "workload_type": req.workload_type,
                            "workload_label": req.workload_label,
                            "budget_vnd": user_budget,
                            "min_budget": verified_min,
                            "shortage": max(0, verified_min - user_budget),
                            "required_hardware": f"{anchor_cat} {f_name} kèm tản nhiệt đạt chuẩn TDP, bo mạch, SSD NVMe và nguồn/GPU cân xứng",
                            "description": f"ghép cấu hình cân đối và an toàn quanh {f_name}",
                        }
        except Exception:
            pass

    return {
        "is_feasible": True,
        "workload_type": req.workload_type,
        "workload_label": req.workload_label,
        "budget_vnd": user_budget,
        "min_budget": min_budget,
        "shortage": 0,
    }


def is_vague_pc_request(user_question: str, budget_vnd: Optional[int] = None) -> bool:
    """
    Kiểm tra xem yêu cầu người dùng có quá mơ hồ hoặc thiếu dữ kiện cốt lõi (ngân sách và mục đích) hay không.
    Trả về True nếu là yêu cầu tư vấn build PC chung chung mà thiếu cả ngân sách lẫn mục đích cụ thể.
    """
    if budget_vnd and budget_vnd > 0:
        return False

    q_lower = user_question.lower()

    # 1. Có ngân sách trong câu hỏi -> Không mơ hồ
    has_budget = bool(re.search(r"\d+\s*(?:củ\b|triệu|tr\b|triệu đồng|million|m vnd|m\b)", q_lower)) or bool(re.search(r"(\d{1,3}(?:[.,]\d{3})+)", q_lower))
    if has_budget:
        return False

    # 2. Câu hỏi tra cứu thông số / linh kiện / lỗi kỹ thuật / so sánh / lệnh sửa tiếp nối -> Không phải yêu cầu build PC mơ hồ
    hardware_inquiry_keywords = [
        "thông số", "chi tiết của", "so sánh", "có tốt không", "đánh giá", "nâng cấp", "thay card",
        "màn hình đen", "quạt quay", "bị lỗi", "không lên", "no signal", "ray tracing", "dlss",
        "rtx", "gtx", "rx ", "core i", "ryzen", "ddr4", "ddr5", "nvme", "b760", "z790", "b650", "h610",
        "tiến hành sửa", "sửa cho tôi", "sửa lại", "tiến hành đi", "tiến hành", "sửa giúp",
        "sửa hộ", "fix lại", "fix giúp", "chỉnh lại", "sửa lỗi", "tối ưu lại", "thay main",
        "lệch socket", "0 đồng", "amd gắn intel", "intel gắn amd"
    ]
    if any(k in q_lower for k in hardware_inquiry_keywords):
        return False

    # 3. Có mục đích / phần mềm / tựa game cụ thể -> Không mơ hồ
    q_cleaned = re.sub(r"card\s+đồ\s+họa", "", q_lower)
    purpose_keywords = [
        "chơi game", "gaming", "đồ họa", "render", "văn phòng", "làm việc", "ai", "học tập",
        "cs2", "valorant", "lol", "cyberpunk", "gta", "blender", "premiere", "photoshop", "autocad",
        "2k", "4k", "1080p", "giả lập", "nox", "ldplayer", "deep learning", "machine learning",
        "dựng phim", "lập trình", "coding", "code"
    ]
    if any(p in q_cleaned for p in purpose_keywords):
        return False

    # 4. Yêu cầu build PC chung chung (không budget, không purpose)
    build_keywords = [
        "build pc", "build dàn", "dàn pc", "dàn máy", "cấu hình", "lắp máy mới",
        "lắp pc", "nguyên bộ", "nguyên dàn", "full bộ", "bộ máy tính", "case máy tính",
        "tư vấn máy", "tư vấn pc", "tư vấn dàn", "ráp máy", "ráp pc", "mua pc", "mua máy tính",
        "tôi muốn mua pc", "tư vấn máy tính", "cần mua máy tính", "cần mua pc", "tư vấn cấu hình"
    ]
    if any(kw in q_lower for kw in build_keywords) or len(q_lower.split()) <= 7:
        return True

    return False


def format_clarification_advisory() -> str:
    """
    Tạo thông điệp làm rõ thông tin khi yêu cầu của người dùng quá ngắn hoặc thiếu các dữ kiện cốt lõi.
    Văn phong thân thiện, ấm áp, dắt tay người mới, không dùng thuật ngữ kỹ thuật khô cứng.
    Bộ 3 câu hỏi làm rõ cốt lõi chuẩn: 💰 Ngân sách / 🎯 Mục đích / 🖥️ Màn hình & Phụ kiện.
    """
    return (
        "Dạ em chào bạn ạ! Rất vui được đồng hành cùng bạn xây dựng dàn PC ưng ý nhất.\n\n"
        "Để em có thể tư vấn cấu hình chuẩn xác, vừa vặn với túi tiền và đáp ứng mượt mà nhu cầu của bạn "
        "(tránh lãng phí vào linh kiện không cần thiết), bạn chia sẻ thêm giúp em **3 thông tin đơn giản** sau nhé:\n\n"
        "1. 💰 **Mức ngân sách dự kiến của bạn khoảng bao nhiêu?**\n"
        "   *(Ví dụ: khoảng 10–12 triệu, 15 triệu, 20–25 triệu, hay trên 30 triệu... Bạn cứ ước lượng con số thoải mái nhất nhé)*\n\n"
        "2. 🎯 **Mục đích sử dụng chính của bạn là gì?**\n"
        "   - 💼 **Học tập / Văn phòng**: Word, Excel, mở nhiều tab trình duyệt, kế toán, học online...\n"
        "   - 🎮 **Chơi game**: Các tựa game bạn yêu thích như LMHT, FO4, Valorant, CS2, hay game AAA đồ họa nặng (Black Myth: Wukong, Cyberpunk 2077...)?\n"
        "   - 🎬 **Thiết kế đồ họa / Dựng phim / 3D**: Photoshop, Premiere, AutoCAD 2D, Blender, dựng hình 3D...\n"
        "   - 📱 **Giả lập / Ảo hóa**: Chạy nhiều tab giả lập Android (Nox/LDPlayer) hoặc máy ảo?\n"
        "   - 🧠 **AI / Học máy**: Huấn luyện mô hình, Stable Diffusion, LLM local?\n\n"
        "3. 🖥️ **Bạn đã có sẵn màn hình và phụ kiện (chuột, phím, tai nghe) chưa ạ?**\n"
        "   *(Ngân sách trên là dành trọn cho thùng máy PC hay cần chia ra mua thêm cả màn hình và phím chuột luôn?)*\n\n"
        "👉 Nếu bạn là người mới chưa rành công nghệ thì cũng đừng ngần ngại nhé, bạn cứ nhắn chia sẻ nhu cầu, em sẽ hỗ trợ và giải thích dễ hiểu từng chút một cho bạn!"
    )


def format_infeasible_budget_advisory(feasibility: Dict[str, Any], reference_build: Optional[List[Dict[str, Any]]] = None) -> str:
    """
    Định dạng báo cáo tư vấn trung thực khi ngân sách người dùng chưa đạt mức sàn tối thiểu khả thi.
    Văn phong nhẹ nhàng, đồng cảm, giải thích rõ nguyên nhân và đưa ra giải pháp thực tế.
    """
    workload_label = feasibility.get("workload_label", "Tác vụ yêu cầu")
    budget_vnd = feasibility.get("budget_vnd", 0) or 0
    min_budget = feasibility.get("min_budget", 0) or 0
    shortage = feasibility.get("shortage", 0) or (min_budget - budget_vnd if min_budget > budget_vnd else 0)
    required_hw = feasibility.get("required_hardware", "Phần cứng chuyên dụng đạt chuẩn")
    desc = feasibility.get("description", "đảm bảo hiệu năng ổn định")

    if feasibility.get("infeasible_reason") == "fixed_component_budget_insufficient":
        f_name = feasibility.get("fixed_component_name", "linh kiện bạn yêu cầu")
        f_price = int(feasibility.get("fixed_component_price") or 0)
        pct = int(round((f_price / float(budget_vnd)) * 100)) if budget_vnd > 0 else 0
        lines = [
            f"Hiện tại AI Build **chưa thể tìm được cấu hình phù hợp và cân đối** cho **{f_name}** trong tầm ngân sách **{budget_vnd:,} VND**.",
            "",
            f"- **Nguyên nhân:** Riêng **{f_name}** đã có giá **{f_price:,} VND** (chiếm khoảng **{pct}%** tổng ngân sách). Nếu cố ép đủ 8 linh kiện trong phần tiền còn lại (**{max(0, budget_vnd - f_price):,} VND**), hệ thống sẽ buộc phải cắt giảm quá mức xuống tản nhiệt yếu (dễ quá nhiệt/giảm xung), ổ cứng chậm hoặc card đồ họa yếu gây **nghẽn cổ chai nặng** — dùng thực tế sẽ rất kém ổn định.",
            f"- **Mức ngân sách tối thiểu khuyến nghị:** Khoảng từ **{min_budget:,} VND** (cần thêm khoảng **{shortage:,} VND**) để ghép bo mạch, tản nhiệt, SSD NVMe, nguồn và card đồ họa xứng tầm với **{f_name}**.",
            "",
            "**Gợi ý 2 hướng xử lý cho bạn:**",
            f"1. **Nâng ngân sách:** Bạn có thể nâng ngân sách lên khoảng **{min_budget:,} VND** để mình lên trọn bộ 8 linh kiện chạy mát, ổn định và phát huy hết sức mạnh của **{f_name}** không?",
            f"2. **Giữ nguyên mức {budget_vnd:,} VND:** Nếu muốn chốt cứng trong tầm **{budget_vnd:,} VND**, mình có thể gợi ý đổi sang linh kiện cân bằng hơn để tổng thể dàn máy đạt hiệu năng thực tế cao nhất và không bị nghẽn cổ chai.",
        ]
        return "\n".join(lines)

    lines = [
        f"Chào bạn! Với nhu cầu **{workload_label}** ở mức ngân sách **{budget_vnd:,} VND**, hiện tại kho linh kiện mới 100% của AI Build chưa đủ để ghép trọn bộ 8 món chạy ổn định ({desc}).",
        "",
        f"Để máy vận hành mát mẻ, bền bỉ và không nghẽn cổ chai, mức ngân sách tối thiểu thực tế sẽ từ **{min_budget:,} VND** (chênh thêm khoảng **{shortage:,} VND**).",
        f"- **Phần cứng tối thiểu khuyến nghị:** {required_hw}.",
        "",
        "**Mình gợi ý 2 hướng để bạn chọn:**",
        f"1. **Nâng ngân sách lên khoảng {min_budget:,} VND:** Bạn xác nhận giúp mình (VD: nhắn *\"nâng lên {min_budget:,}đ\"* hoặc *\"chọn cách 1\"*) để mình lên ngay cấu hình 8 linh kiện tối ưu nhất nhé.",
        f"2. **Giữ nguyên tầm {budget_vnd:,} VND:** Bạn có thể dùng CPU tích hợp đồ họa trước rồi nâng cấp card rời sau — nhắn *\"giữ nguyên {budget_vnd:,}đ\"* để mình ghép cấu hình phù hợp nhất.",
    ]

    if reference_build and isinstance(reference_build, list) and len(reference_build) > 0:
        from urllib.parse import quote
        lines.append("")
        lines.append("#### 📋 CẤU HÌNH THAM KHẢO TỐI THIỂU THỰC TẾ TRONG KHO (GIÁ TỐT NHẤT):")
        lines.append("| STT | Loại | Tên sản phẩm | Đơn giá |")
        lines.append("| :---: | :--- | :--- | :---: |")
        total_ref = 0
        for idx, comp in enumerate(reference_build, 1):
            cat = comp.get("category", "Linh kiện")
            name = comp.get("name", "N/A")
            sku = str(comp.get("sku") or "").strip()
            price = int(comp.get("price_vnd", 0) or 0)
            total_ref += price
            q_val = quote(sku if sku else name, safe="")
            linked_name = f"[{name}](/products?q={q_val})"
            lines.append(f"| {idx} | **{cat}** | {linked_name} | {price:,} VNĐ |")
        lines.append(f"| | **TỔNG CỘNG** | **Dàn {len(reference_build)} linh kiện đạt chuẩn tối thiểu** | **{total_ref:,} VNĐ** |")

    return "\n".join(lines)


def _strip_budget_expressions(text: str) -> str:
    """Loại bỏ các cụm số ngân sách cũ trong câu hỏi để tránh xung đột khi thay bằng ngân sách mới."""
    if not text:
        return ""
    # 1. Xóa số định dạng đầy đủ trước (VD: 'ngân sách 32,000,000 VND', '30.000.000đ')
    cleaned = re.sub(
        r"(?:tầm|khoảng|dưới|trên|ngân\s*sách|giá|tài\s*chính|từ)?\s*"
        r"\b\d{1,3}(?:[.,]\d{3}){2,}\s*(?:vnđ|vnd|đ|đồng)?\b",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    # 2. Xóa số viết gọn theo triệu/củ/tr (VD: 'tầm 30 triệu', '40-50tr', '25 củ')
    cleaned = re.sub(
        r"(?:tầm|khoảng|dưới|trên|ngân\s*sách|giá|tài\s*chính|từ)?\s*"
        r"\d+(?:[.,]\d+)?\s*(?:-\s*\d+(?:[.,]\d+)?\s*)?"
        r"(?:triệu\s*đồng|triệu|trieu|củ|cu|tr|vnđ|vnd|đồng)\b",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    return re.sub(r"\s+", " ", cleaned).strip(" ,.-")


def build_infeasible_budget_options(
    feasibility: Dict[str, Any],
    original_query: str = "",
) -> List[Dict[str, Any]]:
    """
    Tạo danh sách phương án thực thi có cấu trúc tương ứng 1-1 với 2 hướng xử lý
    trong `format_infeasible_budget_advisory`, dùng cho cơ chế `pending_options` của Router.
    """
    budget_vnd = int(feasibility.get("budget_vnd") or 0)
    min_budget = int(feasibility.get("min_budget") or 0)
    workload_label = feasibility.get("workload_label") or "hiệu năng tối ưu"
    reason = feasibility.get("infeasible_reason") or "workload_budget_insufficient"
    base_no_budget = _strip_budget_expressions(original_query)

    if reason == "fixed_component_budget_insufficient":
        f_name = feasibility.get("fixed_component_name") or "linh kiện yêu cầu"
        opt1_query = (
            f"{base_no_budget} ngân sách {min_budget:,} VND".strip()
            if base_no_budget
            else f"Build PC dùng {f_name} với ngân sách {min_budget:,} VND"
        )
        opt2_query = f"Build PC tối ưu hiệu năng cho {workload_label} trong ngân sách {budget_vnd:,} VND"
        return [
            {
                "id": "1",
                "label": f"Nâng ngân sách lên khoảng {min_budget:,} VND và giữ nguyên {f_name}",
                "intent": "deep_consultation",
                "rewritten_query": opt1_query,
                "budget_vnd": min_budget,
                "metadata_overrides": {
                    "ignore_fixed_components": False,
                    "relax_workload_floor": False,
                },
            },
            {
                "id": "2",
                "label": f"Giữ nguyên ngân sách {budget_vnd:,} VND, bỏ ràng buộc {f_name} và đổi sang linh kiện cân bằng hơn",
                "intent": "deep_consultation",
                "rewritten_query": opt2_query,
                "budget_vnd": budget_vnd,
                "metadata_overrides": {
                    "ignore_fixed_components": True,
                    "relax_workload_floor": False,
                    "excluded_components": [f_name],
                },
            },
        ]

    # Trường hợp ngân sách thấp hơn sàn tối thiểu của workload (VD: AI/ML, Gaming 2K/4K, Render 3D...)
    opt1_query = (
        f"{base_no_budget} ngân sách {min_budget:,} VND".strip()
        if base_no_budget
        else f"Build PC cho {workload_label} với ngân sách {min_budget:,} VND"
    )
    opt2_query = f"Build PC cân bằng tối ưu nhất trong ngân sách {budget_vnd:,} VND (chấp nhận hạ nhẹ cấu hình cho {workload_label})"
    return [
        {
            "id": "1",
            "label": f"Nâng ngân sách lên khoảng {min_budget:,} VND để đáp ứng chuẩn {workload_label}",
            "intent": "deep_consultation",
            "rewritten_query": opt1_query,
            "budget_vnd": min_budget,
            "metadata_overrides": {
                "ignore_fixed_components": False,
                "relax_workload_floor": False,
            },
        },
        {
            "id": "2",
            "label": f"Giữ cố định ngân sách {budget_vnd:,} VND và hạ nhẹ yêu cầu để lên cấu hình tối ưu nhất trong tầm giá",
            "intent": "deep_consultation",
            "rewritten_query": opt2_query,
            "budget_vnd": budget_vnd,
            "metadata_overrides": {
                "ignore_fixed_components": False,
                "relax_workload_floor": True,
            },
        },
    ]


def analyze_workload_dynamic(query: str, budget: Optional[int] = None) -> Dict[str, Any]:
    """
    Phân tích động đa chiều yêu cầu phần cứng (Multi-Dimensional Hardware Systems & Workload Analyst).
    Đặc biệt nhận diện và xử lý các tác vụ lai (Hybrid Workload: Game 4K/2K + Render 3D / Stream / AI).
    """
    q_low = query.lower()
    budget_val = budget or 0

    is_4k = any(k in q_low for k in ["4k", "2160p", "uhd"])
    is_2k = any(k in q_low for k in ["2k", "1440p", "wqhd", "qhd"])
    is_gaming = is_4k or is_2k or any(k in q_low for k in ["game", "gaming", "chơi game", "fps"])
    is_3d_render = any(k in q_low for k in ["render 3d", "3d render", "blender", "cinema4d", "v-ray", "unreal", "3ds max", "maya", "đồ họa 3d", "render"])
    is_streaming = any(k in q_low for k in ["stream", "streaming", "obs", "live"])
    is_ai = any(k in q_low for k in ["deep learning", "machine learning", "llm", "stable diffusion", "pytorch", "tensorflow"]) or bool(re.search(r"\bai\b", q_low))
    is_emulator = any(k in q_low for k in ["giả lập", "nox", "ldplayer", "memu", "tab"])

    # Xử lý tổ hợp tác vụ lai
    is_hybrid = False
    workload_combination = "standard"
    bottleneck_vulnerabilities = []

    if is_4k and is_3d_render:
        is_hybrid = True
        workload_combination = "4k_gaming_and_3d_render"
        bottleneck_vulnerabilities = ["gpu_vram", "cpu_multi_core", "thermal_throttling"]
    elif is_2k and is_3d_render:
        is_hybrid = True
        workload_combination = "2k_gaming_and_3d_render"
        bottleneck_vulnerabilities = ["gpu_vram", "cpu_multi_core"]
    elif is_gaming and is_streaming:
        is_hybrid = True
        workload_combination = "gaming_and_streaming"
        bottleneck_vulnerabilities = ["cpu_multi_core", "ram_capacity"]
    elif is_streaming and not is_gaming:
        # OBS Stream thuần: cũng cần CPU đa nhân (không kém gaming)
        is_hybrid = True
        workload_combination = "streaming_only"
        bottleneck_vulnerabilities = ["cpu_multi_core", "ram_capacity"]
    elif is_gaming and is_ai:
        is_hybrid = True
        workload_combination = "gaming_and_ai"
        bottleneck_vulnerabilities = ["gpu_vram", "ram_capacity"]
    elif is_3d_render:
        bottleneck_vulnerabilities = ["cpu_multi_core", "gpu_vram", "ram_capacity"]
        workload_combination = "3d_render"
    elif is_ai:
        bottleneck_vulnerabilities = ["gpu_vram", "ram_capacity"]
        workload_combination = "ai_ml"
    elif is_emulator:
        bottleneck_vulnerabilities = ["cpu_multi_core", "ram_capacity"]
        workload_combination = "emulator_multitab"
    elif is_4k:
        bottleneck_vulnerabilities = ["gpu_vram"]
        workload_combination = "4k_gaming"
    elif is_2k:
        bottleneck_vulnerabilities = ["gpu_vram", "cpu_single_core"]
        workload_combination = "2k_gaming"
    else:
        bottleneck_vulnerabilities = ["cpu_balance"]
        workload_combination = "general"

    # Dynamic Floor calculation
    is_esport = any(k in q_low for k in ["esport", "lmht", "lol", "liên minh", "cs2", "csgo", "fo4", "fifa", "valorant"])
    is_stream_content = is_streaming or is_3d_render or any(k in q_low for k in ["edit video", "dựng video", "premiere", "after effect", "davinci", "content creation", "render"])
    is_office = any(k in q_low for k in ["văn phòng", "van phong", "kế toán", "ke toan", "word", "excel", "office"]) and not (is_gaming or is_3d_render or is_streaming or is_ai or is_emulator)
    is_tier1 = budget_val < 15_000_000
    is_tier3 = budget_val >= 35_000_000

    require_vrm_heatsink = False
    require_80_plus_psu = False
    min_psu_w = 500

    if is_hybrid and workload_combination == "4k_gaming_and_3d_render":
        min_cpu_cores = 8
        min_ram_gb = 16 if is_tier1 else 32
        force_dual_channel = False if is_tier1 else True
        min_vram_gb = 16 if is_tier3 else 12
        require_nvenc = True
        require_vrm_heatsink = True
        require_80_plus_psu = True
        min_psu_w = 750
    elif is_stream_content or is_hybrid:
        # Sàn tác vụ lai: Stream OBS, Video Editing, Content creation
        # Ở tầm giá < 30M: CPU 6 nhân 12 luồng (Core i5, Ryzen 5 7500F), VRAM 8GB (RTX 4060) và PSU 600W-650W là tối ưu thực tế
        min_cpu_cores = 8 if (is_3d_render or budget_val >= 30_000_000) else 6
        min_ram_gb = 16 if is_tier1 else 32
        force_dual_channel = False if is_tier1 else True
        min_vram_gb = 12 if (is_3d_render or budget_val >= 35_000_000) else 8
        require_nvenc = True
        require_vrm_heatsink = True
        require_80_plus_psu = True
        min_psu_w = 750 if budget_val >= 35_000_000 else 600
    elif is_3d_render or is_ai:
        min_cpu_cores = 8 if is_3d_render else 6
        min_ram_gb = 16 if is_tier1 else 32
        force_dual_channel = False if is_tier1 else True
        min_vram_gb = 16 if (budget_val >= 42_000_000 and is_ai) else 12
        require_nvenc = bool(is_3d_render)
        require_vrm_heatsink = bool(is_3d_render or budget_val >= 25_000_000)
        require_80_plus_psu = bool(is_3d_render or budget_val >= 20_000_000)
        min_psu_w = 650
    elif is_emulator:
        min_cpu_cores = 8
        min_ram_gb = 16 if is_tier1 else 32
        force_dual_channel = False if is_tier1 else True
        min_vram_gb = 6
        require_nvenc = False
        min_psu_w = 650 if budget_val >= 25_000_000 else 550
    elif is_4k:
        min_cpu_cores = 8 if (is_streaming or is_3d_render) else 6
        min_ram_gb = 16
        force_dual_channel = False if is_tier1 else True
        min_vram_gb = 16 if is_tier3 else 12
        require_nvenc = False
        min_psu_w = 750
    elif is_2k:
        min_cpu_cores = 8 if (is_streaming or is_3d_render) else 6
        min_ram_gb = 16
        force_dual_channel = False if is_tier1 else True
        min_vram_gb = 8
        require_nvenc = False
        min_psu_w = 650
    else:
        min_cpu_cores = 4
        min_ram_gb = 8 if is_tier1 else 16
        force_dual_channel = False if is_tier1 else (True if is_esport else True)
        min_vram_gb = 0
        require_nvenc = False
        min_psu_w = 500

    # Ép Dual-Channel RAM cho Gaming Esport nếu ngân sách >= 15 triệu để chống sụt khung hình 1% Low FPS
    if not is_tier1 and is_esport:
        force_dual_channel = True

    return {
        "is_hybrid": is_hybrid,
        "workload_combination": workload_combination,
        "bottleneck_vulnerabilities": bottleneck_vulnerabilities,
        "dynamic_floor": {
            "min_cpu_cores": min_cpu_cores,
            "min_ram_gb": min_ram_gb,
            "force_dual_channel": force_dual_channel,
            "min_vram_gb": min_vram_gb,
            "require_nvenc": require_nvenc,
            "require_vrm_heatsink": require_vrm_heatsink,
            "require_80_plus_psu": require_80_plus_psu,
            "min_psu_w": min_psu_w,
            "require_discrete_gpu": False if is_office else True,
        }
    }


def analyze_workload(
    query: Optional[str] = None,
    budget_vnd: Optional[int] = None,
    user_question: Optional[str] = None
) -> WorkloadProfile:
    """
    Phân tích câu hỏi người dùng và trả về WorkloadProfile hoàn chỉnh (kế thừa dict).
    Bóc tách tác vụ lai theo hàm MAX() và sàn kỹ thuật (Adequacy Floor Vector).
    """
    # Đồng bộ tham số đầu vào: query hoặc user_question
    q = (query if query is not None else user_question) or ""
    q_low = q.lower()

    # Ưu tiên số 1: Nếu Router / Caller đã phân giải ngân sách chuẩn (kể cả floor/range/unlimited), dùng trực tiếp;
    # ngược lại mới trích xuất từ chuỗi câu hỏi qua _extract_budget (cùng 1 bộ parser thống nhất).
    if budget_vnd and budget_vnd > 0:
        effective_budget = budget_vnd
        has_explicit = True
    else:
        extracted_b = _extract_budget(q)
        if extracted_b and extracted_b > 0:
            effective_budget = extracted_b
            has_explicit = True
        else:
            effective_budget = 25_000_000
            has_explicit = False

    # 1. Quét từ khóa để phát hiện danh sách các tác vụ có trong câu hỏi:
    # - is_gaming: game, chơi game, lol, fo4, cs2, valorant, pubg, 2k, 4k, aaa...
    is_gaming = any(k in q_low for k in [
        "game", "chơi game", "choi game", "gaming", "lol", "fo4", "cs2", "csgo",
        "valorant", "pubg", "2k", "4k", "aaa", "esport", "liên minh", "fifa", "fps"
    ])

    # - is_stream: stream, obs, livestream, live tiktok, live fb...
    is_stream = any(k in q_low for k in [
        "stream", "obs", "livestream", "live tiktok", "live fb", "live youtube", "streaming"
    ])

    # - is_editing: edit, video, premiere, capcut, davinci, after effects, dựng phim...
    q_low_no_gpu_phrase = re.sub(
        r"\b(?:card|cạc|nhân|chip|vga|gpu)\s+(?:đồ\s+họa|do\s+hoa)\b|\b(?:đồ\s+họa|do\s+hoa)\s+(?:tích\s+hợp|rời|nvidia|amd|intel)\b",
        " ",
        q_low,
    )
    is_editing = any(k in q_low_no_gpu_phrase for k in [
        "edit", "video", "premiere", "capcut", "davinci", "after effects", "after effect",
        "dựng phim", "dung phim", "dựng video", "dung video", "render", "render 3d", "blender",
        "cinema4d", "v-ray", "maya", "photoshop", "đồ họa", "do hoa"
    ])

    # - is_ai: train ai, deep learning, machine learning, llm, pytorch, tensorflow, cuda...
    is_ai = any(k in q_low for k in [
        "train ai", "deep learning", "machine learning", "llm", "pytorch", "tensorflow",
        "cuda", "stable diffusion", "trí tuệ nhân tạo", "tri tue nhan tao"
    ]) or bool(re.search(r"\bai\b", q_low))

    # - is_emulation: giả lập, nox, ldplayer, cày view, tab...
    is_emulation = any(k in q_low for k in [
        "giả lập", "gia lap", "nox", "ldplayer", "cày view", "cay view", "tab", "memu"
    ])

    # - is_office: văn phòng, kế toán, học tập, word, excel, lướt web...
    is_office = any(k in q_low for k in [
        "văn phòng", "van phong", "kế toán", "ke toan", "học tập", "hoc tap",
        "word", "excel", "lướt web", "luot web", "office"
    ])

    # Kiểm tra số tab giả lập nếu có
    tab_count = 0
    tab_match = re.search(r'(\d+)\s*(?:tab|máy ảo|acc)', q_low)
    if tab_match:
        try:
            tab_count = int(tab_match.group(1))
        except ValueError:
            tab_count = 0

    # 2. Áp dụng toán tử MAX để thiết lập Sàn kỹ thuật (Adequacy Floor Vector):
    # - min_cpu_cores:
    #   * Mặc định = 4 (nếu chỉ văn phòng hoặc game nhẹ).
    #   * Nếu is_gaming và budget_vnd >= 20_000_000 -> min = 6.
    #   * Nếu is_stream HOẶC is_editing: min = 6 nếu ngân sách < 30 triệu, min = 8 nếu >= 30 triệu.
    #   * Nếu is_emulation -> min = 8.
    min_cpu_cores = 4
    if is_gaming and effective_budget >= 20_000_000:
        min_cpu_cores = max(min_cpu_cores, 6)
    if is_stream or is_editing:
        min_cpu_cores = max(min_cpu_cores, 8 if effective_budget >= 30_000_000 else 6)
    elif is_emulation:
        min_cpu_cores = max(min_cpu_cores, 8)
    if is_emulation and tab_count >= 20:
        min_cpu_cores = max(min_cpu_cores, 12)

    # - min_ram_gb:
    #   * Mặc định = 16.
    #   * Nếu is_stream HOẶC is_editing HOẶC is_ai HOẶC (is_emulation và tab >= 15) -> min = 32.
    min_ram_gb = 16
    if is_stream or is_editing or is_ai or (is_emulation and tab_count >= 15):
        min_ram_gb = max(min_ram_gb, 32)
    if is_emulation and tab_count >= 25:
        min_ram_gb = max(min_ram_gb, 64)

    # - require_dual_channel: Bắt buộc True nếu is_gaming (ngân sách >= 15tr), is_stream, is_editing hoặc is_ai.
    require_dual_channel = False
    if (is_gaming and effective_budget >= 15_000_000) or is_stream or is_editing or is_ai:
        require_dual_channel = True

    # - require_discrete_gpu: Gán False nếu chỉ là tác vụ văn phòng/kế toán thuần túy (không lãng phí mua card rời)
    is_pure_office = is_office and not (is_gaming or is_stream or is_editing or is_ai or is_emulation)
    if is_pure_office:
        require_discrete_gpu = False
    else:
        require_discrete_gpu = True

    # - prefer_nvidia_cuda: Gán True nếu is_ai HOẶC is_editing HOẶC is_stream.
    prefer_nvidia_cuda = bool(is_ai or is_editing or is_stream)

    # - min_vram_gb:
    #   * Nếu is_ai và budget_vnd >= 42_000_000 -> min = 16 (RTX 4070 Ti Super 16G có giá từ 25tr).
    #   * Nếu is_ai và budget_vnd >= 22_000_000 -> min = 12 (RTX 4070 Super 12G / RTX 3060 12G).
    #   * Nếu is_gaming (2K/4K) -> min = 12.
    #   * Mặc định = 8 (nếu có GPU rời, 0 nếu không có GPU rời).
    is_2k_4k = any(k in q_low for k in ["2k", "4k", "1440p", "2160p", "uhd"])
    if not require_discrete_gpu:
        min_vram_gb = 0
    elif is_ai and effective_budget >= 42_000_000:
        min_vram_gb = 16
    elif is_ai and effective_budget >= 22_000_000:
        min_vram_gb = 12
    elif is_gaming and is_2k_4k:
        min_vram_gb = 12
    else:
        min_vram_gb = 8

    # 3. Phân tích bổ trợ và tích hợp với hệ thống cũ
    req = parse_user_requirements(q, explicit_budget=budget_vnd)
    if not has_explicit and req.max_budget_vnd and req.max_budget_vnd > 0:
        effective_budget = req.max_budget_vnd
        has_explicit = True

    dyn_profile = analyze_workload_dynamic(q, effective_budget)
    dyn_floor = dyn_profile.get("dynamic_floor", {})
    dyn_floor["min_cpu_cores"] = max(dyn_floor.get("min_cpu_cores", 4), min_cpu_cores)
    dyn_floor["min_ram_gb"] = max(dyn_floor.get("min_ram_gb", 16), min_ram_gb)
    dyn_floor["force_dual_channel"] = dyn_floor.get("force_dual_channel", False) or require_dual_channel
    dyn_floor["min_vram_gb"] = max(dyn_floor.get("min_vram_gb", 0), min_vram_gb)
    dyn_floor["require_discrete_gpu"] = require_discrete_gpu

    sensitivities = _build_sensitivities(req)
    floor = _build_adequacy_floor(req, effective_budget, dyn_floor=dyn_floor)
    floor.cpu_cores_min = max(floor.cpu_cores_min, min_cpu_cores)
    floor.ram_min_gb = max(floor.ram_min_gb, min_ram_gb)
    floor.require_dual_channel = floor.require_dual_channel or require_dual_channel
    is_pure_office = is_office and not (is_gaming or is_stream or is_editing or is_ai or is_emulation)
    is_office_task = is_pure_office or req.workload_type == "office_productivity"
    floor.require_dedicated_gpu = False if is_office_task else require_discrete_gpu
    floor.vram_min_gb = 0 if is_office_task else max(floor.vram_min_gb, min_vram_gb)
    if req.workload_type == "content_creation":
        floor.storage_min_gb = 1000 if effective_budget >= 20_000_000 else 500

    archetypes = _build_archetypes(req, effective_budget)
    constraints = HardConstraints(
        vram_min_gb=floor.vram_min_gb,
        ram_min_gb=floor.ram_min_gb,
        cpu_cores_min=floor.cpu_cores_min,
        psu_headroom_pct=floor.psu_headroom_pct,
        require_dedicated_gpu=False if is_office_task else require_discrete_gpu,
        storage_min_gb=floor.storage_min_gb,
        require_vrm_heatsink=floor.require_vrm_heatsink,
        require_nvenc=floor.require_nvenc or prefer_nvidia_cuda,
        require_nvenc_av1=floor.require_nvenc_av1,
        require_80_plus_psu=floor.require_80_plus_psu,
        require_dual_channel=floor.require_dual_channel,
    )
    scoring = _build_scoring_weights(req)

    balanced_arch = next((a for a in archetypes if a.name == "balanced"), archetypes[0] if archetypes else None)
    weights = balanced_arch.component_weights if balanced_arch else {"gpu": 0.45, "cpu": 0.20, "mainboard": 0.10, "ram": 0.10, "psu": 0.06, "storage": 0.05, "cooler": 0.02, "case": 0.02}
    allocation = BudgetAllocation(
        gpu=int(effective_budget * weights.get("gpu", 0)),
        cpu=int(effective_budget * weights.get("cpu", 0)),
        mainboard=int(effective_budget * weights.get("mainboard", 0)),
        ram=int(effective_budget * weights.get("ram", 0)),
        psu=int(effective_budget * weights.get("psu", 0)),
        storage=int(effective_budget * weights.get("storage", 0)),
        cooler=int(effective_budget * weights.get("cooler", 0)),
        case=int(effective_budget * weights.get("case", 0)),
    )

    feasibility = check_workload_budget_feasibility(q, budget_vnd=effective_budget if has_explicit else None)

    primary_map = {
        "gaming_4k": "GPU (VRAM ≥ 12GB)",
        "gaming_2k": "GPU (VRAM ≥ 8-12GB)",
        "gaming_1080p": "GPU & CPU",
        "emulator_multitab": "CPU (Đa nhân) & RAM (≥ 32GB)",
        "ai_ml": "GPU (NVIDIA VRAM ≥ 12-16GB) & RAM (≥ 32GB)",
        "content_creation": "CPU (Đa nhân) & RAM & GPU",
        "office_productivity": "CPU (Single-core) & SSD NVMe",
    }
    primary_comp = primary_map.get(req.workload_type, "GPU & CPU")

    rationale_map = {
        "gaming_4k": "Ở 4K UHD, GPU là thành phần quyết định hiệu năng tối đa. VRAM tối thiểu 12GB để tránh tràn texture.",
        "gaming_2k": "Ở 2K / 1440p, GPU gánh phần lớn tác vụ đồ họa, CPU cân đối để không gây nghẽn cổ chai.",
        "gaming_1080p": "Ở 1080p Full HD, sự cân bằng giữa CPU và GPU quan trọng nhất, xung nhịp đơn nhân CPU cao giúp FPS ổn định.",
        "emulator_multitab": "Giả lập nhiều tab ưu tiên CPU đa nhân thực và dung lượng RAM lớn (tối thiểu 32GB) để gánh mượt nhiều máy ảo.",
        "ai_ml": "Tác vụ AI/Deep Learning bắt buộc sử dụng GPU NVIDIA có VRAM lớn (từ 12GB trở lên) và RAM hệ thống dồi dào.",
        "content_creation": "Thiết kế & Render đòi hỏi CPU nhiều nhân xử lý timeline, GPU NVIDIA hỗ trợ CUDA/RT Core, RAM tối thiểu 32GB.",
        "office_productivity": "Tác vụ văn phòng ưu tiên CPU tích hợp iGPU, SSD NVMe tốc độ cao và RAM đủ dùng mà không cần card rời.",
    }
    rationale = rationale_map.get(req.workload_type, "Tối ưu hóa linh kiện cân bằng theo ngân sách và nhu cầu người dùng.")

    # Quỹ xử lý tính toán cốt lõi (Core Compute Pool) động theo CSDL Neo4j
    try:
        from src.database.cypher_queries import get_minimal_foundation_cost
        foundation_data = get_minimal_foundation_cost(
            has_discrete_gpu=floor.require_dedicated_gpu,
            ram_type="DDR4" if effective_budget < 30_000_000 else "DDR5"
        )
        total_foundation_floor = foundation_data.get("total_foundation_floor", 6349000)
    except Exception as e:
        foundation_data = {}
        total_foundation_floor = 6349000

    compute_pool = max(0, effective_budget - total_foundation_floor)

    return WorkloadProfile(
        workload_type=req.workload_type,
        workload_label=req.workload_label,
        budget_vnd=effective_budget,
        has_explicit_budget=has_explicit,
        parsed_req=req,
        sensitivities=sensitivities,
        adequacy_floor=floor,
        archetypes=archetypes,
        allocation=allocation,
        constraints=constraints,
        scoring=scoring,
        rationale=rationale,
        primary_bottleneck_component=primary_comp,
        dynamic_profile=dyn_profile,
        is_feasible=feasibility.get("is_feasible", True),
        feasibility_info=feasibility,
        compute_pool=compute_pool,
        foundation_floor=total_foundation_floor,
        foundation_breakdown=foundation_data,
        # Dict flags & Adequacy Floor Vector
        is_gaming=is_gaming,
        is_stream=is_stream,
        is_editing=is_editing,
        is_ai=is_ai,
        is_emulation=is_emulation,
        is_office=is_office,
        min_cpu_cores=min_cpu_cores,
        min_ram_gb=min_ram_gb,
        require_dual_channel=require_dual_channel,
        require_discrete_gpu=require_discrete_gpu,
        prefer_nvidia_cuda=prefer_nvidia_cuda,
        min_vram_gb=min_vram_gb,
        weights=weights,
        component_weights=weights,
    )


# ---------------------------------------------------------------------------
# Critic Issue Classification & Rules
# ---------------------------------------------------------------------------

class IssueLevel:
    """Mức độ issue của Critic Agent."""
    CRITICAL = "CRITICAL"   # Bắt buộc phải sửa (incompatibility, vram < min, psu không đủ)
    WARNING = "WARNING"     # Đáng chú ý nhưng không bắt buộc sửa
    NOTE = "NOTE"           # Ghi chú thông tin thêm


CRITIC_ESCALATION_RULES = """
## QUY TẮC PHẢN BIỆN (BẮT BUỘC TUÂN THEO)

### CRITICAL (Phải sửa — Refiner PHẢI thay linh kiện):
- Socket CPU ≠ Socket Mainboard
- RAM Type (DDR4/DDR5) không khớp Mainboard
- PSU < (CPU TDP + GPU TDP) × 1.2 (thiếu 20% headroom)
- GPU VRAM < {vram_min_gb}GB (Hard Constraint của workload này)
- RAM < {ram_min_gb}GB (Hard Constraint của workload này)
- Tổng giá > Ngân sách người dùng

### WARNING (Đáng chú ý — Refiner CÓ THỂ giữ nguyên với giải thích):
- CPU/GPU bottleneck > 20% (CPU quá yếu so với GPU)
- PSU dư < 10% (hơi sát tải)
- Thermal rating thấp dưới 70/100

### NOTE (Thông tin thêm — Refiner KHÔNG cần xử lý):
- Khuyến nghị nâng cấp trong tương lai
- So sánh hiệu năng với linh kiện đắt hơn
- Thẩm mỹ (màu sắc, LED)
- Thương hiệu ưa thích

### CẤM TUYỆT ĐỐI:
- Không tự thay linh kiện trong báo cáo Critic
- Không nâng cấp linh kiện vì "đắt hơn thì tốt hơn"
- Không đề xuất nâng cấp khi không có CRITICAL issue
- Không dùng từ "nên dùng X thay vì Y" trong phần NOTE/WARNING
"""


def get_critic_rules_for_profile(profile: WorkloadProfile) -> str:
    """Trả về quy tắc phản biện đã điền các ngưỡng cụ thể từ WorkloadProfile."""
    return CRITIC_ESCALATION_RULES.format(
        vram_min_gb=profile.constraints.vram_min_gb,
        ram_min_gb=profile.constraints.ram_min_gb,
    )
