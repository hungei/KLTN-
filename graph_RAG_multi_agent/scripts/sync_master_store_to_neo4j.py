"""
sync_master_store_to_neo4j.py
=============================
Đồng bộ 1-1 toàn diện lấy Web Store (https://aibuild.ap.vn/api/products hoặc runtime_store.json)
làm Nguồn Chân Lý Duy Nhất (Single Source of Truth) cho đồ thị tri thức Neo4j:
1. Cập nhật đồng bộ 100% Tên, Giá (price & price_vnd), Tồn kho (stock & stock_status),
   Mô tả (description), store_id, và thông số kỹ thuật cho mọi node khớp SKU/Tên trong Neo4j
   (vẫn giữ nguyên embedding, expert_score và các cạnh quan hệ GraphRAG).
2. Nạp bổ sung các sản phẩm có trên Web Store nhưng chưa có trong Neo4j.
3. Dọn sạch các node :Product "ma" trong Neo4j không còn tồn tại trên Web Store để AI
   không bao giờ tư vấn sản phẩm lệch hoặc không có trên web.
"""
import json
import os
import sys
import urllib.request
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from neo4j import GraphDatabase
from src.tools.sync_service import sync_single_product_to_neo4j

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PWD = os.getenv("NEO4J_PASSWORD", "")
LIVE_API_URL = os.getenv("STORE_PRODUCTS_URL", "https://aibuild.ap.vn/api/products")
FALLBACK_JSON = ROOT.parent / "KLTN_final" / "database" / "runtime_store.json"


def load_store_products() -> list[dict]:
    try:
        req = urllib.request.Request(LIVE_API_URL, headers={"User-Agent": "KLTN-Master-Sync"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            items = data if isinstance(data, list) else (data.get("items") or data.get("products") or data.get("data") or [])
            if items:
                print(f"[SOURCE] Đã tải {len(items)} sản phẩm trực tiếp từ Web Live: {LIVE_API_URL}")
                return items
    except Exception as e:
        print(f"[WARN] Không gọi được API live ({e}), dùng file local {FALLBACK_JSON}")

    with open(FALLBACK_JSON, "r", encoding="utf-8") as f:
        items = json.load(f).get("products", [])
    print(f"[SOURCE] Đã đọc {len(items)} sản phẩm từ {FALLBACK_JSON}")
    return items


def run_master_sync():
    products = load_store_products()
    if not products:
        print("[ERROR] Không có sản phẩm nào để đồng bộ.")
        return

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PWD))

    store_skus = set()
    store_names_lower = set()
    batch_updates = []

    for p in products:
        sku = str(p.get("sku") or "").strip()
        name = str(p.get("name") or "").strip()
        if not name:
            continue
        if sku:
            store_skus.add(sku)
        store_names_lower.add(name.lower())

        price = int(round(float(p.get("price") or 0)))
        stock = int(p.get("stock") or 0)
        stock_status = "Còn hàng" if stock > 0 else "Hết hàng"
        desc = str(p.get("description") or "").strip()
        attrs = p.get("technical_attributes") or p.get("technicalAttributes") or {}
        imgs = p.get("image_urls") or p.get("imageUrls") or []
        img_url = imgs[0] if isinstance(imgs, list) and imgs else ""

        batch_updates.append({
            "store_id": p.get("id"),
            "sku": sku,
            "name": name,
            "price": price,
            "price_vnd": price,
            "stock": stock,
            "stock_status": stock_status,
            "description": desc,
            "image_url": img_url,
            "brand": str(attrs.get("brand") or "").strip() or None,
            "cpu": str(attrs.get("cpu") or "").strip() or None,
            "gpu": str(attrs.get("gpu") or "").strip() or None,
            "ram": str(attrs.get("ram") or "").strip() or None,
            "storage": str(attrs.get("storage") or "").strip() or None,
            "specs_json": json.dumps(attrs, ensure_ascii=False) if attrs else None,
        })

    with driver.session() as session:
        # Bước 1: Cập nhật đồng bộ 100% Tên, Giá, Tồn kho, Mô tả cho các node đang có trong Neo4j
        q_update = """
        UNWIND $items AS item
        MATCH (n:Product)
        WHERE (item.sku <> '' AND n.sku = item.sku)
           OR toLower(trim(coalesce(n.name, ''))) = toLower(item.name)
        SET n.store_id = item.store_id,
            n.sku = CASE WHEN item.sku <> '' THEN item.sku ELSE n.sku END,
            n.name = item.name,
            n.price = item.price,
            n.price_vnd = item.price_vnd,
            n.stock = item.stock,
            n.stock_status = item.stock_status,
            n.description = CASE WHEN item.description <> '' THEN item.description ELSE n.description END,
            n.image_url = CASE WHEN item.image_url <> '' THEN item.image_url ELSE n.image_url END,
            n.brand = coalesce(item.brand, n.brand),
            n.cpu = coalesce(item.cpu, n.cpu),
            n.gpu = coalesce(item.gpu, n.gpu),
            n.ram = coalesce(item.ram, n.ram),
            n.storage = coalesce(item.storage, n.storage),
            n.specs = coalesce(item.specs_json, n.specs),
            n.in_store = true
        RETURN count(DISTINCT n) AS updated_count
        """
        res1 = session.run(q_update, items=batch_updates).single()
        print(f"[1/3] Đã đồng bộ chuẩn 100% Tên/Giá/Tồn kho/Specs cho {res1['updated_count']} node hiện có trong Neo4j.")

        # Bước 2: Tìm các sản phẩm có trên Web Store nhưng CHƯA có trong Neo4j để nạp bổ sung
        existing_rows = session.run("MATCH (n:Product) RETURN n.sku AS sku, toLower(trim(coalesce(n.name, ''))) AS lname").data()
        existing_skus = {str(r["sku"]).strip() for r in existing_rows if r.get("sku")}
        existing_names = {r["lname"] for r in existing_rows if r.get("lname")}

        missing_in_neo4j = [
            p for p in products
            if (str(p.get("sku") or "").strip() not in existing_skus)
            and (str(p.get("name") or "").strip().lower() not in existing_names)
        ]
        added = 0
        for p in missing_in_neo4j:
            try:
                sync_single_product_to_neo4j(p)
                added += 1
            except Exception as e:
                print(f"  [WARN] Lỗi nạp sản phẩm {p.get('sku')} - {p.get('name')}: {e}")
        print(f"[2/3] Đã nạp bổ sung {added}/{len(missing_in_neo4j)} sản phẩm mới từ Web Store vào Neo4j.")

        # Bước 3: Dọn sạch các node :Product "ma" trong Neo4j không tồn tại trên Web Store
        q_prune = """
        MATCH (n:Product)
        WHERE NOT (coalesce(n.sku, '') IN $skus)
          AND NOT (toLower(trim(coalesce(n.name, ''))) IN $names)
        WITH collect(n) AS orphans, count(n) AS cnt
        FOREACH (o IN orphans | DETACH DELETE o)
        RETURN cnt AS deleted_count
        """
        res3 = session.run(q_prune, skus=list(store_skus), names=list(store_names_lower)).single()
        print(f"[3/3] Đã dọn sạch {res3['deleted_count']} node không còn tồn tại trên Web Store khỏi Neo4j.")

        # Thống kê sau đồng bộ
        total_after = session.run("MATCH (n:Product) RETURN count(n) AS c").single()["c"]
        print(f"\n=== HOÀN TẤT ĐỒNG BỘ 1-1: Web Store ({len(products)}) <-> Neo4j ({total_after}) ===")

    driver.close()


if __name__ == "__main__":
    run_master_sync()
