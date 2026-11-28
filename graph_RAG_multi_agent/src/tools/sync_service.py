"""
Catalog Synchronization Service:
Đồng bộ sản phẩm giữa TechShop E-commerce Core và Neo4j Knowledge Graph của AI Advisor.
Đảm bảo khi Admin thêm/sửa sản phẩm mới trên Web, AI lập tức cập nhật vào cơ sở tri thức đồ thị và Vector Search.
"""
from __future__ import annotations

import re
from typing import Dict, Any, List, Optional
from src.database.connection import neo4j_db

CATEGORY_TO_NEO4J_LABEL = {
    "laptop": "Laptop",
    "cpu": "CPU",
    "gpu": "GPU",
    "vga": "GPU",
    "motherboard": "Mainboard",
    "mainboard": "Mainboard",
    "ram": "RAM",
    "storage": "Storage",
    "ssd": "Storage",
    "hdd": "Storage",
    "psu": "PSU",
    "power": "PSU",
    "cooler": "Cooler",
    "case": "Case",
    "monitor": "Monitor",
    "mouse": "Mouse",
    "keyboard": "Keyboard",
    "audio": "Audio",
    "networking": "Networking",
    "software": "Software",
}


def infer_neo4j_label(category: str, component_type: Optional[str] = None, name: str = "") -> str:
    """Xác định Label tương ứng trong Neo4j từ category và component_type của Web Store."""
    cat_lower = (category or "").lower().strip()
    comp_lower = (component_type or "").lower().strip()
    name_lower = (name or "").lower().strip()

    if comp_lower in CATEGORY_TO_NEO4J_LABEL:
        return CATEGORY_TO_NEO4J_LABEL[comp_lower]

    if cat_lower in CATEGORY_TO_NEO4J_LABEL:
        return CATEGORY_TO_NEO4J_LABEL[cat_lower]

    # Suy luận qua tên sản phẩm
    if any(k in name_lower for k in ["laptop", "máy tính xách tay", "macbook"]):
        return "Laptop"
    if any(k in name_lower for k in ["core i", "ryzen", "intel core", "amd ryzen", "cpu"]):
        return "CPU"
    if any(k in name_lower for k in ["geforce", "radeon", "rtx", "gtx", "vga", "card màn hình"]):
        return "GPU"
    if any(k in name_lower for k in ["mainboard", "bo mạch chủ", "b760", "b650", "z790"]):
        return "Mainboard"
    if any(k in name_lower for k in ["ram", "ddr4", "ddr5"]):
        return "RAM"
    if any(k in name_lower for k in ["ssd", "nvme", "ổ cứng", "hdd"]):
        return "Storage"
    if any(k in name_lower for k in ["nguồn", "psu", "power"]):
        return "PSU"
    if any(k in name_lower for k in ["tản nhiệt", "cooler", "fan cpu"]):
        return "Cooler"
    if any(k in name_lower for k in ["vỏ case", "thùng máy", "case"]):
        return "Case"
    if any(k in name_lower for k in ["màn hình", "monitor"]):
        return "Monitor"
    if any(k in name_lower for k in ["chuột", "mouse"]):
        return "Mouse"
    if any(k in name_lower for k in ["bàn phím", "keyboard"]):
        return "Keyboard"

    return "Product"


def sync_single_product_to_neo4j(prod_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Đồng bộ 1 sản phẩm vào Neo4j Knowledge Graph:
    - Nếu đã có (theo SKU hoặc Name): Cập nhật giá, tình trạng kho, thông số.
    - Nếu chưa có: Tạo mới Node, gán nhãn, thuộc tính kỹ thuật và sẵn sàng phục vụ AI.
    """
    name = (prod_data.get("name") or "").strip()
    sku = (prod_data.get("sku") or "").strip()
    if not name or not sku:
        return {"status": "error", "message": "Thiếu Tên sản phẩm hoặc mã SKU"}

    category = prod_data.get("category", "")
    comp_type = prod_data.get("component_type") or prod_data.get("componentType")
    label = infer_neo4j_label(category, comp_type, name)

    price_vnd = int(prod_data.get("price") or prod_data.get("price_vnd") or 0)
    stock = int(prod_data.get("stock") or 0)
    stock_status = "Còn hàng" if stock > 0 else "Hết hàng"
    description = prod_data.get("description", "")
    tech_attrs = prod_data.get("technical_attributes") or prod_data.get("technicalAttributes") or {}

    # Trích xuất thông số kỹ thuật nếu là Laptop
    cypher_props = {
        "name": name,
        "clean_name": name,
        "sku": sku,
        "price_vnd": price_vnd,
        "price": price_vnd,
        "stock": stock,
        "stock_status": stock_status,
        "category": label,
        "description": description,
        "expert_score": 8.5,
    }

    if label == "Laptop":
        cypher_props.update({
            "cpu": tech_attrs.get("cpu") or tech_attrs.get("summary") or "Đang cập nhật",
            "gpu": tech_attrs.get("gpu") or "Intel Graphics / AMD Radeon",
            "ram": tech_attrs.get("ram") or "16GB",
            "storage": tech_attrs.get("storage") or "512GB SSD",
            "display": tech_attrs.get("display") or "15.6 inch FHD",
            "weight": tech_attrs.get("weight") or "1.7 kg",
            "battery": tech_attrs.get("battery") or "Tiêu chuẩn",
            "os": "Windows 11",
            "warranty": "Chính hãng 24 tháng",
            "expert_verdict": f"Sản phẩm {name} chính hãng sẵn hàng tại kho TechShop, đáp ứng tốt nhu cầu công việc và học tập.",
            "professional_pros": f"Thiết kế bền đẹp, bảo hành chính hãng, hiệu năng ổn định trong tầm giá {price_vnd:,} VND.",
            "technical_cons": "Vui lòng chọn cấu hình RAM và ổ cứng phù hợp với khối lượng công việc lâu dài.",
        })
    elif label in ["CPU", "GPU", "Mainboard", "RAM", "Storage", "PSU", "Cooler", "Case"]:
        for k, v in tech_attrs.items():
            if k not in cypher_props:
                cypher_props[k] = v
        if "expert_verdict" not in cypher_props:
            cypher_props["expert_verdict"] = f"Linh kiện {name} chính hãng được phân phối tại TechShop với giá ưu đãi."
        if "professional_pros" not in cypher_props:
            cypher_props["professional_pros"] = f"Hiệu năng tin cậy, bảo hành chính hãng tại TechShop."

    # Thực hiện lệnh MERGE an toàn trên Neo4j
    cypher = f"""
    MERGE (n:{label} {{sku: $sku}})
    SET n += $props,
        n.updated_at = timestamp()
    RETURN n.name as name, labels(n)[0] as label, n.sku as sku, n.price_vnd as price
    """
    res = neo4j_db.execute_query(cypher, {"sku": sku, "props": cypher_props})

    # Đảm bảo Node cũng có nhãn phụ 'Product' để tìm kiếm chung
    neo4j_db.execute_query(f"MATCH (n:{label} {{sku: $sku}}) SET n:Product", {"sku": sku})

    return {
        "status": "success",
        "action": "synced",
        "label": label,
        "sku": sku,
        "name": name,
        "price": price_vnd,
        "stock_status": stock_status
    }


def sync_all_products_from_web_store(web_products: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Đồng bộ danh mục toàn diện từ Web Store sang Neo4j:
    Duyệt qua toàn bộ danh sách sản phẩm, so khớp và cập nhật.
    """
    synced_count = 0
    errors = []

    for item in web_products:
        try:
            res = sync_single_product_to_neo4j(item)
            if res.get("status") == "success":
                synced_count += 1
            else:
                errors.append({"sku": item.get("sku"), "reason": res.get("message")})
        except Exception as e:
            errors.append({"sku": item.get("sku"), "reason": str(e)})

    return {
        "total_received": len(web_products),
        "synced_success": synced_count,
        "errors_count": len(errors),
        "sample_errors": errors[:5]
    }
