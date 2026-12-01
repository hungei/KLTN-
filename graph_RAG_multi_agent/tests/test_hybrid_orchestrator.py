"""
test_hybrid_orchestrator.py
===========================
Kiểm thử mô hình Hybrid Multi-Agent:
- LangGraph (Master Orchestrator & Fast Executor):
  + Bắt bệnh phần cứng, phần mềm, đọc mã lỗi
  + Kiểm tra tương thích cơ bản qua đồ thị Neo4j
  + Tra cứu chính sách bảo hành, đổi trả, giờ mở cửa, trả góp
- CrewAI (Deep Reasoning Subsystem):
  + Tư vấn cấu hình chi tiết
  + Các tình huống nâng cấp phức tạp
"""

import unittest
from src.services.store_knowledge import classify_user_intent, search_store_policy, diagnose_hardware_symptom
from src.agents.langgraph_workflow import (
    run_hybrid_orchestrator,
    node_triage_router,
    node_troubleshoot_handler,
    node_basic_compatibility_handler,
    node_store_policy_handler,
    PCBuildState
)


class TestHybridOrchestrator(unittest.TestCase):
    """Kiểm thử phân luồng và xử lý của Hybrid Orchestrator."""

    def test_intent_classification_troubleshoot(self):
        """Khách báo sự cố màn đen/sập nguồn -> intent phải là troubleshoot."""
        queries = [
            "Máy mình bật quạt quay nhưng màn hình đen không lên hình",
            "Chơi game bị màn hình xanh dump BSOD VIDEO_TDR_FAILURE",
            "Máy tự tắt khi chơi game nặng, quạt tản rú to",
            "Mainboard báo đèn đỏ ở chữ DRAM không boot được"
        ]
        for q in queries:
            intent = classify_user_intent(q)
            self.assertEqual(intent, "troubleshoot", f"Query '{q}' phải classify là troubleshoot, got {intent}")

    def test_intent_classification_store_policy(self):
        """Khách hỏi giờ mở cửa, bảo hành, trả góp -> intent phải là store_policy."""
        queries = [
            "Shop mở cửa mấy giờ vậy?",
            "Chính sách bảo hành 1 đổi 1 trong bao lâu?",
            "Có hỗ trợ trả góp 0% qua thẻ tín dụng không?",
            "Chính sách đổi trả hàng như thế nào?"
        ]
        for q in queries:
            intent = classify_user_intent(q)
            self.assertEqual(intent, "store_policy", f"Query '{q}' phải classify là store_policy, got {intent}")

    def test_intent_classification_basic_compatibility(self):
        """Khách hỏi 2 linh kiện có lắp được với nhau không -> basic_compatibility."""
        queries = [
            "CPU Ryzen 5 7600 có lắp được với mainboard B650 không?",
            "Mainboard H610 có chạy chung với RAM DDR4 không?",
            "Chip i5 13400F dùng được main B760 không?"
        ]
        for q in queries:
            intent = classify_user_intent(q)
            self.assertEqual(intent, "basic_compatibility", f"Query '{q}' phải classify là basic_compatibility, got {intent}")

    def test_intent_classification_deep_consultation(self):
        """Khách nhờ build PC hoặc nâng cấp dàn máy -> deep_consultation."""
        queries = [
            "Tư vấn build PC 25 triệu chơi game 2K mượt mà",
            "Cần cấu hình làm đồ họa kiến trúc 30 triệu",
            "Tôi muốn nâng cấp dàn máy cũ lên chơi game 4K ngân sách 15 triệu"
        ]
        for q in queries:
            intent = classify_user_intent(q)
            self.assertEqual(intent, "deep_consultation", f"Query '{q}' phải classify là deep_consultation, got {intent}")

    def test_troubleshoot_handler_no_display(self):
        """Node troubleshoot phải đưa ra giải pháp cắm nhầm dây hoặc lỏng RAM."""
        state: PCBuildState = {
            "user_query": "Máy bật quạt quay nhưng màn hình không lên hình báo No Signal",
            "budget_vnd": 0
        }
        res = node_troubleshoot_handler(state)
        self.assertEqual(res.get("execution_route"), "langgraph_troubleshoot")
        diag = res.get("diagnostic_result", {})
        self.assertIn("causes", diag)
        self.assertIn("diagnostic_steps", diag)
        self.assertTrue(any("hdmi" in c.lower() or "cáp" in c.lower() or "dây" in c.lower() for c in diag["causes"]))

    def test_store_policy_handler_warranty_and_hours(self):
        """Node store_policy phải trả lời đúng giờ mở cửa và bảo hành."""
        state: PCBuildState = {
            "user_query": "Cửa hàng mở cửa mấy giờ và bảo hành bao lâu?",
            "budget_vnd": 0
        }
        res = node_store_policy_handler(state)
        self.assertEqual(res.get("execution_route"), "langgraph_store_policy")
        policy = res.get("policy_result", {})
        self.assertIn("content", policy)
        self.assertTrue("08:30" in policy["content"] or "bảo hành" in policy["content"].lower())

    def test_basic_compatibility_handler_am5_b650(self):
        """Node basic_compatibility phải tra cứu đồ thị Neo4j và trả về kết quả."""
        state: PCBuildState = {
            "user_query": "Ryzen 5 7600 lắp mainboard B650 có được không?",
            "budget_vnd": 0
        }
        res = node_basic_compatibility_handler(state)
        self.assertEqual(res.get("execution_route"), "langgraph_basic_compatibility")
        compat = res.get("compatibility_result", {})
        self.assertIn("is_compatible", compat)
        self.assertIn("passed_rules", compat)

    def test_hybrid_orchestrator_e2e_troubleshoot(self):
        """E2E Hybrid Orchestrator chạy hoàn chỉnh một câu hỏi sự cố."""
        res = run_hybrid_orchestrator("Máy mình bật quạt quay nhưng màn hình tối thui không lên hình")
        self.assertEqual(res["intent"], "troubleshoot")
        self.assertEqual(res["execution_route"], "langgraph_troubleshoot")
        self.assertIn("KẾT QUẢ CHẨN ĐOÁN SỰ CỐ", res["answer"])
        self.assertIn("Các bước cô lập", res["answer"])

    def test_intent_classification_greeting(self):
        """Khách chào hỏi hoặc hỏi năng lực -> intent phải là greeting."""
        queries = ["Chào bạn", "Hello shop", "Bạn có thể làm được gì?"]
        for q in queries:
            intent = classify_user_intent(q)
            self.assertEqual(intent, "greeting", f"Query '{q}' phải classify là greeting, got {intent}")

    def test_intent_classification_component_inquiry(self):
        """Khách hỏi giá hoặc thông số linh kiện đơn lẻ -> intent phải là component_inquiry."""
        queries = [
            "RTX 4060 giá bao nhiêu",
            "Thông số kỹ thuật của Core i5 13400F",
            "Card màn hình RTX 4070 có mấy GB VRAM?"
        ]
        for q in queries:
            intent = classify_user_intent(q)
            self.assertEqual(intent, "component_inquiry", f"Query '{q}' phải classify là component_inquiry, got {intent}")

    def test_intent_classification_component_comparison(self):
        """Khách so sánh 2 linh kiện -> intent phải là component_comparison."""
        queries = [
            "So sánh RTX 4060 và RX 7600",
            "Nên chọn i5 13400F hay Ryzen 5 7600?",
            "RTX 4070 Super vs RTX 4070 Ti"
        ]
        for q in queries:
            intent = classify_user_intent(q)
            self.assertEqual(intent, "component_comparison", f"Query '{q}' phải classify là component_comparison, got {intent}")

    def test_intent_classification_upgrade_consultation(self):
        """Khách nhờ tư vấn nâng cấp linh kiện lẻ -> intent phải là upgrade_consultation."""
        queries = [
            "Tôi muốn nâng cấp GPU tầm 8 triệu",
            "Thay RAM từ 16GB lên 32GB",
            "Cần nâng cấp card màn hình cho máy đang dùng"
        ]
        for q in queries:
            intent = classify_user_intent(q)
            self.assertEqual(intent, "upgrade_consultation", f"Query '{q}' phải classify là upgrade_consultation, got {intent}")

    def test_hybrid_orchestrator_e2e_greeting(self):
        """E2E Hybrid Orchestrator chạy câu chào hỏi -> Không tư vấn nguyên bộ PC."""
        res = run_hybrid_orchestrator("Chào bạn")
        self.assertEqual(res["intent"], "greeting")
        self.assertEqual(res["execution_route"], "langgraph_greeting")
        self.assertIn("PC Advisor Assistant", res["answer"])
        self.assertNotIn("TỔNG CỘNG", res["answer"])

    def test_hybrid_orchestrator_e2e_component_inquiry(self):
        """E2E Hybrid Orchestrator tra cứu giá và thông số RTX 4060."""
        res = run_hybrid_orchestrator("RTX 4060 giá bao nhiêu")
        self.assertEqual(res["intent"], "component_inquiry")
        self.assertEqual(res["execution_route"], "langgraph_component_inquiry")
        self.assertIn("THÔNG TIN CHI TIẾT LINH KIỆN", res["answer"])
        self.assertIn("RTX 4060", res["answer"])

    def test_hybrid_orchestrator_e2e_component_comparison(self):
        """E2E Hybrid Orchestrator so sánh 2 GPU trực diện."""
        res = run_hybrid_orchestrator("So sánh RTX 4060 và RTX 3060")
        self.assertEqual(res["intent"], "component_comparison")
        self.assertEqual(res["execution_route"], "langgraph_component_comparison")
        self.assertIn("BẢNG SO SÁNH TRỰC DIỆN", res["answer"])
        self.assertIn("RTX 4060", res["answer"])
        self.assertIn("RTX 3060", res["answer"])

    def test_hybrid_orchestrator_e2e_upgrade(self):
        """E2E Hybrid Orchestrator nâng cấp linh kiện lẻ -> không build nguyên bộ 8 món."""
        res = run_hybrid_orchestrator("Tôi muốn nâng cấp GPU tầm 8 triệu", budget_vnd=8_000_000)
        self.assertEqual(res["intent"], "upgrade_consultation")
        self.assertEqual(res["execution_route"], "langgraph_upgrade_consultation")
        self.assertTrue(
            "TƯ VẤN NÂNG CẤP" in res["answer"].upper() or "nâng cấp" in res["answer"].lower(),
            f"Expected upgrade advice in answer: {res['answer'][:200]}"
        )

    def test_hybrid_orchestrator_e2e_policy(self):
        """E2E Hybrid Orchestrator chạy câu hỏi chính sách bảo hành."""
        res = run_hybrid_orchestrator("Chính sách bảo hành 1 đổi 1 và trả góp 0% như thế nào?")
        self.assertEqual(res["intent"], "store_policy")
        self.assertEqual(res["execution_route"], "langgraph_store_policy")
        self.assertTrue(
            "THÔNG TIN CỬA HÀNG" in res["answer"].upper() or "chính sách" in res["answer"].lower(),
            f"Expected store policy in answer: {res['answer'][:200]}"
        )

    def test_hybrid_orchestrator_e2e_deep_consultation(self):
        """E2E Hybrid Orchestrator chạy tư vấn cấu hình (nhánh deep consultation)."""
        res = run_hybrid_orchestrator("Tư vấn build PC gaming 20 triệu", budget_vnd=20_000_000)
        self.assertEqual(res["intent"], "deep_consultation")
        self.assertIn("answer", res)
        self.assertTrue(len(res["answer"]) > 100)


if __name__ == "__main__":
    unittest.main()

