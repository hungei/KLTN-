"""
Script nap toan bo do thi tri thuc (Knowledge Graph) vao Neo4j (Local hoac AuraDB).
Cach dung:
    python import_neo4j_graph.py
Hoac chi dinh URI va Password:
    $env:NEO4J_URI="neo4j+s://xxxx.databases.neo4j.io"
    $env:NEO4J_PASSWORD="your_password"
    python import_neo4j_graph.py
"""
import os
import re
import time
from neo4j import GraphDatabase

CYPHER_FILE = os.path.join(os.path.dirname(__file__), "neo4j_knowledge_export.cypher")

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PWD = os.getenv("NEO4J_PASSWORD", "hung2004@")

def run_import():
    if not os.path.exists(CYPHER_FILE):
        print(f"Error: Khong tim thay file {CYPHER_FILE}")
        return

    print(f"=== BAT DAU NAP KNOWLEDGE GRAPH VAO NEO4J ===")
    print(f"Target URI : {NEO4J_URI}")
    print(f"User       : {NEO4J_USER}")
    print(f"Source file: {CYPHER_FILE} ({round(os.path.getsize(CYPHER_FILE)/(1024*1024), 2)} MB)")

    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PWD))

    with open(CYPHER_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    # Split statements by semicolon at the end of line
    statements = [stmt.strip() for stmt in content.split(";\n") if stmt.strip() and not stmt.strip().startswith("//")]

    print(f"Tong so cau lenh can thuc thi: {len(statements)}")

    # Step 1: Create an index on _export_id to make relationship matching fast
    with driver.session() as session:
        try:
            session.run("CREATE INDEX export_id_idx IF NOT EXISTS FOR (n:Node) ON (n._export_id)")
        except Exception:
            pass

    t0 = time.time()
    batch_size = 500
    success_count = 0

    with driver.session() as session:
        for i, stmt in enumerate(statements):
            if stmt.startswith("//"):
                continue
            try:
                session.run(stmt)
                success_count += 1
            except Exception as e:
                # print first few errors if any
                if success_count < 5 or i % 500 == 0:
                    print(f"Warning at stmt {i}: {e}")

            if (i + 1) % 500 == 0 or (i + 1) == len(statements):
                elapsed = round(time.time() - t0, 1)
                print(f"  Da xu ly {i + 1}/{len(statements)} cau lenh ({elapsed}s)...")

    # Drop index if created
    with driver.session() as session:
        try:
            session.run("DROP INDEX export_id_idx IF EXISTS")
        except Exception:
            pass

        count_res = session.run("MATCH (n) RETURN count(n) AS node_count")
        node_count = count_res.single()["node_count"]
        rel_res = session.run("MATCH ()-[r]->() RETURN count(r) AS rel_count")
        rel_count = rel_res.single()["rel_count"]

    print(f"\n HOAN TAT NAP GRAPH THANH CONG!")
    print(f"Tong so Node trong CSDL: {node_count}")
    print(f"Tong so Quan he (Relationships): {rel_count}")
    print(f"Tong thoi gian: {round(time.time() - t0, 2)}s")

if __name__ == "__main__":
    run_import()
