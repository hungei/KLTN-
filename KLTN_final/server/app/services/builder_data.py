"""
builder_data.py — Service layer for 3D PC Builder

Loads normalized spec data from Data/spec_data/normalized_output/
and merges price information from Data/specifications_by_category/.
Provides enhanced compatibility checking for the 3D builder.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from app.core.paths import get_repo_root
from app.services.data_store import Product, store


# ── Paths ───────────────────────────────────────────────────────────────────
_ROOT = get_repo_root()
_NORM_DIR = _ROOT / "Data" / "spec_data" / "normalized_output"
_SPEC_DIR = _ROOT / "Data" / "specifications_by_category"
_CATALOG_3D_PATH = Path(__file__).resolve().parents[3] / "database" / "products_3d_catalog.json"


def _ensure_3d_catalog_in_store() -> dict[str, list[dict]]:
    """
    Đọc file dữ liệu riêng `database/products_3d_catalog.json` chứa danh sách chuẩn 47 sản phẩm
    gắn 1-1 với 47 tệp mô hình 3D (.glb) đã tải về và đồng bộ vào `store.products` để khách hàng
    có thể tự do chọn xem 3D, lắp ráp, đổi linh kiện và đặt mua.
    """
    if not _CATALOG_3D_PATH.exists():
        return {}
    try:
        payload = json.loads(_CATALOG_3D_PATH.read_text(encoding="utf-8"))
        by_cat = payload.get("productsByCategory") or {}
        for comp_type, items in by_cat.items():
            for item in items:
                pid = int(item["id"])
                if pid not in store.products:
                    store.products[pid] = Product(
                        id=pid,
                        name=item["name"],
                        sku=item["sku"],
                        price=float(item["price"]),
                        category="linhkien",
                        stock=int(item.get("stock", 20)),
                        description=f"Linh kiện gắn mô hình 3D thực tế ({item.get('model3d', {}).get('glbUrl', '')})",
                        product_type="component",
                        component_type="cooler" if comp_type == "cpu_cooler" else comp_type,
                        technical_attributes={
                            "brand": item.get("brand", "LaptopAI"),
                            **(item.get("specs") or {}),
                            "model3d": item.get("model3d"),
                        },
                        estimated_wattage=int(item.get("estimatedWattage", 0)),
                        image_urls=item.get("imageUrls") or ["/images/pc/1_pc_gaming.jpg"],
                    )
                else:
                    # Đồng bộ giá và tồn kho trực tiếp từ store.products nếu Admin vừa chỉnh sửa
                    live_p = store.products[pid]
                    item["price"] = live_p.price
                    item["stock"] = live_p.stock
                    item["name"] = live_p.name
        return by_cat
    except Exception:
        return {}

# Category → (normalized filename, specs filename, component_type key)
_CATEGORY_MAP = {
    "cpu":        ("normalized_cpu.json",        "cpu_specs.json",        "cpu"),
    "mainboard":  ("normalized_mainboard.json",  "mainboard_specs.json",  "motherboard"),
    "ram":        ("normalized_ram.json",        "ram_specs.json",        "ram"),
    "gpu":        ("normalized_gpu.json",        "gpu_specs.json",        "gpu"),
    "storage":    ("normalized_storage.json",    "storage_specs.json",    "storage"),
    "case":       ("normalized_case.json",       "case_specs.json",       "case"),
    "psu":        ("normalized_psu.json",        "psu_specs.json",        "psu"),
    "cpu_cooler": ("normalized_cpu_cooler.json", "cooler_specs.json",     "cpu_cooler"),
}


def _load_json(path: Path) -> list[dict]:
    """Load a JSON file and return list of dicts."""
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def _extract_price(raw: str | float | int | None) -> float:
    """Extract numeric price from various formats."""
    if raw is None:
        return 0.0
    if isinstance(raw, (int, float)):
        return float(raw)
    matches = re.findall(r"\d[\d,.]*", str(raw))
    for m in matches:
        normalized = m.replace(".", "").replace(",", "")
        if normalized.isdigit():
            val = float(normalized)
            if val >= 10000:
                return val
    return 0.0


def _build_price_map(spec_items: list[dict]) -> dict[str, dict]:
    """Build a SKU → {price, original_price, discount, url} lookup."""
    result = {}
    for item in spec_items:
        sku = str(item.get("sku", "")).strip()
        if sku:
            result[sku] = {
                "price": _extract_price(item.get("price")),
                "original_price": _extract_price(item.get("original_price")),
                "discount": item.get("discount"),
                "url": item.get("url"),
            }
    return result


def load_all_builder_specs() -> dict[str, list[dict]]:
    """
    Ưu tiên trả về danh sách sản phẩm chuẩn đã được gắn 1-1 với mô hình 3D (.glb)
    từ file dữ liệu riêng `database/products_3d_catalog.json` để người dùng có thể
    chọn xem, xoay 360° và thay đổi/lắp ráp tùy ý từng mô hình 3D trong Build PC 3D.
    """
    curated_3d = _ensure_3d_catalog_in_store()
    if curated_3d and sum(len(v) for v in curated_3d.values()) > 0:
        return curated_3d

    result: dict[str, list[dict]] = {}

    for cat_key, (norm_file, spec_file, comp_type) in _CATEGORY_MAP.items():
        norm_items = _load_json(_NORM_DIR / norm_file)
        spec_items = _load_json(_SPEC_DIR / spec_file)
        price_map = _build_price_map(spec_items)

        sku_lookup = {str(p.sku).strip(): p for p in store.products.values() if p.sku}
        seen_product_ids: set[int] = set()

        enriched = []
        for item in norm_items:
            sku = str(item.get("sku", "")).strip()
            price_info = price_map.get(sku, {})
            real_prod = sku_lookup.get(sku)
            if real_prod:
                seen_product_ids.add(real_prod.id)

            # Ưu tiên lấy giá, tên, tồn kho trực tiếp từ store.products (để khi Admin sửa giá/tên sẽ cập nhật ngay trong PC Builder 3D)
            live_price = (real_prod.price if real_prod and real_prod.price > 0 else 0) or price_info.get("price", 0)
            live_name = (real_prod.name if real_prod and real_prod.name else "") or item.get("ten_san_pham", "")

            product = {
                "id": real_prod.id if real_prod else f"{comp_type}_{item.get('id', 0)}",
                "sku": sku,
                "name": live_name,
                "brand": (real_prod.technical_attributes.get("brand") if real_prod else None) or item.get("brand", ""),
                "model": item.get("model", ""),
                "componentType": comp_type,
                "price": live_price,
                "stock": real_prod.stock if real_prod else 10,
                "originalPrice": price_info.get("original_price", 0),
                "discount": price_info.get("discount"),
                "url": price_info.get("url"),
                "imageUrls": (real_prod.image_urls if real_prod and hasattr(real_prod, "image_urls") and real_prod.image_urls else []),
                "specs": _extract_specs(comp_type, item),
            }
            enriched.append(product)

        # Bổ sung các linh kiện do Admin mới thêm trực tiếp trong Quản lý sản phẩm vào đầu danh sách PC Builder 3D
        alias_types = {comp_type}
        if comp_type == "cpu_cooler":
            alias_types.add("cooler")
        elif comp_type == "motherboard":
            alias_types.add("mainboard")

        custom_admin_parts = [
            p for p in sorted(store.products.values(), key=lambda x: x.id, reverse=True)
            if p.id not in seen_product_ids
            and ((p.component_type or "").lower() in alias_types or (p.category or "").lower() in alias_types)
        ]
        for cp in custom_admin_parts:
            enriched.insert(
                0,
                {
                    "id": cp.id,
                    "sku": cp.sku,
                    "name": cp.name,
                    "brand": (cp.technical_attributes or {}).get("brand", "LaptopAI"),
                    "model": cp.sku,
                    "componentType": comp_type,
                    "price": cp.price,
                    "stock": cp.stock,
                    "originalPrice": round(cp.price * 1.1),
                    "discount": 10,
                    "url": "",
                    "imageUrls": cp.image_urls or [],
                    "specs": cp.technical_attributes or {},
                },
            )

        result[comp_type] = enriched

    return result


def _extract_specs(comp_type: str, item: dict) -> dict[str, Any]:
    """Extract the relevant spec fields per component type."""
    if comp_type == "cpu":
        return {
            "socket": item.get("socket"),
            "series": item.get("series"),
            "cores": item.get("so_nhan"),
            "threads": item.get("so_luong"),
            "baseClock": item.get("xung_nhip_co_ban_mhz"),
            "boostClock": item.get("xung_nhip_boost_mhz"),
            "tdp": item.get("tdp_w"),
            "integratedGraphics": item.get("do_hoa_tich_hop"),
            "pcieVersion": item.get("phien_ban_pcie"),
            "ramSupport": item.get("loai_ram_ho_tro"),
            "coolerIncluded": item.get("tan_nhiet_kem_theo"),
        }
    elif comp_type == "motherboard":
        return {
            "socket": item.get("socket"),
            "chipset": item.get("chipset"),
            "formFactor": item.get("form_factor"),
            "ramType": item.get("loai_ram_ho_tro"),
            "ramSlots": item.get("so_khe_ram"),
            "maxRamGb": item.get("dung_luong_ram_toi_da_gb"),
            "m2Slots": item.get("so_khe_m2"),
            "pcieVersion": item.get("phien_ban_pcie"),
        }
    elif comp_type == "ram":
        return {
            "ramType": item.get("loai_ram"),
            "capacityGb": item.get("dung_luong_gb"),
            "busMhz": item.get("bus_ram_mhz"),
            "formFactor": item.get("form_factor"),
            "casLatency": item.get("do_trac_cas_latency"),
            "voltage": item.get("dien_ap_v"),
            "ledRgb": item.get("led_rgb"),
            "color": item.get("mau_sac"),
        }
    elif comp_type == "gpu":
        return {
            "gpuBrand": item.get("hang_gpu"),
            "gpuSeries": item.get("dong_gpu"),
            "vramGb": item.get("dung_luong_vram_gb"),
            "vramType": item.get("loai_vram"),
            "busBit": item.get("bang_thong_bus_bit"),
            "pcieVersion": item.get("phien_ban_pcie"),
            "tdp": item.get("cong_suat_tieu_thu_w"),
            "recommendedPsu": item.get("cong_suat_nguon_khuyen_nghi_w"),
        }
    elif comp_type == "storage":
        return {
            "storageType": item.get("loai_o_cung"),
            "capacityGb": item.get("dung_luong_gb"),
            "interface": item.get("chuan_giao_tiep"),
            "formFactor": item.get("form_factor"),
            "readSpeed": item.get("toc_do_doc_mbps"),
            "writeSpeed": item.get("toc_do_ghi_mbps"),
            "nandFlash": item.get("nand_flash"),
        }
    elif comp_type == "case":
        return {
            "caseType": item.get("loai_case"),
            "supportedMainboards": item.get("ho_tro_mainboard"),
            "maxCoolerHeightMm": item.get("chieu_cao_tan_cpu_toi_da_mm"),
            "includedFans": item.get("quat_kem_theo"),
            "sidePanel": item.get("mat_hong"),
            "color": item.get("mau_sac"),
        }
    elif comp_type == "psu":
        return {
            "wattage": item.get("cong_suat_w"),
            "efficiency": item.get("hieu_suat_psu"),
            "modularity": item.get("modularity_psu"),
            "formFactor": item.get("form_factor"),
        }
    elif comp_type == "cpu_cooler":
        return {
            "coolerType": item.get("loai_tan_nhiet"),
            "supportedSockets": item.get("socket_ho_tro"),
            "radiatorMm": item.get("kich_thuoc_radiator_mm"),
            "fanSizeMm": item.get("kich_thuoc_quat_mm"),
            "ledRgb": item.get("led_rgb"),
            "hasLcd": item.get("co_man_hinh_lcd"),
        }
    return {}


def _safe_int(val: Any) -> int:
    """Parse numbers such as 65, '65W', '125 W', 65.0 safely; returns 0 on failure."""
    if isinstance(val, (int, float)):
        return int(val)
    digits = re.sub(r"[^\d]", "", str(val or ""))
    return int(digits) if digits else 0


def _get_spec(item: dict | None, key: str) -> Any:
    """Safely extract spec whether nested in 'specs' dict or directly on item."""
    if not item or not isinstance(item, dict):
        return None
    specs = item.get("specs")
    if isinstance(specs, dict):
        return specs.get(key)
    return item.get(key)


def _extract_tokens(val: Any) -> set[str]:
    """Extract normalized alphanumeric tokens from spec string or list."""
    if not val:
        return set()
    if isinstance(val, (list, tuple, set)):
        raw_list = val
    else:
        raw_list = re.split(r"[/,|+;\s]+", str(val))
    tokens = set()
    for item in raw_list:
        clean = re.sub(r"[\s\-_]", "", str(item)).upper()
        if clean:
            tokens.add(clean)
    return tokens


def _is_compatible_socket(s1: Any, s2: Any) -> bool:
    t1 = _extract_tokens(s1)
    t2 = _extract_tokens(s2)
    if not t1 or not t2:
        return True
    if t1 & t2:
        return True
    for a in t1:
        for b in t2:
            if a in b or b in a:
                return True
    return False


def _extract_ddr_types(val: Any) -> set[str]:
    """Extract DDR types like DDR3, DDR4, DDR5, LPDDR5, etc."""
    if not val:
        return set()
    found = set(re.findall(r"L?P?DDR\d+", str(val).upper()))
    if not found:
        return _extract_tokens(val)
    return found


def _is_compatible_ram(r1: Any, r2: Any) -> bool:
    t1 = _extract_ddr_types(r1)
    t2 = _extract_ddr_types(r2)
    if not t1 or not t2:
        return True
    return bool(t1 & t2)


def check_builder_compatibility(selections: dict[str, dict]) -> dict[str, Any]:
    """
    Enhanced compatibility check using normalized spec data.

    selections: dict keyed by component_type, value is the product dict
    (with 'specs' sub-dict).
    """
    errors: list[str] = []
    warnings: list[str] = []

    cpu = selections.get("cpu")
    mb = selections.get("motherboard")
    ram = selections.get("ram")
    gpu = selections.get("gpu")
    case = selections.get("case")
    psu = selections.get("psu")
    cooler = selections.get("cpu_cooler")
    storage = selections.get("storage")

    # ── CPU ↔ Mainboard Socket ──────────────────────────────────────────────
    if cpu and mb:
        cpu_socket = _get_spec(cpu, "socket")
        mb_socket = _get_spec(mb, "socket")
        if cpu_socket and mb_socket:
            if not _is_compatible_socket(cpu_socket, mb_socket):
                errors.append(
                    f"Socket CPU ({cpu_socket}) không khớp với socket Mainboard ({mb_socket})."
                )

    # ── RAM ↔ Mainboard DDR Type ────────────────────────────────────────────
    if ram and mb:
        ram_type = _get_spec(ram, "ramType") or _get_spec(ram, "memory_type")
        mb_ram_type = _get_spec(mb, "ramType") or _get_spec(mb, "memory_types")
        if ram_type and mb_ram_type:
            if not _is_compatible_ram(ram_type, mb_ram_type):
                errors.append(
                    f"RAM {ram_type} không tương thích với Mainboard hỗ trợ {mb_ram_type}."
                )

    # ── CPU RAM support ↔ RAM type ──────────────────────────────────────────
    if cpu and ram:
        cpu_ram = _get_spec(cpu, "ramSupport")
        ram_type = _get_spec(ram, "ramType") or _get_spec(ram, "memory_type")
        if cpu_ram and ram_type:
            if not _is_compatible_ram(cpu_ram, ram_type):
                warnings.append(
                    f"CPU hỗ trợ {cpu_ram}, nhưng RAM đang chọn là {ram_type}."
                )

    # ── Mainboard form factor ↔ Case ────────────────────────────────────────
    if mb and case:
        mb_ff = _get_spec(mb, "formFactor") or _get_spec(mb, "form_factor")
        case_supported = _get_spec(case, "supportedMainboards") or _get_spec(case, "supported_form_factors") or ""
        if mb_ff and case_supported:
            mb_tokens = _extract_tokens(mb_ff)
            case_tokens = _extract_tokens(case_supported)
            matched = False
            for m in mb_tokens:
                for c in case_tokens:
                    if m in c or c in m:
                        matched = True
                        break
                if matched:
                    break
            if not matched:
                errors.append(
                    f"Mainboard {mb_ff} không vừa với Case chỉ hỗ trợ {case_supported}."
                )

    # ── Cooler socket compatibility ─────────────────────────────────────────
    if cooler and cpu:
        cpu_socket = _get_spec(cpu, "socket")
        cooler_sockets = _get_spec(cooler, "supportedSockets") or _get_spec(cooler, "supported_sockets") or ""
        if cpu_socket and cooler_sockets:
            if not _is_compatible_socket(cpu_socket, cooler_sockets):
                errors.append(
                    f"Tản nhiệt không hỗ trợ socket {cpu_socket} của CPU."
                )

    # ── Cooler height ↔ Case max height ─────────────────────────────────────
    if cooler and case:
        cooler_type = _get_spec(cooler, "coolerType") or ""
        if "AIR" in str(cooler_type).upper():
            max_height = _get_spec(case, "maxCoolerHeightMm")
            if max_height and isinstance(max_height, (int, float)):
                warnings.append(
                    f"Case cho phép chiều cao tản nhiệt tối đa {max_height}mm. "
                    f"Hãy kiểm tra chiều cao tản khí của bạn."
                )

    # ── PSU Wattage ─────────────────────────────────────────────────────────
    total_tdp = 0
    if cpu:
        total_tdp += _safe_int(_get_spec(cpu, "tdp"))
    if gpu:
        total_tdp += _safe_int(_get_spec(gpu, "tdp"))
    # Add base system load (MB + RAM + Storage + fans)
    total_tdp += 80

    if psu:
        psu_w = _safe_int(_get_spec(psu, "wattage"))
        if psu_w > 0:
            if total_tdp > psu_w:
                errors.append(
                    f"Tổng công suất ước tính {total_tdp}W vượt quá PSU {psu_w}W!"
                )
            elif total_tdp > psu_w * 0.8:
                warnings.append(
                    f"Tải {total_tdp}W đang trên 80% công suất PSU {psu_w}W. "
                    f"Nên cân nhắc PSU lớn hơn."
                )
    else:
        if gpu:
            rec_psu = _safe_int(_get_spec(gpu, "recommendedPsu"))
            if rec_psu:
                warnings.append(
                    f"GPU khuyến nghị PSU tối thiểu {rec_psu}W. Chưa chọn PSU."
                )

    # ── Storage interface check ─────────────────────────────────────────────
    if storage and mb:
        iface = _get_spec(storage, "interface") or ""
        m2_slots = _get_spec(mb, "m2Slots")
        if "NVMe" in str(iface) or "M.2" in str(iface):
            if isinstance(m2_slots, int) and m2_slots == 0:
                warnings.append(
                    f"Ổ cứng M.2 NVMe được chọn nhưng Mainboard không có khe M.2."
                )

    # ── Total price ─────────────────────────────────────────────────────────
    total_price = sum(
        (s.get("price") or 0) for s in selections.values() if isinstance(s, dict)
    )

    return {
        "compatible": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "totalPrice": total_price,
        "estimatedTdp": total_tdp,
    }
