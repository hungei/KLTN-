"""
Single Source of Truth cho toàn bộ ràng buộc Build PC (BuildConstraints & ConstraintEnforcer).

Thay vì để Proposer, Critic, Refiner và Repair tự parse lại user_query bằng regex rời rạc
và ghi đè lẫn nhau, mọi ràng buộc của người dùng được gom vào 1 đối tượng `BuildConstraints`
duy nhất và mọi bước chọn/sửa linh kiện đều kiểm duyệt qua cùng 1 bộ hàm trung tâm.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Set

HIGH_TDP_CPU_MARKERS = (
    "12600k", "13600k", "14600k", "13600", "14600",
    "12700k", "13700k", "14700k", "13700", "14700",
    "12900k", "13900k", "14900k", "13900", "14900",
    "5800x", "5900x", "5950x", "7700x", "7800x3d", "7900x", "7950x", "9800x3d", "9900x", "9950x",
)
ENTRY_MAINBOARD_MARKERS = ("h610", "a520", "a320", "h510")


def strip_replaced_clauses(text: str) -> str:
    """
    Loại bỏ vế linh kiện CŨ bị thay thế/bỏ trước khi trích xuất linh kiện cố định hoặc hãng ưu tiên.
    VD: 'thay VGA ASRock AMD Radeon RX 7800 XT thành VGA NVIDIA' -> 'thay thành VGA NVIDIA'
    """
    if not text:
        return ""
    cleaned = re.sub(
        r"\b(?:thay(?:\s+thế)?|đổi|bỏ|chuyển(?:\s+từ)?)\s+[^,\.\n]{2,110}?\s+(?=thành\b|sang\b|bằng\b|qua\b|lên\b|xuống\b)",
        "thay ",
        text,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(
        r"\b(?:thay\s+vì|không\s+(?:dùng|lấy|mua|chọn)|loại\s+bỏ|tránh)\s+[^,\.\n]{2,90}",
        " ",
        cleaned,
        flags=re.IGNORECASE,
    )
    return cleaned


def is_high_tdp_cpu(cpu_name: str, tdp_w: int = 0) -> bool:
    """Nhận diện CPU dòng K / TDP cao không được phép cắm trên bo mạch chủ cỏ H610/A520."""
    if tdp_w and tdp_w >= 105:
        return True
    cl = (cpu_name or "").lower()
    return any(m in cl for m in HIGH_TDP_CPU_MARKERS)


def is_entry_mainboard(mb_name: str) -> bool:
    """Nhận diện bo mạch chủ phổ thông không có giáp tản VRM (H610/A520)."""
    ml = (mb_name or "").lower()
    return any(m in ml for m in ENTRY_MAINBOARD_MARKERS)


def matches_brand_preference(category: str, item_name: str, brand_pref: Optional[str]) -> bool:
    """
    Kiểm tra chính xác tên linh kiện có thỏa mãn hãng ưu tiên hay không.
    Giải quyết triệt để lỗi tên card NVIDIA trong Neo4j chỉ ghi 'GeForce RTX ...' (không có chữ 'nvidia').
    """
    if not brand_pref:
        return True
    nl = (item_name or "").lower()
    bp = brand_pref.strip().lower()
    cat = (category or "").strip()

    if cat == "GPU":
        if bp == "nvidia":
            return any(k in nl for k in ("rtx", "gtx", "geforce", "nvidia")) and not any(
                k in nl for k in ("radeon", "rx ", "amd", "arc")
            )
        if bp == "amd":
            return any(k in nl for k in ("radeon", "rx ", "amd")) and not any(
                k in nl for k in ("rtx", "gtx", "geforce", "nvidia")
            )
    elif cat == "CPU":
        if bp == "intel":
            return any(k in nl for k in ("intel", "core i", "core ultra", "i3-", "i5-", "i7-", "i9-"))
        if bp == "amd":
            return any(k in nl for k in ("amd", "ryzen"))
    return bp in nl


@dataclass
class BuildConstraints:
    """Single Source of Truth cho mọi ràng buộc của 1 phiên Build / Modify PC."""
    fixed_components: Dict[str, str] = field(default_factory=dict)
    brand_preferences: Dict[str, str] = field(default_factory=dict)
    owned_categories: Set[str] = field(default_factory=set)
    budget_ceiling: int = 0
    total_budget_with_monitor: Optional[int] = None
    selected_monitor: Optional[Dict[str, Any]] = None
    workload_type: str = "gaming_1080p"
    is_modifying_previous_build: bool = False
    target_modify_categories: Set[str] = field(default_factory=set)

    @property
    def locked_categories(self) -> Set[str]:
        return set(self.fixed_components.keys()) | set(self.owned_categories)

    @property
    def require_nvidia_gpu(self) -> bool:
        return self.brand_preferences.get("GPU") == "nvidia" or self.workload_type in ("ai_ml",)

    @property
    def require_amd_gpu(self) -> bool:
        return self.brand_preferences.get("GPU") == "amd"

    def is_candidate_allowed(
        self,
        category: str,
        candidate_name: str,
        current_build: Optional[Dict[str, str]] = None,
        candidate_tdp_w: int = 0,
    ) -> bool:
        """
        Hàm kiểm duyệt trung tâm: mọi bước chọn/nâng/hạ linh kiện đều đi qua đây.
        Trả về False nếu ứng viên vi phạm khóa linh kiện, khóa hãng hoặc tương thích VRM.
        """
        if not candidate_name:
            return False

        # 1. Không ghi đè danh mục khách đã khóa cứng (trừ khi đúng tên đã khóa)
        if category in self.fixed_components:
            if candidate_name.strip().lower() != self.fixed_components[category].strip().lower():
                return False

        # 2. Tuân thủ nghiêm ngặt hãng ưu tiên (VD: GPU NVIDIA / AMD, CPU Intel / AMD)
        brand_pref = self.brand_preferences.get(category)
        if brand_pref and not matches_brand_preference(category, candidate_name, brand_pref):
            return False
        if category == "GPU":
            if self.require_nvidia_gpu and not matches_brand_preference("GPU", candidate_name, "nvidia"):
                return False
            if self.require_amd_gpu and not matches_brand_preference("GPU", candidate_name, "amd"):
                return False

        # 3. Chặn ghép CPU dòng K / TDP cao lên Mainboard cỏ H610 / A520
        if current_build:
            if category == "CPU" and is_high_tdp_cpu(candidate_name, candidate_tdp_w):
                if is_entry_mainboard(current_build.get("Mainboard", "")):
                    return False
            elif category == "Mainboard" and is_entry_mainboard(candidate_name):
                if is_high_tdp_cpu(current_build.get("CPU", "")):
                    return False

        return True

    def enforce_hard_locks(self, build: Dict[str, Any]) -> Dict[str, Any]:
        """Khóa cứng tuyệt đối các linh kiện người dùng đã chỉ định sau mọi bước tối ưu/repair."""
        for cat, fname in self.fixed_components.items():
            if fname and cat not in self.owned_categories:
                build[cat] = fname
        return build

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fixed_components": dict(self.fixed_components),
            "brand_preferences": dict(self.brand_preferences),
            "owned_categories": sorted(self.owned_categories),
            "budget_ceiling": self.budget_ceiling,
            "total_budget_with_monitor": self.total_budget_with_monitor,
            "selected_monitor": dict(self.selected_monitor) if self.selected_monitor else None,
            "workload_type": self.workload_type,
            "is_modifying_previous_build": self.is_modifying_previous_build,
            "target_modify_categories": sorted(self.target_modify_categories),
        }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "BuildConstraints":
        d = data or {}
        return cls(
            fixed_components=dict(d.get("fixed_components") or {}),
            brand_preferences=dict(d.get("brand_preferences") or {}),
            owned_categories=set(d.get("owned_categories") or []),
            budget_ceiling=int(d.get("budget_ceiling") or 0),
            total_budget_with_monitor=d.get("total_budget_with_monitor"),
            selected_monitor=d.get("selected_monitor"),
            workload_type=str(d.get("workload_type") or "gaming_1080p"),
            is_modifying_previous_build=bool(d.get("is_modifying_previous_build", False)),
            target_modify_categories=set(d.get("target_modify_categories") or []),
        )


def detect_modify_target_categories(query: str) -> Set[str]:
    """Xác định danh mục cụ thể khách muốn thay/đổi trong yêu cầu sửa cấu hình cũ."""
    ql = (query or "").lower()
    targets: Set[str] = set()
    if any(k in ql for k in ("vga", "gpu", "card", "rtx", "gtx", "rx ", "radeon", "nvidia", "geforce")):
        targets.add("GPU")
    if any(k in ql for k in ("cpu", "chip", "vi xử lý", "intel", "ryzen", "core i", "i3", "i5", "i7", "i9")):
        targets.add("CPU")
    if any(k in ql for k in ("mainboard", "main ", "bo mạch", "b760", "b650", "z790", "h610")):
        targets.add("Mainboard")
    if any(k in ql for k in ("ram", "ddr4", "ddr5", "32gb", "64gb")):
        targets.add("RAM")
    if any(k in ql for k in ("ssd", "ổ cứng", "nvme", "hdd", "storage")):
        targets.add("Storage")
    if any(k in ql for k in ("nguồn", "psu", "watt", "650w", "750w", "850w")):
        targets.add("PSU")
    if any(k in ql for k in ("case", "vỏ máy", "thùng máy")):
        targets.add("Case")
    if any(k in ql for k in ("tản", "cooler", "aio")):
        targets.add("Cooler")
    return targets
