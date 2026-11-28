"""
Script xuat toan bo do thi tri thuc (Knowledge Graph) tu Neo4j thanh file Cypher portable.
File nay co the duoc dung de nap vao Neo4j Desktop (Local) hoac Neo4j AuraDB (Cloud).
"""
import os
import json
from neo4j import GraphDatabase

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USERNAME", "neo4j")
NEO4J_PWD = os.getenv("NEO4J_PASSWORD", "hung2004@")

OUTPUT_CYPHER = os.path.join(os.path.dirname(__file__), "neo4j_knowledge_export.cypher")

def escape_val(v):
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, list):
        items = [escape_val(x) for x in v]
        return "[" + ", ".join(items) + "]"
    if isinstance(v, dict):
        pairs = [f"`{k}`: {escape_val(val)}" for k, val in v.items()]
        return "{" + ", ".join(pairs) + "}"
    # String
    s = str(v).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "")
    return f'"{s}"'

def main():
    print(f"Connecting to Neo4j at {NEO4J_URI}...")
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PWD))

    with driver.session() as session:
        # 1. Fetch all nodes
        print("Fetching all nodes...")
        node_res = session.run("""
            MATCH (n)
            RETURN id(n) AS old_id, labels(n) AS labels, properties(n) AS props
        """)
        nodes = list(node_res)
        print(f"Found {len(nodes)} nodes.")

        # 2. Fetch all relationships
        print("Fetching all relationships...")
        rel_res = session.run("""
            MATCH (a)-[r]->(b)
            RETURN id(a) AS source_id, type(r) AS rel_type, properties(r) AS props, id(b) AS target_id
        """)
        rels = list(rel_res)
        print(f"Found {len(rels)} relationships.")

    with open(OUTPUT_CYPHER, "w", encoding="utf-8") as f:
        f.write("// ==========================================================\n")
        f.write("// EXPORTED NEO4J KNOWLEDGE GRAPH FOR KLTN\n")
        f.write(f"// Total Nodes: {len(nodes)} | Total Relationships: {len(rels)}\n")
        f.write("// ==========================================================\n\n")

        # Create nodes with unique temporary id property for linking
        f.write("// --- 1. CREATE NODES ---\n")
        for node in nodes:
            old_id = node["old_id"]
            labels = ":".join(f"`{l}`" for l in node["labels"])
            props = dict(node["props"])
            props["_export_id"] = old_id
            
            # Format properties
            prop_strs = [f"`{k}`: {escape_val(v)}" for k, v in props.items()]
            prop_body = "{" + ", ".join(prop_strs) + "}"
            f.write(f"CREATE (:{labels} {prop_body});\n")

        # Create indexes for linking
        f.write("\n// --- 2. CREATE RELATIONSHIPS ---\n")
        for rel in rels:
            src = rel["source_id"]
            tgt = rel["target_id"]
            rtype = rel["rel_type"]
            props = dict(rel["props"])
            prop_str = ""
            if props:
                prop_strs = [f"`{k}`: {escape_val(v)}" for k, v in props.items()]
                prop_str = " {" + ", ".join(prop_strs) + "}"
            
            f.write(
                f"MATCH (a {{_export_id: {src}}}), (b {{_export_id: {tgt}}}) "
                f"CREATE (a)-[:`{rtype}`{prop_str}]->(b);\n"
            )

        # Cleanup temporary export ids
        f.write("\n// --- 3. CLEANUP TEMP IDS ---\n")
        f.write("MATCH (n) REMOVE n._export_id;\n")

    size_mb = round(os.path.getsize(OUTPUT_CYPHER) / (1024 * 1024), 2)
    print(f"Export completed: {OUTPUT_CYPHER} ({size_mb} MB)")

if __name__ == "__main__":
    main()
