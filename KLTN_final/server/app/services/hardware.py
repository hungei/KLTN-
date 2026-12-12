from __future__ import annotations

import re
from typing import Any

from app.services.data_store import Product, store
from app.services.builder_data import _is_compatible_socket, _is_compatible_ram


def _to_int(value: Any) -> int:
    """Parse numbers such as 650, '650', '650W', '1,000 W' safely; returns 0 on failure."""
    if isinstance(value, (int, float)):
        return int(value)
    digits = re.sub(r"[^\d]", "", str(value or ""))
    return int(digits) if digits else 0


def serialize_product(product: Product) -> dict[str, Any]:
    # Exclude internal / sensitive attributes (prevent leaking vendor or referenceUrl)
    clean_specs = {}
    hidden_keys = {"referenceurl", "vendor", "sourceprice", "source_url", "source", "url"}
    for k, v in (product.technical_attributes or {}).items():
        if k.lower() in hidden_keys:
            continue
        if isinstance(v, str) and ("phongvu.vn" in v.lower() or v.startswith("http://") or v.startswith("https://")):
            continue
        clean_specs[k] = v

    brand = product.technical_attributes.get("brand") or ""

    # Tính trung bình sao & tổng số lượt đánh giá THẬT từ store.reviews để thẻ sản phẩm khớp 100% với trang chi tiết
    pid_str = str(product.id)
    rev_ratings = [
        float(getattr(r, "rating", 0) or 0)
        for r in store.reviews.values()
        if str(getattr(r, "product_id", "")) == pid_str and float(getattr(r, "rating", 0) or 0) > 0
    ]
    review_count = len(rev_ratings)
    avg_rating = round(sum(rev_ratings) / review_count, 1) if review_count > 0 else 0.0

    clean_description = str(product.description or "")
    if "/models/" in clean_description or ".glb" in clean_description.lower():
        clean_description = re.sub(
            r"Linh kiện gắn mô hình 3D thực tế\s*\([^)]*\.glb\)",
            "Linh kiện chính hãng, hỗ trợ mô phỏng 3D trực quan trong PC Builder.",
            clean_description,
            flags=re.IGNORECASE,
        )
        clean_description = re.sub(r"\s*\(/models/[^)]+\.glb\)", "", clean_description, flags=re.IGNORECASE).strip()

    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "price": int(round(float(product.price or 0))),
        "category": product.category,
        "brand": brand,
        "stock": product.stock,
        "rating": avg_rating,
        "avgRating": avg_rating,
        "reviewCount": review_count,
        "description": clean_description,
        "productType": product.product_type,
        "componentType": product.component_type,
        "technicalAttributes": clean_specs,
        "estimatedWattage": product.estimated_wattage,
        "imageUrls": product.image_urls or ["/images/laptop/1_laptop_gaming_acer_nitro_v_15_anv15_41_r2up_1.jpg"],
        "sourceUrl": "",
        "source": "AI Build",
    }


def list_categories() -> list[dict[str, str]]:
    return [
        {"key": "laptop", "name": "Laptop"},
        {"key": "pc", "name": "Máy tính PC"},
        {"key": "linhkien", "name": "Linh kiện máy tính"},
        {"key": "cpu", "name": "CPU - Vi xử lý"},
        {"key": "gpu", "name": "VGA - Card màn hình"},
        {"key": "motherboard", "name": "Bo mạch chủ"},
        {"key": "ram", "name": "RAM"},
        {"key": "storage", "name": "Ổ cứng SSD/HDD"},
        {"key": "psu", "name": "Nguồn (PSU)"},
        {"key": "case", "name": "Vỏ Case"},
        {"key": "cooler", "name": "Tản nhiệt"},
        {"key": "monitor", "name": "Màn hình"},
        {"key": "keyboard", "name": "Bàn phím"},
        {"key": "mouse", "name": "Chuột"},
        {"key": "audio", "name": "Tai nghe & Âm thanh"},
        {"key": "networking", "name": "Thiết bị mạng"},
        {"key": "software", "name": "Phần mềm"},
        {"key": "combo", "name": "Combo linh kiện PC"},
    ]


def list_technical_attributes() -> dict[str, list[Any]]:
    sockets: set[str] = set()
    memory_types: set[str] = set()
    form_factors: set[str] = set()
    component_types: set[str] = set()

    for product in store.products.values():
        if product.component_type:
            component_types.add(product.component_type)
        attributes = product.technical_attributes
        socket = attributes.get("socket")
        if isinstance(socket, str):
            sockets.add(socket)
        memory_type = attributes.get("memory_type")
        if isinstance(memory_type, str):
            memory_types.add(memory_type)
        form_factor = attributes.get("form_factor")
        if isinstance(form_factor, str):
            form_factors.add(form_factor)
        supported_form_factors = attributes.get("supported_form_factors")
        if isinstance(supported_form_factors, list):
            form_factors.update(str(item) for item in supported_form_factors)

    return {
        "sockets": sorted(sockets),
        "memoryTypes": sorted(memory_types),
        "formFactors": sorted(form_factors),
        "componentTypes": sorted(component_types),
    }


def build_compatibility_report(product_ids: list[int]) -> dict[str, Any]:
    selected_products = [store.get_product(product_id) for product_id in product_ids]
    selected_products = [product for product in selected_products if product]

    errors: list[str] = []
    warnings: list[str] = []

    cpu = next((product for product in selected_products if product.component_type == "cpu"), None)
    motherboard = next((product for product in selected_products if product.component_type == "motherboard"), None)
    ram = next((product for product in selected_products if product.component_type == "ram"), None)
    case = next((product for product in selected_products if product.component_type == "case"), None)
    psu = next((product for product in selected_products if product.component_type == "psu"), None)

    if cpu and motherboard:
        cpu_socket = cpu.technical_attributes.get("socket")
        motherboard_socket = motherboard.technical_attributes.get("socket")
        if cpu_socket and motherboard_socket and not _is_compatible_socket(cpu_socket, motherboard_socket):
            errors.append(f"Socket CPU {cpu_socket} không khớp với socket mainboard {motherboard_socket}.")

    if motherboard and case:
        motherboard_form_factor = motherboard.technical_attributes.get("form_factor") or motherboard.technical_attributes.get("formFactor")
        supported_form_factors = case.technical_attributes.get("supported_form_factors") or case.technical_attributes.get("supportedMainboards") or []
        if motherboard_form_factor and supported_form_factors:
            s_ff = str(supported_form_factors).upper()
            m_ff = str(motherboard_form_factor).upper()
            if m_ff not in s_ff:
                errors.append(f"Mainboard {motherboard_form_factor} không phù hợp với case hiện tại.")

    if ram and motherboard:
        memory_type = ram.technical_attributes.get("memory_type") or ram.technical_attributes.get("ramType")
        supported_memory_types = motherboard.technical_attributes.get("memory_types") or motherboard.technical_attributes.get("ramType") or []
        if memory_type and supported_memory_types and not _is_compatible_ram(memory_type, supported_memory_types):
            errors.append(f"RAM {memory_type} không được mainboard hỗ trợ.")

    total_load = sum(product.estimated_wattage for product in selected_products if product.component_type != "psu")
    if psu:
        psu_capacity = _to_int(psu.technical_attributes.get("wattage"))
        if psu_capacity > 0 and total_load > psu_capacity * 0.8:
            warnings.append(f"Tải ước tính {total_load}W đang vượt 80% công suất PSU {psu_capacity}W.")
    else:
        warnings.append("Chưa chọn PSU nên chưa thể đánh giá đầy đủ công suất cấp nguồn.")

    total_price = sum(product.price for product in selected_products)
    return {
        "compatible": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "total_price": total_price,
    }


def _choose_cheapest(products: list[Product]) -> Product | None:
    if not products:
        return None
    return sorted(products, key=lambda item: item.price)[0]


def _find_by_component(component_type: str) -> list[Product]:
    return [product for product in store.products.values() if product.component_type == component_type]


def recommend_build(question: str) -> dict[str, Any]:
    normalized = question.lower()
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*triệu", normalized)
    budget = 0
    if match:
        budget = int(float(match.group(1).replace(",", ".")) * 1_000_000)
    else:
        alt = re.search(r"\d{7,}", normalized)
        if alt:
            budget = int(alt.group(0))

    families = [
        {"name": "AM5 / DDR5", "socket": "AM5", "memory_type": "DDR5"},
        {"name": "AM4 / DDR4", "socket": "AM4", "memory_type": "DDR4"},
        {"name": "LGA1700 / DDR4", "socket": "LGA1700", "memory_type": "DDR4"},
    ]

    candidates: list[dict[str, Any]] = []
    for family in families:
        cpu = _choose_cheapest([product for product in _find_by_component("cpu") if product.technical_attributes.get("socket") == family["socket"]])
        motherboard = _choose_cheapest([
            product
            for product in _find_by_component("motherboard")
            if product.technical_attributes.get("socket") == family["socket"]
            and family["memory_type"] in product.technical_attributes.get("memory_types", [])
        ])
        ram = _choose_cheapest([product for product in _find_by_component("ram") if product.technical_attributes.get("memory_type") == family["memory_type"]])
        gpu = _choose_cheapest(_find_by_component("gpu"))
        # Ưu tiên ổ cứng gắn trong (SSD / NVMe / SATA), loại bỏ ổ cứng di động gắn ngoài
        internal_storages = [
            p for p in _find_by_component("storage")
            if not any(k in p.name.lower() for k in ["di động", "portable", "external", "box"])
        ]
        storage = _choose_cheapest(internal_storages) or _choose_cheapest(_find_by_component("storage"))
        # Ưu tiên vỏ thùng máy Case thực tế, loại bỏ quạt tản nhiệt / fan case rời
        real_cases = [
            p for p in _find_by_component("case")
            if not any(k in p.name.lower() for k in ["quạt", "fan", "led strip", "dây nối"])
        ]
        case = _choose_cheapest(real_cases) or _choose_cheapest(_find_by_component("case"))

        parts = [part for part in [cpu, motherboard, ram, gpu, storage, case] if part]
        if not parts:
            continue

        total_load = sum(part.estimated_wattage for part in parts)
        psu = _choose_cheapest([
            product
            for product in _find_by_component("psu")
            if _to_int(product.technical_attributes.get("wattage")) >= max(450, int(total_load * 1.25))
        ])
        if psu:
            parts.append(psu)

        report = build_compatibility_report([product.id for product in parts])
        if not report["compatible"]:
            continue
        if budget and report["total_price"] > budget:
            continue

        candidates.append(
            {
                "name": family["name"],
                "total_price": report["total_price"],
                "products": parts,
                "compatibility": report,
            }
        )

    if budget and budget > 0:
        # Chọn cấu hình tối ưu hiệu năng sát với trần ngân sách mà không vượt quá
        candidates.sort(key=lambda item: item["total_price"], reverse=True)
    else:
        candidates.sort(key=lambda item: item["total_price"])
    return candidates[0] if candidates else {}