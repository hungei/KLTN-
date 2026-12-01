import unittest
from src.agents.memory import agent_memory
from src.agents.langgraph_workflow import run_hybrid_orchestrator

class TestMultiTurnMemory(unittest.TestCase):
    def setUp(self):
        self.session_id = "test_eval_session_multi_turn"
        agent_memory.clear_session(self.session_id)

    def test_multi_turn_follow_up_question(self):
        """
        Kiểm tra kịch bản hỏi tiếp nối:
        Turn 1: Hỏi tư vấn 3 GPU nâng cấp
        Turn 2: Hỏi 'vậy trong 3 cái bạn vừa nêu thì cái nào chơi game tốt nhất'
        Hệ thống phải nhận diện được 3 linh kiện từ lượt trước và đưa ra bảng so sánh + lời khuyên chơi game.
        """
        # Turn 1
        q1 = "Có khoảng 10 triệu nên mua card màn hình nào để chơi game?"
        res1 = run_hybrid_orchestrator(user_query=q1, session_id=self.session_id)
        self.assertEqual(res1.get("intent"), "upgrade_consultation")
        ans1 = res1.get("answer", "")
        self.assertIn("GPU", ans1)

        # Cập nhật memory như main.py thực hiện
        agent_memory.add_message(self.session_id, role="user", content=q1)
        recent_comps = agent_memory.get_recent_components(self.session_id)
        self.assertGreaterEqual(len(recent_comps), 2)
        agent_memory.add_message(
            self.session_id,
            role="assistant",
            content=ans1,
            metadata={"intent": res1.get("intent"), "components": recent_comps}
        )

        # Turn 2: So sánh 3 sản phẩm vừa nêu
        q2 = "so sánh 3 card màn hình bạn vừa nêu"
        res2 = run_hybrid_orchestrator(user_query=q2, session_id=self.session_id)
        self.assertEqual(res2.get("intent"), "component_comparison")
        ans2 = res2.get("answer", "")

        # Kiểm tra nội dung câu trả lời có bảng so sánh
        self.assertIn("BẢNG SO SÁNH TRỰC DIỆN", ans2)
        self.assertNotIn("chỉ nhận diện được 1 linh kiện", ans2)

        # Cập nhật memory sau Turn 2
        agent_memory.add_message(self.session_id, role="user", content=q2)
        recent2 = agent_memory.get_recent_components(self.session_id)
        agent_memory.add_message(
            self.session_id,
            role="assistant",
            content=ans2,
            metadata={"intent": res2.get("intent"), "components": recent2}
        )

        # Turn 3: Yêu cầu chọn cái tốt nhất / chốt 1 sản phẩm duy nhất
        q3 = "vậy trong 3 cái bạn vừa nêu thì cái nào chơi game tốt nhất"
        res3 = run_hybrid_orchestrator(user_query=q3, session_id=self.session_id)
        self.assertEqual(res3.get("intent"), "component_comparison")
        ans3 = res3.get("answer", "")

        # Đảm bảo KHÔNG lặp lại bảng so sánh đa cột mà chốt 1 sản phẩm
        self.assertNotIn("BẢNG SO SÁNH TRỰC DIỆN", ans3)
        self.assertTrue(
            "lựa chọn hợp lý nhất" in ans3.lower() or "quyết định chốt" in ans3.lower() or "chốt phương án" in ans3.lower(),
            f"Expected decision verdict in ans3, got: {ans3[:200]}"
        )

    def test_comparison_context_direct_api(self):
        """
        Kiểm tra trực tiếp các API phân vùng comparison_context, giải quyết đại từ
        và cơ chế Flush on Intent Shift của AgentMemory / BuildContextMemory.
        """
        sid = "test_direct_comp_session"
        agent_memory.clear_session(sid)

        # 1. Trạng thái mặc định
        ctx = agent_memory.get_comparison_context(sid)
        self.assertIsNone(ctx["base_component"])
        self.assertIsNone(ctx["target_component"])
        self.assertEqual(ctx["candidate_pool"], [])
        self.assertEqual(ctx["history_pairs"], [])

        # 2. Cặp so sánh đầu tiên: A vs B
        agent_memory.update_comparison_context(
            session_id=sid,
            base_component="NVIDIA GeForce RTX 4060",
            target_component="AMD Radeon RX 7600",
            candidate_pool=["NVIDIA GeForce RTX 4060", "AMD Radeon RX 7600"],
            pair=("NVIDIA GeForce RTX 4060", "AMD Radeon RX 7600")
        )
        ctx = agent_memory.get_comparison_context(sid)
        self.assertEqual(ctx["base_component"], "NVIDIA GeForce RTX 4060")
        self.assertEqual(ctx["target_component"], "AMD Radeon RX 7600")
        self.assertEqual(len(ctx["candidate_pool"]), 2)
        self.assertEqual(ctx["history_pairs"], [("NVIDIA GeForce RTX 4060", "AMD Radeon RX 7600")])

        # recent_components có tối đa 2 phần tử
        recents = agent_memory.get_recent_components(sid)
        self.assertLessEqual(len(recents), 2)
        self.assertIn("AMD Radeon RX 7600", recents)

        # 3. So sánh tiếp nối với C (giữ nguyên Anchor A)
        agent_memory.update_comparison_context(
            session_id=sid,
            base_component="NVIDIA GeForce RTX 4060",
            target_component="NVIDIA GeForce RTX 3060",
            candidate_pool=["NVIDIA GeForce RTX 3060"],
            pair=("NVIDIA GeForce RTX 4060", "NVIDIA GeForce RTX 3060")
        )
        ctx = agent_memory.get_comparison_context(sid)
        self.assertEqual(ctx["base_component"], "NVIDIA GeForce RTX 4060")
        self.assertEqual(ctx["target_component"], "NVIDIA GeForce RTX 3060")
        # Candidate pool tích lũy cả 3
        self.assertEqual(ctx["candidate_pool"], [
            "NVIDIA GeForce RTX 4060",
            "AMD Radeon RX 7600",
            "NVIDIA GeForce RTX 3060"
        ])
        # History pairs lưu vết đủ 2 trận đối đầu
        self.assertEqual(len(ctx["history_pairs"]), 2)
        self.assertEqual(ctx["history_pairs"][1], ("NVIDIA GeForce RTX 4060", "NVIDIA GeForce RTX 3060"))

        # 4. Kế thừa và giải quyết đại từ chỉ định
        ref_base = agent_memory.resolve_pronoun_reference(sid, "thế còn so với con ban đầu thì sao?")
        self.assertEqual(ref_base, "NVIDIA GeForce RTX 4060")

        ref_target = agent_memory.resolve_pronoun_reference(sid, "card đó bảo hành mấy năm?")
        self.assertEqual(ref_target, "NVIDIA GeForce RTX 3060")

        # 5. Flush on Intent Shift sang store_policy
        flushed = agent_memory.flush_on_intent_shift(sid, "store_policy")
        self.assertTrue(flushed)
        ctx_flushed = agent_memory.get_comparison_context(sid)
        self.assertIsNone(ctx_flushed["base_component"])
        self.assertIsNone(ctx_flushed["target_component"])
        self.assertEqual(ctx_flushed["candidate_pool"], [])
        self.assertEqual(ctx_flushed["history_pairs"], [])

        agent_memory.clear_session(sid)

    def test_sequential_comparison_chain_e2e(self):
        """
        Kiểm tra E2E chuỗi so sánh nối tiếp và chuyển dịch chủ đề (Intent Shift):
        Turn 1: So sánh RTX 4060 và RX 7600 -> Neo4j Table
        Turn 2: Thế còn so với RTX 3060 thì sao -> Ghép cặp RTX 4060 (Anchor) vs RTX 3060
        Turn 3: Trong các con trên con nào tốt nhất -> Đánh giá toàn bộ 3 ứng viên trong candidate_pool
        Turn 4: Cửa hàng có hỗ trợ trả góp 0% không? -> Intent Shift flush sạch comparison_context
        """
        seq_sid = "test_seq_comp_e2e"
        agent_memory.clear_session(seq_sid)

        # Turn 1: A vs B
        q1 = "So sánh RTX 4060 và RX 7600"
        res1 = run_hybrid_orchestrator(user_query=q1, session_id=seq_sid)
        self.assertEqual(res1.get("intent"), "component_comparison")
        ans1 = res1.get("answer", "")
        self.assertIn("BẢNG SO SÁNH TRỰC DIỆN", ans1)

        ctx1 = agent_memory.get_comparison_context(seq_sid)
        self.assertIsNotNone(ctx1["base_component"])
        self.assertIsNotNone(ctx1["target_component"])
        self.assertGreaterEqual(len(ctx1["candidate_pool"]), 2)

        # Turn 2: So sánh tiếp với C
        q2 = "thế còn so với RTX 3060 thì sao"
        res2 = run_hybrid_orchestrator(user_query=q2, session_id=seq_sid)
        self.assertEqual(res2.get("intent"), "component_comparison")
        ans2 = res2.get("answer", "")
        self.assertIn("BẢNG SO SÁNH TRỰC DIỆN", ans2)

        ctx2 = agent_memory.get_comparison_context(seq_sid)
        # Linh kiện mốc (Anchor) phải được giữ nguyên
        self.assertEqual(ctx1["base_component"], ctx2["base_component"])
        # Target component phải là RTX 3060
        self.assertIn("3060", ctx2["target_component"])
        # Candidate pool phải tích lũy đủ cả 3 card
        self.assertGreaterEqual(len(ctx2["candidate_pool"]), 3)

        # Turn 3: Chốt con tốt nhất trong toàn bộ candidate_pool
        q3 = "trong các con trên con nào tốt nhất để chơi game"
        res3 = run_hybrid_orchestrator(user_query=q3, session_id=seq_sid)
        self.assertEqual(res3.get("intent"), "component_comparison")
        ans3 = res3.get("answer", "")
        # Phải đưa ra kết luận chốt đơn chứ không vẽ lại bảng đa cột
        self.assertNotIn("BẢNG SO SÁNH TRỰC DIỆN", ans3)
        self.assertTrue(
            "lựa chọn hợp lý nhất" in ans3.lower() or "quyết định chốt" in ans3.lower() or "chốt phương án" in ans3.lower() or "ưu tiên" in ans3.lower(),
            f"Expected decision verdict in ans3: {ans3[:200]}"
        )

        # Turn 4: Chuyển dịch Intent sang Chính sách cửa hàng (Intent Shift)
        q4 = "Cửa hàng có hỗ trợ trả góp 0% qua thẻ tín dụng không?"
        res4 = run_hybrid_orchestrator(user_query=q4, session_id=seq_sid)
        self.assertEqual(res4.get("intent"), "store_policy")
        ans4 = res4.get("answer", "")
        self.assertTrue("trả góp" in ans4.lower(), f"Expected 'trả góp' in answer: {ans4}")

        # Ngữ cảnh so sánh phải được Flush sạch sẽ
        ctx4 = agent_memory.get_comparison_context(seq_sid)
        self.assertIsNone(ctx4["base_component"])
        self.assertIsNone(ctx4["target_component"])
        self.assertEqual(ctx4["candidate_pool"], [])

        agent_memory.clear_session(seq_sid)

    def tearDown(self):
        agent_memory.clear_session(self.session_id)

if __name__ == "__main__":
    unittest.main()

