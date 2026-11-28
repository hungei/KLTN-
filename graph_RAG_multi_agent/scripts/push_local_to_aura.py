"""
Script day truc tiep toan bo du lieu Graph tu Neo4j Local len Neo4j Aura Cloud (1 cham).
Toi uu hoa toc do voi UNWIND batching va Temporary Label.
"""
import sys
import time
import os
from collections import defaultdict
from neo4j import GraphDatabase

LOCAL_URI = os.getenv("LOCAL_NEO4J_URI", "bolt://localhost:7687")
LOCAL_USER = os.getenv("LOCAL_NEO4J_USERNAME", "neo4j")
LOCAL_PWD = os.getenv("LOCAL_NEO4J_PASSWORD", "hung2004@")

def push_data(aura_uri: str, aura_pwd: str, aura_user: str = "ffb9d3f6"):
    print("=" * 70)
    print("   CHUYEN TRUC TIEP DU LIEU: NEO4J LOCAL  ===>  NEO4J AURA CLOUD")
    print("=" * 70)
    print(f"[*] Nguon (Local) : {LOCAL_URI} (User: {LOCAL_USER})")
    print(f"[*] Dich (Aura)   : {aura_uri} (User: {aura_user})")

    # 1. Ket noi Local
    try:
        local_driver = GraphDatabase.driver(LOCAL_URI, auth=(LOCAL_USER, LOCAL_PWD))
        with local_driver.session() as s:
            n_count = s.run("MATCH (n) RETURN count(n) AS c").single()["c"]
            r_count = s.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]
        print(f"[+] Ket noi Local thanh cong! Co san {n_count} Nodes va {r_count} Relationships.")
    except Exception as e:
        print(f"[-] Loi ket noi Neo4j Local: {e}")
        return

    # 2. Ket noi Aura Cloud
    try:
        print("\n[*] Dang ket noi toi Neo4j Aura Cloud...")
        aura_driver = GraphDatabase.driver(aura_uri, auth=(aura_user, aura_pwd))
        with aura_driver.session() as s:
            test_c = s.run("RETURN 1 AS ok").single()["ok"]
        print("[+] Ket noi toi Neo4j Aura Cloud thanh cong!")
    except Exception as e:
        print(f"[-] Khong the ket noi toi Aura Cloud! Vui long kiem tra URI va Mat khau: {e}")
        return

    t0 = time.time()

    # 3. Doc Nodes tu Local
    print("\n[*] Buoc 1/3: Dang doc Nodes tu Local...")
    with local_driver.session() as s:
        node_res = s.run("""
            MATCH (n)
            RETURN id(n) AS old_id, labels(n) AS labels, properties(n) AS props
        """)
        nodes = []
        for r in node_res:
            props = dict(r["props"])
            props["_export_id"] = r["old_id"]
            nodes.append({
                "old_id": r["old_id"],
                "labels": list(r["labels"]),
                "props": props
            })
    print(f"[+] Da doc {len(nodes)} nodes tu Local.")

    # 4. Doc Relationships tu Local va gom nhom theo rel_type
    print("[*] Buoc 2/3: Dang doc Relationships tu Local...")
    rels_by_type = defaultdict(list)
    total_rels = 0
    with local_driver.session() as s:
        rel_res = s.run("""
            MATCH (a)-[r]->(b)
            RETURN id(a) AS src, type(r) AS rel_type, properties(r) AS props, id(b) AS tgt
        """)
        for r in rel_res:
            total_rels += 1
            rels_by_type[r["rel_type"]].append({
                "src": r["src"],
                "tgt": r["tgt"],
                "props": dict(r["props"])
            })
    print(f"[+] Da doc {total_rels} relationships thuoc {len(rels_by_type)} loai quan he tu Local.")

    # 5. Ghi sang Aura Cloud
    print("\n[*] Buoc 3/3: Dang ghi sang Neo4j Aura Cloud...")
    with aura_driver.session() as s:
        # Tao index tam tren nhan _AuraSync de match O(1)
        print("  -> Tao chi muc tang toc (temporary index)...")
        try:
            s.run("CREATE INDEX aura_sync_idx IF NOT EXISTS FOR (n:_AuraSync) ON (n._export_id)")
            time.sleep(1)
        except Exception as e:
            print(f"     Note index: {e}")

        # Ghi Nodes theo batch bang UNWIND (gom theo cung set labels)
        print("  -> Dang nap Nodes vao Aura...")
        # Group nodes by labels string
        nodes_by_labels = defaultdict(list)
        for n in nodes:
            lbl_key = ":".join(f"`{lbl}`" for lbl in n["labels"])
            nodes_by_labels[lbl_key].append(n["props"])

        imported_nodes = 0
        for lbl_key, prop_list in nodes_by_labels.items():
            for i in range(0, len(prop_list), 500):
                batch = prop_list[i:i + 500]
                cypher = f"""
                UNWIND $batch AS props
                CREATE (n:_AuraSync:{lbl_key})
                SET n = props
                """
                s.run(cypher, {"batch": batch})
                imported_nodes += len(batch)
                print(f"     Da nap {imported_nodes}/{len(nodes)} nodes...", end="\r")
        print(f"\n[+] Nap hoan tat {imported_nodes} nodes len Aura.")

        # Ghi Relationships theo batch cho tung rel_type
        print("  -> Dang nap Relationships vao Aura...")
        imported_rels = 0
        for rtype, rlist in rels_by_type.items():
            for i in range(0, len(rlist), 1000):
                batch = rlist[i:i + 1000]
                cypher = f"""
                UNWIND $batch AS r
                MATCH (a:_AuraSync {{_export_id: r.src}}), (b:_AuraSync {{_export_id: r.tgt}})
                CREATE (a)-[rel:`{rtype}`]->(b)
                SET rel = r.props
                """
                s.run(cypher, {"batch": batch})
                imported_rels += len(batch)
                print(f"     Da nap {imported_rels}/{total_rels} relationships...", end="\r")
        print(f"\n[+] Nap hoan tat {imported_rels} relationships len Aura.")

        # Don dep nhan _AuraSync va thuoc tinh _export_id
        print("  -> Dang don dep nhan va thuoc tinh tam...")
        s.run("MATCH (n:_AuraSync) REMOVE n:_AuraSync, n._export_id")
        try:
            s.run("DROP INDEX aura_sync_idx IF EXISTS")
        except Exception:
            pass

        cloud_nodes = s.run("MATCH (n) RETURN count(n) AS c").single()["c"]
        cloud_rels = s.run("MATCH ()-[r]->() RETURN count(r) AS c").single()["c"]

    elapsed = round(time.time() - t0, 2)
    print("\n" + "=" * 70)
    print("🎉 DONG BO SANG NEO4J AURA CLOUD HOAN TAT 100%!")
    print(f"[*] Tong so Nodes tren Aura        : {cloud_nodes}")
    print(f"[*] Tong so Relationships tren Aura: {cloud_rels}")
    print(f"[*] Tong thoi gian thuc hien       : {elapsed} giay")
    print("=" * 70)

    # 6. Cap nhat file .env
    env_path = r"d:\KLTN\graph_RAG_multi_agent\.env"
    if os.path.exists(env_path):
        import re
        with open(env_path, "r", encoding="utf-8") as f:
            content = f.read()
        content = re.sub(r'NEO4J_URI=.*', f'NEO4J_URI={aura_uri}', content)
        content = re.sub(r'NEO4J_USERNAME=.*', f'NEO4J_USERNAME={aura_user}', content)
        content = re.sub(r'NEO4J_PASSWORD=.*', f'NEO4J_PASSWORD={aura_pwd}', content)
        with open(env_path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[+] Da tu dong cap nhat {env_path} sang Aura Cloud!")

if __name__ == "__main__":
    if len(sys.argv) >= 3:
        aura_uri = sys.argv[1]
        aura_pwd = sys.argv[2]
        aura_user = sys.argv[3] if len(sys.argv) >= 4 else "ffb9d3f6"
    else:
        aura_uri = "neo4j+s://ffb9d3f6.databases.neo4j.io"
        aura_pwd = "E8tWOdYSN6vtd9o2SB7K53iIKyxKJavrBCVLtP30hEI"
        aura_user = "ffb9d3f6"

    push_data(aura_uri, aura_pwd, aura_user)
