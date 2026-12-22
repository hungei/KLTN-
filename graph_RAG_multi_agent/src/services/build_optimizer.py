"""
build_optimizer.py — Continuous 4-Axis Multi-Objective PC Build Optimizer
=========================================================================
Thay thế các hồ sơ cứng và đoạn vá lẻ tẻ bằng 1 mô hình toán học thống nhất
cho MỌI kịch bản đơn tác vụ & đa tác vụ lai (Hybrid):

  D = (d_gpu, d_cpu, d_ram, d_vram) ∈ [0, 1]^4  +  (needs_igpu, needs_cuda)

Mọi ngưỡng tối ưu (tỷ trọng ngân sách GPU, trần Main+Tản, VRAM >= 12GB,
RAM >= 32GB, đổi CPU non-F -> -F) đều được suy ra liên tục từ Vector D,
kết hợp mô hình công suất nhiệt thực tế PL2/PPT (chặn triệt để bẫy 65W non-K).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


@dataclass(frozen=True)
class ResourceDemandVector:
    d_gpu: float         # [0..1] Mức độ phụ thuộc GPU
    d_cpu: float         # [0..1] Mức độ phụ thuộc CPU đa nhân
    d_ram: float         # [0..1] Mức độ tiêu thụ RAM
    d_vram: float        # [0..1] Mức độ tiêu thụ VRAM (2K/4K/3D/AI)
    needs_igpu: bool     # Cần iGPU (QuickSync dựng video / máy không VGA rời)
    needs_cuda: bool     # Ưu tiên NVIDIA CUDA (AI/3D/Adobe)

    @property
    def gpu_share_min(self) -> float:
        return round(0.42 * self.d_gpu, 3) if self.d_gpu >= 0.50 else 0.0

    @property
    def platform_share_max(self) -> float:
        # Máy càng ít phụ thuộc GPU thì càng được phép đầu tư Main/CPU nhiều hơn
        return round(0.22 + 0.12 * (1.0 - self.d_gpu), 3)

    @property
    def prefers_f_series(self) -> bool:
        return (self.d_gpu >= 0.50) and (not self.needs_igpu)


def infer_demand_vector(
    workload_type: str,
    user_query: str = "",
    workload_profile: Optional[Dict[str, Any]] = None,
) -> ResourceDemandVector:
    """
    Suy diễn liên tục Vector nhu cầu 4 chiều D = (d_gpu, d_cpu, d_ram, d_vram)
    cho mọi kịch bản (kể cả kịch bản lai nhiều tác vụ bằng phép lấy cực đại `max`).
    """
    wt = (workload_type or "").lower()
    ql = (user_query or "").lower()
    wp = workload_profile or {}
    dyn = wp.get("dynamic_profile") or {}
    wp_data = dyn.get("workload_profile") or {}
    parsed = wp.get("parsed_req") or {}

    d_gpu, d_cpu, d_ram, d_vram = 0.50, 0.55, 0.55, 0.45
    needs_igpu = False
    needs_cuda = False

    # 1. Tín hiệu tác vụ cơ bản từ workload_analyzer (nếu có)
    if wt in ("office", "student", "office_work"):
        d_gpu, d_cpu, d_ram, d_vram = 0.10, 0.55, 0.55, 0.10
        needs_igpu = True
    elif wt == "gaming_1080p":
        d_gpu, d_cpu, d_ram, d_vram = 0.80, 0.65, 0.65, 0.60
    elif wt == "gaming_2k":
        d_gpu, d_cpu, d_ram, d_vram = 0.88, 0.65, 0.75, 0.85
    elif wt == "gaming_4k":
        d_gpu, d_cpu, d_ram, d_vram = 0.95, 0.65, 0.80, 0.95
    elif wt == "ai_ml":
        d_gpu, d_cpu, d_ram, d_vram = 0.92, 0.70, 0.90, 0.95
        needs_cuda = True
    elif wt == "content_creation":
        d_gpu, d_cpu, d_ram, d_vram = 0.82, 0.80, 0.88, 0.80
        needs_cuda = True

    # 2. Hợp nhất (max / OR) mọi tín hiệu tác vụ lai trực tiếp từ câu hỏi người dùng
    if any(k in ql for k in ["2k", "1440p", "qhd"]):
        d_gpu = max(d_gpu, 0.88)
        d_vram = max(d_vram, 0.85)
        d_ram = max(d_ram, 0.72)
    if "4k" in ql or "uhd" in ql:
        d_gpu = max(d_gpu, 0.95)
        d_vram = max(d_vram, 0.95)
        d_ram = max(d_ram, 0.80)
    if any(k in ql for k in ["game", "gaming", "aaa", "cyberpunk", "wukong", "gta", "valorant", "cs2"]):
        d_gpu = max(d_gpu, 0.80)
        d_ram = max(d_ram, 0.65)
    if any(k in ql for k in ["ai", "deep learning", "machine learning", "llm", "stable diffusion", "train", "cuda", "pytorch"]):
        d_gpu = max(d_gpu, 0.92)
        d_vram = max(d_vram, 0.95)
        d_ram = max(d_ram, 0.90)
        needs_cuda = True
    if any(k in ql for k in ["blender", "3ds max", "3dsmax", "maya", "cinema 4d", "lumion", "v-ray", "vray", "render 3d", "đồ họa 3d", "kiến trúc", "3d"]):
        d_gpu = max(d_gpu, 0.86)
        d_cpu = max(d_cpu, 0.78)
        d_ram = max(d_ram, 0.88)
        d_vram = max(d_vram, 0.85)
        needs_cuda = True
    if any(k in ql for k in ["premiere", "after effects", "davinci", "edit video", "dựng video", "dựng phim"]):
        d_cpu = max(d_cpu, 0.85)
        d_ram = max(d_ram, 0.90)
        d_gpu = max(d_gpu, 0.72)
        needs_igpu = True   # Giữ Intel QuickSync decode/encode video
        needs_cuda = True
    if any(k in ql for k in ["docker", "máy ảo", "vmware", "virtualbox", "lập trình", "code", "dev", "giả lập", "nox", "ldplayer", "fl studio", "làm nhạc"]):
        d_cpu = max(d_cpu, 0.88)
        d_ram = max(d_ram, 0.92)
        # Nếu chỉ lập trình / máy ảo / làm nhạc (không nhắc game/3D/AI) -> không ép dồn tiền vào GPU
        if not any(g in ql for g in ["game", "gaming", "3d", "render", "ai", "blender", "video"]):
            d_gpu = min(d_gpu, 0.25)
            d_vram = min(d_vram, 0.20)
            needs_igpu = True
    if any(k in ql for k in ["stream", "livestream", "obs"]) or wp_data.get("is_hybrid") or parsed.get("multitasking_heavy"):
        d_cpu = max(d_cpu, 0.78)
        d_ram = max(d_ram, 0.85)

    return ResourceDemandVector(
        d_gpu=round(d_gpu, 2),
        d_cpu=round(d_cpu, 2),
        d_ram=round(d_ram, 2),
        d_vram=round(d_vram, 2),
        needs_igpu=needs_igpu,
        needs_cuda=needs_cuda,
    )


def estimate_cpu_real_pl2_w(cpu_name: str, reported_tdp_w: int = 65) -> Tuple[int, str]:
    """
    Mô hình công suất nhiệt thực tế (PL2 / PPT) của CPU khi tải nặng kéo dài.
    Chặn triệt để bẫy TDP danh định 65W trên các chip Intel non-K đời cao (VD: i7-14700 PL2 = 219W).
    """
    cl = (cpu_name or "").lower()
    pl2 = int(reported_tdp_w or 65)

    if re.search(r"\b(?:i9|14900|13900|12900)\b", cl):
        pl2 = max(pl2, 253 if "k" in cl else 219)
    elif re.search(r"\b(?:14700|13700)\b", cl):
        pl2 = max(pl2, 253 if "k" in cl else 219)
    elif re.search(r"\b12700\b", cl):
        pl2 = max(pl2, 190 if "k" in cl else 180)
    elif re.search(r"\b(?:14600|13600)\b", cl):
        pl2 = max(pl2, 181 if "k" in cl else 154)
    elif re.search(r"\b(?:14500|13500|12600k)\b", cl):
        pl2 = max(pl2, 154)
    elif re.search(r"\b(?:14400|13400)\b", cl):
        pl2 = max(pl2, 120)
    elif re.search(r"\b(?:7950|9950|7900x|9900x|5950x|5900x)\b", cl):
        pl2 = max(pl2, 200 if ("950" in cl or "x" in cl) else 170)
    elif re.search(r"\b(?:7700x|7800x3d|9800x3d|5800x)\b", cl):
        pl2 = max(pl2, 150)

    if pl2 >= 200:
        return pl2, "aio240_360_or_top_dual"
    if pl2 >= 150:
        return pl2, "dual_tower_or_aio240"
    return pl2, "standard"


def _is_strong_cooler(cooler_name: str, cooler_price: int, tier: str) -> bool:
    cl = (cooler_name or "").lower()
    is_aio = any(k in cl for k in ["360", "280", "240", "aio", "liquid", "tản nhiệt nước", "masterliquid", "coreliquid", "nautilus", "le240", "le360"])
    is_dual = any(k in cl for k in ["ak620", "ag620", "pa120", "ps120", "peerless", "phantom spirit", "assassin iv", "assassin 4", "hyper 620", "620s", "nh-d15", "tháp đôi", "dual tower", "fc140"])
    if tier == "aio240_360_or_top_dual":
        return is_aio or is_dual or cooler_price >= 1_050_000
    if tier == "dual_tower_or_aio240":
        return is_aio or is_dual or cooler_price >= 750_000
    return True


def _extract_vram_gb(gpu_name: str, gpu_node: Optional[Dict[str, Any]] = None) -> int:
    if gpu_node and int(gpu_node.get("vram_gb") or 0) > 0:
        return int(gpu_node["vram_gb"])
    m = re.search(r"\b(\d{1,2})\s*(?:gb|g)\b", gpu_name or "", re.IGNORECASE)
    return int(m.group(1)) if m else 0


def _extract_ram_gb(ram_name: str, ram_node: Optional[Dict[str, Any]] = None) -> int:
    gb = int(ram_node.get("capacity_gb") or 0) if ram_node else 0
    if gb <= 0:
        m = re.search(r"\b(\d{1,3})\s*(?:gb|g)\b", ram_name or "", re.IGNORECASE)
        gb = int(m.group(1)) if m else 0
    if ram_name and ram_name.strip().lower().startswith(("2 x ", "2x ", "2*")):
        gb *= 2
    return gb


def is_intel_non_f_with_igpu(cpu_name: str) -> Optional[str]:
    """Trả về mã bản `-F` / `-KF` nếu là CPU Intel có iGPU (non-F); ngược lại trả None."""
    if not cpu_name:
        return None
    if re.search(r"\b(?:i[3579][ -]?\d{4,5}k?f)\b", cpu_name, re.IGNORECASE):
        return None
    m = re.search(r"\b(i[3579])[ -]?(\d{4,5})(k)?\b", cpu_name, re.IGNORECASE)
    if not m:
        return None
    num = m.group(2)
    k_suf = (m.group(3) or "").upper()
    if num in ("12100", "12400", "13400", "14400", "13600", "14600", "12700", "13700", "14700", "13900", "14900"):
        return f"{num}{k_suf}F"
    return None


def evaluate_build_objective(
    components: Dict[str, str],
    prices: Dict[str, int],
    budget_vnd: int,
    workload_type: str,
    user_query: str = "",
    workload_profile: Optional[Dict[str, Any]] = None,
    fixed_cats: Optional[Set[str]] = None,
    cpu_node: Optional[Dict[str, Any]] = None,
    gpu_node: Optional[Dict[str, Any]] = None,
    ram_node: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Hàm mục tiêu tối ưu đa tiêu chí J(B) ∈ [0, 100] dựa trên Vector nhu cầu 4 chiều D.
    Dùng làm Single Source of Truth cho cả Critic (kiểm toán & chấm điểm) và Refiner (tự cân bằng).
    """
    fixed = {c.lower() for c in (fixed_cats or set())}
    vec = infer_demand_vector(workload_type, user_query, workload_profile)

    cpu_name = components.get("CPU") or ""
    gpu_name = components.get("GPU") or ""
    ram_name = components.get("RAM") or ""
    cooler_name = components.get("Cooler") or ""

    total_price = sum(int(v or 0) for v in prices.values())
    denom = max(total_price, budget_vnd, 1)

    gpu_p = int(prices.get("GPU") or 0)
    mb_p = int(prices.get("Mainboard") or 0)
    cooler_p = int(prices.get("Cooler") or 0)

    gpu_share = gpu_p / denom
    platform_share = (mb_p + cooler_p) / denom

    base_tdp = int((cpu_node or {}).get("max_tdp") or (cpu_node or {}).get("base_tdp") or (cpu_node or {}).get("tdp_w") or 65)
    real_pl2_w, cooler_tier = estimate_cpu_real_pl2_w(cpu_name, base_tdp)
    vram_gb = _extract_vram_gb(gpu_name, gpu_node)
    ram_gb = _extract_ram_gb(ram_name, ram_node)

    score = 100.0
    criticals: List[str] = []
    warnings: List[str] = []
    actions: List[str] = []

    # 1. BẪY NHIỆT THỰC TẾ PL2 / PPT (Áp dụng phổ quát cho mọi kịch bản, kể cả Intel non-K 65W -> 219W)
    if cpu_name and cooler_name and real_pl2_w >= 150:
        if not _is_strong_cooler(cooler_name, cooler_p, cooler_tier):
            score -= 22.0
            req_desc = "tản nước AIO 240/360mm hoặc tản khí tháp đôi cao cấp" if cooler_tier == "aio240_360_or_top_dual" else "tản khí tháp đôi hoặc AIO 240mm"
            criticals.append(
                f"[THERMAL AUDIT] 🔴 Bẫy nhiệt PL2: CPU '{cpu_name}' ăn công suất tải nặng thực tế (PL2) lên tới ~{real_pl2_w}W, "
                f"tản nhiệt '{cooler_name}' không đủ giải nhiệt, dễ gây quá nhiệt tụt xung. Bắt buộc nâng lên {req_desc}."
            )
            actions.append("upgrade_cooler_pl2")

    # 2. CHỐNG LỆCH PHA NGÂN SÁCH ("ĐẦU VOI ĐUÔI CHUỘT") THEO VECTOR D
    if gpu_name and vec.gpu_share_min > 0 and budget_vnd >= 18_000_000:
        if platform_share > vec.platform_share_max and gpu_share < vec.gpu_share_min:
            score -= 18.0
            if not ({"mainboard", "cooler", "gpu"} & fixed):
                criticals.append(
                    f"[OBJECTIVE BUDGET] 🔴 Lệch pha ngân sách: Mainboard + Tản nhiệt chiếm {platform_share*100:.0f}% tổng tiền "
                    f"(vượt trần {vec.platform_share_max*100:.0f}%) trong khi GPU chỉ chiếm {gpu_share*100:.0f}% "
                    f"(mục tiêu >= {vec.gpu_share_min*100:.0f}%). Cần cân đối lại để dồn hiệu năng vào GPU!"
                )
                actions.append("rebalance_platform_to_gpu")
            else:
                warnings.append(
                    f"[OBJECTIVE BUDGET] Mainboard + Tản đang chiếm {platform_share*100:.0f}% ngân sách so với GPU ({gpu_share*100:.0f}%)."
                )

    # 3. ĐÁP ỨNG DUNG LƯỢNG RAM THEO VECTOR d_ram & NGÂN SÁCH
    ram_target = 32 if ((budget_vnd >= 28_000_000 and vec.d_ram >= 0.65) or (budget_vnd >= 20_000_000 and vec.d_ram >= 0.85)) else 16
    if ram_name and 0 < ram_gb < ram_target and "ram" not in fixed:
        score -= 14.0
        criticals.append(
            f"[OBJECTIVE RAM] 🔴 Thiếu dung lượng RAM: Tác vụ hiện tại (d_ram={vec.d_ram}) ở phân khúc {budget_vnd:,} VND "
            f"yêu cầu tối thiểu {ram_target}GB RAM Dual-Channel (hiện chỉ có {ram_gb}GB)."
        )
        actions.append("upgrade_ram_32gb")

    # 4. ĐÁP ỨNG VRAM THEO VECTOR d_vram & NGÂN SÁCH (>= 25M cho 2K/4K/3D/AI)
    if gpu_name and budget_vnd >= 25_000_000 and vec.d_vram >= 0.80 and 0 < vram_gb < 12:
        score -= 16.0
        if "gpu" not in fixed:
            criticals.append(
                f"[OBJECTIVE VRAM] 🔴 Thiếu VRAM cho tác vụ tải đồ họa cao (d_vram={vec.d_vram}) ở mức {budget_vnd:,} VND: "
                f"GPU '{gpu_name}' chỉ có {vram_gb}GB VRAM — cần ưu tiên nâng lên card >= 12GB VRAM có sẵn trong kho."
            )
            actions.append("upgrade_gpu_vram")
        else:
            warnings.append(
                f"[OBJECTIVE VRAM] GPU '{gpu_name}' ({vram_gb}GB VRAM) hơi hạn chế cho nhu cầu đồ họa cao."
            )

    # 5. HIỆU QUẢ CPU NON-F KHI ĐÃ CÓ GPU RỜI (chỉ khi không cần QuickSync/iGPU)
    if gpu_name and cpu_name and vec.prefers_f_series and "cpu" not in fixed:
        f_equiv = is_intel_non_f_with_igpu(cpu_name)
        if f_equiv:
            score -= 6.0
            actions.append(f"swap_cpu_f:{f_equiv}")

    return {
        "score": round(max(0.0, min(100.0, score)), 1),
        "demand_vector": {
            "d_gpu": vec.d_gpu, "d_cpu": vec.d_cpu, "d_ram": vec.d_ram, "d_vram": vec.d_vram,
            "needs_igpu": vec.needs_igpu, "needs_cuda": vec.needs_cuda,
        },
        "criticals": criticals,
        "warnings": warnings,
        "actions": actions,
        "metrics": {
            "gpu_share_pct": round(gpu_share * 100, 1),
            "platform_share_pct": round(platform_share * 100, 1),
            "real_pl2_w": real_pl2_w,
            "cooler_tier": cooler_tier,
            "vram_gb": vram_gb,
            "ram_gb": ram_gb,
        },
    }


def extract_explicit_spec_constraints(user_query: str) -> Dict[str, int]:
    """
    Trích xuất các ràng buộc định lượng tường minh từ câu hỏi của khách hàng
    (VD: 'muốn 32GB RAM', 'lên SSD 1TB', 'card 16GB VRAM') để khóa ưu tiên tái phân bổ ngân sách.
    """
    q = (user_query or "").lower()
    constraints: Dict[str, int] = {}

    # 1. Explicit RAM capacity (tránh nhầm với VRAM / GPU)
    ram_m = re.search(
        r"(?:\bram\s*(?:lên|len|tối\s*thiểu|>=|từ)?\s*(\d{2,3})\s*g(?:b)?\b|\b(\d{2,3})\s*g(?:b)?\s*ram\b)",
        q,
    )
    if ram_m:
        gb = int(ram_m.group(1) or ram_m.group(2) or 0)
        if gb in (16, 24, 32, 48, 64, 96, 128):
            constraints["min_ram_gb"] = gb

    # 2. Explicit Storage capacity (SSD/NVMe/ổ cứng 512GB / 1TB / 2TB)
    sto_m = re.search(
        r"(?:(?:ssd|nvme|ổ\s*cứng|o\s*cung|storage)\s*(?:lên|len|>=|từ)?\s*(\d+(?:\.\d+)?)\s*(tb|gb)|\b(\d+(?:\.\d+)?)\s*(tb|gb)\s*(?:ssd|nvme|ổ\s*cứng))",
        q,
    )
    if sto_m:
        val = float(sto_m.group(1) or sto_m.group(3) or 0)
        unit = (sto_m.group(2) or sto_m.group(4) or "gb").lower()
        gb_val = int(round(val * 1000)) if unit == "tb" else int(round(val))
        if gb_val >= 256:
            constraints["min_storage_gb"] = gb_val

    # 3. Explicit VRAM capacity
    vram_m = re.search(
        r"(?:\bvram\s*(?:>=|từ|lên)?\s*(\d{1,2})\s*g(?:b)?\b|\b(\d{1,2})\s*g(?:b)?\s*vram\b)",
        q,
    )
    if vram_m:
        vgb = int(vram_m.group(1) or vram_m.group(2) or 0)
        if vgb in (8, 10, 12, 16, 20, 24):
            constraints["min_vram_gb"] = vgb

    return constraints


def _extract_storage_gb(storage_name: str, storage_node: Optional[Dict[str, Any]] = None) -> int:
    if storage_node and int(storage_node.get("capacity_gb") or 0) > 0:
        return int(storage_node["capacity_gb"])
    s = (storage_name or "").lower()
    m_tb = re.search(r"\b(\d+)\s*tb\b", s)
    if m_tb:
        return int(m_tb.group(1)) * 1000
    m_gb = re.search(r"\b(\d{3,4})\s*gb\b", s)
    if m_gb:
        return int(m_gb.group(1))
    return 0


def _reallocate_budget_for_upgrade(
    build: Dict[str, str],
    target_cat: str,
    new_name: str,
    new_price: int,
    budget_vnd: int,
    fixed: Set[str],
    get_price_fn: Callable[[str], int],
    get_component_fn: Callable[[str], Optional[Dict[str, Any]]],
    neo4j_query_fn: Callable[[str, Dict[str, Any]], List[Dict[str, Any]]],
    min_storage_gb: int = 0,
) -> Tuple[bool, List[str], int]:
    """
    Bộ tái phân bổ ngân sách tổng quát (Priority-Driven Budget Reallocator):
    Khi nâng cấp `target_cat` lên `new_name` (giá `new_price`) vượt trần `budget_vnd`,
    tự động hạ cấp tuần tự các linh kiện phụ trợ không bị khóa (Case -> Cooler -> Storage -> PSU -> Mainboard -> CPU)
    mà vẫn giữ nguyên 100% tương thích (Socket, DDR, PL2, PSU wattage, SSD) cho tới khi tổng giá <= budget_vnd.
    Trả về: (success, tradeoff_notes, remaining_shortage_vnd).
    """
    cur_total = sum(get_price_fn(v) for v in build.values() if v)
    cur_target_p = get_price_fn(build.get(target_cat) or "")
    projected_total = cur_total - cur_target_p + new_price
    if budget_vnd <= 0 or projected_total <= budget_vnd:
        build[target_cat] = new_name
        return True, [], 0

    deficit = projected_total - budget_vnd
    planned_swaps: Dict[str, str] = {target_cat: new_name}
    swap_notes: List[str] = []
    saved = 0

    # Ngữ cảnh tương thích từ dàn máy hiện tại
    cpu_node = get_component_fn(build.get("CPU") or "") or {}
    mb_node = get_component_fn(build.get("Mainboard") or "") or {}
    gpu_node = get_component_fn(build.get("GPU") or "") or {}
    cpu_tdp = int(cpu_node.get("tdp_w") or cpu_node.get("tdp") or 65)
    _, req_cooler_tier = estimate_cpu_real_pl2_w(build.get("CPU") or "", cpu_tdp)
    req_psu_w = int(gpu_node.get("recommended_psu") or gpu_node.get("cong_suat_nguon_khuyen_nghi_w") or 550)
    cpu_socket = str(cpu_node.get("socket") or mb_node.get("socket") or "").strip().lower()
    mb_low = (build.get("Mainboard") or "").lower()
    ddr_target = "ddr5" if ("ddr5" in mb_low or "d5" in mb_low) else "ddr4"

    # Thứ tự hy sinh từ ít ảnh hưởng hiệu năng nhất -> nhiều nhất
    sacrifice_order = ["Case", "Cooler", "Storage", "PSU", "Mainboard", "CPU"]

    for cat in sacrifice_order:
        if saved >= deficit:
            break
        if cat == target_cat or cat.lower() in fixed:
            continue
        cur_name = build.get(cat) or ""
        if not cur_name:
            continue
        cur_p = get_price_fn(cur_name)
        if cur_p <= 0:
            continue

        rows: List[Dict[str, Any]] = []
        if cat == "Case":
            rows = neo4j_query_fn(
                """
                MATCH (c:Case)
                WHERE c.price_vnd IS NOT NULL AND c.price_vnd < $cur_p
                  AND (c.stock IS NULL OR c.stock > 0)
                  AND NOT toLower(c.name) CONTAINS 'quạt' AND NOT toLower(c.name) CONTAINS 'fan case'
                RETURN c.name AS name, c.price_vnd AS price_vnd
                ORDER BY c.price_vnd DESC
                LIMIT 15
                """,
                {"cur_p": int(cur_p)},
            ) or []
        elif cat == "Cooler":
            raw_rows = neo4j_query_fn(
                """
                MATCH (cl:Cooler)
                WHERE cl.price_vnd IS NOT NULL AND cl.price_vnd < $cur_p
                  AND (cl.stock IS NULL OR cl.stock > 0)
                RETURN cl.name AS name, cl.price_vnd AS price_vnd
                ORDER BY cl.price_vnd DESC
                LIMIT 20
                """,
                {"cur_p": int(cur_p)},
            ) or []
            rows = [r for r in raw_rows if _is_strong_cooler(r["name"], int(r["price_vnd"]), req_cooler_tier)]
        elif cat == "Storage":
            raw_rows = neo4j_query_fn(
                """
                MATCH (s:Storage)
                WHERE s.price_vnd IS NOT NULL AND s.price_vnd < $cur_p
                  AND (s.stock IS NULL OR s.stock > 0)
                RETURN s.name AS name, s.price_vnd AS price_vnd, coalesce(s.capacity_gb, 0) AS capacity_gb
                ORDER BY s.price_vnd DESC
                LIMIT 20
                """,
                {"cur_p": int(cur_p)},
            ) or []
            for r in raw_rows:
                nm_low = r["name"].lower()
                if budget_vnd >= 15_000_000 and ("hdd" in nm_low and "ssd" not in nm_low and "nvme" not in nm_low):
                    continue
                if min_storage_gb > 0 and _extract_storage_gb(r["name"], r) < min_storage_gb:
                    continue
                rows.append(r)
        elif cat == "PSU":
            rows = neo4j_query_fn(
                """
                MATCH (p:PSU)
                WHERE p.price_vnd IS NOT NULL AND p.price_vnd < $cur_p
                  AND (p.stock IS NULL OR p.stock > 0)
                  AND coalesce(p.wattage, 0) >= $min_w
                RETURN p.name AS name, p.price_vnd AS price_vnd
                ORDER BY p.price_vnd DESC
                LIMIT 15
                """,
                {"cur_p": int(cur_p), "min_w": int(req_psu_w)},
            ) or []
        elif cat == "Mainboard" and cpu_socket:
            raw_rows = neo4j_query_fn(
                """
                MATCH (m:Mainboard)
                WHERE m.price_vnd IS NOT NULL AND m.price_vnd < $cur_p
                  AND (m.stock IS NULL OR m.stock > 0)
                  AND toLower(coalesce(m.socket, '')) = $sock
                RETURN m.name AS name, m.price_vnd AS price_vnd
                ORDER BY m.price_vnd DESC
                LIMIT 15
                """,
                {"cur_p": int(cur_p), "sock": cpu_socket},
            ) or []
            for r in raw_rows:
                ml = r["name"].lower()
                is_d5 = "ddr5" in ml or "d5" in ml
                if (ddr_target == "ddr5" and is_d5) or (ddr_target == "ddr4" and not is_d5):
                    rows.append(r)
        elif cat == "CPU" and cpu_socket:
            rows = neo4j_query_fn(
                """
                MATCH (c:CPU)
                WHERE c.price_vnd IS NOT NULL AND c.price_vnd < $cur_p
                  AND (c.stock IS NULL OR c.stock > 0)
                  AND toLower(coalesce(c.socket, '')) = $sock
                RETURN c.name AS name, c.price_vnd AS price_vnd
                ORDER BY c.price_vnd DESC
                LIMIT 15
                """,
                {"cur_p": int(cur_p), "sock": cpu_socket},
            ) or []

        if not rows:
            continue

        # Chọn phương án cắt giảm VỪA ĐỦ phần thiếu (ưu tiên giữ chất lượng cao nhất có thể thay vì tụt xuống món rẻ nhất)
        need_more = deficit - saved
        best_pick = None
        for r in rows:
            cand_save = cur_p - int(r["price_vnd"])
            if cand_save >= need_more:
                best_pick = r
                break  # Vì rows đã ORDER BY price_vnd DESC nên bản ghi đầu tiên đạt >= need_more là bản tốt nhất!
        if best_pick is None:
            # Chưa đủ 1 mình -> lấy bản rẻ nhất trong danh sách hợp lệ để tích lũy sang bước tiếp theo
            best_pick = rows[-1]

        delta_save = cur_p - int(best_pick["price_vnd"])
        if delta_save > 0:
            planned_swaps[cat] = best_pick["name"]
            saved += delta_save
            swap_notes.append(f"{cat}: {cur_name} -> {best_pick['name']} (giảm {delta_save:,}đ)")

    if saved >= deficit:
        for k, v in planned_swaps.items():
            build[k] = v
        return True, swap_notes, 0
    return False, [], max(0, deficit - saved)


def apply_objective_refinements(
    build: Dict[str, str],
    budget_vnd: int,
    workload_type: str,
    user_query: str,
    workload_profile: Optional[Dict[str, Any]],
    fixed_cats: Set[str],
    get_price_fn: Callable[[str], int],
    get_component_fn: Callable[[str], Optional[Dict[str, Any]]],
    neo4j_query_fn: Callable[[str, Dict[str, Any]], List[Dict[str, Any]]],
    report_out: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """
    Bộ tự tái cân bằng theo Vector nhu cầu 4 chiều D + Tái phân bổ ngân sách cho ràng buộc tường minh của khách
    (tôn trọng 100% fixed_cats và trần budget_vnd).
    """
    fixed = {c.lower() for c in (fixed_cats or set())}
    vec = infer_demand_vector(workload_type, user_query, workload_profile)
    explicit = extract_explicit_spec_constraints(user_query)
    applied: List[str] = []
    if report_out is not None:
        report_out.setdefault("locked_cats", set())
        report_out.setdefault("tradeoffs", [])
        report_out.setdefault("unmet_constraints", [])

    def _total() -> int:
        return sum(get_price_fn(v) for k, v in build.items() if v)

    # A. Đổi CPU non-F -> bản -F cùng mã nếu có GPU rời, không cần QuickSync và rẻ hơn trong kho
    cpu_name = build.get("CPU") or ""
    if build.get("GPU") and cpu_name and vec.prefers_f_series and "cpu" not in fixed:
        f_code = is_intel_non_f_with_igpu(cpu_name)
        if f_code:
            cur_cpu_p = get_price_fn(cpu_name)
            f_node = get_component_fn(f_code)
            if f_node and f_node.get("name"):
                f_name = f_node["name"]
                f_price = int(f_node.get("price_vnd") or get_price_fn(f_name) or 0)
                if 0 < f_price <= cur_cpu_p - 300_000:
                    build["CPU"] = f_name
                    applied.append(f"CPU non-F -> {f_name} (tiết kiệm {cur_cpu_p - f_price:,}đ)")
                    cpu_name = f_name

    # B. Chặn bẫy nhiệt PL2 thực tế (kể cả Intel non-K 65W -> 219W)
    cooler_name = build.get("Cooler") or ""
    if cpu_name and cooler_name and "cooler" not in fixed:
        cpu_node = get_component_fn(cpu_name)
        base_tdp = int((cpu_node or {}).get("max_tdp") or (cpu_node or {}).get("base_tdp") or (cpu_node or {}).get("tdp_w") or 65)
        real_pl2, tier = estimate_cpu_real_pl2_w(cpu_name, base_tdp)
        cur_cooler_p = get_price_fn(cooler_name)
        if real_pl2 >= 150 and not _is_strong_cooler(cooler_name, cur_cooler_p, tier):
            headroom = max(0, budget_vnd - _total()) + cur_cooler_p
            rows = neo4j_query_fn(
                """
                MATCH (cl:Cooler)
                WHERE cl.price_vnd IS NOT NULL AND cl.price_vnd >= 750000 AND cl.price_vnd <= $max_p
                  AND (cl.stock IS NULL OR cl.stock > 0)
                RETURN cl.name AS name, cl.price_vnd AS price_vnd
                ORDER BY cl.price_vnd ASC
                LIMIT 15
                """,
                {"max_p": int(headroom)},
            ) or []
            for r in rows:
                rname = r.get("name") or ""
                rp = int(r.get("price_vnd") or 0)
                if rname and _is_strong_cooler(rname, rp, tier):
                    build["Cooler"] = rname
                    applied.append(f"PL2 {real_pl2}W Cooler -> {rname}")
                    break

    # C. Nâng GPU lên >= 12GB VRAM khi budget >= 25M và d_vram >= 0.80
    gpu_name = build.get("GPU") or ""
    if gpu_name and budget_vnd >= 25_000_000 and vec.d_vram >= 0.80 and "gpu" not in fixed:
        gpu_node = get_component_fn(gpu_name)
        cur_vram = _extract_vram_gb(gpu_name, gpu_node)
        if 0 < cur_vram < 12:
            cur_gpu_p = get_price_fn(gpu_name)
            max_gpu_budget = max(cur_gpu_p, budget_vnd - _total() + cur_gpu_p)
            nvidia_clause = "AND (toLower(g.name) CONTAINS 'rtx' OR toLower(g.name) CONTAINS 'nvidia' OR toLower(g.name) CONTAINS 'geforce')" if vec.needs_cuda else ""
            rows = neo4j_query_fn(
                f"""
                MATCH (g:GPU)
                WHERE g.price_vnd IS NOT NULL AND g.price_vnd > $min_p AND g.price_vnd <= $max_p
                  AND (g.stock IS NULL OR g.stock > 0)
                  AND (coalesce(g.vram_gb, 0) >= 12 OR toLower(g.name) CONTAINS '12g' OR toLower(g.name) CONTAINS '16g')
                  {nvidia_clause}
                RETURN g.name AS name, g.price_vnd AS price_vnd, coalesce(g.vram_gb, 12) AS vram_gb
                ORDER BY g.price_vnd DESC
                LIMIT 5
                """,
                {"min_p": max(6_500_000, cur_gpu_p - 500_000), "max_p": int(max_gpu_budget)},
            ) or []
            if rows:
                best_g = rows[0]
                build["GPU"] = best_g["name"]
                applied.append(f"VRAM {cur_vram}GB -> {best_g.get('vram_gb', 12)}GB ({best_g['name']})")

    # D. Nâng RAM lên 32GB/64GB Dual-Channel khi khách yêu cầu trực tiếp HOẶC vector d_ram & ngân sách yêu cầu
    ram_name = build.get("RAM") or ""
    explicit_ram_gb = int(explicit.get("min_ram_gb") or 0)
    auto_ram_target = 32 if ((budget_vnd >= 28_000_000 and vec.d_ram >= 0.65) or (budget_vnd >= 20_000_000 and vec.d_ram >= 0.85)) else 16
    ram_target = max(explicit_ram_gb, auto_ram_target)
    if ram_name and ram_target >= 32 and "ram" not in fixed:
        ram_node = get_component_fn(ram_name)
        cur_ram_gb = _extract_ram_gb(ram_name, ram_node)
        if 0 < cur_ram_gb < ram_target:
            cur_ram_p = get_price_fn(ram_name)
            max_ram_budget = max(cur_ram_p, budget_vnd - _total() + cur_ram_p)
            mb_low = (build.get("Mainboard") or "").lower()
            ddr_target = "ddr5" if ("ddr5" in mb_low or "d5" in mb_low or "ddr5" in ram_name.lower()) else "ddr4"
            # Nếu là yêu cầu tường minh của khách (VD: '32GB RAM giữ nguyên 28tr'), tìm kit đạt chuẩn rẻ nhất trong kho
            # kể cả khi vượt phần tiền dư hiện tại để kích hoạt Bộ tái phân bổ ngân sách (Trade-off Engine).
            query_max_p = int(budget_vnd) if explicit_ram_gb >= 32 else int(max_ram_budget)
            rows = neo4j_query_fn(
                """
                MATCH (r:RAM)
                WHERE r.price_vnd IS NOT NULL AND r.price_vnd <= $max_p
                  AND (r.stock IS NULL OR r.stock > 0)
                  AND toLower(r.name) CONTAINS $ddr
                  AND (coalesce(r.capacity_gb, 0) >= $target_gb OR toLower(r.name) CONTAINS $gb_tag)
                RETURN r.name AS name, r.price_vnd AS price_vnd
                ORDER BY r.price_vnd ASC
                LIMIT 5
                """,
                {
                    "max_p": query_max_p,
                    "ddr": ddr_target,
                    "target_gb": int(ram_target),
                    "gb_tag": f"{ram_target}g",
                },
            ) or []
            if rows:
                target_ram = rows[0]
                ok, swaps, shortage = _reallocate_budget_for_upgrade(
                    build=build,
                    target_cat="RAM",
                    new_name=target_ram["name"],
                    new_price=int(target_ram["price_vnd"]),
                    budget_vnd=budget_vnd,
                    fixed=fixed,
                    get_price_fn=get_price_fn,
                    get_component_fn=get_component_fn,
                    neo4j_query_fn=neo4j_query_fn,
                    min_storage_gb=int(explicit.get("min_storage_gb") or 0),
                )
                if ok:
                    applied.append(f"RAM {cur_ram_gb}GB -> {ram_target}GB ({target_ram['name']})")
                    fixed.add("ram")
                    if report_out is not None:
                        report_out["locked_cats"].add("RAM")
                        if swaps:
                            report_out["tradeoffs"].append(
                                f"Đã nâng RAM lên {ram_target}GB ({target_ram['name']}) và tối ưu lại: " + "; ".join(swaps)
                            )
                        else:
                            report_out["tradeoffs"].append(f"Đã nâng RAM lên {ram_target}GB ({target_ram['name']}) trong ngân sách.")
                elif explicit_ram_gb >= 32 and report_out is not None:
                    report_out["unmet_constraints"].append(
                        f"Không thể nâng RAM lên {ram_target}GB ({target_ram['name']}) trong trần {budget_vnd:,} VND ngay cả sau khi tối ưu các linh kiện phụ trợ (còn thiếu tối thiểu {shortage:,} VND)."
                    )
            elif explicit_ram_gb >= 32 and report_out is not None:
                report_out["unmet_constraints"].append(
                    f"Kho hiện không có kit RAM {ram_target}GB chuẩn {ddr_target.upper()} còn hàng phù hợp."
                )

    # E. Nâng Storage lên 1TB/2TB nếu khách yêu cầu trực tiếp
    explicit_sto_gb = int(explicit.get("min_storage_gb") or 0)
    sto_name = build.get("Storage") or ""
    if sto_name and explicit_sto_gb >= 500 and "storage" not in fixed:
        sto_node = get_component_fn(sto_name)
        cur_sto_gb = _extract_storage_gb(sto_name, sto_node)
        if cur_sto_gb < explicit_sto_gb:
            tb_tag = f"{explicit_sto_gb // 1000}tb" if explicit_sto_gb >= 1000 else f"{explicit_sto_gb}g"
            rows = neo4j_query_fn(
                """
                MATCH (s:Storage)
                WHERE s.price_vnd IS NOT NULL AND s.price_vnd <= $max_p
                  AND (s.stock IS NULL OR s.stock > 0)
                  AND (coalesce(s.capacity_gb, 0) >= $target_gb OR toLower(s.name) CONTAINS $tag)
                RETURN s.name AS name, s.price_vnd AS price_vnd
                ORDER BY s.price_vnd ASC
                LIMIT 5
                """,
                {"max_p": int(budget_vnd), "target_gb": int(explicit_sto_gb), "tag": tb_tag},
            ) or []
            if rows:
                target_sto = rows[0]
                ok, swaps, shortage = _reallocate_budget_for_upgrade(
                    build=build,
                    target_cat="Storage",
                    new_name=target_sto["name"],
                    new_price=int(target_sto["price_vnd"]),
                    budget_vnd=budget_vnd,
                    fixed=fixed,
                    get_price_fn=get_price_fn,
                    get_component_fn=get_component_fn,
                    neo4j_query_fn=neo4j_query_fn,
                    min_storage_gb=explicit_sto_gb,
                )
                if ok:
                    applied.append(f"Storage -> {target_sto['name']}")
                    fixed.add("storage")
                    if report_out is not None:
                        report_out["locked_cats"].add("Storage")
                        if swaps:
                            report_out["tradeoffs"].append(
                                f"Đã nâng ổ cứng lên {target_sto['name']} và tối ưu lại: " + "; ".join(swaps)
                            )
                elif report_out is not None:
                    report_out["unmet_constraints"].append(
                        f"Không thể nâng ổ cứng lên {target_sto['name']} trong trần {budget_vnd:,} VND (còn thiếu tối thiểu {shortage:,} VND)."
                    )

    return applied
