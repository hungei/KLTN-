import os
import json
import re
import time
from dotenv import load_dotenv

load_dotenv(r"d:\KLTN\graph_RAG_multi_agent\.env")
from neo4j import GraphDatabase

uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
user = os.getenv("NEO4J_USERNAME", "neo4j")
pwd = os.getenv("NEO4J_PASSWORD", "hung2004@")

STORE_JSON_PATH = r"d:\KLTN\KLTN_final\database\runtime_store.json"

def clean_str(val):
    if val is None:
        return ""
    return str(val).strip()

def determine_pc_usage(name: str, desc: str, gpu: str, cpu: str) -> str:
    combined = (name + " " + desc + " " + gpu + " " + cpu).lower()
    if any(k in combined for k in ["gaming", "game", "esport", "rtx", "gtx", "radeon rx"]):
        return "gaming"
    if any(k in combined for k in ["đồ họa", "render", "3d", "workstation", "xeon", "i7", "i9", "ryzen 7", "ryzen 9"]):
        return "graphic"
    return "office"

def run_import():
    print(f"=== ĐỒNG BỘ TOÀN DIỆN 100% SẢN PHẨM SHOP VÀO NEO4J ===")
    print(f"Kết nối tới Neo4j: {uri} (User: {user})")
    driver = GraphDatabase.driver(uri, auth=(user, pwd))

    with open(STORE_JSON_PATH, "r", encoding="utf-8") as f:
        store_data = json.load(f)
    products = store_data.get("products", [])
    print(f"Đã đọc {len(products)} sản phẩm từ {STORE_JSON_PATH}")

    pc_items = []
    storage_items = []
    ram_items = []
    case_items = []
    combo_items = []
    other_items = []

    for p in products:
        cat = p.get("category", "")
        ctype = p.get("component_type", "")
        attrs = p.get("technical_attributes") or p.get("techAttributes") or {}
        
        sku = clean_str(p.get("sku"))
        name = clean_str(p.get("name"))
        price = int(round(float(p.get("price", 0) or 0)))
        stock = int(p.get("stock", 0) or 0)
        stock_status = "Còn hàng" if stock > 0 else "Hết hàng"
        desc = clean_str(p.get("description"))

        item_dict = {
            "id": int(p.get("id", 0)),
            "sku": sku,
            "name": name,
            "price": price,
            "price_vnd": price,
            "stock": stock,
            "stock_status": stock_status,
            "category": cat,
            "description": desc,
            "source_url": clean_str(p.get("source_url")),
        }

        if cat == "pc":
            brand = clean_str(attrs.get("brand") or ("HP" if "hp" in name.lower() else "MSI" if "msi" in name.lower() else "Phong Vũ" if "phong vũ" in name.lower() else "ASUS" if "asus" in name.lower() else "Dell" if "dell" in name.lower() else "Khác"))
            cpu = clean_str(attrs.get("cpu"))
            gpu = clean_str(attrs.get("gpu"))
            ram = clean_str(attrs.get("ram"))
            storage = clean_str(attrs.get("storage"))
            os_name = clean_str(attrs.get("os"))
            warranty = clean_str(attrs.get("warranty"))
            usage = determine_pc_usage(name, desc, gpu, cpu)

            item_dict.update({
                "brand": brand,
                "cpu": cpu,
                "gpu": gpu,
                "ram": ram,
                "storage": storage,
                "os": os_name,
                "warranty": warranty,
                "usage": usage,
                "expert_score": 9.0 if usage == "gaming" else 8.5,
                "professional_pros": f"Đồng bộ chính hãng {brand}, cấu hình {cpu} mượt mà, sẵn sàng sử dụng ngay.",
                "technical_cons": "Khó nâng cấp mainboard chuẩn riêng của hãng so với tự lắp ráp PC 8 món."
            })
            pc_items.append(item_dict)
        elif cat == "linhkien":
            if ctype == "storage":
                storage_items.append(item_dict)
            elif ctype == "ram":
                ram_items.append(item_dict)
            elif ctype == "case":
                case_items.append(item_dict)
            elif ctype == "combo":
                combo_items.append(item_dict)
            else:
                other_items.append(item_dict)
        else:
            other_items.append(item_dict)

    print(f"\nPhân loại nạp vào Neo4j:")
    print(f"  - Máy tính để bàn PC lắp sẵn (:Desktop:PC): {len(pc_items)}")
    print(f"  - Ổ cứng lưu trữ (:Storage): {len(storage_items)}")
    print(f"  - Bộ nhớ RAM (:RAM): {len(ram_items)}")
    print(f"  - Vỏ thùng máy (:Case): {len(case_items)}")
    print(f"  - Combo linh kiện (:ComponentCombo): {len(combo_items)}")
    print(f"  - Các sản phẩm khác (Laptop, Màn hình, Phụ kiện, CPU, GPU, Mainboard...): {len(other_items)}")

    with driver.session() as session:
        # 1. Nạp / Cập nhật PC lắp sẵn
        print("\n[*] Đang nạp 65 bộ PC lắp sẵn vào Neo4j...")
        q_pc = """
        UNWIND $items AS it
        MERGE (d:Product {sku: it.sku})
        SET d:Desktop, d:PC,
            d.id = it.id,
            d.name = it.name,
            d.price = it.price,
            d.price_vnd = it.price_vnd,
            d.stock = it.stock,
            d.stock_status = it.stock_status,
            d.category = 'pc',
            d.brand = it.brand,
            d.cpu = it.cpu,
            d.gpu = it.gpu,
            d.ram = it.ram,
            d.storage = it.storage,
            d.os = it.os,
            d.warranty = it.warranty,
            d.usage = it.usage,
            d.description = it.description,
            d.source_url = it.source_url,
            d.expert_score = it.expert_score,
            d.professional_pros = it.professional_pros,
            d.technical_cons = it.technical_cons
        WITH d, it
        WHERE it.brand <> ''
        MERGE (b:Brand {name: it.brand})
        MERGE (d)-[:MADE_BY]->(b)
        RETURN count(d) AS cnt
        """
        r_pc = session.run(q_pc, items=pc_items).single()["cnt"]
        print(f"[+] Đã nạp thành công {r_pc} nodes PC lắp sẵn (:Desktop:PC) vào Neo4j!")

        # 2. Nạp / Cập nhật Storage còn thiếu
        print("\n[*] Đang đồng bộ Ổ cứng (:Storage)...")
        q_storage = """
        UNWIND $items AS it
        MERGE (s:Product {sku: it.sku})
        SET s:Storage,
            s.id = it.id,
            s.name = it.name,
            s.price = it.price,
            s.price_vnd = it.price_vnd,
            s.stock = it.stock,
            s.stock_status = it.stock_status,
            s.category = 'linhkien',
            s.component_type = 'storage',
            s.description = it.description
        RETURN count(s) AS cnt
        """
        r_st = session.run(q_storage, items=storage_items).single()["cnt"]
        print(f"[+] Đã đồng bộ thành công {r_st} nodes Ổ cứng (:Storage)!")

        # 3. Nạp / Cập nhật RAM (kể cả RAM laptop)
        print("\n[*] Đang đồng bộ RAM (:RAM)...")
        q_ram = """
        UNWIND $items AS it
        MERGE (r:Product {sku: it.sku})
        SET r:RAM,
            r.id = it.id,
            r.name = it.name,
            r.price = it.price,
            r.price_vnd = it.price_vnd,
            r.stock = it.stock,
            r.stock_status = it.stock_status,
            r.category = 'linhkien',
            r.component_type = 'ram',
            r.description = it.description
        RETURN count(r) AS cnt
        """
        r_ram = session.run(q_ram, items=ram_items).single()["cnt"]
        print(f"[+] Đã đồng bộ thành công {r_ram} nodes RAM (:RAM)!")

        # 4. Nạp / Cập nhật Case
        print("\n[*] Đang đồng bộ Vỏ thùng máy (:Case)...")
        q_case = """
        UNWIND $items AS it
        MERGE (c:Product {sku: it.sku})
        SET c:Case,
            c.id = it.id,
            c.name = it.name,
            c.price = it.price,
            c.price_vnd = it.price_vnd,
            c.stock = it.stock,
            c.stock_status = it.stock_status,
            c.category = 'linhkien',
            c.component_type = 'case',
            c.description = it.description
        RETURN count(c) AS cnt
        """
        r_case = session.run(q_case, items=case_items).single()["cnt"]
        print(f"[+] Đã đồng bộ thành công {r_case} nodes Case (:Case)!")

        # 5. Nạp / Cập nhật Combo linh kiện
        print("\n[*] Đang đồng bộ Combo linh kiện (:ComponentCombo)...")
        q_combo = """
        UNWIND $items AS it
        MERGE (cb:Product {sku: it.sku})
        SET cb:ComponentCombo,
            cb.id = it.id,
            cb.name = it.name,
            cb.price = it.price,
            cb.price_vnd = it.price_vnd,
            cb.stock = it.stock,
            cb.stock_status = it.stock_status,
            cb.category = 'linhkien',
            cb.component_type = 'combo',
            cb.description = it.description
        RETURN count(cb) AS cnt
        """
        r_combo = session.run(q_combo, items=combo_items).single()["cnt"]
        print(f"[+] Đã đồng bộ thành công {r_combo} nodes Combo (:ComponentCombo)!")

        # 6. Cập nhật giá và tồn kho cho toàn bộ 903 sản phẩm
        print("\n[*] Đồng bộ giá và tồn kho cho toàn bộ 903 sản phẩm của Shop...")
        all_store_items = []
        for p in products:
            all_store_items.append({
                "sku": clean_str(p.get("sku")),
                "name": clean_str(p.get("name")),
                "price": int(round(float(p.get("price", 0) or 0))),
                "stock": int(p.get("stock", 0) or 0),
                "stock_status": "Còn hàng" if int(p.get("stock", 0) or 0) > 0 else "Hết hàng"
            })
        
        q_sync_all = """
        UNWIND $items AS it
        MATCH (p:Product)
        WHERE (it.sku <> '' AND p.sku = it.sku)
           OR toLower(p.name) = toLower(it.name)
        SET p.price = it.price,
            p.price_vnd = it.price,
            p.stock = it.stock,
            p.stock_status = it.stock_status
        RETURN count(p) AS cnt
        """
        r_sync = session.run(q_sync_all, items=all_store_items).single()["cnt"]
        print(f"[+] Đã đồng bộ giá & tồn kho thành công cho {r_sync} nodes trong Neo4j!")

        # 7. Kiểm định lại độ phủ
        print("\n=== KIỂM ĐỊNH LẠI ĐỘ PHỦ SAU KHI NẠP ===")
        check_q = """
        UNWIND $skus AS sku
        OPTIONAL MATCH (p:Product {sku: sku})
        RETURN count(sku) AS total_shop,
               count(p) AS found_in_neo
        """
        all_skus = [clean_str(p.get("sku")) for p in products if clean_str(p.get("sku"))]
        chk = session.run(check_q, skus=all_skus).single()
        print(f"Tổng SKU từ Shop: {chk['total_shop']}")
        print(f"Tổng SKU đã có trong Neo4j: {chk['found_in_neo']}")
        print(f"Tỷ lệ hoàn thành: {round(chk['found_in_neo'] / chk['total_shop'] * 100, 2)}%")

    driver.close()
    print("\n=== HOÀN TẤT ĐỒNG BỘ ===")

if __name__ == "__main__":
    run_import()
