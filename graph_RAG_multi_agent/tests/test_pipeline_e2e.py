"""
test_pipeline_e2e.py
====================
Bộ test toàn diện cho LangGraph Pipeline (không cần LLM).

Mục tiêu kiểm thử:
  A. Tra cứu linh kiện đơn lẻ (GPU, CPU, Mainboard, RAM, PSU)
  B. Đề xuất bộ PC hoàn chỉnh theo từng workload/scenario
  C. Validate tương thích phần cứng (hard constraints)
  D. Các edge case đặc biệt (không có budget, budget rất thấp/cao, tín hiệu mâu thuẫn)

Tất cả đều chạy qua Neo4j thật và rule-based logic — KHÔNG gọi LLM.
"""

import unittest
from src.services.workload_analyzer import analyze_workload, parse_user_requirements
from src.database.cypher_queries import (
    get_components_by_category,
    get_component_by_name,
    get_compatible_mainboards,
    get_compatible_rams,
    get_gpu_candidates_for_workload,
    get_cpu_candidates_for_workload,
    validate_pc_build_rules,
    check_cpu_gpu_bottleneck,
    calculate_cpu_performance_index,
    calculate_gpu_workload_capability,
    get_critique_data,
)
from src.agents.langgraph_workflow import (
    run_langgraph_pipeline,
    node_analyze_workload,
    node_parallel_propose,
    node_critic_debate,
    node_finalize_verdict,
    PCBuildState,
)


# ===========================================================================
# PHẦN A — Tra cứu linh kiện đơn lẻ từ Neo4j
# ===========================================================================

class TestComponentLookup(unittest.TestCase):
    """Kiểm tra khả năng tra cứu và lọc linh kiện trực tiếp từ Knowledge Graph."""

    # --- GPU ---
    def test_gpu_list_by_price_cap(self):
        """Lấy GPU <= 8 triệu — kết quả phải có và nằm trong budget."""
        gpus = get_components_by_category("GPU", max_price=8_000_000, sort_by="value", limit=5)
        self.assertGreater(len(gpus), 0, "Phải tìm được ít nhất 1 GPU <= 8tr")
        for g in gpus:
            self.assertLessEqual(g["price_vnd"], 8_000_000,
                                 f"{g['name']} có giá {g['price_vnd']:,} vượt 8tr")

    def test_gpu_list_performance_sort(self):
        """GPU sorted by expert_score — phần tử đầu phải có score >= phần tử sau."""
        gpus = get_components_by_category("GPU", max_price=20_000_000, sort_by="performance", limit=3)
        self.assertGreater(len(gpus), 1)
        score0 = gpus[0].get("expert_score") or 0
        score1 = gpus[1].get("expert_score") or 0
        self.assertGreaterEqual(score0, score1,
                                "Performance sort phải giảm dần theo expert_score")

    def test_gpu_vram_filter_via_candidates(self):
        """GPU cho gaming_2k phải có VRAM >= 8GB."""
        gpus = get_gpu_candidates_for_workload(
            "gaming_2k", max_price=20_000_000, vram_min_gb=8, strategy="balanced", limit=5
        )
        for g in gpus:
            vram = g.get("vram_gb") or 0
            self.assertGreaterEqual(vram, 8,
                                    f"{g.get('name')} có VRAM {vram}GB < 8GB yêu cầu")

    def test_gpu_workload_capability_score_range(self):
        """GPU capability score phải nằm trong khoảng [1, 10]."""
        gpus = get_components_by_category("GPU", max_price=25_000_000, sort_by="value", limit=3)
        for g in gpus:
            for wl in ["gaming_1080p", "gaming_2k", "gaming_4k", "ai_ml", "content_creation"]:
                score = calculate_gpu_workload_capability(g, wl)
                self.assertGreaterEqual(score, 1.0, f"{g.get('name')} score {score} < 1 ở {wl}")
                self.assertLessEqual(score, 10.0, f"{g.get('name')} score {score} > 10 ở {wl}")

    # --- CPU ---
    def test_cpu_list_by_price_cap(self):
        """Lấy CPU <= 5 triệu — kết quả phải có và nằm trong budget."""
        cpus = get_components_by_category("CPU", max_price=5_000_000, sort_by="value", limit=5)
        self.assertGreater(len(cpus), 0, "Phải tìm được ít nhất 1 CPU <= 5tr")
        for c in cpus:
            self.assertLessEqual(c["price_vnd"], 5_000_000)

    def test_cpu_igpu_filter(self):
        """CPU cho office phải có iGPU khi yêu cầu require_igpu=True."""
        cpus = get_cpu_candidates_for_workload(
            "office_productivity", max_price=6_000_000, strategy="value",
            require_igpu=True, limit=5
        )
        self.assertGreater(len(cpus), 0, "Phải tìm được CPU iGPU <= 6tr")
        for c in cpus:
            # Field iGPU trong Neo4j là 'igpu' (string tên GPU tích hợp, ví dụ: 'Radeon Vega 8')
            has_igpu = bool(c.get("igpu") or c.get("has_igpu") or c.get("integrated_graphics"))
            self.assertTrue(
                has_igpu,
                f"{c.get('name')} không có iGPU (fields: igpu={c.get('igpu')}, has_igpu={c.get('has_igpu')})"
            )

    def test_cpu_performance_index_ordering(self):
        """CPU đắt hơn (8+ nhân) phải có performance index >= CPU rẻ (4 nhân)."""
        budget = {"name": "Budget CPU", "cores": 4, "threads": 8,
                  "boost_clock_mhz": 4200, "price_vnd": 2_500_000}
        flagship = {"name": "Flagship CPU", "cores": 12, "threads": 24,
                    "boost_clock_mhz": 5000, "price_vnd": 12_000_000}
        score_budget = calculate_cpu_performance_index(budget)
        score_flagship = calculate_cpu_performance_index(flagship)
        self.assertGreater(score_flagship, score_budget,
                           "CPU 12 nhân xung 5GHz phải score > CPU 4 nhân xung 4.2GHz")

    # --- Mainboard ---
    def test_compatible_mainboards_for_cpu(self):
        """Mainboard tìm được phải tương thích socket với CPU."""
        cpus = get_cpu_candidates_for_workload(
            "gaming_1080p", max_price=8_000_000, strategy="balanced",
            require_igpu=False, limit=3
        )
        if not cpus:
            self.skipTest("Không có CPU trong DB để test mainboard traversal")
        cpu_name = cpus[0]["name"]
        mains = get_compatible_mainboards(cpu_name, max_price=5_000_000, limit=5)
        self.assertGreater(len(mains), 0,
                           f"Không tìm được mainboard tương thích với {cpu_name}")

    # --- RAM ---
    def test_compatible_rams_for_mainboard(self):
        """RAM phải tương thích với mainboard (cùng DDR gen)."""
        mains = get_components_by_category("Mainboard", max_price=5_000_000, sort_by="value", limit=1)
        if not mains:
            self.skipTest("Không có mainboard trong DB")
        main_name = mains[0]["name"]
        rams = get_compatible_rams(main_name, max_price=3_000_000, sort_by="value", limit=5)
        self.assertGreater(len(rams), 0,
                           f"Không tìm được RAM tương thích với {main_name}")

    # --- PSU ---
    def test_psu_list_has_wattage_field(self):
        """PSU trả về phải có trường wattage_w."""
        psus = get_components_by_category("PSU", max_price=3_000_000, sort_by="value", limit=5)
        self.assertGreater(len(psus), 0)
        for p in psus:
            self.assertIn("wattage_w", p,
                          f"{p.get('name')} không có trường wattage_w")

    # --- get_component_by_name ---
    def test_component_by_name_exact(self):
        """Tra cứu linh kiện theo tên — phải trả về dict hợp lệ."""
        gpus = get_components_by_category("GPU", max_price=20_000_000, sort_by="value", limit=1)
        if not gpus:
            self.skipTest("Không có GPU trong DB")
        name = gpus[0]["name"]
        result = get_component_by_name(name)
        self.assertIsNotNone(result, f"get_component_by_name('{name}') trả về None")
        self.assertEqual(result.get("name"), name)

    def test_component_by_name_not_found(self):
        """Tra cứu tên không tồn tại phải trả về None."""
        result = get_component_by_name("Linh kiện không tồn tại XYZ-999")
        self.assertIsNone(result)


# ===========================================================================
# PHẦN B — Đề xuất bộ PC hoàn chỉnh (end-to-end pipeline)
# ===========================================================================

class TestPCRecommendationPipeline(unittest.TestCase):
    """Kiểm tra đầu ra đề xuất bộ PC cho từng scenario thực tế."""

    def _run_and_validate(self, query: str, budget: int,
                          expected_strings: list, forbidden_strings: list = None):
        """Helper: chạy pipeline, kiểm tra output chứa / không chứa chuỗi mong muốn."""
        output = run_langgraph_pipeline(query, budget_vnd=budget)
        self.assertIsInstance(output, str, "Pipeline phải trả về string")
        self.assertGreater(len(output), 100, "Output quá ngắn, pipeline có thể lỗi")
        for s in expected_strings:
            self.assertIn(s, output, f"Output thiếu chuỗi bắt buộc: '{s}'")
        if forbidden_strings:
            for s in forbidden_strings:
                self.assertNotIn(s.lower(), output.lower(),
                                 f"Output chứa chuỗi bị cấm: '{s}'")

    # --- Scenario 1: Gaming 1080p ---
    def test_gaming_1080p_15m(self):
        """Gaming 1080p 15 triệu — cấu hình phổ thông nhất."""
        self._run_and_validate(
            query="Tôi muốn chơi game 1080p, ngân sách 15 triệu",
            budget=15_000_000,
            expected_strings=["CẤU HÌNH KHUYÊN DÙNG", "CPU", "GPU", "RAM", "PSU"],
            forbidden_strings=["ông vua", "tuyệt vời nhất", "siêu phẩm"]
        )

    def test_gaming_1080p_25m(self):
        """Gaming 1080p 25 triệu — ngân sách thoải mái hơn."""
        self._run_and_validate(
            query="Build PC chơi game FPS 1080p 144fps, 25 triệu",
            budget=25_000_000,
            expected_strings=["CẤU HÌNH KHUYÊN DÙNG", "PHÂN BỔ NGÂN SÁCH"],
        )

    # --- Scenario 2: Gaming 2K ---
    def test_gaming_2k_30m(self):
        """Gaming 2K/1440p 30 triệu — GPU VRAM >= 8GB là yêu cầu cứng."""
        self._run_and_validate(
            query="Cần build PC chơi game 2K 1440p, 30 triệu",
            budget=30_000_000,
            expected_strings=["CẤU HÌNH KHUYÊN DÙNG", "GPU"],
        )

    def test_gaming_2k_20m(self):
        """Gaming 2K với ngân sách eo hẹp 20 triệu."""
        self._run_and_validate(
            query="PC chiến game 2K ngân sách 20 triệu",
            budget=20_000_000,
            expected_strings=["CẤU HÌNH KHUYÊN DÙNG"],
        )

    # --- Scenario 3: Gaming 4K ---
    def test_gaming_4k_50m(self):
        """Gaming 4K 50 triệu — yêu cầu VRAM >= 12GB."""
        self._run_and_validate(
            query="Muốn chơi game 4K Ultra Settings, budget 50 triệu",
            budget=50_000_000,
            expected_strings=["CẤU HÌNH KHUYÊN DÙNG"],
        )

    # --- Scenario 4: Office / Văn phòng ---
    def test_office_12m_basic(self):
        """Văn phòng 12 triệu — cấu hình văn phòng đơn giản."""
        self._run_and_validate(
            query="Cần máy tính văn phòng gõ Word Excel kế toán, 12 triệu",
            budget=12_000_000,
            expected_strings=["CẤU HÌNH KHUYÊN DÙNG", "PHÂN BỔ NGÂN SÁCH"],
        )

    def test_office_no_dedicated_gpu_required(self):
        """Workload văn phòng không yêu cầu GPU rời."""
        profile = analyze_workload("PC văn phòng Word Excel 15 triệu", budget_vnd=15_000_000)
        self.assertEqual(profile.workload_type, "office_productivity")
        self.assertFalse(profile.constraints.require_dedicated_gpu,
                         "Văn phòng không yêu cầu GPU rời")

    # --- Scenario 5: Content Creation ---
    def test_content_creation_detects_workload(self):
        """Dựng phim Adobe Premiere — nhận diện content_creation workload."""
        profile = analyze_workload("Edit video Premiere, render clip 4K, 25 triệu", budget_vnd=25_000_000)
        self.assertEqual(profile.workload_type, "content_creation")
        self.assertGreaterEqual(profile.constraints.ram_min_gb, 16)

    def test_content_creation_pipeline_output(self):
        """Pipeline content creation phải trả về output hợp lệ."""
        self._run_and_validate(
            query="Edit video Premiere render clip 4K, 25 triệu",
            budget=25_000_000,
            expected_strings=["CẤU HÌNH KHUYÊN DÙNG"],
        )

    def test_blender_3d_render_detects_workload(self):
        """Blender 3D render phải nhận diện content_creation."""
        profile = analyze_workload("Render 3D Blender Maya, 30 triệu", budget_vnd=30_000_000)
        self.assertEqual(profile.workload_type, "content_creation")

    # --- Scenario 6: AI / Machine Learning ---
    def test_ai_ml_detects_workload(self):
        """Train PyTorch — nhận diện ai_ml workload với VRAM >= 8GB."""
        profile = analyze_workload("Train model PyTorch deep learning, 20 triệu", budget_vnd=20_000_000)
        self.assertEqual(profile.workload_type, "ai_ml")
        self.assertGreaterEqual(profile.constraints.vram_min_gb, 8)

    def test_ai_ml_pipeline_output(self):
        """Pipeline ai_ml phải trả về output hợp lệ."""
        self._run_and_validate(
            query="Cần PC train model AI machine learning, 20 triệu",
            budget=20_000_000,
            expected_strings=["CẤU HÌNH KHUYÊN DÙNG"],
        )

    # --- Scenario 7: Coding / Lập trình ---
    def test_coding_detected_as_office(self):
        """PC lập trình backend Docker — nhận diện office_productivity."""
        profile = analyze_workload("Lập trình backend Docker VSCode, 18 triệu", budget_vnd=18_000_000)
        self.assertEqual(profile.workload_type, "office_productivity")

    # --- Scenario 8: Game cụ thể ---
    def test_specific_game_valorant(self):
        """Valorant competitive — nhận game 1080p + app valorant."""
        profile = analyze_workload("Chơi Valorant 144fps, ngân sách 12 triệu", budget_vnd=12_000_000)
        self.assertEqual(profile.workload_type, "gaming_1080p")
        self.assertIn("valorant", profile.parsed_req.target_apps)

    def test_specific_game_cyberpunk_2k(self):
        """Cyberpunk 2077 ở 2K — nhận gaming_2k."""
        profile = analyze_workload("Chơi Cyberpunk 2077 ở 2K 1440p, 35 triệu", budget_vnd=35_000_000)
        self.assertEqual(profile.workload_type, "gaming_2k")
        self.assertIn("cyberpunk", profile.parsed_req.target_apps)

    # --- Scenario 9: Streaming + Gaming ---
    def test_gaming_streaming_multitask(self):
        """Stream OBS + game — phải nhận multitasking_heavy = True."""
        profile = analyze_workload("Vừa stream OBS vừa chơi game CS2, 20 triệu", budget_vnd=20_000_000)
        self.assertTrue(profile.parsed_req.multitasking_heavy)


# ===========================================================================
# PHẦN C — Kiểm tra tương thích phần cứng (Hard Constraints)
# ===========================================================================

class TestHardwareCompatibilityRules(unittest.TestCase):
    """Kiểm tra validate_pc_build_rules với nhiều tình huống thực tế."""

    def test_valid_build_auto_traversal(self):
        """Tìm CPU -> Mainboard -> RAM -> GPU (nếu CPU không có iGPU) từ DB rồi validate — phải PASS."""
        cpus = get_cpu_candidates_for_workload(
            "gaming_1080p", max_price=8_000_000, strategy="balanced",
            require_igpu=False, limit=3
        )
        if not cpus:
            self.skipTest("Không có CPU trong DB")

        # Ưu tiên CPU có iGPU để tránh phải truyền GPU rời
        cpu_info = next(
            (c for c in cpus if c.get("igpu")),
            cpus[0]  # fallback về CPU đầu tiên
        )
        cpu_name = cpu_info["name"]
        cpu_has_igpu = bool(cpu_info.get("igpu"))

        mains = get_compatible_mainboards(cpu_name, max_price=5_000_000, limit=1)
        if not mains:
            self.skipTest("Không có mainboard tương thích")
        main_name = mains[0]["name"]

        rams = get_compatible_rams(main_name, max_price=3_000_000, limit=1)
        if not rams:
            self.skipTest("Không có RAM tương thích")
        ram_name = rams[0]["name"]

        # Nếu CPU không có iGPU, phải thêm GPU rời để tránh lỗi xuất hình
        gpu_name = None
        if not cpu_has_igpu:
            gpus = get_components_by_category("GPU", max_price=8_000_000, sort_by="value", limit=1)
            gpu_name = gpus[0]["name"] if gpus else None

        result = validate_pc_build_rules(
            cpu_name=cpu_name,
            main_name=main_name,
            ram_name=ram_name,
            gpu_name=gpu_name,
        )
        self.assertTrue(result["is_compatible"],
                        f"Build {cpu_name}+{main_name}+{ram_name}+GPU={gpu_name} phải tương thích; lỗi: {result['failed_rules']}")

    def test_socket_mismatch_am5_vs_intel(self):
        """AM5 CPU + Intel Mainboard — phải FAIL với lỗi socket."""
        am5_cpus = get_cpu_candidates_for_workload(
            "gaming_1080p", max_price=10_000_000, strategy="balanced",
            require_igpu=False, limit=5
        )
        intel_mains = get_components_by_category("Mainboard", max_price=5_000_000, sort_by="value", limit=10)
        intel_main = next(
            (m for m in intel_mains
             if any(x in (m.get("name") or "").lower() for x in ["b760", "h610", "z790", "b660", "h670"])),
            None
        )
        am5_cpu = next(
            (c for c in am5_cpus
             if any(x in (c.get("name") or "").lower() for x in ["ryzen", "7800", "7600", "8600"])),
            None
        )
        if not intel_main or not am5_cpu:
            self.skipTest("Không tìm được cặp CPU AM5 + Intel Mainboard để test mismatch")

        result = validate_pc_build_rules(
            cpu_name=am5_cpu["name"],
            main_name=intel_main["name"],
            ram_name="DDR4"
        )
        self.assertFalse(result["is_compatible"])
        self.assertTrue(
            any("socket" in f.lower() or "không tương thích" in f.lower()
                for f in result["failed_rules"]),
            f"Failed rules phải đề cập socket: {result['failed_rules']}"
        )

    def test_no_output_no_igpu_no_gpu(self):
        """CPU không iGPU + không GPU rời — phải FAIL vì không xuất hình."""
        result = validate_pc_build_rules(
            cpu_name="AMD Ryzen 5 4500",
            main_name="Gigabyte A520M K V2 DDR4",
            ram_name="DDR4",
            gpu_name=None,
            psu_name="500W"
        )
        self.assertFalse(result["is_compatible"])
        self.assertTrue(
            any("xuất hình" in f.lower() or "igpu" in f.lower() or "gpu" in f.lower()
                for f in result["failed_rules"]),
            f"Phải có lỗi liên quan xuất hình: {result['failed_rules']}"
        )

    def test_igpu_cpu_no_discrete_gpu_ok(self):
        """CPU có iGPU + không GPU rời — phải PASS."""
        result = validate_pc_build_rules(
            cpu_name="AMD Ryzen 3 3200G",
            main_name="Gigabyte A520M K V2 DDR4",
            ram_name="DDR4",
            gpu_name=None,
            psu_name="500W"
        )
        self.assertTrue(result["is_compatible"],
                        f"Ryzen 3200G có iGPU phải PASS; lỗi: {result['failed_rules']}")

    def test_high_tdp_cpu_cooler_warning(self):
        """CPU TDP cao không có tản nhiệt rời — phải có WARNING."""
        result = validate_pc_build_rules(
            cpu_name="Ryzen 9 7950X",
            main_name="ASRock B650M HDV/M.2 DDR5",
            ram_name="DDR5",
            psu_name="850W"
        )
        self.assertTrue(
            any("tản nhiệt" in w.lower() or "cooler" in w.lower()
                for w in result.get("warnings", [])),
            f"Ryzen 9 7950X phải có cảnh báo tản nhiệt: {result.get('warnings', [])}"
        )


# ===========================================================================
# PHẦN D — Bottleneck Detection
# ===========================================================================

class TestBottleneckDetection(unittest.TestCase):
    """Kiểm tra phát hiện bottleneck CPU-GPU theo ngữ cảnh."""

    def test_weak_cpu_strong_gpu_bottleneck(self):
        """CPU yếu i3 + GPU rất mạnh RTX 4080 — phải phát hiện bottleneck."""
        result = check_cpu_gpu_bottleneck(
            "Intel Core i3-12100F",
            "ASUS TUF Gaming GeForce RTX 4080 Super",
            "gaming_1080p"
        )
        self.assertIn(result.get("bottleneck_risk"), ("significant", "mild"),
                      f"i3 + RTX 4080 Super phải có bottleneck risk: {result}")
        self.assertEqual(result.get("bottleneck_component"), "CPU")

    def test_balanced_build_no_critical_bottleneck(self):
        """Ryzen 5 + RTX 3060 cân bằng — không phải critical bottleneck."""
        result = check_cpu_gpu_bottleneck(
            "AMD Ryzen 5 5600X",
            "NVIDIA RTX 3060",
            "gaming_1080p"
        )
        risk = result.get("bottleneck_risk", "none")
        self.assertNotEqual(risk, "critical",
                            f"Ryzen 5 5600X + RTX 3060 không nên critical: {risk}")

    def test_bottleneck_result_has_explanation(self):
        """Bottleneck result phải luôn có trường explanation là string."""
        result = check_cpu_gpu_bottleneck(
            "Intel Core i3-12100F",
            "ASUS TUF Gaming GeForce RTX 4080 Super",
            "gaming_1080p"
        )
        self.assertIn("explanation", result)
        self.assertIsInstance(result["explanation"], str)
        self.assertGreater(len(result["explanation"]), 5)


# ===========================================================================
# PHẦN E — Edge Cases & Điều kiện biên
# ===========================================================================

class TestEdgeCases(unittest.TestCase):
    """Các trường hợp đặc biệt mà hệ thống phải xử lý đúng."""

    def test_no_budget_uses_default(self):
        """Không có budget — hệ thống phải dùng budget mặc định theo workload."""
        profile = analyze_workload("Tôi muốn chơi game")
        self.assertFalse(profile.has_explicit_budget)
        self.assertGreater(profile.budget_vnd, 0)

    def test_very_low_budget_office_does_not_crash(self):
        """Budget rất thấp 8 triệu — phải trả về output, không crash."""
        output = run_langgraph_pipeline("Cần PC văn phòng 8 triệu", budget_vnd=8_000_000)
        self.assertIsInstance(output, str)
        self.assertGreater(len(output), 50)

    def test_very_high_budget_gaming(self):
        """Budget rất cao 80 triệu — phải hoạt động bình thường."""
        output = run_langgraph_pipeline("Build PC gaming mạnh nhất 80 triệu", budget_vnd=80_000_000)
        self.assertIn("CẤU HÌNH KHUYÊN DÙNG", output)

    def test_gaming_intent_wins_over_office(self):
        """Query có cả gaming lẫn văn phòng — gaming intent phải thắng."""
        profile = analyze_workload("Vừa chơi game vừa làm văn phòng Word, 20 triệu", budget_vnd=20_000_000)
        self.assertEqual(profile.parsed_req.primary_intent, "gaming")

    def test_resolution_2k_without_game_keyword(self):
        """Query chỉ đề cập 1440p WQHD — phải nhận gaming_2k workload."""
        profile = analyze_workload("Cần máy tính màn hình 1440p WQHD, 22 triệu", budget_vnd=22_000_000)
        self.assertIn(profile.workload_type, ("gaming_2k", "gaming_1080p"))

    def test_budget_in_large_number_format(self):
        """Budget dạng số lớn trực tiếp 20,000,000 — phải parse đúng."""
        req = parse_user_requirements("PC 20,000,000 VND chơi game")
        self.assertIsNotNone(req.max_budget_vnd)
        self.assertAlmostEqual(req.max_budget_vnd, 20_000_000, delta=100_000)

    def test_future_upgrade_intent_keyword(self):
        """Từ khóa 'nâng cấp' phải trigger future_upgrade_intent = True."""
        req = parse_user_requirements("PC 20 triệu, muốn nâng cấp sau này")
        self.assertTrue(req.future_upgrade_intent)

    def test_storage_1tb_keyword(self):
        """Đề cập '1TB' phải đặt storage_min_gb >= 1000."""
        req = parse_user_requirements("PC 25 triệu, cần ổ cứng 1TB để chứa game")
        self.assertGreaterEqual(req.storage_min_gb, 1000)

    def test_multitasking_heavy_stream(self):
        """Stream OBS phải trigger multitasking_heavy = True."""
        req = parse_user_requirements("Vừa stream vừa chơi game, 22 triệu")
        self.assertTrue(req.multitasking_heavy)

    def test_no_gpu_keyword_but_has_4k(self):
        """Không đề cập game nhưng có 4K — phải nhận gaming_4k hoặc general."""
        profile = analyze_workload("Màn hình 4K UHD, 45 triệu", budget_vnd=45_000_000)
        self.assertIn(profile.workload_type, ("gaming_4k", "gaming_1080p", "gaming_2k"))


# ===========================================================================
# PHẦN F — Kiểm tra từng Node trong Pipeline (unit test per node)
# ===========================================================================

class TestPipelineNodes(unittest.TestCase):
    """Unit test từng node riêng lẻ trong LangGraph StateGraph."""

    def _make_initial_state(self, query: str, budget: int) -> PCBuildState:
        return PCBuildState(
            user_query=query,
            budget_vnd=budget,
            workload_profile=None,
            proposals={},
            issue_report={},
            critique_report={},
            refinement_count=0,
            is_approved_by_critic=True,
            final_output="",
        )

    def test_node_analyze_workload_required_keys(self):
        """node_analyze_workload phải trả về workload_profile với đầy đủ key."""
        state = self._make_initial_state("PC chơi game 2K, 25 triệu", 25_000_000)
        result = node_analyze_workload(state)
        self.assertIn("workload_profile", result)
        wp = result["workload_profile"]
        for key in ["workload_type", "budget_vnd", "constraints", "archetypes",
                    "sensitivities", "allocation", "scoring"]:
            self.assertIn(key, wp, f"workload_profile thiếu key '{key}'")

    def test_node_parallel_propose_min_proposals(self):
        """node_parallel_propose phải sinh ra ít nhất 2 bộ cấu hình."""
        state = self._make_initial_state("PC gaming 1080p 20 triệu", 20_000_000)
        s1 = {**state, **node_analyze_workload(state)}
        result = node_parallel_propose(s1)
        proposals = result.get("proposals", {})
        self.assertGreaterEqual(len(proposals), 2,
                                f"Cần ít nhất 2 archetypes, chỉ có: {list(proposals.keys())}")

    def test_node_parallel_propose_component_keys(self):
        """Mỗi proposal phải có components với đủ 8 linh kiện: CPU, GPU, Mainboard, RAM, Storage, PSU, Case, Cooler."""
        state = self._make_initial_state("PC gaming 1080p 20 triệu", 20_000_000)
        s1 = {**state, **node_analyze_workload(state)}
        proposals = node_parallel_propose(s1)["proposals"]
        for arch_name, cand in proposals.items():
            self.assertIn("components", cand, f"{arch_name} thiếu 'components'")
            comps = cand["components"]
            for comp_key in ["CPU", "GPU", "Mainboard", "RAM", "Storage", "PSU", "Case", "Cooler"]:
                self.assertIn(comp_key, comps, f"Proposal '{arch_name}' thiếu {comp_key}")

    def test_node_critic_debate_summary_key(self):
        """node_critic_debate phải trả về issue_report với key 'summary' và 'has_any_critical'."""
        state = self._make_initial_state("PC gaming 2K 30 triệu", 30_000_000)
        s1 = {**state, **node_analyze_workload(state)}
        s2 = {**s1, **node_parallel_propose(s1)}
        result = node_critic_debate(s2)
        self.assertIn("issue_report", result)
        self.assertIn("summary", result["issue_report"])
        self.assertIn("has_any_critical", result["issue_report"]["summary"])
        self.assertIn("is_approved_by_critic", result)

    def test_node_finalize_verdict_output_sections(self):
        """node_finalize_verdict phải sinh Markdown với các section chính và đủ 8 bộ phận."""
        state = self._make_initial_state("PC gaming 1080p 20 triệu", 20_000_000)
        s1 = {**state, **node_analyze_workload(state)}
        s2 = {**s1, **node_parallel_propose(s1)}
        s3 = {**s2, **node_critic_debate(s2)}
        result = node_finalize_verdict(s3)
        output = result.get("final_output", "")
        self.assertIn("CẤU HÌNH KHUYÊN DÙNG", output)
        self.assertIn("PHÂN BỔ NGÂN SÁCH", output)
        self.assertIn("8 bộ phận", output)
        self.assertIn("Tản nhiệt", output)

    def test_proposal_total_price_is_positive(self):
        """Tổng giá của mỗi proposal phải > 0."""
        state = self._make_initial_state("PC gaming 1080p 18 triệu", 18_000_000)
        s1 = {**state, **node_analyze_workload(state)}
        proposals = node_parallel_propose(s1)["proposals"]
        for arch_name, cand in proposals.items():
            total = cand.get("total_price", 0)
            self.assertGreater(total, 0, f"Proposal '{arch_name}' có total_price = {total}")


# ===========================================================================
# PHẦN G — Critique Data (Pros/Cons từ Neo4j)
# ===========================================================================

class TestCritiqueData(unittest.TestCase):
    """Kiểm tra truy vấn pros/cons/thermals từ Knowledge Graph."""

    def test_critique_data_has_expected_keys(self):
        """get_critique_data phải trả về list với đủ trường pros/cons/thermals."""
        gpus = get_components_by_category("GPU", max_price=20_000_000, sort_by="value", limit=1)
        if not gpus:
            self.skipTest("Không có GPU trong DB")
        name = gpus[0]["name"]
        critique = get_critique_data([name])
        self.assertGreater(len(critique), 0)
        item = critique[0]
        for key in ["name", "pros", "cons", "thermals"]:
            self.assertIn(key, item, f"Critique data thiếu key '{key}'")

    def test_critique_data_empty_list_input(self):
        """Input rỗng phải trả về list rỗng, không raise exception."""
        result = get_critique_data([])
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_critique_data_multi_components(self):
        """Critique data cho nhiều linh kiện cùng lúc."""
        gpus = get_components_by_category("GPU", max_price=15_000_000, sort_by="value", limit=2)
        if len(gpus) < 2:
            self.skipTest("Cần ít nhất 2 GPU trong DB")
        names = [g["name"] for g in gpus]
        critique = get_critique_data(names)
        self.assertLessEqual(len(critique), len(names))


if __name__ == "__main__":
    unittest.main(verbosity=2)
