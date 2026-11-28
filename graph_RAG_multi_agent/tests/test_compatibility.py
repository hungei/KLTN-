import unittest
from src.database.connection import neo4j_db
from src.database.cypher_queries import (
    validate_pc_build_rules,
    check_mainboard_case_compatibility,
    check_cooler_case_compatibility,
    check_cpu_mainboard_compatibility,
    check_mainboard_ram_compatibility,
    get_components_by_category,
    get_critique_data
)

class TestHardwareCompatibility(unittest.TestCase):
    def test_neo4j_connection(self):
        """Kiểm tra kết nối tới Neo4j"""
        self.assertTrue(neo4j_db.health_check(), "Kết nối Neo4j phải thành công")

    def test_get_components_by_category(self):
        """Kiểm tra query danh sách GPU theo expert_score"""
        gpus = get_components_by_category("GPU", max_price=15000000, sort_by="performance", limit=2)
        self.assertGreater(len(gpus), 0)
        self.assertIn("price_vnd", gpus[0])
        self.assertLessEqual(gpus[0]["price_vnd"], 15000000)

    def test_compatible_pc_build(self):
        """Kiểm tra cấu hình tương thích hợp lệ: AM5 CPU + AM5 Mainboard + DDR5 RAM"""
        result = validate_pc_build_rules(
            cpu_name="Ryzen 5 8600G",
            main_name="B650M HDV",
            ram_name="DDR5",
            gpu_name="RX 7800 XT",
            psu_name="750W",
            case_name="4000D"
        )
        self.assertTrue(result["is_compatible"])
        self.assertEqual(result["status"], "PASS")
        self.assertGreaterEqual(len(result["passed_rules"]), 3)
        self.assertEqual(len(result["failed_rules"]), 0)
        self.assertIn("mainboard_case_check", result["details"])

    def test_incompatible_socket_pc_build(self):
        """Kiểm tra phát hiện xung đột Socket: AM5 CPU + LGA1700 Mainboard"""
        result = validate_pc_build_rules(
            cpu_name="Ryzen 5 8600G",
            main_name="B760M Pro RS",
            ram_name="DDR4"
        )
        self.assertFalse(result["is_compatible"])
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("Socket không tương thích" in f for f in result["failed_rules"]))

    def test_mainboard_case_compatibility(self):
        """Kiểm tra Cypher Auditor: Mainboard Form Factor vs Case Support"""
        res = check_mainboard_case_compatibility("B650M", "GT502")
        self.assertEqual(res["status"], "COMPATIBLE")
        self.assertIn("Tương thích kích thước", res["reason"])
        self.assertEqual(res["mainboard_form_factor"], "Micro-ATX")

    def test_mainboard_case_missing_data(self):
        """Kiểm tra Cypher Auditor bắt lỗi rỗng MISSING_DATA khi linh kiện không tồn tại"""
        res = check_mainboard_case_compatibility("NonExistentMB123", "NonExistentCaseXYZ")
        self.assertEqual(res["status"], "MISSING_DATA")
        self.assertIn("⚠️", res["reason"])

    def test_cooler_case_compatibility(self):
        """Kiểm tra Cypher Auditor: Cooler Height vs Case Max Cooler Height"""
        res = check_cooler_case_compatibility("SE-214-XT", "4000D")
        self.assertEqual(res["status"], "COMPATIBLE")
        self.assertGreaterEqual(res["case_max_cooler_height_mm"], res["cooler_height_mm"])

    def test_cpu_mainboard_compatibility(self):
        """Kiểm tra Cypher Auditor: Socket CPU vs Socket Mainboard với chuẩn hóa fuzzy"""
        res = check_cpu_mainboard_compatibility("i5 13400", "B760M")
        self.assertEqual(res["status"], "COMPATIBLE")
        self.assertIn("LGA1700", res["cpu_socket"].replace(" ", ""))

    def test_mainboard_ram_compatibility(self):
        """Kiểm tra Cypher Auditor: Mainboard RAM Type vs RAM Module Type"""
        res = check_mainboard_ram_compatibility("B760M Pro RS DDR4", "DDR4")
        self.assertEqual(res["status"], "COMPATIBLE")

    def test_critique_data_retrieval(self):
        """Kiểm tra trích xuất dữ liệu phản biện cho Critic Agent từ Neo4j"""
        critique = get_critique_data(["RX 7800 XT"])
        self.assertEqual(len(critique), 1)
        item = critique[0]
        self.assertIn("cons", item)
        self.assertIn("pros", item)
        self.assertIn("thermals", item)

if __name__ == "__main__":
    unittest.main()
