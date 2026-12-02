"""
Automated CI/CD Verification Suite for AI Advisor Audit Fixes & Intelligence Upgrades.
Chạy hoàn toàn độc lập (không yêu cầu Neo4j/MongoDB/API key thật) để đảm bảo GitHub Actions CI luôn xanh và chính xác.
"""
import os
from pathlib import Path
import unittest

os.environ["NEO4J_SKIP_INIT_CONNECT"] = "true"


def test_memory_session_isolation_no_cross_user_leakage():
    """Đảm bảo ngân sách, lịch sử và build context của User A tuyệt đối không rò rỉ sang User B."""
    from src.agents.memory import BuildContextMemory

    mem = BuildContextMemory()
    mem.set_last_budget("user_A", 35_000_000)
    mem.add_message("user_A", "user", "Build PC 35 triệu")
    mem.add_message("user_A", "assistant", "Đề xuất cấu hình RTX 4070", metadata={"components": ["RTX 4070"]})
    mem.update_build_context("user_A", {"GPU": "RTX 4070", "CPU": "Ryzen 5 7500F"})
    mem.set_pending_clarification("user_A", "Build PC gaming")

    # User B là phiên hoàn toàn mới -> không được kế thừa bất kỳ dữ liệu nào từ User A hay default_user
    assert mem.get_last_budget("user_B") is None
    assert mem.get_build_context("user_B") == {}
    assert mem.get_last_bot_message("user_B") is None
    assert mem.get_recent_components("user_B") == []
    assert mem.get_conversation_context_str("user_B") == ""

    # Xóa phiên user_A phải xóa luôn pending_clarifications
    mem.clear_session("user_A")
    assert mem.get_pending_clarification("user_A") is None
    assert mem.get_last_budget("user_A") is None


def test_memory_lru_eviction_and_history_cap():
    """Đảm bảo BuildContextMemory tự giới hạn số lượng tin nhắn và số phiên tránh tràn RAM."""
    from src.agents.memory import BuildContextMemory

    mem = BuildContextMemory()
    mem.MAX_SESSIONS = 3
    mem.MAX_HISTORY_PER_SESSION = 5

    for i in range(10):
        mem.add_message("sess_1", "user", f"msg {i}")
    assert len(mem.get_history("sess_1", limit=100)) == 5

    for s in ["sess_2", "sess_3", "sess_4", "sess_5"]:
        mem.set_last_budget(s, 20_000_000)
    assert len(mem._session_last_access) <= 3


def test_embedding_service_provider_targets_3072_dims(monkeypatch):
    """Đảm bảo GOOGLE_API_KEY vẫn chọn gemini_openai_compat (3072 dims khớp Neo4j Vector Index)."""
    from src.services.embedding_service import _detect_api_provider, _NEO4J_VECTOR_DIM

    monkeypatch.setenv("GOOGLE_API_KEY", "test_google_key")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert _detect_api_provider() == "gemini_openai_compat"
    assert _NEO4J_VECTOR_DIM == 3072


def test_advisor_intelligence_multi_intent_and_upgrade_insights():
    """Kiểm thử lớp Advisor Intelligence: phân tích FPS, lộ trình nâng cấp, trả góp 0% và gợi ý tiếp theo."""
    from src.services.advisor_intelligence import enrich_advisor_response

    raw_table = (
        "| STT | Linh kiện | Tên sản phẩm | Đơn giá |\n"
        "|---|---|---|---|\n"
        "| 1 | CPU | AMD Ryzen 5 7500F | 3,990,000 |\n"
        "| 2 | GPU | ASUS Dual RTX 4070 12GB | 15,500,000 |\n"
        "| **TỔNG CỘNG** | | | **24,000,000 VND** |"
    )
    build_ctx = {
        "CPU": "AMD Ryzen 5 7500F",
        "Mainboard": "MSI PRO B650M-P AM5 DDR5",
        "GPU": "ASUS Dual RTX 4070 12GB",
        "RAM": "16GB DDR5 5600MHz",
        "PSU": "MSI MAG A750GL 750W 80 Plus Gold",
    }

    enriched = enrich_advisor_response(
        user_query="Build PC 24 triệu chơi game 2K, cho hỏi bên shop có trả góp 0% và bảo hành thế nào?",
        answer=raw_table,
        intent="deep_consultation",
        budget_vnd=24_000_000,
        build_context=build_ctx,
        execution_route="hybrid_langgraph",
    )

    assert "Phân tích Hiệu năng thực tế & Lộ trình nâng cấp" in enriched
    assert "Nền tảng AM5" in enriched
    assert "Dư địa Nguồn (750W)" in enriched
    assert "Trả góp 0% lãi suất" in enriched
    assert "2,000,000 VNĐ/tháng" in enriched  # 24,000,000 / 12
    assert "Bảo hành chính hãng" in enriched
    assert "Gợi ý bước tiếp theo" in enriched


def test_advisor_intelligence_respects_clarification_and_greeting():
    """Không chèn khối phân tích/gợi ý thừa vào lời chào hoặc câu hỏi làm rõ."""
    from src.services.advisor_intelligence import enrich_advisor_response

    out_greet = enrich_advisor_response("Xin chào", "Chào bạn!", intent="greeting")
    assert out_greet == "Chào bạn!"

    out_clar = enrich_advisor_response(
        "Build PC",
        "Bạn cho mình biết ngân sách nhé?",
        intent="deep_consultation",
        execution_route="clarification_first",
    )
    assert out_clar == "Bạn cho mình biết ngân sách nhé?"


def test_internal_sync_token_protection(monkeypatch=None):
    """Kiểm thử cơ chế bảo vệ endpoint /api/v1/sync/* bằng INTERNAL_SYNC_TOKEN."""
    from fastapi import HTTPException
    from src.main import _verify_internal_sync_token

    prev = os.environ.get("INTERNAL_SYNC_TOKEN")
    os.environ["INTERNAL_SYNC_TOKEN"] = "super_secret_sync_123"
    try:
        _verify_internal_sync_token("super_secret_sync_123")  # Hợp lệ -> không lỗi
        raised_403 = False
        try:
            _verify_internal_sync_token("wrong_token")
        except HTTPException as exc:
            raised_403 = (exc.status_code == 403)
        assert raised_403, "Token sai phải bị chặn với mã 403"
    finally:
        if prev is None:
            os.environ.pop("INTERNAL_SYNC_TOKEN", None)
        else:
            os.environ["INTERNAL_SYNC_TOKEN"] = prev


def test_langgraph_singleton_cache():
    """Đảm bảo StateGraph được cache thay vì compile lại trên mỗi request."""
    from src.agents.langgraph_workflow import build_hybrid_orchestrator

    g1 = build_hybrid_orchestrator(use_cache=True)
    g2 = build_hybrid_orchestrator(use_cache=True)
    assert g1 is g2


def test_nginx_observatory_api_route_precedes_store_api():
    """Đảm bảo file nginx_kltn.conf đặt /api/v1/observatory/ (port 8000) trước /api/ (port 5000)."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    nginx_conf = repo_root / "deploy" / "nginx_kltn.conf"
    assert nginx_conf.exists()
    content = nginx_conf.read_text(encoding="utf-8")
    idx_obs = content.find("location /api/v1/observatory/ {")
    idx_api = content.find("location /api/ {")
    assert idx_obs != -1, "Thiếu location /api/v1/observatory/ trong nginx_kltn.conf"
    assert idx_api != -1
    assert idx_obs < idx_api, "/api/v1/observatory/ phải đứng trước /api/"


def test_troubleshoot_screen_stripes_intent_and_diagnosis():
    """Đảm bảo câu hỏi tự nhiên 'màn hình của tôi bị sọc nhiều là bị gì' đi đúng nhánh troubleshoot."""
    from src.services.store_knowledge import classify_user_intent, diagnose_hardware_symptom

    q = "màn hình của tôi bị sọc nhiều là bị gì"
    assert classify_user_intent(q) == "troubleshoot"
    diag = diagnose_hardware_symptom(q)
    assert diag is not None
    assert diag["id"] == "ERR_SCREEN_STRIPES_ARTIFACT"


def test_natural_ddr4_keyword_extraction():
    """Đảm bảo 'Tôi muốn mua ram ddr 4' trích đúng danh mục RAM và từ khóa DDR4."""
    from src.agents.nodes.fast_lane_nodes import _extract_category_and_keywords

    cat, budget, kw = _extract_category_and_keywords("Tôi muốn mua ram ddr 4")
    assert cat == "RAM"
    assert kw is not None and kw.upper() == "DDR4"


def test_conversational_psu_query_does_not_leak_sentence_as_keyword():
    """Đảm bảo 'Vậy cho tôi vài bộ nguồn phù hợp đi' trả cat=PSU và keyword=None (không in cả câu làm từ khóa)."""
    from src.agents.nodes.fast_lane_nodes import _extract_category_and_keywords

    cat, budget, kw = _extract_category_and_keywords("Vậy cho tôi vài bộ nguồn phù hợp đi")
    assert cat == "PSU"
    assert kw is None


def test_semantic_router_contextual_rewrite_and_sanitization():
    """Kiểm thử Semantic Router v2: viết lại câu có đại từ + sửa chính tả + lọc JSON bọc <think>."""
    from src.services.semantic_router import route_and_rewrite_with_llm

    def fake_llm(_prompt: str) -> str:
        return (
            "<think>Khách hỏi về RTX 4060 Ti với nguồn 500W</think>\n"
            "```json\n"
            "{\n"
            '  "rewritten_query": "Card đồ họa RTX 4060 Ti lắp nguồn 500W có đủ công suất và ổn định không?",\n'
            '  "intent": "basic_compatibility",\n'
            '  "confidence": 0.96,\n'
            '  "entities": {\n'
            '    "category": "psu",\n'
            '    "components": ["RTX 4060 Ti", "Nguồn 500W", "con này"],\n'
            '    "keyword": "500W",\n'
            '    "budget_vnd": null\n'
            "  }\n"
            "}\n"
            "```"
        )

    res = route_and_rewrite_with_llm(
        query="Vậy còn này lắp nguốn 500W có ổn không",
        conversation_context="Trợ lý: Mình khuyên dùng RTX 4060 Ti 8GB (yêu cầu nguồn từ 550W).",
        recent_components=["RTX 4060 Ti 8GB"],
        llm_callable=fake_llm,
    )
    assert res is not None
    assert res["intent"] == "basic_compatibility"
    assert "RTX 4060 Ti" in res["rewritten_query"]
    assert res["extracted_entities"]["category"] == "PSU"
    assert "con này" not in res["extracted_entities"]["components"]
    assert "RTX 4060 Ti" in res["extracted_entities"]["components"]


def test_semantic_router_graceful_fallback_on_invalid_json():
    """Đảm bảo Semantic Router trả None an toàn (để fallback rule-based) nếu LLM trả chuỗi lỗi."""
    from src.services.semantic_router import route_and_rewrite_with_llm

    res = route_and_rewrite_with_llm(
        query="Build PC 20 triệu",
        llm_callable=lambda _p: "not valid json at all",
    )
    assert res is None


def test_psu_compatibility_check_with_context():
    """Đảm bảo 'Lắp RTX 4060 Ti 8GB vào nguồn 650W có đủ không?' trả kết luận ĐỦ TẢI AN TOÀN thay vì CHƯA ĐỦ THÔNG SỐ."""
    from src.agents.nodes.fast_lane_nodes import node_basic_compatibility_handler

    res = node_basic_compatibility_handler({
        "user_query": "Lắp RTX 4060 Ti 8GB vào nguồn 650W có đủ không?",
        "session_id": "test_psu_sess",
        "metadata": {"extracted_entities": {"components": ["RTX 4060 Ti 8GB", "Nguồn 650W"]}},
    })
    assert res.get("execution_route") == "langgraph_psu_compatibility"
    compat = res.get("compatibility_result", {})
    assert compat.get("is_compatible") is True
    assert any("650W" in r for r in compat.get("passed_rules", []))


def test_neo4j_read_cache_detection():
    """Đảm bảo Neo4jConnection phân biệt chính xác truy vấn đọc (cache) vs ghi (invalidate), kể cả từ chứa 'SET' như CHIPSET."""
    from src.database.connection import Neo4jConnection

    assert Neo4jConnection._is_read_only_query("MATCH (n:GPU) RETURN n") is True
    assert Neo4jConnection._is_read_only_query("MATCH (m:Mainboard) WHERE m.chipset = 'B760' RETURN m") is True
    assert Neo4jConnection._is_read_only_query("MERGE (n:GPU {sku: $sku}) SET n.price = 100") is False
    assert Neo4jConnection._is_read_only_query("MATCH (n:GPU) DETACH DELETE n") is False


def test_troubleshoot_screen_stripes_routing_and_diagnosis():
    """Đảm bảo câu hỏi triệu chứng như 'màn hình của tôi bị sọc nhiều là bị gì' vào đúng luồng chẩn đoán sự cố."""
    from src.services.store_knowledge import classify_user_intent, diagnose_hardware_symptom

    q = "màn hình của tôi bị sọc nhiều là bị gì"
    assert classify_user_intent(q) == "troubleshoot"
    diag = diagnose_hardware_symptom(q)
    assert diag is not None
    assert diag["id"] == "ERR_SCREEN_STRIPES_ARTIFACT"


def test_natural_keyword_extraction_ram_ddr_4():
    """Đảm bảo câu tự nhiên 'Tôi muốn mua ram ddr 4' trích xuất đúng cat='RAM', keyword='DDR4'."""
    from src.agents.nodes.fast_lane_nodes import _extract_category_and_keywords

    cat, budget, kw = _extract_category_and_keywords("Tôi muốn mua ram ddr 4")
    assert cat == "RAM"
    assert kw is not None and kw.upper() == "DDR4"
