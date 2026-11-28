import os
import sys

# Ensure root directory is in sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.services.neo4j_memory_service import (
    is_authenticated_user,
    detect_owned_components,
    check_owned_components_specs,
    save_essential_graph_memory,
    get_user_graph_memory,
    format_user_graph_memory_for_prompt
)
from src.database.connection import neo4j_db

def test_user_authentication_filter():
    print("--- 1. Testing User Authentication Filter ---")
    assert not is_authenticated_user(None), "None should be unauthenticated"
    assert not is_authenticated_user(""), "Empty string should be unauthenticated"
    assert not is_authenticated_user("default_user"), "default_user should be unauthenticated"
    assert not is_authenticated_user("techshop_client"), "techshop_client should be unauthenticated"
    assert not is_authenticated_user("guest_99"), "guest_99 should be unauthenticated"
    assert not is_authenticated_user("anonymous"), "anonymous should be unauthenticated"

    assert is_authenticated_user("1"), "User ID '1' should be authenticated"
    assert is_authenticated_user("user_1"), "User ID 'user_1' should be authenticated"
    assert is_authenticated_user("customer_102"), "User ID 'customer_102' should be authenticated"
    print("✓ is_authenticated_user passed all assertions!")

def test_owned_component_detection():
    print("--- 2. Testing Owned Component Detection ---")
    q1 = "Tôi có sẵn card RTX 3060, tư vấn giúp tôi các món còn lại"
    owned1 = detect_owned_components(q1)
    print(f"Detected from '{q1}': {owned1}")
    assert any("3060" in c.lower() for c in owned1), "Should detect RTX 3060"

    q2 = "Shop có bán RTX 4060 không ạ?"
    owned2 = detect_owned_components(q2)
    print(f"Detected from '{q2}': {owned2}")
    assert len(owned2) == 0, "Should NOT detect store inquiry as user-owned component"

    q3 = "Mình đang dùng nguồn 650w và vỏ case cũ"
    owned3 = detect_owned_components(q3)
    print(f"Detected from '{q3}': {owned3}")
    assert len(owned3) >= 1, "Should detect at least 1 component"
    print("✓ detect_owned_components passed!")

def test_owned_component_clarification():
    print("--- 3. Testing Missing Specs Clarification ---")
    q_vague = "Tôi có nguồn 500w, tư vấn tôi build pc 12 triệu chơi game"
    clarification = check_owned_components_specs(q_vague, ["nguồn 500w"])
    print(f"Clarification output for vague PSU:\n{clarification}")
    assert clarification is not None, "Should prompt for PSU brand / 80 Plus rating"
    assert "80 Plus" in clarification or "Watt" in clarification or "nguồn" in clarification.lower()

    q_full = "Tôi có sẵn card ASUS TUF RTX 3060 12GB và nguồn Corsair CV650 650W Bronze, tư vấn tôi dàn PC 15 triệu"
    clarification_full = check_owned_components_specs(q_full, ["ASUS TUF RTX 3060 12GB", "Corsair CV650 650W Bronze"])
    print(f"Clarification for full specs: {clarification_full}")
    assert clarification_full is None, "Should NOT prompt when specs are sufficient"
    print("✓ check_owned_components_specs passed!")

def test_neo4j_selective_persistence():
    print("--- 4. Testing Neo4j Selective Persistence ---")
    test_uid = "test_user_graph_memory_999"
    test_sid = "test_session_999"

    # Cleanup any previous run
    neo4j_db.execute_query(
        "MATCH (u:User {id: $uid}) OPTIONAL MATCH (u)-[:HAS_SESSION]->(s) DETACH DELETE u, s",
        {"uid": test_uid}
    )

    # A. Test unauthenticated guest -> MUST BE SKIPPED
    res_guest = save_essential_graph_memory(
        user_id="default_user",
        session_id="guest_session",
        query="Tôi cần build pc 20 triệu",
        answer="Dàn PC đề xuất...",
        intent="deep_consultation",
        budget_vnd=20000000
    )
    assert res_guest.get("status") == "skipped", "Guest must be skipped"
    print("✓ Guest memory persistence correctly skipped!")

    # B. Test authenticated user -> PERSIST ESSENTIAL MEMORY ONLY
    res_user = save_essential_graph_memory(
        user_id=test_uid,
        session_id=test_sid,
        query="Tôi có sẵn card RTX 3060, tư vấn dàn PC 15 triệu",
        answer="Báo cáo đề xuất...",
        intent="deep_consultation",
        budget_vnd=15000000,
        components=["Core i5-12400F", "B760M GAMING", "RAM Corsair 16GB"],
        owned_components=["Card RTX 3060"]
    )
    print("Save result:", res_user)
    assert res_user.get("status") == "success"

    # Query back to verify nodes in Neo4j
    check_records = neo4j_db.execute_query("""
        MATCH (u:User {id: $uid})-[:HAS_SESSION]->(s:ChatSession {id: $sid})
        OPTIONAL MATCH (u)-[:OWNS_COMPONENT]->(owned)
        OPTIONAL MATCH (s)-[:RECOMMENDED]->(rec)
        RETURN u.id as user_id, 
               u.preferred_budget as budget, 
               s.title as session_title,
               s.summary as session_summary,
               collect(DISTINCT owned.name) as owned_parts,
               collect(DISTINCT rec.name) as recommended_parts
    """, {"uid": test_uid, "sid": test_sid})

    assert len(check_records) > 0, "User and ChatSession nodes must exist in Neo4j"
    rec = check_records[0]
    print(f"Verified Neo4j Record: {rec}")
    assert rec["user_id"] == test_uid
    assert rec["budget"] == 15000000
    assert len(rec["owned_parts"]) > 0, "Must have linked owned component"

    # Test retrieval function
    mem = get_user_graph_memory(test_uid)
    print("Retrieved memory:", mem)
    assert mem.get("user_id") == test_uid
    assert len(mem.get("owned_components", [])) > 0
    assert len(mem.get("sessions", [])) > 0

    prompt_ctx = format_user_graph_memory_for_prompt(test_uid)
    print(f"Formatted prompt context:\n{prompt_ctx}")
    assert "THÔNG TIN KHÁCH HÀNG TỪ KNOWLEDGE GRAPH" in prompt_ctx

    # Cleanup test nodes
    neo4j_db.execute_query(
        "MATCH (u:User {id: $uid}) OPTIONAL MATCH (u)-[:HAS_SESSION]->(s) DETACH DELETE u, s",
        {"uid": test_uid}
    )
    # Cleanup any custom component created during test
    neo4j_db.execute_query("MATCH (c:CustomComponent {name: 'Card RTX 3060'}) DETACH DELETE c")

    print("✓ Neo4j selective persistence and retrieval verified cleanly!")

if __name__ == "__main__":
    test_user_authentication_filter()
    test_owned_component_detection()
    test_owned_component_clarification()
    test_neo4j_selective_persistence()
    print("\n🎉 ALL TESTS PASSED SUCCESSFULLY!")
