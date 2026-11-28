import unittest
from src.services.workload_analyzer import (
    analyze_workload,
    parse_user_requirements,
)
from src.database.cypher_queries import (
    get_gpu_candidates_for_workload,
    get_cpu_candidates_for_workload,
)
from src.agents.nodes.deep_lane_nodes import (
    _build_archetype_candidate,
    node_critic_debate,
    node_refiner_adjust,
)


class TestSpecializedWorkloads(unittest.TestCase):
    """Kiểm thử chuyên sâu cho 3 trường hợp chuyên biệt: Giả lập, AI/ML, Đồ họa & 3D."""

    def test_emulator_workload_analysis(self):
        """1. Kiểm tra nhận diện nhu cầu giả lập Android nhiều tab."""
        prof_small = analyze_workload("Tư vấn build PC chạy NoxPlayer 10 tab mượt mà ngân sách 20 triệu", 20_000_000)
        self.assertEqual(prof_small.workload_type, "emulator_multitab")
        self.assertGreaterEqual(prof_small.constraints.ram_min_gb, 32)
        self.assertGreaterEqual(prof_small.constraints.cpu_cores_min, 8)

        # 20 - 30+ tab
        prof_large = analyze_workload("Tư vấn dàn máy kéo 25 tab LDPlayer cày game giả lập 35 triệu", 35_000_000)
        self.assertEqual(prof_large.workload_type, "emulator_multitab")
        self.assertGreaterEqual(prof_large.constraints.ram_min_gb, 64)
        self.assertGreaterEqual(prof_large.constraints.cpu_cores_min, 12)

    def test_ai_ml_workload_analysis_and_rules(self):
        """2. Kiểm tra nhận diện và luật bắt buộc NVIDIA GPU + VRAM + RAM cho AI/ML."""
        prof = analyze_workload("Build PC chạy AI Deep Learning huấn luyện Stable Diffusion và LLM", 35_000_000)
        self.assertEqual(prof.workload_type, "ai_ml")
        self.assertGreaterEqual(prof.constraints.vram_min_gb, 12)

        # Kiểm tra Cypher query GPU chỉ trả về NVIDIA GPU
        gpus = get_gpu_candidates_for_workload(
            workload_type="ai_ml",
            max_price=25_000_000,
            vram_min_gb=12,
            strategy="performance",
            require_nvidia=True,
            limit=5
        )
        for g in gpus:
            g_text = f"{g.get('name', '')} {g.get('chipset', '')} {g.get('brand', '')}".lower()
            self.assertTrue(any(k in g_text for k in ["geforce", "rtx", "gtx", "nvidia"]), f"GPU {g['name']} must be NVIDIA")
            self.assertFalse(any(k in g_text for k in ["radeon", "arc"]), f"GPU {g['name']} must not be AMD or Intel Arc")

    def test_content_creation_workload_analysis(self):
        """3. Kiểm tra nhận diện và luật cho Đồ họa 2D / Video Editing & 3D Render."""
        # 2D / Video Editing
        prof_video = analyze_workload("Build máy dựng video Premiere Pro và After Effects 25 triệu", 25_000_000)
        self.assertEqual(prof_video.workload_type, "content_creation")
        self.assertGreaterEqual(prof_video.constraints.ram_min_gb, 32)

        # 3D Render (Blender, Cinema4D, V-Ray, Unreal)
        prof_3d = analyze_workload("Cần máy render 3D kiến trúc Blender V-Ray Unreal Engine 40 triệu", 40_000_000)
        self.assertEqual(prof_3d.workload_type, "content_creation")
        self.assertGreaterEqual(prof_3d.constraints.vram_min_gb, 12)
        self.assertGreaterEqual(prof_3d.constraints.cpu_cores_min, 8)

    def test_critic_debate_ai_and_emulator_rules(self):
        """4. Kiểm tra Critic bắt lỗi non-NVIDIA cho AI và thiếu RAM/CPU cho Giả lập."""
        # Fake state AI với GPU AMD và RAM < 2x VRAM
        state_ai = {
            "proposals": {
                "proposer_a": {
                    "components": {
                        "CPU": "CPU AMD Ryzen 5 7600",
                        "GPU": "Card màn hình ASUS Dual Radeon RX 7600 EVO OC Edition 8GB",
                        "RAM": "RAM Desktop Kingston Fury Beast 16GB DDR5 5200MHz",
                        "Mainboard": "Mainboard ASUS TUF GAMING B650M-PLUS WIFI",
                        "PSU": "Nguồn máy tính MSI MAG A650BN 650W 80 Plus Bronze",
                        "Storage": "Ổ cứng SSD Kingston NV2 1TB M.2 PCIe Gen4 NVMe",
                        "Case": "Vỏ máy tính Xigmatek Gaming X 3FX 3 fan LED",
                        "Cooler": "Tản Nhiệt Khí CPU ID-Cooling SE-214-XT ARGB"
                    },
                    "total_price": 20_000_000,
                    "rule_check": {"failed_rules": [], "warnings": []}
                }
            },
            "workload_profile": {
                "workload_type": "ai_ml",
                "constraints": {"vram_min_gb": 12, "ram_min_gb": 32}
            },
            "budget_vnd": 25_000_000,
            "user_query": "Build PC học AI Deep Learning và LLM"
        }
        res_ai = node_critic_debate(state_ai)
        crits = res_ai["issue_report"]["proposer_a"]["critical"]
        self.assertTrue(any("[AI GPU VENDOR]" in c for c in crits), "Critic must flag AMD GPU for AI")
        self.assertTrue(any("[AI VRAM MIN]" in c or "[VRAM]" in c for c in crits), "Critic must flag low VRAM for AI")

        # Fake state Emulator với CPU 4 nhân và RAM 16GB
        state_emu = {
            "proposals": {
                "proposer_a": {
                    "components": {
                        "CPU": "CPU Intel Core i3-12100F",
                        "GPU": "Card màn hình ASUS Dual GeForce RTX 4060 White OC Edition 8GB",
                        "RAM": "RAM Desktop Kingston Fury Beast 16GB DDR4 3200MHz",
                        "Mainboard": "Mainboard ASUS PRIME H610M-K D4",
                        "PSU": "Nguồn máy tính MSI MAG A650BN 650W 80 Plus Bronze",
                        "Storage": "Ổ cứng SSD Kingston NV2 1TB M.2 PCIe Gen4 NVMe",
                        "Case": "Vỏ máy tính Xigmatek Gaming X 3FX 3 fan LED",
                        "Cooler": "Tản Nhiệt Khí CPU ID-Cooling SE-214-XT ARGB"
                    },
                    "total_price": 18_000_000,
                    "rule_check": {"failed_rules": [], "warnings": []}
                }
            },
            "workload_profile": {
                "workload_type": "emulator_multitab",
                "constraints": {"cpu_cores_min": 8, "ram_min_gb": 32}
            },
            "budget_vnd": 20_000_000,
            "user_query": "Build PC chạy giả lập NoxPlayer 15 tab"
        }
        res_emu = node_critic_debate(state_emu)
        crits_emu = res_emu["issue_report"]["proposer_a"]["critical"]
        self.assertTrue(any("[EMULATOR CPU CORES]" in c for c in crits_emu), "Critic must flag low CPU cores for emulator")
        self.assertTrue(any("[EMULATOR RAM CAPACITY]" in c for c in crits_emu), "Critic must flag low RAM for emulator")


if __name__ == "__main__":
    unittest.main()
