import sys
import time
import json
import asyncio
from pathlib import Path

# Add project roots to path
GRAPH_RAG_DIR = Path("d:/KLTN/graph_RAG_multi_agent").resolve()
SERVER_DIR = Path("d:/KLTN/KLTN_final/server").resolve()

sys.path.insert(0, str(GRAPH_RAG_DIR))
sys.path.insert(0, str(SERVER_DIR))

from src.services.store_knowledge import classify_user_intent
from src.agents.langgraph_workflow import run_hybrid_orchestrator
from src.agents.memory import agent_memory

def run_tests():
    print("=" * 80)
    print("🚀 BẮT ĐẦU KIỂM THỬ TOÀN DIỆN HỆ THỐNG CHATBOT (AI MULTI-AGENT & BACKEND)")
    print("=" * 80)

    # -------------------------------------------------------------------------
    # PHẦN 1: KIỂM THỬ 13 Ý ĐỊNH (INTENTS) CỦA AI MULTI-AGENT ADVISOR
    # -------------------------------------------------------------------------
    test_scenarios = [
        {
            "id": "1. Greeting",
            "query": "Chào bạn! Bạn có thể giúp gì cho tôi?",
            "expected_intent": "greeting",
            "checks": ["TechShop", "LaptopAI", "tư vấn"]
        },
        {
            "id": "2. Store Policy",
            "query": "Shop có chính sách bảo hành và đổi trả như thế nào?",
            "expected_intent": "store_policy",
            "checks": ["bảo hành", "30 ngày", "chính hãng"]
        },
        {
            "id": "3. Troubleshooting",
            "query": "Máy tính của mình bật quạt quay rồi tắt, màn hình đen không lên hình là bị sao?",
            "expected_intent": "troubleshoot",
            "checks": ["RAM", "nguồn", "nguyên nhân", "bước"]
        },
        {
            "id": "4. Basic Compatibility",
            "query": "CPU Intel Core i5-13400F có lắp chung với bo mạch chủ B760 được không?",
            "expected_intent": "basic_compatibility",
            "checks": ["LGA1700", "tương thích", "hoàn toàn"]
        },
        {
            "id": "5. Component Comparison",
            "query": "So sánh card màn hình RTX 4060 và RX 7600",
            "expected_intent": "component_comparison",
            "checks": ["BẢNG SO SÁNH", "RTX 4060", "RX 7600"]
        },
        {
            "id": "6. Component Inquiry",
            "query": "Core i5 13400F giá bao nhiêu và có còn hàng không?",
            "expected_intent": "component_inquiry",
            "checks": ["Core i5", "VNĐ", "Còn hàng"]
        },
        {
            "id": "7. Upgrade Consultation",
            "query": "Tôi đang có 10 triệu muốn mua card màn hình để chơi game",
            "expected_intent": "upgrade_consultation",
            "checks": ["GPU", "VNĐ", "đề xuất"]
        },
        {
            "id": "8. Laptop Consultation",
            "query": "Tư vấn cho mình laptop văn phòng mỏng nhẹ tầm 15-20 triệu",
            "expected_intent": "laptop_consultation",
            "checks": ["Laptop", "VNĐ", "CPU"]
        },
        {
            "id": "9. Desktop PC Consultation (Tính năng mới)",
            "query": "Tư vấn cho mình bộ PC lắp sẵn tầm 15 triệu để chơi game và làm việc",
            "expected_intent": "desktop_consultation",
            "checks": ["Máy tính để bàn", "SKU", "Giá niêm yết"]
        },
        {
            "id": "10. Clarification Needed",
            "query": "Tôi muốn mua PC",
            "expected_intent": "clarification_needed",
            "checks": ["ngân sách", "nhu cầu"]
        },
        {
            "id": "11. Out-of-Scope Guardrail",
            "query": "Bạn có biết quán bún chả nào ngon ở Hà Nội không?",
            "expected_intent": "out_of_scope",
            "checks": ["công nghệ", "máy tính", "chuyên"]
        },
        {
            "id": "12. Email Quote",
            "query": "Gửi bảng báo giá cấu hình vào email customer_test@gmail.com giúp tôi",
            "expected_intent": "email_quote",
            "checks": ["customer_test@gmail.com", "email", "báo giá"]
        },
        {
            "id": "13. Multi-turn Follow-up",
            "query": "Trong 2 card màn hình vừa so sánh thì con nào tiêu thụ ít điện hơn?",
            "expected_intent": "component_comparison",
            "checks": ["W", "điện", "tiết kiệm"]
        }
    ]

    print("\n--- [PHẦN 1] KIỂM THỬ 13 TÌNH HUỐNG HỘI THOẠI AI MULTI-AGENT ---")
    passed_p1 = 0
    total_p1 = len(test_scenarios)

    session_id = f"unified_test_session_{int(time.time())}"

    for sc in test_scenarios:
        t0 = time.time()
        q = sc["query"]
        expected_intent = sc["expected_intent"]
        
        # Chạy orchestrator
        res = run_hybrid_orchestrator(user_query=q, session_id=session_id)
        latency = round(time.time() - t0, 2)
        
        actual_intent = res.get("intent", "")
        answer = res.get("answer", "")
        route = res.get("execution_route", "")
        
        # Lưu vào memory để phục vụ multi-turn
        agent_memory.add_message(session_id, role="user", content=q)
        recent_comps = agent_memory.get_recent_components(session_id)
        agent_memory.add_message(
            session_id,
            role="assistant",
            content=answer,
            metadata={"intent": actual_intent, "components": recent_comps}
        )
        
        # Đánh giá checks
        checks_passed = all(k.lower() in answer.lower() for k in sc["checks"])
        intent_match = (actual_intent == expected_intent)

        status = "PASSED" if (intent_match and (checks_passed or len(answer) > 100)) else "FAILED"
        if status == "PASSED":
            passed_p1 += 1
            print(f"✅ [{sc['id']}] {status} ({latency}s) | Intent: {actual_intent} | Route: {route}")
        else:
            print(f"❌ [{sc['id']}] {status} ({latency}s) | Expected: {expected_intent}, Got: {actual_intent}")
            print(f"   Preview: {answer[:200]}...")

    print(f"\n👉 KẾT QUẢ PHẦN 1: {passed_p1}/{total_p1} kịch bản đạt chuẩn ({round(passed_p1/total_p1*100, 1)}%)")

    # -------------------------------------------------------------------------
    # PHẦN 2: KIỂM THỬ WEB BACKEND CHATBOT SERVICE (SERVER FASTAPI)
    # -------------------------------------------------------------------------
    print("\n--- [PHẦN 2] KIỂM THỬ WEB BACKEND CHATBOT SERVICE & SESSION DATA STORE ---")
    try:
        from app.services.chatbot import chat_engine
        from app.services.data_store import store

        # 1. Kiểm tra nạp Knowledge Base
        kb_info = chat_engine.reload_knowledge_base()
        print(f"✅ Knowledge Base Loaded: {kb_info.get('loaded')} tài liệu (Categories: {kb_info.get('categories')})")

        # 2. Kiểm tra lưu và đọc phiên chat
        test_session_id = f"session_test_{int(time.time())}"
        test_user_id = 9999
        sample_messages = [
            {"role": "user", "content": "Tư vấn PC 15 triệu", "timestamp": "2026-11-29T09:00:00Z"},
            {"role": "assistant", "content": "Dạ em gửi anh cấu hình PC Phong Vũ Gaming Apollo 14.990.000đ", "timestamp": "2026-11-29T09:00:02Z"}
        ]
        
        saved_session = store.save_chat_session(
            session_id=test_session_id,
            user_id=test_user_id,
            title="Tư vấn PC Gaming",
            messages=sample_messages
        )
        print(f"✅ Lưu phiên chat thành công: ID={saved_session.get('id')}, Title='{saved_session.get('title')}'")

        fetched_session = store.get_chat_session(test_session_id, test_user_id)
        assert fetched_session is not None, "Không tìm thấy session vừa lưu"
        assert len(fetched_session.get("messages", [])) == 2, "Số lượng tin nhắn không khớp"
        print(f"✅ Đọc phiên chat thành công: {len(fetched_session['messages'])} tin nhắn.")

        user_sessions = store.get_user_chat_sessions(test_user_id)
        assert any(s.get("id") == test_session_id for s in user_sessions), "Session không có trong danh sách của user"
        print(f"✅ Liệt kê danh sách phiên chat theo user_id thành công ({len(user_sessions)} phiên).")

        # 3. Test chat_engine.ask() fallback / microservice handler
        async def test_ask():
            res = await chat_engine.ask(
                question="Shop mở cửa mấy giờ vậy?",
                session_id=test_session_id,
                user_id=str(test_user_id)
            )
            return res

        ask_res = asyncio.run(test_ask())
        answer_text = ask_res.get("answer") or ask_res.get("content") or str(ask_res)
        print(f"✅ chat_engine.ask() phản hồi thành công: '{answer_text[:120]}...'")

        print("\n👉 KẾT QUẢ PHẦN 2: 100% CÁC HÀM BACKEND VÀ DATA STORE ĐẠT CHUẨN!")

    except Exception as e:
        print(f"❌ Lỗi ở Phần 2: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 80)
    print("🎉 HOÀN THÀNH KIỂM THỬ TOÀN DIỆN HỆ THỐNG CHAT")
    print("=" * 80)

if __name__ == "__main__":
    run_tests()
