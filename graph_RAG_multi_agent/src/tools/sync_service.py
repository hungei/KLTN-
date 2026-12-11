"""
Catalog Synchronization Service:
Đồng bộ sản phẩm giữa TechShop E-commerce Core và Neo4j Knowledge Graph của AI Advisor.
Đảm bảo khi Admin thêm/sửa/xóa sản phẩm trên Web, AI lập tức cập nhật vào cơ sở tri thức đồ thị và Vector Search.
Tự động suy luận thông số kỹ thuật (Socket, RAM Type, Form Factor, Wattage) và thiết lập Relationship trên đồ thị.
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
    "manhinh": "Monitor",
    "mouse": "Mouse",
    "chuot": "Mouse",
    "keyboard": "Keyboard",
    "banphim": "Keyboard",
    "audio": "Audio",
    "tainghe": "Audio",
    "loa": "Audio",
    "networking": "Networking",
    "software": "Software",
    "pc": "Desktop",
    "desktop": "Desktop",
    "desktop_pc": "Desktop",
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
    if any(k in name_lower for k in ["core i", "ryzen", "intel core", "amd ryzen", "cpu", "vi xử lý"]):
        return "CPU"
    if any(k in name_lower for k in ["geforce", "radeon", "rtx", "gtx", "vga", "card màn hình", "card đồ họa"]):
        return "GPU"
    if any(k in name_lower for k in ["mainboard", "bo mạch chủ", "b760", "b650", "z790", "h610", "b550", "a520"]):
        return "Mainboard"
    if any(k in name_lower for k in ["ram", "ddr4", "ddr5", "bộ nhớ trong"]):
        return "RAM"
    if any(k in name_lower for k in ["ssd", "nvme", "ổ cứng", "hdd", "m.2"]):
        return "Storage"
    if any(k in name_lower for k in ["nguồn", "psu", "power"]):
        return "PSU"
    if any(k in name_lower for k in ["tản nhiệt", "cooler", "fan cpu", "aio"]):
        return "Cooler"
    if any(k in name_lower for k in ["vỏ case", "thùng máy", "case", "chassis"]):
        return "Case"
    if any(k in name_lower for k in ["màn hình", "monitor"]):
        return "Monitor"
    if any(k in name_lower for k in ["chuột", "mouse", "lót chuột"]):
        return "Mouse"
    if any(k in name_lower for k in ["bàn phím", "keyboard", "keycap"]):
        return "Keyboard"
    if any(k in name_lower for k in ["tai nghe", "headphone", "loa", "speaker", "soundbar"]):
        return "Audio"
    if any(k in name_lower for k in ["máy tính để bàn", "pc đồng bộ", "pc lắp sẵn"]):
        return "Desktop"

    return "Product"


def infer_hardware_specs(label: str, name: str, desc: str, tech_attrs: Dict[str, Any]) -> Dict[str, Any]:
    """Tự động suy luận thông số kỹ thuật chuẩn hóa cho đồ thị Neo4j từ tên và mô tả sản phẩm."""
    combined = (name + " " + desc).lower()
    specs = dict(tech_attrs or {})

    # 1. Thương hiệu (Brand)
    brand = specs.get("brand")
    if not brand:
        for b_name in ["ASUS", "MSI", "Gigabyte", "Intel", "AMD", "Corsair", "Kingston", "Samsung", "Western Digital", "WD", "Seagate", "Deepcool", "Thermalright", "NZXT", "Logitech", "Razer", "E-Dra", "DareU", "HP", "Dell", "Lenovo", "Acer"]:
            if b_name.lower() in combined:
                brand = b_name
                break
    specs["brand"] = brand or "TechShop"

    # 2. Suy luận theo từng Category
    if label == "CPU":
        if any(k in combined for k in ["lga1700", "lga 1700", "12100", "12400", "12600", "12700", "13100", "13400", "13500", "13600", "13700", "13900", "14400", "14600", "14700", "14900"]):
            specs["socket"] = "LGA1700"
            specs["series"] = "Intel Core"
        elif any(k in combined for k in ["lga1200", "lga 1200", "10100", "10400", "10700", "11400", "11700"]):
            specs["socket"] = "LGA1200"
            specs["series"] = "Intel Core"
        elif any(k in combined for k in ["am5", "7500f", "7600", "7700", "7800x3d", "7900", "7950"]):
            specs["socket"] = "AM5"
            specs["series"] = "AMD Ryzen"
        elif any(k in combined for k in ["am4", "3600", "5500", "5600", "5700", "5800"]):
            specs["socket"] = "AM4"
            specs["series"] = "AMD Ryzen"
        
        if "cores" not in specs:
            m_core = re.search(r'(\d+)\s*(?:cores|nhân|core)', combined)
            if m_core:
                specs["cores"] = int(m_core.group(1))
        if "tdp_w" not in specs:
            m_tdp = re.search(r'(\d+)\s*(?:w|watt)\s*tdp', combined)
            specs["tdp_w"] = int(m_tdp.group(1)) if m_tdp else 65

    elif label == "Mainboard":
        if any(k in combined for k in ["b760", "z790", "h610", "b660", "z690"]):
            specs["socket"] = "LGA1700"
            m_cs = re.search(r'\b(b760|z790|h610|b660|z690)\b', combined)
            if m_cs:
                specs["chipset"] = m_cs.group(1).upper()
        elif any(k in combined for k in ["b650", "x670", "a620", "b850", "x870"]):
            specs["socket"] = "AM5"
            m_cs = re.search(r'\b(b650|x670|a620|b850|x870)\b', combined)
            if m_cs:
                specs["chipset"] = m_cs.group(1).upper()
        elif any(k in combined for k in ["b550", "b450", "a520", "x570"]):
            specs["socket"] = "AM4"
            m_cs = re.search(r'\b(b550|b450|a520|x570)\b', combined)
            if m_cs:
                specs["chipset"] = m_cs.group(1).upper()

        if "ddr5" in combined or " d5" in combined:
            specs["ram_type"] = "DDR5"
        elif "ddr4" in combined or " d4" in combined:
            specs["ram_type"] = "DDR4"
        else:
            specs["ram_type"] = "DDR5" if specs.get("socket") == "AM5" else "DDR4"

        if any(k in combined for k in ["matx", "m-atx", "micro-atx", "m-k", "m-a", "mortar", "b760m", "b650m", "h610m"]):
            specs["form_factor"] = "Micro-ATX"
        elif any(k in combined for k in ["itx", "mini-itx"]):
            specs["form_factor"] = "Mini-ITX"
        else:
            specs["form_factor"] = "ATX"

    elif label == "RAM":
        specs["ram_type"] = "DDR5" if "ddr5" in combined else "DDR4"
        m_cap = re.search(r'(\d+)\s*gb', combined)
        if m_cap:
            specs["capacity_gb"] = int(m_cap.group(1))
        m_bus = re.search(r'\b(2666|3200|3600|4800|5200|5600|6000|6400)\b', combined)
        if m_bus:
            specs["bus_speed_mhz"] = int(m_bus.group(1))

    elif label == "GPU":
        if "vram_gb" not in specs:
            m_vram = re.search(r'(\d+)\s*gb', combined)
            if m_vram:
                specs["vram_gb"] = int(m_vram.group(1))
            elif any(k in combined for k in ["4090"]):
                specs["vram_gb"] = 24
            elif any(k in combined for k in ["4080"]):
                specs["vram_gb"] = 16
            elif any(k in combined for k in ["4070 ti", "4070 super", "4070"]):
                specs["vram_gb"] = 12
            elif any(k in combined for k in ["4060", "7600"]):
                specs["vram_gb"] = 8
        if "recommended_psu_w" not in specs:
            if any(k in combined for k in ["4090"]):
                specs["recommended_psu_w"] = 850
            elif any(k in combined for k in ["4080", "4070 ti"]):
                specs["recommended_psu_w"] = 750
            elif any(k in combined for k in ["4070"]):
                specs["recommended_psu_w"] = 650
            else:
                specs["recommended_psu_w"] = 550

    elif label == "PSU":
        m_w = re.search(r'(\d{3,4})\s*w\b', combined)
        if m_w:
            specs["wattage_w"] = int(m_w.group(1))
            specs["wattage"] = int(m_w.group(1))

    elif label == "Storage":
        if "capacity_gb" not in specs:
            if "2tb" in combined:
                specs["capacity_gb"] = 2000
            elif "1tb" in combined:
                specs["capacity_gb"] = 1000
            elif "512gb" in combined or "500gb" in combined:
                specs["capacity_gb"] = 512
            elif "256gb" in combined or "250gb" in combined:
                specs["capacity_gb"] = 256
            elif "128gb" in combined:
                specs["capacity_gb"] = 128
        specs["storage_type"] = "NVMe SSD" if ("nvme" in combined or "pcie" in combined) else "SSD"

    return specs


def sync_single_product_to_neo4j(prod_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Đồng bộ 1 sản phẩm vào Neo4j Knowledge Graph:
    - Nếu đã có: Cập nhật giá, tình trạng kho, thông số.
    - Nếu chưa có: Tạo mới Node, gán nhãn, thuộc tính kỹ thuật và TẠO QUAN HỆ (Socket, RAMType, Brand).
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

    # Fast-path: khi chỉ cập nhật tồn kho (thêm/xóa giỏ hàng, hủy đơn) -> 1 câu Cypher duy nhất cho mọi nhãn
    if prod_data.get("stock_only"):
        fast_res = neo4j_db.execute_query(
            """
            MATCH (n {sku: $sku})
            SET n.stock = $stock,
                n.stock_status = $stock_status,
                n.updated_at = timestamp()
            RETURN count(n) AS updated, head(collect(n.name)) AS name
            """,
            {"sku": sku, "stock": stock, "stock_status": stock_status},
        )
        updated_cnt = int(fast_res[0].get("updated", 0)) if fast_res else 0
        if updated_cnt > 0:
            return {
                "status": "success",
                "action": "stock_synced",
                "sku": sku,
                "name": fast_res[0].get("name") or name,
                "stock": stock,
                "stock_status": stock_status,
            }

    description = prod_data.get("description", "")
    raw_tech = prod_data.get("technical_attributes") or prod_data.get("technicalAttributes") or {}
    
    # Tự động trích xuất thông số chuẩn xác
    tech_attrs = infer_hardware_specs(label, name, description, raw_tech)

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
            "cpu": tech_attrs.get("cpu") or tech_attrs.get("summary") or "Intel Core / AMD Ryzen",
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
    else:
        for k, v in tech_attrs.items():
            if k in cypher_props or k == "model3d" or v is None:
                continue
            if isinstance(v, (str, int, float, bool)):
                cypher_props[k] = v
            elif isinstance(v, list) and all(isinstance(x, (str, int, float, bool)) for x in v):
                cypher_props[k] = v
            else:
                import json as _json
                cypher_props[k] = _json.dumps(v, ensure_ascii=False)
        if "expert_verdict" not in cypher_props:
            cypher_props["expert_verdict"] = f"Linh kiện {name} chính hãng được phân phối tại TechShop với giá ưu đãi."
        if "professional_pros" not in cypher_props:
            cypher_props["professional_pros"] = f"Hiệu năng tin cậy, bảo hành chính hãng tại TechShop."

    # 1. Tạo / cập nhật Node chính
    cypher = f"""
    MERGE (n:{label} {{sku: $sku}})
    SET n += $props,
        n.updated_at = timestamp()
    RETURN n.name as name, labels(n)[0] as label, n.sku as sku, n.price_vnd as price
    """
    res = neo4j_db.execute_query(cypher, {"sku": sku, "props": cypher_props})

    # 2. Đảm bảo Node có nhãn phụ 'Product' để tra cứu toàn diện
    neo4j_db.execute_query(f"MATCH (n:{label} {{sku: $sku}}) SET n:Product", {"sku": sku})

    # 3. Tạo các Relationship tương thích cốt lõi
    neo4j_db.execute_query(
        f"MATCH (n:{label} {{sku: $sku}}) MERGE (c:Category {{name: $cat}}) MERGE (n)-[:BELONGS_TO_CATEGORY]->(c)",
        {"sku": sku, "cat": label}
    )

    brand = tech_attrs.get("brand")
    if brand:
        neo4j_db.execute_query(
            f"MATCH (n:{label} {{sku: $sku}}) MERGE (b:Brand {{name: $brand}}) MERGE (n)-[:MADE_BY]->(b)",
            {"sku": sku, "brand": brand}
        )

    if label == "GPU":
        low_n = name.lower()
        mfg = "NVIDIA" if any(k in low_n for k in ["rtx", "gtx", "geforce", "nvidia"]) else (
            "AMD" if any(k in low_n for k in ["rx ", "radeon", "amd"]) else ("Intel" if "arc" in low_n else None)
        )
        if mfg:
            neo4j_db.execute_query(
                "MATCH (g:GPU {sku: $sku}) MERGE (m:GPUManufacturer {name: $mfg}) MERGE (g)-[:USES_CHIPSET_FROM]->(m)",
                {"sku": sku, "mfg": mfg}
            )

    socket = tech_attrs.get("socket")
    if socket and label in ["CPU", "Mainboard"]:
        rel_name = "USES_SOCKET"
        neo4j_db.execute_query(
            f"MATCH (n:{label} {{sku: $sku}}) MERGE (s:Socket {{name: $socket}}) MERGE (n)-[:{rel_name}]->(s)",
            {"sku": sku, "socket": socket}
        )

    ram_type = tech_attrs.get("ram_type")
    if ram_type:
        if label == "Mainboard":
            neo4j_db.execute_query(
                f"MATCH (m:Mainboard {{sku: $sku}}) MERGE (rt:RAMType {{name: $rt}}) MERGE (m)-[:REQUIRES_RAM_TYPE]->(rt)",
                {"sku": sku, "rt": ram_type}
            )
        elif label == "RAM":
            neo4j_db.execute_query(
                f"MATCH (r:RAM {{sku: $sku}}) MERGE (rt:RAMType {{name: $rt}}) MERGE (r)-[:IS_RAM_TYPE]->(rt)",
                {"sku": sku, "rt": ram_type}
            )

    return {
        "status": "success",
        "action": "synced",
        "label": label,
        "sku": sku,
        "name": name,
        "price": price_vnd,
        "stock_status": stock_status
    }


def delete_single_product_from_neo4j(sku: str) -> Dict[str, Any]:
    """Xóa sản phẩm khỏi Neo4j khi Admin xóa trên Web."""
    if not sku:
        return {"status": "error", "message": "Thiếu SKU"}
    cypher = """
    MATCH (n:Product {sku: $sku})
    DETACH DELETE n
    RETURN count(n) as deleted
    """
    res = neo4j_db.execute_query(cypher, {"sku": sku})
    return {"status": "success", "action": "deleted", "sku": sku, "count": res[0]["deleted"] if res else 0}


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
