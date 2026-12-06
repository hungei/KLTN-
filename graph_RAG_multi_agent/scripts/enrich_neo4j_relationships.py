"""
Idempotent Neo4j Knowledge Graph Relationship Enrichment Script.
Bo sung day du cac moi quan he cho toan bo san pham tren Neo4j:
  1. (Product)-[:MADE_BY]->(Brand) (khop khong phan biet hoa/thuong voi Brand hien co, tranh trung lap)
  2. (Product)-[:BELONGS_TO_CATEGORY]->(Category)
  3. (RAM)-[:IS_RAM_TYPE]->(RAMType) & (RAM)-[:HAS_FORM_FACTOR]->(FormFactor)
  4. (Storage)-[:USES_INTERFACE]->(StorageInterface) & (Storage)-[:HAS_FORM_FACTOR]->(FormFactor)
  5. (GPU)-[:USES_CHIPSET_FROM]->(GPUManufacturer), (GPU)-[:HAS_PCIe_INTERFACE]->(PCIeInterface), (PSU)-[:SUFFICIENT_FOR]->(GPU)
  6. (Case)-[:SUPPORTS_MAINBOARD]->(FormFactor)
  7. (Laptop/Desktop)-[:USES_CPU_BRAND]->(Brand), [:HAS_GPU_CHIPSET]->(GPUManufacturer), [:USES_RAM_TYPE]->(RAMType)
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

from src.database.connection import neo4j_db

KNOWN_BRANDS = [
    ("ASUS", ["asus", "rog", "tuf", "proart", "zenbook", "vivobook"]),
    ("MSI", ["msi", "katana", "cyborg", "thin", "prestige", "modern", "stealth", "raider", "ventus"]),
    ("Gigabyte", ["gigabyte", "aorus", "aero"]),
    ("ASRock", ["asrock"]),
    ("Intel", ["intel", "core i", "core ultra", "xeon", "pentium", "celeron"]),
    ("AMD", ["amd", "ryzen", "radeon", "athlon"]),
    ("NVIDIA", ["nvidia", "geforce", "rtx", "gtx"]),
    ("Corsair", ["corsair", "vengeance", "dominator"]),
    ("Kingston", ["kingston", "fury"]),
    ("Samsung", ["samsung", "odyssey"]),
    ("Crucial", ["crucial"]),
    ("WD", ["western digital", "wd ", "wd_black", "wd blue", "wd green", "wd red"]),
    ("Seagate", ["seagate", "barracuda", "ironwolf"]),
    ("Kioxia", ["kioxia"]),
    ("ADATA", ["adata", "xpg"]),
    ("Lexar", ["lexar"]),
    ("Apacer", ["apacer"]),
    ("TeamGroup", ["teamgroup", "t-force", "tforce"]),
    ("G.Skill", ["g.skill", "gskill", "trident", "ripjaws"]),
    ("Deepcool", ["deepcool"]),
    ("Cooler Master", ["cooler master"]),
    ("ID-Cooling", ["id-cooling", "id cooling"]),
    ("Thermalright", ["thermalright"]),
    ("Jonsbo", ["jonsbo"]),
    ("NZXT", ["nzxt"]),
    ("Noctua", ["noctua"]),
    ("Xigmatek", ["xigmatek"]),
    ("Montech", ["montech"]),
    ("Antec", ["antec"]),
    ("Seasonic", ["seasonic"]),
    ("SilverStone", ["silverstone"]),
    ("Mik", ["mik "]),
    ("AIGO", ["aigo"]),
    ("ZOTAC", ["zotac"]),
    ("GALAX", ["galax"]),
    ("Inno3D", ["inno3d"]),
    ("Colorful", ["colorful", "igame"]),
    ("Sapphire", ["sapphire"]),
    ("PowerColor", ["powercolor"]),
    ("Dell", ["dell", "inspiron", "vostro", "latitude", "xps", "alienware"]),
    ("HP", ["hp ", "pavilion", "envy", "victus", "omen", "probook", "elitebook"]),
    ("Lenovo", ["lenovo", "thinkpad", "ideapad", "legion", "loq", "yoga", "thinkbook"]),
    ("Acer", ["acer", "nitro", "predator", "aspire", "swift"]),
    ("LG", ["lg ", "lg gram", "ultragear"]),
    ("Apple", ["apple", "macbook", "imac"]),
    ("ViewSonic", ["viewsonic"]),
    ("AOC", ["aoc"]),
    ("BenQ", ["benq"]),
    ("Philips", ["philips"]),
    ("HKC", ["hkc"]),
    ("Dahua", ["dahua"]),
    ("Xiaomi", ["xiaomi", "redmi"]),
    ("Logitech", ["logitech"]),
    ("Razer", ["razer"]),
    ("SteelSeries", ["steelseries"]),
    ("HyperX", ["hyperx"]),
    ("DareU", ["dareu"]),
    ("E-Dra", ["e-dra", "edra"]),
    ("Fuhlen", ["fuhlen"]),
    ("Rapoo", ["rapoo"]),
    ("Akko", ["akko"]),
    ("Keychron", ["keychron"]),
    ("TP-Link", ["tp-link", "tplink", "archer", "deco"]),
    ("Mercusys", ["mercusys"]),
    ("Tenda", ["tenda"]),
    ("Linksys", ["linksys"]),
    ("Totolink", ["totolink"]),
    ("Microsoft", ["microsoft", "windows", "office 365", "microsoft 365"]),
    ("Kaspersky", ["kaspersky"]),
    ("ESET", ["eset", "nod32"]),
    ("Bkav", ["bkav"]),
    ("Sandisk", ["sandisk"]),
    ("Transcend", ["transcend"]),
    ("Silicon Power", ["silicon power"]),
    ("Netac", ["netac"]),
    ("Orico", ["orico"]),
    ("Ugreen", ["ugreen"]),
    ("Sony", ["sony"]),
    ("JBL", ["jbl"]),
    ("Edifier", ["edifier"]),
]

CATEGORY_LABELS = [
    "CPU", "GPU", "Mainboard", "RAM", "Storage", "PSU", "Case", "Cooler",
    "Laptop", "Desktop", "Monitor", "Keyboard", "Mouse", "Audio",
    "Networking", "Software", "ComponentCombo",
]


def detect_brand(name: str, raw_brand: str | None, existing_brands_lower: dict[str, str]) -> str | None:
    if raw_brand and str(raw_brand).strip():
        rb = str(raw_brand).strip()
        if rb.lower() not in ("unknown", "none", "null", "other", "khác", "n/a", "test"):
            if rb.lower() in existing_brands_lower:
                return existing_brands_lower[rb.lower()]
            return rb
    low = f" {(name or '').lower()} "
    for canonical, kws in KNOWN_BRANDS:
        if any(k in low for k in kws):
            if canonical.lower() in existing_brands_lower:
                return existing_brands_lower[canonical.lower()]
            return canonical
    return None


def main() -> None:
    print("=== START NEO4J KNOWLEDGE GRAPH ENRICHMENT ===")

    # 0. Load existing Brand nodes (case-insensitive map to avoid duplicate Brand nodes)
    brand_rows = neo4j_db.execute_query("MATCH (b:Brand) WHERE b.name IS NOT NULL RETURN b.name AS name")
    existing_brands: dict[str, str] = {}
    for r in brand_rows:
        nm = str(r["name"]).strip()
        if nm and nm.lower() not in existing_brands:
            existing_brands[nm.lower()] = nm

    # 1. Ensure Category nodes & (Product)-[:BELONGS_TO_CATEGORY]->(Category)
    cat_links = 0
    for cat in CATEGORY_LABELS:
        res = neo4j_db.execute_query(
            f"""
            MERGE (c:Category {{name: $cat}})
            WITH c
            MATCH (p:{cat})
            WHERE p.name IS NOT NULL
              AND coalesce(p.price_vnd, 0) >= 50000
              AND NOT toLower(p.name) CONTAINS 'test'
            MERGE (p)-[r:BELONGS_TO_CATEGORY]->(c)
            RETURN count(r) AS cnt
            """,
            {"cat": cat},
        )
        cat_links += int(res[0]["cnt"]) if res else 0
    print(f"[1/7] BELONGS_TO_CATEGORY linked: {cat_links}")

    # 2. Link ALL products missing MADE_BY -> Brand
    missing_brand_rows = neo4j_db.execute_query(
        """
        MATCH (p)
        WHERE (p:Product OR p:GPU OR p:CPU OR p:Mainboard OR p:RAM OR p:Storage OR p:PSU OR p:Case OR p:Cooler)
          AND NOT (p)-[:MADE_BY]->(:Brand)
          AND p.name IS NOT NULL
          AND coalesce(p.price_vnd, 0) >= 50000
          AND NOT toLower(p.name) CONTAINS 'test'
        RETURN elementId(p) AS eid, p.name AS name, p.brand AS brand
        """
    )
    brand_linked = 0
    for row in missing_brand_rows:
        b_name = detect_brand(row["name"], row.get("brand"), existing_brands)
        if not b_name:
            continue
        existing_brands[b_name.lower()] = b_name
        neo4j_db.execute_query(
            """
            MATCH (p) WHERE elementId(p) = $eid
            MERGE (b:Brand {name: $bname})
            MERGE (p)-[:MADE_BY]->(b)
            SET p.brand = coalesce(p.brand, $bname)
            """,
            {"eid": row["eid"], "bname": b_name},
        )
        brand_linked += 1
    print(f"[2/7] MADE_BY linked for previously unlinked products: {brand_linked} / {len(missing_brand_rows)}")

    # 3. Link RAM -> RAMType & FormFactor
    ram_rows = neo4j_db.execute_query(
        """
        MATCH (r:RAM)
        WHERE r.name IS NOT NULL AND NOT (r)-[:IS_RAM_TYPE]->(:RAMType)
        RETURN elementId(r) AS eid, r.name AS name
        """
    )
    ram_linked = 0
    for row in ram_rows:
        low = row["name"].lower()
        rtype = "DDR5" if "ddr5" in low else ("DDR4" if "ddr4" in low else ("DDR3" if "ddr3" in low else None))
        ff = "SO-DIMM" if ("sodimm" in low or "so-dimm" in low or "laptop" in low) else "DIMM"
        if rtype:
            neo4j_db.execute_query(
                """
                MATCH (r) WHERE elementId(r) = $eid
                MERGE (rt:RAMType {name: $rtype})
                MERGE (f:FormFactor {name: $ff})
                MERGE (r)-[:IS_RAM_TYPE]->(rt)
                MERGE (r)-[:HAS_FORM_FACTOR]->(f)
                SET r.ram_type = coalesce(r.ram_type, $rtype)
                """,
                {"eid": row["eid"], "rtype": rtype, "ff": ff},
            )
            ram_linked += 1
    print(f"[3/7] RAM IS_RAM_TYPE & HAS_FORM_FACTOR linked: {ram_linked}")

    # 4. Link Storage -> StorageInterface & FormFactor
    st_rows = neo4j_db.execute_query(
        """
        MATCH (s:Storage)
        WHERE s.name IS NOT NULL AND NOT (s)-[:USES_INTERFACE]->(:StorageInterface)
        RETURN elementId(s) AS eid, s.name AS name, s.form_factor AS ff
        """
    )
    st_linked = 0
    for row in st_rows:
        low = row["name"].lower()
        if any(k in low for k in ["usb", "di động", "portable", "gắn ngoài", "external"]):
            iface, ff = "USB", "2.5 inch"
        elif any(k in low for k in ["gen5", "gen 5", "pcie 5"]):
            iface, ff = "NVMe PCIe 5.0", "M.2 2280"
        elif any(k in low for k in ["gen4", "gen 4", "pcie 4"]):
            iface, ff = "NVMe PCIe 4.0", "M.2 2280"
        elif any(k in low for k in ["nvme", "m.2", "gen3", "gen 3", "pcie"]):
            iface, ff = "NVMe PCIe 3.0", "M.2 2280"
        else:
            iface = "SATA III"
            ff = "3.5 inch" if ("3.5" in low or "hdd" in low) else "2.5 inch"
        neo4j_db.execute_query(
            """
            MATCH (s) WHERE elementId(s) = $eid
            MERGE (si:StorageInterface {name: $iface})
            MERGE (f:FormFactor {name: $ff})
            MERGE (s)-[:USES_INTERFACE]->(si)
            MERGE (s)-[:HAS_FORM_FACTOR]->(f)
            """,
            {"eid": row["eid"], "iface": iface, "ff": ff},
        )
        st_linked += 1
    print(f"[4/7] Storage USES_INTERFACE & HAS_FORM_FACTOR linked: {st_linked}")

    # 5. Link GPU -> GPUManufacturer, PCIeInterface, and PSU SUFFICIENT_FOR GPU
    gpu_rows = neo4j_db.execute_query(
        """
        MATCH (g:GPU)
        WHERE g.name IS NOT NULL
        RETURN elementId(g) AS eid, g.name AS name, g.recommended_psu_w AS rec_w
        """
    )
    gpu_linked = 0
    for row in gpu_rows:
        low = row["name"].lower()
        mfg = "NVIDIA" if any(k in low for k in ["rtx", "gtx", "geforce", "nvidia", "quadro"]) else (
            "AMD" if any(k in low for k in ["rx ", "radeon", "amd"]) else (
                "Intel" if any(k in low for k in ["arc", "intel"]) else None
            )
        )
        pcie = "PCIe 5.0" if any(k in low for k in ["5090", "5080", "5070", "5060"]) else "PCIe 4.0"
        rec_w = row.get("rec_w")
        if not rec_w:
            if any(k in low for k in ["4090", "5090"]): rec_w = 850
            elif any(k in low for k in ["4080", "5080", "7900 xtx"]): rec_w = 750
            elif any(k in low for k in ["4070 ti", "4070 super", "7900 xt"]): rec_w = 700
            elif any(k in low for k in ["4070", "7800 xt", "7700 xt", "a750", "a770"]): rec_w = 650
            elif any(k in low for k in ["4060", "3060", "7600", "6600"]): rec_w = 550
            else: rec_w = 450
        if mfg:
            neo4j_db.execute_query(
                """
                MATCH (g) WHERE elementId(g) = $eid
                SET g:Product, g.recommended_psu_w = coalesce(g.recommended_psu_w, $rec_w)
                MERGE (m:GPUManufacturer {name: $mfg})
                MERGE (p:PCIeInterface {name: $pcie})
                MERGE (g)-[:USES_CHIPSET_FROM]->(m)
                MERGE (g)-[:HAS_PCIe_INTERFACE]->(p)
                """,
                {"eid": row["eid"], "mfg": mfg, "pcie": pcie, "rec_w": rec_w},
            )
            gpu_linked += 1
    # Sync PSU -[:SUFFICIENT_FOR]-> GPU for all GPUs
    psu_res = neo4j_db.execute_query(
        """
        MATCH (psu:PSU), (g:GPU)
        WHERE coalesce(psu.wattage_w, psu.wattage, 0) >= coalesce(g.recommended_psu_w, 550)
        MERGE (psu)-[r:SUFFICIENT_FOR]->(g)
        RETURN count(r) AS cnt
        """
    )
    print(f"[5/7] GPU chipset/PCIe linked: {gpu_linked}, PSU->GPU SUFFICIENT_FOR total: {psu_res[0]['cnt'] if psu_res else 0}")

    # 6. Link orphan Cases -> SUPPORTS_MAINBOARD -> FormFactor
    case_rows = neo4j_db.execute_query(
        """
        MATCH (c:Case)
        WHERE c.name IS NOT NULL AND NOT (c)-[:SUPPORTS_MAINBOARD]->(:FormFactor)
        RETURN elementId(c) AS eid, c.name AS name
        """
    )
    case_linked = 0
    for row in case_rows:
        low = row["name"].lower()
        ffs = ["Mini-ITX", "Micro-ATX"] if any(k in low for k in ["m100", "m-atx", "matx", "micro", "mini"]) else ["Mini-ITX", "Micro-ATX", "ATX"]
        for ff in ffs:
            neo4j_db.execute_query(
                """
                MATCH (c) WHERE elementId(c) = $eid
                MERGE (f:FormFactor {name: $ff})
                MERGE (c)-[:SUPPORTS_MAINBOARD]->(f)
                """,
                {"eid": row["eid"], "ff": ff},
            )
        case_linked += 1
    print(f"[6/7] Case SUPPORTS_MAINBOARD linked: {case_linked}")

    # 7. Link Laptop & Desktop -> USES_CPU_BRAND, HAS_GPU_CHIPSET, USES_RAM_TYPE
    sys_rows = neo4j_db.execute_query(
        """
        MATCH (s)
        WHERE (s:Laptop OR s:Desktop)
          AND s.name IS NOT NULL
          AND coalesce(s.price_vnd, 0) >= 50000
          AND NOT toLower(s.name) CONTAINS 'test'
        RETURN elementId(s) AS eid, s.name AS name,
               coalesce(s.cpu, '') AS cpu, coalesce(s.gpu, '') AS gpu, coalesce(s.ram, '') AS ram
        """
    )
    sys_links = 0
    for row in sys_rows:
        blob = f"{row['name']} {row['cpu']} {row['gpu']} {row['ram']}".lower()
        cpu_b = "Intel" if any(k in blob for k in ["intel", "core i", "i3-", "i5-", "i7-", "i9-", "core ultra", "ultra 5", "ultra 7", "ultra 9"]) else (
            "AMD" if any(k in blob for k in ["amd", "ryzen", "r5-", "r7-", "r9-"]) else (
                "Apple" if any(k in blob for k in ["apple", "macbook", " m1", " m2", " m3", " m4"]) else None
            )
        )
        gpu_m = "NVIDIA" if any(k in blob for k in ["rtx", "gtx", "geforce", "nvidia"]) else (
            "AMD" if any(k in blob for k in ["radeon", "rx "]) else (
                "Intel" if any(k in blob for k in ["iris", "intel uhd", "intel arc"]) else None
            )
        )
        ram_t = "DDR5" if "ddr5" in blob else ("DDR4" if "ddr4" in blob else None)
        if cpu_b:
            neo4j_db.execute_query(
                "MATCH (s) WHERE elementId(s) = $eid MERGE (b:Brand {name: $cb}) MERGE (s)-[:USES_CPU_BRAND]->(b)",
                {"eid": row["eid"], "cb": cpu_b},
            )
            sys_links += 1
        if gpu_m:
            neo4j_db.execute_query(
                "MATCH (s) WHERE elementId(s) = $eid MERGE (m:GPUManufacturer {name: $gm}) MERGE (s)-[:HAS_GPU_CHIPSET]->(m)",
                {"eid": row["eid"], "gm": gpu_m},
            )
            sys_links += 1
        if ram_t:
            neo4j_db.execute_query(
                "MATCH (s) WHERE elementId(s) = $eid MERGE (rt:RAMType {name: $rt}) MERGE (s)-[:USES_RAM_TYPE]->(rt)",
                {"eid": row["eid"], "rt": ram_t},
            )
            sys_links += 1
    print(f"[7/7] Laptop/Desktop hardware spec relationships linked: {sys_links}")

    # Final Summary
    print("\n=== UPDATED RELATIONSHIP COUNTS ===")
    for r in neo4j_db.execute_query("MATCH ()-[r]->() RETURN type(r) AS rel, count(r) AS cnt ORDER BY cnt DESC"):
        print(f"  {r['rel']}: {r['cnt']}")

    print("\n=== REMAINING ORPHAN REAL PRODUCTS (price >= 50,000, non-test) ===")
    orphans = neo4j_db.execute_query(
        """
        MATCH (n:Product)
        WHERE NOT (n)--() AND coalesce(n.price_vnd, 0) >= 50000 AND NOT toLower(n.name) CONTAINS 'test'
        RETURN labels(n) AS lbls, count(n) AS cnt
        """
    )
    print(f"  Remaining orphans: {orphans or '0 (ZERO ORPHAN PRODUCTS!)'}")


if __name__ == "__main__":
    main()
