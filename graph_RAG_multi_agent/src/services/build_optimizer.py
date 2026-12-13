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
) -> List[str]:
    """
    Bộ tự tái cân bằng theo Vector nhu cầu 4 chiều D (tôn trọng 100% fixed_cats và trần budget_vnd).
    """
    fixed = {c.lower() for c in (fixed_cats or set())}
    vec = infer_demand_vector(workload_type, user_query, workload_profile)
    applied: List[str] = []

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

    # D. Nâng RAM lên 32GB Dual-Channel khi vector d_ram & ngân sách yêu cầu
    ram_name = build.get("RAM") or ""
    ram_target = 32 if ((budget_vnd >= 28_000_000 and vec.d_ram >= 0.65) or (budget_vnd >= 20_000_000 and vec.d_ram >= 0.85)) else 16
    if ram_name and ram_target >= 32 and "ram" not in fixed:
        ram_node = get_component_fn(ram_name)
        cur_ram_gb = _extract_ram_gb(ram_name, ram_node)
        if 0 < cur_ram_gb < 32:
            cur_ram_p = get_price_fn(ram_name)
            max_ram_budget = max(cur_ram_p, budget_vnd - _total() + cur_ram_p)
            mb_low = (build.get("Mainboard") or "").lower()
            ddr_target = "ddr5" if ("ddr5" in mb_low or "d5" in mb_low or "ddr5" in ram_name.lower()) else "ddr4"
            rows = neo4j_query_fn(
                """
                MATCH (r:RAM)
                WHERE r.price_vnd IS NOT NULL AND r.price_vnd <= $max_p
                  AND (r.stock IS NULL OR r.stock > 0)
                  AND toLower(r.name) CONTAINS $ddr
                  AND (coalesce(r.capacity_gb, 0) >= 32 OR toLower(r.name) CONTAINS '32g' OR toLower(r.name) CONTAINS '2x16')
                RETURN r.name AS name, r.price_vnd AS price_vnd
                ORDER BY r.price_vnd ASC
                LIMIT 5
                """,
                {"max_p": int(max_ram_budget), "ddr": ddr_target},
            ) or []
            if rows:
                build["RAM"] = rows[0]["name"]
                applied.append(f"RAM {cur_ram_gb}GB -> 32GB ({rows[0]['name']})")

    return applied
