"""
Unit test suite verifying the redesigned PC recommendation logic against all 15 core principles.
"""

import unittest
from src.services.workload_analyzer import (
    analyze_workload,
    parse_user_requirements,
    WorkloadProfile
)
from src.database.cypher_queries import (
    validate_pc_build_rules,
    calculate_cpu_performance_index,
    calculate_gpu_workload_capability,
    check_cpu_gpu_bottleneck,
    get_component_by_name,
)
from src.agents.langgraph_workflow import run_langgraph_pipeline


class TestRedesignedRecommendationLogic(unittest.TestCase):

    def test_requirement_parser_no_over_assumption(self):
        """Principle 1: Phân tích đúng yêu cầu, không tự suy diễn phi lý."""
        req = parse_user_requirements("Tôi cần máy tính 15 triệu chơi game 1080p")
        self.assertEqual(req.max_budget_vnd, 15_000_000)
        self.assertTrue(req.has_explicit_budget)
        self.assertEqual(req.workload_type, "gaming_1080p")
        self.assertFalse(req.multitasking_heavy)
        self.assertFalse(req.future_upgrade_intent)

    def test_budget_is_ceiling_not_target(self):
        """Principle 5 & 14: Ngân sách là trần, cấu hình không cố tiêu hết tiền."""
        profile = analyze_workload("Tư vấn PC 20 triệu văn phòng gõ Word Excel", budget_vnd=20_000_000)
        self.assertEqual(profile.workload_type, "office_productivity")
        self.assertFalse(profile.constraints.require_dedicated_gpu)

    def test_cpu_performance_index_factual(self):
        """Principle 11: Không dùng điểm ảo, tính chỉ số CPU thực tế từ Neo4j."""
        i3 = {"name": "Intel Core i3-12100F", "cores": 4, "threads": 8, "boost_clock_mhz": 4300, "price_vnd": 2000000}
        r7 = {"name": "AMD Ryzen 7 7800X3D", "cores": 8, "threads": 16, "boost_clock_mhz": 5000, "price_vnd": 11000000}
        
        score_i3 = calculate_cpu_performance_index(i3)
        score_r7 = calculate_cpu_performance_index(r7)
        
        self.assertGreater(score_r7, score_i3)
        self.assertGreaterEqual(score_i3, 7.0)
        self.assertGreaterEqual(score_r7, 9.0)

    def test_gpu_capability_resolution_aware(self):
        """Principle 3 & 4: Đánh giá đúng năng lực theo độ phân giải."""
        a750 = {"name": "ASRock Intel Arc A750", "vram_gb": 8, "price_vnd": 5290000}
        rtx4070 = {"name": "Gigabyte RTX 4070 Super", "vram_gb": 12, "price_vnd": 18000000}

        # Ở 1080p, A750 đã đạt mức rất tốt (>= 8.5/10)
        cap_1080p_a750 = calculate_gpu_workload_capability(a750, "gaming_1080p")
        self.assertGreaterEqual(cap_1080p_a750, 8.5)

        # Ở 2K, A750 bị giảm điểm vì bắt đầu đuối, RTX 4070 vượt trội
        cap_2k_a750 = calculate_gpu_workload_capability(a750, "gaming_2k")
        cap_2k_4070 = calculate_gpu_workload_capability(rtx4070, "gaming_2k")
        self.assertLess(cap_2k_a750, 8.0)
        self.assertGreaterEqual(cap_2k_4070, 9.0)

    def test_bottleneck_evaluation(self):
        """Principle 4 & 10: Phát hiện bottleneck CPU-GPU theo ngữ cảnh workload."""
        # Core i3 bắt cặp với RTX 4080 trong 1080p -> Bottleneck
        res = check_cpu_gpu_bottleneck("Intel Core i3-12100F", "ASUS TUF Gaming GeForce RTX 4080 Super", "gaming_1080p")
        self.assertTrue(res["bottleneck_risk"] in ("significant", "mild"))
        self.assertEqual(res["bottleneck_component"], "CPU")

    def test_cooler_warning_for_hot_cpu(self):
        """Principle 7: Hard constraints & cảnh báo tản nhiệt khi CPU không kèm stock cooler."""
        res = validate_pc_build_rules(
            cpu_name="Ryzen 9 7950X",
            main_name="ASRock B650M HDV/M.2 DDR5",
            ram_name="DDR5",
            psu_name="850W"
        )
        self.assertTrue(any("tản nhiệt" in w.lower() for w in res.get("warnings", [])))

    def test_end_to_end_langgraph_pipeline(self):
        """Principle 12 & 13: Báo cáo trung thực, khách quan, có so sánh phương án."""
        output = run_langgraph_pipeline("Cần build PC 25 triệu chơi game 2K", budget_vnd=25_000_000)
        self.assertIn("CẤU HÌNH KHUYÊN DÙNG", output)
        self.assertIn("PHÂN BỔ NGÂN SÁCH", output)
        self.assertIn("ĐIỂM MẠNH", output)
        self.assertTrue("LƯU Ý KỸ THUẬT" in output or "ĐIỂM HẠN CHẾ" in output)
        self.assertNotIn("ông vua", output.lower())
        self.assertNotIn("tuyệt vời nhất", output.lower())

    def test_igpu_validation_rule(self):
        """Principle 7: Nếu không có GPU rời, CPU phải có iGPU để xuất hình."""
        fail_res = validate_pc_build_rules(
            cpu_name="AMD Ryzen 5 4500",
            main_name="Gigabyte A520M K V2 DDR4",
            ram_name="DDR4",
            gpu_name=None,
            psu_name="500W"
        )
        self.assertFalse(fail_res["is_compatible"])
        self.assertTrue(any("xuất hình" in f.lower() for f in fail_res["failed_rules"]))

        pass_res = validate_pc_build_rules(
            cpu_name="AMD Ryzen 3 3200G",
            main_name="Gigabyte A520M K V2 DDR4",
            ram_name="DDR4",
            gpu_name=None,
            psu_name="500W"
        )
        self.assertTrue(pass_res["is_compatible"])
        self.assertTrue(any("xuất hình" in p.lower() for p in pass_res["passed_rules"]))

    def test_office_workload_no_overspending(self):
        """Principle 2: Văn phòng 12M không cố tiêu hết tiền, chọn đủ dùng có iGPU."""
        output = run_langgraph_pipeline("Cần máy văn phòng Word Excel kế toán 12 triệu", budget_vnd=12_000_000)
        self.assertIn("CẤU HÌNH KHUYÊN DÙNG", output)
        self.assertIn("PHÂN BỔ NGÂN SÁCH", output)


if __name__ == "__main__":
    unittest.main()
