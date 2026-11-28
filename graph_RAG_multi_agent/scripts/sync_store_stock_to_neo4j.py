import json
import os
import re
from neo4j import GraphDatabase

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PWD = os.getenv("NEO4J_PASSWORD", "hung2004@")
STORE_JSON_PATH = r"d:\KLTN\KLTN_final\database\runtime_store.json"

prefixes = [
    r'^ổ cứng gắn trong\s+',
    r'^ổ cứng ssd\s+',
    r'^ổ cứng\s+',
    r'^bo mạch chủ\s+',
    r'^card màn hình\s+',
    r'^bộ vi xử lý\s+',
    r'^cpu\s+',
    r'^vga\s+',
    r'^ram\s+',
    r'^bộ nhớ trong ram\s+',
    r'^bộ nhớ trong\s+',
    r'^bộ nhớ\s+',
    r'^nguồn máy tính\s+',
    r'^nguồn\s+',
    r'^vỏ case\s+',
    r'^vỏ máy tính\s+',
    r'^thùng máy\s+',
    r'^tản nhiệt khí cpu\s+',
    r'^tản nhiệt khí\s+',
    r'^tản nhiệt nước\s+',
    r'^tản nhiệt\s+',
]

def clean_name(name: str) -> str:
    s = str(name).lower().strip()
    for p in prefixes:
        s = re.sub(p, '', s)
    return s.strip()

def run_sync():
    print(f"Connecting to Neo4j at {NEO4J_URI} as {NEO4J_USER}...")
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PWD))
    
    with open(STORE_JSON_PATH, "r", encoding="utf-8") as f:
        store_data = json.load(f)
    products = store_data.get("products", [])
    print(f"Loaded {len(products)} products from store.")

    with driver.session() as session:
        # Step 1: Match by exact SKU or exact Name
        items = []
        for p in products:
            sku = str(p.get("sku", "")).strip()
            name = str(p.get("name", "")).strip()
            stock = int(p.get("stock", 0))
            items.append({
                "sku": sku,
                "name": name,
                "clean_name": clean_name(name),
                "stock": stock,
                "stock_status": "Còn hàng" if stock > 0 else "Hết hàng"
            })

        q1 = """
        UNWIND $items AS item
        MATCH (n)
        WHERE (item.sku <> '' AND n.sku = item.sku) 
           OR toLower(n.name) = toLower(item.name)
        SET n.stock = item.stock,
            n.stock_status = item.stock_status
        RETURN count(n) AS cnt
        """
        r1 = session.run(q1, items=items).single()["cnt"]
        print(f"Phase 1 (Exact SKU / Name): updated {r1} nodes.")

        # Step 2: Match remaining hardware nodes by normalized clean name
        # Build clean name map
        clean_map = {item["clean_name"]: item for item in items if item["clean_name"]}
        
        q2_fetch = """
        MATCH (n)
        WHERE n.stock IS NULL
          AND NOT n:Brand AND NOT n:Socket AND NOT n:RAMType AND NOT n:FormFactor 
          AND NOT n:StorageInterface AND NOT n:PCIeInterface AND NOT n:GPUManufacturer 
          AND NOT n:ConnectionType AND NOT n:User AND NOT n:ChatSession
        RETURN elementId(n) AS eid, n.name AS name
        """
        records = list(session.run(q2_fetch))
        
        fuzzy_updates = []
        for rec in records:
            c = clean_name(rec["name"])
            if c in clean_map:
                it = clean_map[c]
                fuzzy_updates.append({
                    "eid": rec["eid"],
                    "stock": it["stock"],
                    "stock_status": it["stock_status"]
                })
        
        if fuzzy_updates:
            q2_update = """
            UNWIND $updates AS up
            MATCH (n) WHERE elementId(n) = up.eid
            SET n.stock = up.stock,
                n.stock_status = up.stock_status
            RETURN count(n) AS cnt
            """
            r2 = session.run(q2_update, updates=fuzzy_updates).single()["cnt"]
            print(f"Phase 2 (Normalized Name): updated {r2} additional nodes.")

        # Step 3: Default stock for remaining hardware nodes (if any) so no hardware node has NULL stock
        q3_default = """
        MATCH (n)
        WHERE n.stock IS NULL
          AND (n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:Storage OR n:PSU OR n:Case OR n:Cooler)
        SET n.stock = 10,
            n.stock_status = 'Còn hàng'
        RETURN count(n) AS cnt
        """
        r3 = session.run(q3_default).single()["cnt"]
        print(f"Phase 3 (Fallback default for remaining components): {r3} nodes.")

        # Final Summary
        res_summary = session.run("""
        MATCH (n)
        WHERE (n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:Storage OR n:PSU OR n:Case OR n:Cooler)
        RETURN count(n) AS total_components,
               sum(CASE WHEN n.stock > 0 THEN 1 ELSE 0 END) AS in_stock,
               sum(CASE WHEN n.stock <= 0 THEN 1 ELSE 0 END) AS out_of_stock
        """)
        s = res_summary.single()
        print(f"\nFinal Hardware Inventory in Neo4j:")
        print(f"- Total Components: {s['total_components']}")
        print(f"- In Stock (Còn hàng): {s['in_stock']}")
        print(f"- Out of Stock (Hết hàng): {s['out_of_stock']}")

    driver.close()

if __name__ == "__main__":
    run_sync()
