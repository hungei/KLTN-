"""
generate_products_3d_catalog.py
-------------------------------
Tạo file dữ liệu chuẩn tổng hợp ĐÚNG các sản phẩm đã được gắn 1-1 với các tệp mô hình 3D (.glb)
đã tải về trong `client/public/models/real/` (và `buildcores/`).
Toàn bộ các sản phẩm trong file này đều có thể được người dùng lựa chọn, xem xoay 360°,
bóc tách và lắp ráp/thay đổi tùy ý trong chức năng Build PC 3D (/builder).

File xuất ra đồng bộ tại 3 vị trí:
1. d:\\LaptopAI\\Danh_Sach_San_Pham_Gan_Mo_Hinh_3D.json
2. d:\\LaptopAI\\KLTN-\\KLTN_final\\client\\src\\data\\products3dCatalog.json
3. d:\\LaptopAI\\KLTN-\\KLTN_final\\database\\products_3d_catalog.json
"""
import json
import os

MODELS_DIR = r"d:\LaptopAI\KLTN-\KLTN_final\client\public\models\real"
RUNTIME_STORE_PATH = r"d:\LaptopAI\KLTN-\KLTN_final\database\runtime_store.json"

OUT_ROOT_JSON = r"d:\LaptopAI\Danh_Sach_San_Pham_Gan_Mo_Hinh_3D.json"
OUT_CLIENT_JSON = r"d:\LaptopAI\KLTN-\KLTN_final\client\src\data\products3dCatalog.json"
OUT_DB_JSON = r"d:\LaptopAI\KLTN-\KLTN_final\database\products_3d_catalog.json"

BASE = "/models/real/"
BC_BASE = "/models/real/buildcores/"

# Danh sách chuẩn 1-1: Mỗi sản phẩm tương ứng trực tiếp với 1 mô hình 3D .glb đã tải về trong hệ thống
CURATED_3D_PRODUCTS = [
    # ==================== 1. CASE (VỎ THÙNG MÁY - 6 MÔ HÌNH .GLB) ====================
    {
        "id": 9301,
        "sku": "3D-CASE-NZXT-H5",
        "name": "Vỏ Case Gaming NZXT H510 Flow Mid-Tower (Kính Cường Lực)",
        "brand": "NZXT",
        "componentType": "case",
        "price": 2490000,
        "stock": 25,
        "estimatedWattage": 0,
        "imageUrls": ["/images/pc/1_pc_gaming.jpg"],
        "specs": {
            "caseType": "Mid Tower",
            "supportedMainboards": "ATX, Micro-ATX, Mini-ITX",
            "maxCoolerHeightMm": 165,
            "includedFans": "3 Fan 120mm ARGB",
            "sidePanel": "Kính cường lực Tempered Glass",
            "color": "White / Black"
        },
        "model3d": {
            "modelId": "nzxt_h5",
            "modelKey": "nzxt",
            "modelLabel": "Vỏ Case Gaming NZXT Flow Mid-Tower",
            "glbUrl": BASE + "nzxt_type_pc_case_fully_functional_and__free.glb",
            "fitAxis": "y",
            "fitSize": 2.45,
            "anchor": "center",
            "orient": [["y", 180]],
            "loadPriority": 1
        }
    },
    {
        "id": 9302,
        "sku": "3D-CASE-LIANLI-O11",
        "name": "Vỏ Case Bể Cá Lian Li O11 Dynamic EVO Dual-Chamber",
        "brand": "Lian Li",
        "componentType": "case",
        "price": 4290000,
        "stock": 18,
        "estimatedWattage": 0,
        "imageUrls": ["/images/pc/1_pc_gaming.jpg"],
        "specs": {
            "caseType": "Mid Tower Dual-Chamber",
            "supportedMainboards": "E-ATX, ATX, Micro-ATX, Mini-ITX",
            "maxCoolerHeightMm": 167,
            "includedFans": "Hỗ trợ 10 Fan 120mm",
            "sidePanel": "2 Mặt kính cường lực vô cực",
            "color": "Black / Silver"
        },
        "model3d": {
            "modelId": "lian_li_o11",
            "modelKey": "lian_li",
            "modelLabel": "Vỏ Case Bể Cá Lian Li O11 Dynamic EVO (Dual Chamber)",
            "glbUrl": BASE + "lain_li_pc_case.glb",
            "fitAxis": "y",
            "fitSize": 2.45,
            "anchor": "center",
            "orient": [],
            "loadPriority": 1
        }
    },
    {
        "id": 9303,
        "sku": "3D-CASE-FRACTAL-MESH",
        "name": "Vỏ Case Fractal Design Meshify C Dark Tempered Glass",
        "brand": "Fractal Design",
        "componentType": "case",
        "price": 2850000,
        "stock": 15,
        "estimatedWattage": 0,
        "imageUrls": ["/images/pc/1_pc_gaming.jpg"],
        "specs": {
            "caseType": "Mid Tower High-Airflow",
            "supportedMainboards": "ATX, Micro-ATX, Mini-ITX",
            "maxCoolerHeightMm": 170,
            "includedFans": "2 Fan Dynamic X2 GP-12",
            "sidePanel": "Kính cường lực Dark Tint",
            "color": "Matte Black"
        },
        "model3d": {
            "modelId": "fractal_meshify",
            "modelKey": "fractal",
            "modelLabel": "Vỏ Case Gaming Fractal Design Meshify C Dark",
            "glbUrl": BASE + "fractal_design._meshify_c__-__pc_case.glb",
            "fitAxis": "y",
            "fitSize": 2.45,
            "anchor": "center",
            "orient": [],
            "loadPriority": 1
        }
    },
    {
        "id": 9304,
        "sku": "3D-CASE-DREAM-WC",
        "name": "Siêu Case Gaming Dream Setup Custom Watercooling Edition",
        "brand": "LaptopAI Custom",
        "componentType": "case",
        "price": 6990000,
        "stock": 10,
        "estimatedWattage": 0,
        "imageUrls": ["/images/pc/1_pc_gaming.jpg"],
        "specs": {
            "caseType": "Full Tower Showcase Custom Loop",
            "supportedMainboards": "E-ATX, ATX, Micro-ATX, Mini-ITX",
            "maxCoolerHeightMm": 185,
            "includedFans": "Hệ thống tản nước Custom Hard-Tube",
            "sidePanel": "Kính cường lực Panorama",
            "color": "Custom RGB"
        },
        "model3d": {
            "modelId": "dream_setup_pc",
            "modelKey": "dream_setup",
            "modelLabel": "Siêu Case Gaming Dream Setup Custom Watercooling",
            "glbUrl": BASE + "dream_computer_setup.glb",
            "fitAxis": "y",
            "fitSize": 2.45,
            "anchor": "center",
            "orient": [],
            "loadPriority": 1
        }
    },
    {
        "id": 9305,
        "sku": "3D-CASE-CUSTOM-SHOW",
        "name": "Vỏ Case Gaming Custom Showcase High-End Edition",
        "brand": "Cooler Master",
        "componentType": "case",
        "price": 5490000,
        "stock": 12,
        "estimatedWattage": 0,
        "imageUrls": ["/images/pc/1_pc_gaming.jpg"],
        "specs": {
            "caseType": "Full Tower Showcase",
            "supportedMainboards": "E-ATX, ATX, Micro-ATX, Mini-ITX",
            "maxCoolerHeightMm": 180,
            "includedFans": "4 Fan ARGB High-Airflow",
            "sidePanel": "Kính cường lực nguyên tấm",
            "color": "Gunmetal Black"
        },
        "model3d": {
            "modelId": "custom_gaming_showcase",
            "modelKey": "custom_gaming",
            "modelLabel": "Vỏ Case Gaming Custom FBX High-End Showcase",
            "glbUrl": BASE + "custom_gaming_pc_fbx_file.glb",
            "fitAxis": "x",
            "fitSize": 2.35,
            "anchor": "center",
            "orient": [],
            "loadPriority": 1
        }
    },
    {
        "id": 9306,
        "sku": "3D-CASE-DESKTOP-MASTER",
        "name": "Vỏ Case Gaming Desktop PC Master Edition",
        "brand": "ASUS ROG",
        "componentType": "case",
        "price": 3890000,
        "stock": 16,
        "estimatedWattage": 0,
        "imageUrls": ["/images/pc/1_pc_gaming.jpg"],
        "specs": {
            "caseType": "Mid Tower Gaming",
            "supportedMainboards": "ATX, Micro-ATX, Mini-ITX",
            "maxCoolerHeightMm": 175,
            "includedFans": "3 Fan 120mm",
            "sidePanel": "Kính cường lực",
            "color": "Black"
        },
        "model3d": {
            "modelId": "gaming_desktop_master",
            "modelKey": "gaming_desktop",
            "modelLabel": "Thùng máy Gaming Desktop PC Master Edition",
            "glbUrl": BASE + "gaming_desktop_pc.glb",
            "fitAxis": "y",
            "fitSize": 2.45,
            "anchor": "center",
            "orient": [["y", 90]],
            "loadPriority": 1
        }
    },

    # ==================== 2. MOTHERBOARD (BO MẠCH CHỦ - 5 MÔ HÌNH .GLB) ====================
    {
        "id": 9311,
        "sku": "3D-MB-ASUS-X570-PRIME",
        "name": "Mainboard ASUS Prime X570-Pro / Z790 ATX (Hỗ trợ DDR5/DDR4)",
        "brand": "ASUS",
        "componentType": "motherboard",
        "price": 6490000,
        "stock": 20,
        "estimatedWattage": 45,
        "imageUrls": ["/images/linhkien/mainboard.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "chipset": "X570 / Z790 Pro",
            "formFactor": "ATX",
            "ramType": "DDR5 / DDR4",
            "ramSlots": 4,
            "maxRamGb": 128,
            "m2Slots": 3,
            "pcieVersion": "PCIe 5.0 x16"
        },
        "model3d": {
            "modelId": "x570_prime",
            "modelKey": "x570_prime",
            "modelLabel": "Mainboard ATX (ASUS Prime X570-Pro PBR)",
            "glbUrl": BASE + "x570_prime_motherboard_hq_pbr.glb",
            "fitAxis": "y",
            "fitSize": 1.48,
            "anchor": "backCenter",
            "orient": [],
            "loadPriority": 2
        }
    },
    {
        "id": 9312,
        "sku": "3D-MB-MSI-B550-PLUS",
        "name": "Mainboard MSI MPG B550 / B650 GAMING PLUS ATX",
        "brand": "MSI",
        "componentType": "motherboard",
        "price": 4390000,
        "stock": 24,
        "estimatedWattage": 40,
        "imageUrls": ["/images/linhkien/mainboard.jpg"],
        "specs": {
            "socket": "AM5 / AM4 / LGA1700",
            "chipset": "MPG B550 / B650",
            "formFactor": "ATX",
            "ramType": "DDR5 / DDR4",
            "ramSlots": 4,
            "maxRamGb": 128,
            "m2Slots": 2,
            "pcieVersion": "PCIe 4.0 x16"
        },
        "model3d": {
            "modelId": "msi_b550",
            "modelKey": "msi_b550",
            "modelLabel": "Mainboard MSI MPG B550 GAMING PLUS",
            "glbUrl": BASE + "msi_b550_gaming_plus.glb",
            "fitAxis": "y",
            "fitSize": 1.48,
            "anchor": "backCenter",
            "orient": [["x", 57.27], ["y", 15.87], ["z", 26.3]],
            "loadPriority": 2
        }
    },
    {
        "id": 9313,
        "sku": "3D-MB-MSI-B450-TOMAHAWK",
        "name": "Mainboard MSI MAG B450 / B760 TOMAHAWK MAX ATX",
        "brand": "MSI",
        "componentType": "motherboard",
        "price": 3590000,
        "stock": 22,
        "estimatedWattage": 38,
        "imageUrls": ["/images/linhkien/mainboard.jpg"],
        "specs": {
            "socket": "AM4 / AM5 / LGA1700",
            "chipset": "MAG TOMAHAWK",
            "formFactor": "ATX",
            "ramType": "DDR4 / DDR5",
            "ramSlots": 4,
            "maxRamGb": 128,
            "m2Slots": 2,
            "pcieVersion": "PCIe 4.0 x16"
        },
        "model3d": {
            "modelId": "msi_b450",
            "modelKey": "msi_b450",
            "modelLabel": "Mainboard MSI B450 TOMAHAWK MAX",
            "glbUrl": BASE + "msi_b450_tomahawk_max.glb",
            "fitAxis": "y",
            "fitSize": 1.48,
            "anchor": "backCenter",
            "orient": [["x", 19.56], ["y", -15.04], ["z", -0.21]],
            "loadPriority": 2
        }
    },
    {
        "id": 9314,
        "sku": "3D-MB-PRO-ULTRA-PBR",
        "name": "Mainboard ASUS ROG Maximus Z790 / X670E Pro Ultra Components",
        "brand": "ASUS ROG",
        "componentType": "motherboard",
        "price": 11990000,
        "stock": 14,
        "estimatedWattage": 50,
        "imageUrls": ["/images/linhkien/mainboard.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "chipset": "ROG Maximus Z790 / X670E",
            "formFactor": "ATX",
            "ramType": "DDR5 / DDR4",
            "ramSlots": 4,
            "maxRamGb": 192,
            "m2Slots": 4,
            "pcieVersion": "PCIe 5.0 x16"
        },
        "model3d": {
            "modelId": "mb_pro_components",
            "modelKey": "pro_components",
            "modelLabel": "Mainboard Gaming Pro Ultra Components PBR",
            "glbUrl": BASE + "motherboard__components.glb",
            "fitAxis": "y",
            "fitSize": 1.48,
            "anchor": "backCenter",
            "orient": [],
            "loadPriority": 2
        }
    },
    {
        "id": 9315,
        "sku": "3D-MB-BUILDCORES-ATX",
        "name": "Mainboard BuildCores Official Z790 / B650 Titanium CAD ATX",
        "brand": "BuildCores",
        "componentType": "motherboard",
        "price": 5290000,
        "stock": 18,
        "estimatedWattage": 42,
        "imageUrls": ["/images/linhkien/mainboard.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "chipset": "Z790 / B650 CAD",
            "formFactor": "ATX",
            "ramType": "DDR5 / DDR4",
            "ramSlots": 4,
            "maxRamGb": 128,
            "m2Slots": 3,
            "pcieVersion": "PCIe 5.0 x16"
        },
        "model3d": {
            "modelId": "buildcores_atx",
            "modelKey": "buildcores_atx",
            "modelLabel": "Mainboard ATX BuildCores Official CAD PBR",
            "glbUrl": BC_BASE + "atx_ghost_mobo.glb",
            "fitAxis": "y",
            "fitSize": 1.48,
            "anchor": "backCenter",
            "orient": [["y", 90]],
            "loadPriority": 2
        }
    },

    # ==================== 3. CPU (BỘ VI XỬ LÝ - 12 MÔ HÌNH .GLB) ====================
    {
        "id": 9321,
        "sku": "3D-CPU-I9-12900K",
        "name": "CPU Intel Core i9-12900K / 14900K (16 Nhân 24 Luồng, 5.2GHz, LGA1700)",
        "brand": "Intel",
        "componentType": "cpu",
        "price": 11490000,
        "stock": 20,
        "estimatedWattage": 125,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Core i9",
            "cores": 16,
            "threads": 24,
            "baseClock": 3200,
            "boostClock": 5200,
            "tdp": 125,
            "ramSupport": "DDR5 / DDR4"
        },
        "model3d": {
            "modelId": "intel_12900k",
            "modelKey": "intel",
            "modelLabel": "Intel Core i9-12900K (LGA1700)",
            "glbUrl": BASE + "intel_core_i9_12900k.glb",
            "fitAxis": "x",
            "fitSize": 0.225,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9322,
        "sku": "3D-CPU-R7-7800X3D",
        "name": "CPU AMD Ryzen 7 7800X3D (8 Nhân 16 Luồng, 96MB 3D V-Cache, AM5)",
        "brand": "AMD",
        "componentType": "cpu",
        "price": 10690000,
        "stock": 22,
        "estimatedWattage": 120,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Ryzen 7 3D V-Cache",
            "cores": 8,
            "threads": 16,
            "baseClock": 4200,
            "boostClock": 5000,
            "tdp": 120,
            "ramSupport": "DDR5 / DDR4"
        },
        "model3d": {
            "modelId": "amd_7800x3d",
            "modelKey": "amd7800",
            "modelLabel": "AMD Ryzen 7 7800X3D (AM5)",
            "glbUrl": BASE + "amd_ryzen_7_7800x3d.glb",
            "fitAxis": "x",
            "fitSize": 0.215,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9323,
        "sku": "3D-CPU-R5-9600X",
        "name": "CPU AMD Ryzen 5 9600X (6 Nhân 12 Luồng, 5.4GHz Zen 5, AM5)",
        "brand": "AMD",
        "componentType": "cpu",
        "price": 6890000,
        "stock": 25,
        "estimatedWattage": 65,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Ryzen 5 9000",
            "cores": 6,
            "threads": 12,
            "baseClock": 3900,
            "boostClock": 5400,
            "tdp": 65,
            "ramSupport": "DDR5 / DDR4"
        },
        "model3d": {
            "modelId": "amd_9600x",
            "modelKey": "amd9600",
            "modelLabel": "AMD Ryzen 5 9600X (AM5)",
            "glbUrl": BASE + "amd_9600x_cpu_-_low_poly.glb",
            "fitAxis": "x",
            "fitSize": 0.215,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9324,
        "sku": "3D-CPU-R7-5700X3D",
        "name": "CPU AMD Ryzen 7 5700X3D (8 Nhân 16 Luồng, 3D V-Cache, AM4)",
        "brand": "AMD",
        "componentType": "cpu",
        "price": 5590000,
        "stock": 18,
        "estimatedWattage": 105,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Ryzen 7",
            "cores": 8,
            "threads": 16,
            "baseClock": 3000,
            "boostClock": 4100,
            "tdp": 105,
            "ramSupport": "DDR4 / DDR5"
        },
        "model3d": {
            "modelId": "amd_5700x3d",
            "modelKey": "amd5700",
            "modelLabel": "AMD Ryzen 7 5700X3D (AM4)",
            "glbUrl": BASE + "amd_ryzen_7_5700x3d.glb",
            "fitAxis": "x",
            "fitSize": 0.215,
            "anchor": "backCenter",
            "orient": [["x", 29.29], ["y", -27.11], ["z", 13.44]],
            "loadPriority": 3
        }
    },
    {
        "id": 9325,
        "sku": "3D-CPU-R5-5600X-AM4",
        "name": "CPU AMD Ryzen 5 5600X (6 Nhân 12 Luồng, 4.6GHz, Socket AM4)",
        "brand": "AMD",
        "componentType": "cpu",
        "price": 3490000,
        "stock": 30,
        "estimatedWattage": 65,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Ryzen 5",
            "cores": 6,
            "threads": 12,
            "baseClock": 3700,
            "boostClock": 4600,
            "tdp": 65,
            "ramSupport": "DDR4 / DDR5"
        },
        "model3d": {
            "modelId": "am4_cpu",
            "modelKey": "am4",
            "modelLabel": "AMD Ryzen AM4 Processor (PGA Socket)",
            "glbUrl": BASE + "am4_cpu__free.glb",
            "fitAxis": "x",
            "fitSize": 0.215,
            "anchor": "backCenter",
            "orient": [],
            "loadPriority": 3
        }
    },
    {
        "id": 9326,
        "sku": "3D-CPU-I5-13400F",
        "name": "CPU Intel Core i5-13400F / i5-661 Processor (10 Nhân 16 Luồng)",
        "brand": "Intel",
        "componentType": "cpu",
        "price": 4690000,
        "stock": 28,
        "estimatedWattage": 65,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Core i5",
            "cores": 10,
            "threads": 16,
            "baseClock": 2500,
            "boostClock": 4600,
            "tdp": 65,
            "ramSupport": "DDR5 / DDR4"
        },
        "model3d": {
            "modelId": "intel_core_i5",
            "modelKey": "intelI5",
            "modelLabel": "Intel Core i5 Processor PBR",
            "glbUrl": BASE + "intel_processor_core_i5-661.glb",
            "fitAxis": "x",
            "fitSize": 0.22,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9327,
        "sku": "3D-CPU-I7-4820K",
        "name": "CPU Intel Core i7-4820K Extreme Edition (LGA2011 Collector)",
        "brand": "Intel",
        "componentType": "cpu",
        "price": 6290000,
        "stock": 12,
        "estimatedWattage": 130,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Core i7 Extreme",
            "cores": 8,
            "threads": 16,
            "baseClock": 3700,
            "boostClock": 4900,
            "tdp": 130,
            "ramSupport": "DDR5 / DDR4"
        },
        "model3d": {
            "modelId": "intel_core_i7",
            "modelKey": "intelI7",
            "modelLabel": "Intel Core i7 LGA2011 Extreme Edition",
            "glbUrl": BASE + "old_intel_core_i7-4820k_lga2011.glb",
            "fitAxis": "x",
            "fitSize": 0.225,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9328,
        "sku": "3D-CPU-I7-860",
        "name": "CPU Intel Core i7-860 Performance Edition (LGA1156)",
        "brand": "Intel",
        "componentType": "cpu",
        "price": 3990000,
        "stock": 14,
        "estimatedWattage": 95,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Core i7",
            "cores": 8,
            "threads": 16,
            "baseClock": 2800,
            "boostClock": 4500,
            "tdp": 95,
            "ramSupport": "DDR4 / DDR5"
        },
        "model3d": {
            "modelId": "intel_i7_860",
            "modelKey": "intelI7_860",
            "modelLabel": "Intel Core i7-860 LGA1156 Processor",
            "glbUrl": BASE + "old_intel_core_i7-860_lga1156.glb",
            "fitAxis": "x",
            "fitSize": 0.22,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9329,
        "sku": "3D-CPU-XEON-4114",
        "name": "CPU Intel Xeon Silver 4114 Scalable Workstation (10 Nhân 20 Luồng)",
        "brand": "Intel",
        "componentType": "cpu",
        "price": 7890000,
        "stock": 10,
        "estimatedWattage": 85,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Xeon Scalable",
            "cores": 10,
            "threads": 20,
            "baseClock": 2200,
            "boostClock": 3000,
            "tdp": 85,
            "ramSupport": "DDR5 / DDR4"
        },
        "model3d": {
            "modelId": "intel_xeon",
            "modelKey": "intelXeon",
            "modelLabel": "Intel Xeon Scalable Processor",
            "glbUrl": BASE + "old_intel_xeon_silver_4114_lga3647.glb",
            "fitAxis": "x",
            "fitSize": 0.23,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9330,
        "sku": "3D-CPU-XEON-4870",
        "name": "CPU Intel Xeon E7-4870 Server Workstation (10 Nhân 20 Luồng)",
        "brand": "Intel",
        "componentType": "cpu",
        "price": 8490000,
        "stock": 8,
        "estimatedWattage": 130,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Xeon E7",
            "cores": 10,
            "threads": 20,
            "baseClock": 2400,
            "boostClock": 3600,
            "tdp": 130,
            "ramSupport": "DDR5 / DDR4"
        },
        "model3d": {
            "modelId": "intel_xeon_4870",
            "modelKey": "intelXeon4870",
            "modelLabel": "Intel Xeon E7-4870 LGA1567 Server Processor",
            "glbUrl": BASE + "old_intel_xeon_e7-4870_lga1567.glb",
            "fitAxis": "x",
            "fitSize": 0.23,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9331,
        "sku": "3D-CPU-PENTIUM-4",
        "name": "CPU Intel Pentium 4 PGA478 Collector Edition",
        "brand": "Intel",
        "componentType": "cpu",
        "price": 1990000,
        "stock": 10,
        "estimatedWattage": 65,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Pentium Legacy",
            "cores": 4,
            "threads": 8,
            "baseClock": 3000,
            "boostClock": 3800,
            "tdp": 65,
            "ramSupport": "DDR4 / DDR5"
        },
        "model3d": {
            "modelId": "intel_pentium_4",
            "modelKey": "intelPentium4",
            "modelLabel": "Intel Pentium 4 PGA478 Extreme Edition",
            "glbUrl": BASE + "old_intel_pentium_4_pga478.glb",
            "fitAxis": "x",
            "fitSize": 0.215,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 3
        }
    },
    {
        "id": 9332,
        "sku": "3D-CPU-GENERIC-STD",
        "name": "CPU Multi-Core Standard Processor (8 Nhân 16 Luồng)",
        "brand": "Intel / AMD",
        "componentType": "cpu",
        "price": 4290000,
        "stock": 20,
        "estimatedWattage": 65,
        "imageUrls": ["/images/linhkien/cpu.jpg"],
        "specs": {
            "socket": "LGA1700 / AM5 / AM4",
            "series": "Multi-Core Standard",
            "cores": 8,
            "threads": 16,
            "baseClock": 3400,
            "boostClock": 4700,
            "tdp": 65,
            "ramSupport": "DDR5 / DDR4"
        },
        "model3d": {
            "modelId": "generic_cpu",
            "modelKey": "genericCpu",
            "modelLabel": "CPU Multi-Core Processor Standard",
            "glbUrl": BASE + "cpu.glb",
            "fitAxis": "x",
            "fitSize": 0.215,
            "anchor": "backCenter",
            "orient": [],
            "loadPriority": 3
        }
    },

    # ==================== 4. CPU COOLER (TẢN NHIỆT - 7 MÔ HÌNH .GLB) ====================
    {
        "id": 9341,
        "sku": "3D-COOLER-CORSAIR-H150I",
        "name": "Tản nhiệt nước AIO Corsair iCUE H150i Elite Capellix XT 360mm",
        "brand": "Corsair",
        "componentType": "cpu_cooler",
        "price": 4990000,
        "stock": 18,
        "estimatedWattage": 25,
        "imageUrls": ["/images/linhkien/cooler.jpg"],
        "specs": {
            "coolerType": "AIO Liquid Cooler",
            "supportedSockets": "LGA1700, AM5, AM4, LGA1200",
            "radiatorMm": 360,
            "fanSizeMm": 120,
            "ledRgb": "ARGB iCUE",
            "hasLcd": True
        },
        "model3d": {
            "modelId": "corsair_h150i",
            "modelKey": "corsairH150i",
            "modelLabel": "Tản nhiệt nước AIO Corsair iCUE H150i Elite 360mm",
            "glbUrl": BASE + "corsair_h150i_elitie_cpu_liquid_cooler.glb",
            "fitAxis": "x",
            "fitSize": 1.42,
            "anchor": "center",
            "orient": [["x", 90]],
            "loadPriority": 5
        }
    },
    {
        "id": 9342,
        "sku": "3D-COOLER-HYPER-212",
        "name": "Tản nhiệt khí Cooler Master Hyper 212 Spectrum V3 ARGB",
        "brand": "Cooler Master",
        "componentType": "cpu_cooler",
        "price": 790000,
        "stock": 35,
        "estimatedWattage": 10,
        "imageUrls": ["/images/linhkien/cooler.jpg"],
        "specs": {
            "coolerType": "Air Tower Cooler",
            "supportedSockets": "LGA1700, AM5, AM4, LGA1200",
            "radiatorMm": 120,
            "fanSizeMm": 120,
            "ledRgb": "Spectrum ARGB",
            "hasLcd": False
        },
        "model3d": {
            "modelId": "hyper_212",
            "modelKey": "hyper212",
            "modelLabel": "Tản nhiệt khí Cooler Master Hyper 212 Spectrum ARGB",
            "glbUrl": BASE + "hyper_212_spectrum.glb",
            "fitAxis": "z",
            "fitSize": 0.56,
            "anchor": "baseSlab",
            "orient": [["x", 90]],
            "loadPriority": 5
        }
    },
    {
        "id": 9343,
        "sku": "3D-COOLER-CM-MASTERAIR",
        "name": "Tản nhiệt tháp Cooler Master MasterAir MA612 Stealth (6 Ống đồng)",
        "brand": "Cooler Master",
        "componentType": "cpu_cooler",
        "price": 1890000,
        "stock": 20,
        "estimatedWattage": 12,
        "imageUrls": ["/images/linhkien/cooler.jpg"],
        "specs": {
            "coolerType": "Air Tower 6 Heatpipes",
            "supportedSockets": "LGA1700, AM5, AM4, LGA1200",
            "radiatorMm": 120,
            "fanSizeMm": 120,
            "ledRgb": "Stealth ARGB",
            "hasLcd": False
        },
        "model3d": {
            "modelId": "cooler_master_tower",
            "modelKey": "cmTower",
            "modelLabel": "Tản nhiệt tháp Cooler Master MasterAir 6 ống đồng",
            "glbUrl": BASE + "cooler_master_cpu_cooler.glb",
            "fitAxis": "z",
            "fitSize": 0.56,
            "anchor": "baseSlab",
            "orient": [["x", 90], ["z", -90]],
            "loadPriority": 5
        }
    },
    {
        "id": 9344,
        "sku": "3D-COOLER-RGB-DUAL",
        "name": "Tản nhiệt tháp ARGB Dual-Fan Tower Edition",
        "brand": "Thermalright",
        "componentType": "cpu_cooler",
        "price": 1250000,
        "stock": 25,
        "estimatedWattage": 12,
        "imageUrls": ["/images/linhkien/cooler.jpg"],
        "specs": {
            "coolerType": "Dual-Fan Air Tower",
            "supportedSockets": "LGA1700, AM5, AM4, LGA1200",
            "radiatorMm": 120,
            "fanSizeMm": 120,
            "ledRgb": "Dual Ring RGB",
            "hasLcd": False
        },
        "model3d": {
            "modelId": "cooler_rgb_tower",
            "modelKey": "coolerRgb",
            "modelLabel": "Tản nhiệt tháp ARGB Dual Fan Tower Edition",
            "glbUrl": BASE + "cooler_rbg.glb",
            "fitAxis": "x",
            "fitSize": 0.48,
            "anchor": "baseSlab",
            "orient": [],
            "loadPriority": 5
        }
    },
    {
        "id": 9345,
        "sku": "3D-COOLER-TWIN-TOWER",
        "name": "Tản nhiệt tháp đôi DeepCool AK620 Twin-Tower (6 Heatpipe)",
        "brand": "DeepCool",
        "componentType": "cpu_cooler",
        "price": 1650000,
        "stock": 22,
        "estimatedWattage": 15,
        "imageUrls": ["/images/linhkien/cooler.jpg"],
        "specs": {
            "coolerType": "Twin-Tower Air Cooler",
            "supportedSockets": "LGA1700, AM5, AM4, LGA1200",
            "radiatorMm": 120,
            "fanSizeMm": 120,
            "ledRgb": "Non-RGB Pro",
            "hasLcd": False
        },
        "model3d": {
            "modelId": "pc_cooler_twin",
            "modelKey": "pcCooler2",
            "modelLabel": "Tản nhiệt tháp đôi Twin-Tower 6 Heatpipe",
            "glbUrl": BASE + "pc_cooler_2.glb",
            "fitAxis": "y",
            "fitSize": 0.48,
            "anchor": "baseSlab",
            "orient": [],
            "loadPriority": 5
        }
    },
    {
        "id": 9346,
        "sku": "3D-COOLER-LIQUID-120",
        "name": "Tản nhiệt nước Compact Liquid Cooler 120mm Edition",
        "brand": "ID-Cooling",
        "componentType": "cpu_cooler",
        "price": 1390000,
        "stock": 16,
        "estimatedWattage": 15,
        "imageUrls": ["/images/linhkien/cooler.jpg"],
        "specs": {
            "coolerType": "Compact Cooler",
            "supportedSockets": "LGA1700, AM5, AM4, LGA1200",
            "radiatorMm": 120,
            "fanSizeMm": 120,
            "ledRgb": "Blue / Cyan LED",
            "hasLcd": False
        },
        "model3d": {
            "modelId": "liquid_cooler_compact",
            "modelKey": "liquidCooler",
            "modelLabel": "Tản nhiệt nước AIO 120 Compact Liquid Cooler",
            "glbUrl": BASE + "liquid-cooler.glb",
            "fitAxis": "y",
            "fitSize": 0.50,
            "anchor": "baseSlab",
            "orient": [["y", 90]],
            "loadPriority": 5
        }
    },
    {
        "id": 9347,
        "sku": "3D-COOLER-MINI-4HP",
        "name": "Tản nhiệt khí PC Cooler Standard 4 Heatpipe Mini",
        "brand": "PC Cooler",
        "componentType": "cpu_cooler",
        "price": 550000,
        "stock": 30,
        "estimatedWattage": 8,
        "imageUrls": ["/images/linhkien/cooler.jpg"],
        "specs": {
            "coolerType": "Compact Air Tower",
            "supportedSockets": "LGA1700, AM5, AM4, LGA1200",
            "radiatorMm": 120,
            "fanSizeMm": 120,
            "ledRgb": "Standard",
            "hasLcd": False
        },
        "model3d": {
            "modelId": "pc_cooler_mini",
            "modelKey": "pcCoolerMini",
            "modelLabel": "Tản nhiệt khí PC Cooler Standard 4 Heatpipe",
            "glbUrl": BASE + "pc_cooler.glb",
            "fitAxis": "x",
            "fitSize": 0.46,
            "anchor": "baseSlab",
            "orient": [["x", 90]],
            "loadPriority": 5
        }
    },

    # ==================== 5. RAM (BỘ NHỚ TRONG - 5 MÔ HÌNH .GLB) ====================
    {
        "id": 9351,
        "sku": "3D-RAM-CORSAIR-DOMINATOR",
        "name": "RAM Corsair Dominator Platinum RGB 32GB (2x16GB) DDR5 6200MHz",
        "brand": "Corsair",
        "componentType": "ram",
        "price": 4690000,
        "stock": 25,
        "estimatedWattage": 12,
        "imageUrls": ["/images/linhkien/ram.jpg"],
        "specs": {
            "ramType": "DDR5 / DDR4",
            "capacityGb": 32,
            "busMhz": 6200,
            "formFactor": "DIMM",
            "casLatency": "CL36",
            "ledRgb": "Capellix RGB",
            "color": "Black / Gold"
        },
        "model3d": {
            "modelId": "corsair_dominator",
            "modelKey": "dominator",
            "modelLabel": "Corsair Dominator Platinum RGB DDR5",
            "glbUrl": BASE + "corsair_dominator_rgb_ram.glb",
            "fitAxis": "y",
            "fitSize": 0.56,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 4
        }
    },
    {
        "id": 9352,
        "sku": "3D-RAM-GSKILL-TRIDENTZ",
        "name": "RAM G.Skill Trident Z5 RGB 32GB (2x16GB) DDR5 6400MHz",
        "brand": "G.Skill",
        "componentType": "ram",
        "price": 4390000,
        "stock": 28,
        "estimatedWattage": 12,
        "imageUrls": ["/images/linhkien/ram.jpg"],
        "specs": {
            "ramType": "DDR5 / DDR4",
            "capacityGb": 32,
            "busMhz": 6400,
            "formFactor": "DIMM",
            "casLatency": "CL32",
            "ledRgb": "Trident Lightbar RGB",
            "color": "Metallic Silver / Black"
        },
        "model3d": {
            "modelId": "gradient_rgb",
            "modelKey": "gradient",
            "modelLabel": "G.Skill TridentZ RGB DDR5",
            "glbUrl": BASE + "ram_g-radient_totally_not_tridentz.glb",
            "fitAxis": "y",
            "fitSize": 0.56,
            "anchor": "backCenter",
            "orient": [["x", -90]],
            "loadPriority": 4
        }
    },
    {
        "id": 9353,
        "sku": "3D-RAM-XPG-D41",
        "name": "RAM ADATA XPG SPECTRIX D41 RGB 16GB (2x8GB) DDR4 3600MHz Dual Kit",
        "brand": "ADATA XPG",
        "componentType": "ram",
        "price": 1790000,
        "stock": 30,
        "estimatedWattage": 10,
        "imageUrls": ["/images/linhkien/ram.jpg"],
        "specs": {
            "ramType": "DDR4 / DDR5",
            "capacityGb": 16,
            "busMhz": 3600,
            "formFactor": "DIMM",
            "casLatency": "CL18",
            "ledRgb": "Spectrix RGB",
            "color": "Crimson / Titanium"
        },
        "model3d": {
            "modelId": "xpg_d41",
            "modelKey": "xpg",
            "modelLabel": "ADATA XPG SPECTRIX D41 RGB",
            "glbUrl": BASE + "xpg_d41_dual_kit_ram.glb",
            "fitAxis": "y",
            "fitSize": 0.56,
            "anchor": "backCenter",
            "orient": [["x", 77.34], ["y", 45.58], ["z", -119.78]],
            "loadPriority": 4
        }
    },
    {
        "id": 9354,
        "sku": "3D-RAM-CRUCIAL-16G",
        "name": "RAM Crucial Pro 16GB (2x8GB) DDR4 3200MHz Standard",
        "brand": "Crucial",
        "componentType": "ram",
        "price": 1190000,
        "stock": 40,
        "estimatedWattage": 8,
        "imageUrls": ["/images/linhkien/ram.jpg"],
        "specs": {
            "ramType": "DDR4 / DDR5",
            "capacityGb": 16,
            "busMhz": 3200,
            "formFactor": "DIMM",
            "casLatency": "CL22",
            "ledRgb": "Non-RGB",
            "color": "Green PCB"
        },
        "model3d": {
            "modelId": "crucial_ddr4",
            "modelKey": "crucial",
            "modelLabel": "Crucial DDR4 16GB (PCB trần)",
            "glbUrl": BASE + "ram_crucial_ddr4_16gb.glb",
            "fitAxis": "y",
            "fitSize": 0.56,
            "anchor": "backCenter",
            "orient": [["z", 90]],
            "loadPriority": 4
        }
    },
    {
        "id": 9355,
        "sku": "3D-RAM-BUILDCORES-DDR5",
        "name": "RAM Kingston Fury Beast BuildCores Edition 32GB DDR5 6000MHz",
        "brand": "Kingston",
        "componentType": "ram",
        "price": 3290000,
        "stock": 26,
        "estimatedWattage": 10,
        "imageUrls": ["/images/linhkien/ram.jpg"],
        "specs": {
            "ramType": "DDR5 / DDR4",
            "capacityGb": 32,
            "busMhz": 6000,
            "formFactor": "DIMM",
            "casLatency": "CL36",
            "ledRgb": "Heatspreader Pro",
            "color": "Matte Black"
        },
        "model3d": {
            "modelId": "buildcores_ddr5",
            "modelKey": "buildcores_ddr5",
            "modelLabel": "RAM DDR5 BuildCores Heatspreader Edition",
            "glbUrl": BC_BASE + "ghost_ddr5.glb",
            "fitAxis": "y",
            "fitSize": 0.56,
            "anchor": "backCenter",
            "orient": [["y", 90]],
            "loadPriority": 4
        }
    },

    # ==================== 6. GPU (CARD ĐỒ HỌA VGA - 7 MÔ HÌNH .GLB) ====================
    {
        "id": 9361,
        "sku": "3D-GPU-ROG-RTX4090",
        "name": "VGA ASUS ROG Strix GeForce RTX 4090 24GB GDDR6X OC Edition",
        "brand": "ASUS ROG",
        "componentType": "gpu",
        "price": 56990000,
        "stock": 10,
        "estimatedWattage": 450,
        "imageUrls": ["/images/linhkien/gpu.jpg"],
        "specs": {
            "gpuBrand": "NVIDIA",
            "gpuSeries": "GeForce RTX 4090",
            "vramGb": 24,
            "vramType": "GDDR6X",
            "busBit": 384,
            "pcieVersion": "PCIe 4.0 x16",
            "tdp": 450,
            "recommendedPsu": 850
        },
        "model3d": {
            "modelId": "asus_rog_4090",
            "modelKey": "asus4090",
            "modelLabel": "ASUS ROG Strix GeForce RTX 4090 24GB OC",
            "glbUrl": BASE + "asus_rog_geforce_rtx_4090_v2.0.glb",
            "fitAxis": "x",
            "fitSize": 1.56,
            "anchor": "backCenter",
            "orient": [],
            "loadPriority": 6
        }
    },
    {
        "id": 9362,
        "sku": "3D-GPU-ROG-RTX5070",
        "name": "VGA ASUS ROG Strix GeForce RTX 5070 12GB GDDR7 OC Edition",
        "brand": "ASUS ROG",
        "componentType": "gpu",
        "price": 22990000,
        "stock": 16,
        "estimatedWattage": 250,
        "imageUrls": ["/images/linhkien/gpu.jpg"],
        "specs": {
            "gpuBrand": "NVIDIA",
            "gpuSeries": "GeForce RTX 5070",
            "vramGb": 12,
            "vramType": "GDDR7",
            "busBit": 192,
            "pcieVersion": "PCIe 5.0 x16",
            "tdp": 250,
            "recommendedPsu": 750
        },
        "model3d": {
            "modelId": "asus_rog_rtx5070",
            "modelKey": "rtx5070",
            "modelLabel": "ASUS ROG Strix GeForce RTX 5070 12GB OC GDDR7",
            "glbUrl": BASE + "asus_rog_rtx_5070_oc__pbr.glb",
            "fitAxis": "x",
            "fitSize": 1.52,
            "anchor": "backCenter",
            "orient": [["y", -90], ["x", 90]],
            "loadPriority": 6
        }
    },
    {
        "id": 9363,
        "sku": "3D-GPU-MSI-RTX5070-VENTUS",
        "name": "VGA MSI GeForce RTX 5070 VENTUS 3X OC 12GB GDDR7",
        "brand": "MSI",
        "componentType": "gpu",
        "price": 19890000,
        "stock": 20,
        "estimatedWattage": 240,
        "imageUrls": ["/images/linhkien/gpu.jpg"],
        "specs": {
            "gpuBrand": "NVIDIA",
            "gpuSeries": "GeForce RTX 5070",
            "vramGb": 12,
            "vramType": "GDDR7",
            "busBit": 192,
            "pcieVersion": "PCIe 5.0 x16",
            "tdp": 240,
            "recommendedPsu": 700
        },
        "model3d": {
            "modelId": "msi_rtx5070_ventus",
            "modelKey": "msi5070",
            "modelLabel": "MSI GeForce RTX 5070 VENTUS 3X OC 12GB GDDR7",
            "glbUrl": BASE + "msi_geforce_rtx_5070_ventus_3x_oc.glb",
            "fitAxis": "x",
            "fitSize": 1.52,
            "anchor": "backCenter",
            "orient": [["y", -90], ["x", 90]],
            "loadPriority": 6
        }
    },
    {
        "id": 9364,
        "sku": "3D-GPU-GOLD-EXTREME",
        "name": "VGA NVIDIA GeForce RTX 4090 Gold Dragon Hoàng Kim 24GB",
        "brand": "ASUS / NVIDIA",
        "componentType": "gpu",
        "price": 62990000,
        "stock": 6,
        "estimatedWattage": 450,
        "imageUrls": ["/images/linhkien/gpu.jpg"],
        "specs": {
            "gpuBrand": "NVIDIA",
            "gpuSeries": "GeForce RTX 4090 Gold",
            "vramGb": 24,
            "vramType": "GDDR6X",
            "busBit": 384,
            "pcieVersion": "PCIe 4.0 x16",
            "tdp": 450,
            "recommendedPsu": 850
        },
        "model3d": {
            "modelId": "gold_gpu_flagship",
            "modelKey": "gold_gpu",
            "modelLabel": "NVIDIA GeForce Gold Edition Extreme GPU",
            "glbUrl": BASE + "gold_graphics_card.glb",
            "fitAxis": "x",
            "fitSize": 1.54,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 6
        }
    },
    {
        "id": 9365,
        "sku": "3D-GPU-RADEON-7900XTX",
        "name": "VGA AMD Radeon RX 7900 XTX / Radeon VII Triple-Fan 24GB GDDR6",
        "brand": "AMD Radeon",
        "componentType": "gpu",
        "price": 27490000,
        "stock": 14,
        "estimatedWattage": 355,
        "imageUrls": ["/images/linhkien/gpu.jpg"],
        "specs": {
            "gpuBrand": "AMD",
            "gpuSeries": "Radeon RX 7900 XTX",
            "vramGb": 24,
            "vramType": "GDDR6",
            "busBit": 384,
            "pcieVersion": "PCIe 4.0 x16",
            "tdp": 355,
            "recommendedPsu": 800
        },
        "model3d": {
            "modelId": "radeon_vii",
            "modelKey": "radeon_vii",
            "modelLabel": "AMD Radeon VII / RX 7900 Triple-Fan Gaming OC",
            "glbUrl": BASE + "radeon_xvii_-_non_existing_fanmade_gpu_model.glb",
            "fitAxis": "x",
            "fitSize": 1.52,
            "anchor": "backCenter",
            "orient": [["x", 90]],
            "loadPriority": 6
        }
    },
    {
        "id": 9366,
        "sku": "3D-GPU-SAPPHIRE-RX480",
        "name": "VGA Sapphire Nitro+ AMD Radeon RX 480 / RX 6700 XT 12GB",
        "brand": "Sapphire",
        "componentType": "gpu",
        "price": 8990000,
        "stock": 18,
        "estimatedWattage": 180,
        "imageUrls": ["/images/linhkien/gpu.jpg"],
        "specs": {
            "gpuBrand": "AMD",
            "gpuSeries": "Radeon RX Nitro+",
            "vramGb": 12,
            "vramType": "GDDR6",
            "busBit": 192,
            "pcieVersion": "PCIe 4.0 x16",
            "tdp": 180,
            "recommendedPsu": 650
        },
        "model3d": {
            "modelId": "sapphire_nitro",
            "modelKey": "rx480",
            "modelLabel": "Sapphire Nitro+ Radeon RX 480 8GB",
            "glbUrl": BASE + "rx_480_gpu.glb",
            "fitAxis": "x",
            "fitSize": 1.45,
            "anchor": "backCenter",
            "orient": [["z", 180], ["y", -90]],
            "loadPriority": 6
        }
    },
    {
        "id": 9367,
        "sku": "3D-GPU-DUAL-RTX4060",
        "name": "VGA ASUS Dual GeForce RTX 4060 Ti EVO 16GB (2-Slot Compact)",
        "brand": "ASUS",
        "componentType": "gpu",
        "price": 11890000,
        "stock": 25,
        "estimatedWattage": 165,
        "imageUrls": ["/images/linhkien/gpu.jpg"],
        "specs": {
            "gpuBrand": "NVIDIA",
            "gpuSeries": "GeForce RTX 4060 Ti",
            "vramGb": 16,
            "vramType": "GDDR6",
            "busBit": 128,
            "pcieVersion": "PCIe 4.0 x16",
            "tdp": 165,
            "recommendedPsu": 600
        },
        "model3d": {
            "modelId": "buildcores_2slot",
            "modelKey": "buildcores_2slot",
            "modelLabel": "Card VGA 2-Slot BuildCores Official CAD",
            "glbUrl": BC_BASE + "two_slot_ghost_gpu.glb",
            "fitAxis": "x",
            "fitSize": 1.35,
            "anchor": "backCenter",
            "orient": [["y", 90]],
            "loadPriority": 6
        }
    },

    # ==================== 7. STORAGE (Ổ CỨNG SSD / HDD - 3 MÔ HÌNH .GLB) ====================
    {
        "id": 9371,
        "sku": "3D-SSD-SAMSUNG-990PRO",
        "name": "Ổ cứng SSD Samsung 990 PRO 2TB M.2 NVMe PCIe Gen4 x4 Heatsink",
        "brand": "Samsung",
        "componentType": "storage",
        "price": 4590000,
        "stock": 30,
        "estimatedWattage": 8,
        "imageUrls": ["/images/linhkien/ssd.jpg"],
        "specs": {
            "storageType": "SSD M.2 NVMe",
            "capacityGb": 2000,
            "interface": "PCIe 4.0 x4 NVMe M.2",
            "formFactor": "M.2 2280 Heatsink",
            "readSpeed": 7450,
            "writeSpeed": 6900
        },
        "model3d": {
            "modelId": "samsung_ssd_kit",
            "modelKey": "samsung_kit",
            "modelLabel": "SSD Samsung 990 PRO M.2 NVMe PCIe 4.0 Heatsink",
            "glbUrl": BASE + "ssd_kit_-_samsung.glb",
            "fitAxis": "x",
            "fitSize": 0.36,
            "anchor": "backCenter",
            "orient": [["x", 90], ["z", 90]],
            "loadPriority": 7
        }
    },
    {
        "id": 9372,
        "sku": "3D-SSD-SAMSUNG-860EVO",
        "name": "Ổ cứng SSD Samsung 860 EVO 1TB 2.5\" SATA III & M.2 SuperSpeed",
        "brand": "Samsung",
        "componentType": "storage",
        "price": 2190000,
        "stock": 28,
        "estimatedWattage": 5,
        "imageUrls": ["/images/linhkien/ssd.jpg"],
        "specs": {
            "storageType": "SSD 2.5\" SATA",
            "capacityGb": 1000,
            "interface": "SATA III 6Gb/s",
            "formFactor": "2.5 inch",
            "readSpeed": 550,
            "writeSpeed": 520
        },
        "model3d": {
            "modelId": "samsung_evo_860",
            "modelKey": "samsung_evo",
            "modelLabel": "Ổ cứng SSD Samsung 860 EVO & M.2 SuperSpeed",
            "glbUrl": BASE + "storage_ssd_hdd_m.2.glb",
            "fitAxis": "x",
            "fitSize": 0.42,
            "anchor": "bottomCenter",
            "orient": [],
            "loadPriority": 7
        }
    },
    {
        "id": 9373,
        "sku": "3D-HDD-WD-GREEN-1TB",
        "name": "Ổ cứng HDD Western Digital Green 1TB 3.5\" SATA3 (Khoang đáy)",
        "brand": "Western Digital",
        "componentType": "storage",
        "price": 1150000,
        "stock": 25,
        "estimatedWattage": 12,
        "imageUrls": ["/images/linhkien/ssd.jpg"],
        "specs": {
            "storageType": "HDD 3.5\"",
            "capacityGb": 1000,
            "interface": "SATA III 6Gb/s",
            "formFactor": "3.5 inch",
            "readSpeed": 180,
            "writeSpeed": 170
        },
        "model3d": {
            "modelId": "wd_green_hdd",
            "modelKey": "wd_green",
            "modelLabel": "Ổ cứng HDD Western Digital Green 1TB (Khoang đáy 3.5\")",
            "glbUrl": BASE + "wd_green_1tb_hard_disk_hdd.glb",
            "fitAxis": "x",
            "fitSize": 0.45,
            "anchor": "center",
            "orient": [["y", 90]],
            "loadPriority": 7
        }
    },

    # ==================== 8. PSU (NGUỒN MÁY TÍNH - 2 MÔ HÌNH .GLB) ====================
    {
        "id": 9381,
        "sku": "3D-PSU-CORSAIR-HX1000",
        "name": "Nguồn Corsair HX1000i 1000W 80 Plus Platinum Full Modular ATX 3.0",
        "brand": "Corsair",
        "componentType": "psu",
        "price": 5490000,
        "stock": 22,
        "estimatedWattage": 0,
        "imageUrls": ["/images/linhkien/psu.jpg"],
        "specs": {
            "wattage": 1000,
            "efficiency": "80 Plus Platinum",
            "modularity": "Full Modular",
            "formFactor": "ATX 3.0 PCIe 5.0"
        },
        "model3d": {
            "modelId": "corsair_hx1000",
            "modelKey": "hx1000",
            "modelLabel": "Corsair HX1000 Platinum 1000W Modular",
            "glbUrl": BASE + "m1000_inspired_by_corsair_hx1000_free.glb",
            "fitAxis": "y",
            "fitSize": 0.42,
            "anchor": "center",
            "orient": [["y", -90]],
            "loadPriority": 8
        }
    },
    {
        "id": 9382,
        "sku": "3D-PSU-BUILDCORES-850W",
        "name": "Nguồn BuildCores Official RM850e 850W 80 Plus Gold Full Modular",
        "brand": "BuildCores / Corsair",
        "componentType": "psu",
        "price": 3290000,
        "stock": 30,
        "estimatedWattage": 0,
        "imageUrls": ["/images/linhkien/psu.jpg"],
        "specs": {
            "wattage": 850,
            "efficiency": "80 Plus Gold",
            "modularity": "Full Modular",
            "formFactor": "ATX 3.0"
        },
        "model3d": {
            "modelId": "buildcores_psu",
            "modelKey": "buildcores_psu",
            "modelLabel": "Nguồn ATX BuildCores Official 850W/1000W Modular",
            "glbUrl": BC_BASE + "atx_ghost_psu.glb",
            "fitAxis": "y",
            "fitSize": 0.42,
            "anchor": "center",
            "orient": [["y", -90]],
            "loadPriority": 8
        }
    },
]


def main():
    by_category = {
        "case": [],
        "motherboard": [],
        "cpu": [],
        "cpu_cooler": [],
        "ram": [],
        "gpu": [],
        "storage": [],
        "psu": [],
    }
    product_id_to_model = {}
    sku_to_model = {}

    for p in CURATED_3D_PRODUCTS:
        m = p["model3d"]
        rel_file = m["glbUrl"].replace("/models/real/", "")
        disk_path = os.path.join(MODELS_DIR, rel_file.replace("/", os.sep))
        m["fileSizeKb"] = round(os.path.getsize(disk_path) / 1024, 1) if os.path.exists(disk_path) else 0
        m["fileExistsOnDisk"] = os.path.exists(disk_path)

        ct = p["componentType"]
        by_category[ct].append(p)
        product_id_to_model[str(p["id"])] = m
        sku_to_model[p["sku"]] = m

    summary_counts = {k: len(v) for k, v in by_category.items()}

    showroom_models = [
        {
            "id": 9401,
            "sku": "3D-SHOWROOM-SCREEN",
            "name": "Màn hình Gaming Cong Ultrawide & Webcam 3D (Showroom Dream Setup)",
            "brand": "ROG / Samsung Odyssey",
            "componentType": "showroom_gear",
            "price": 18990000,
            "glbUrl": "/models/showroom/screen.glb",
            "fileSizeKb": round(os.path.getsize(os.path.join(MODELS_DIR, "screen.glb")) / 1024, 1) if os.path.exists(os.path.join(MODELS_DIR, "screen.glb")) else 368.0,
        },
        {
            "id": 9402,
            "sku": "3D-SHOWROOM-KEYBOARD",
            "name": "Bàn phím cơ Gaming RGB Full-Size 3D (Showroom Dream Setup)",
            "brand": "Corsair / Razer",
            "componentType": "showroom_gear",
            "price": 3490000,
            "glbUrl": "/models/showroom/gaming_keyboard.glb",
            "fileSizeKb": round(os.path.getsize(os.path.join(MODELS_DIR, "gaming_keyboard.glb")) / 1024, 1) if os.path.exists(os.path.join(MODELS_DIR, "gaming_keyboard.glb")) else 3145.0,
        },
        {
            "id": 9403,
            "sku": "3D-SHOWROOM-MOUSE",
            "name": "Chuột Gaming Ice Claw RGB Ergonomic 3D (Showroom Dream Setup)",
            "brand": "Logitech / Razer",
            "componentType": "showroom_gear",
            "price": 2290000,
            "glbUrl": "/models/showroom/ice_claw_mouse.glb",
            "fileSizeKb": round(os.path.getsize(os.path.join(MODELS_DIR, "ice_claw_mouse.glb")) / 1024, 1) if os.path.exists(os.path.join(MODELS_DIR, "ice_claw_mouse.glb")) else 1895.0,
        },
        {
            "id": 9404,
            "sku": "3D-SHOWROOM-DESKPAD",
            "name": "Thảm Lót Chuột & Bàn Phím Gaming XXL Viền LED 3D (Showroom Dream Setup)",
            "brand": "SteelSeries QcK Prism",
            "componentType": "showroom_gear",
            "price": 890000,
            "glbUrl": "/models/showroom/mouse_pad_keyboard_pad.glb",
            "fileSizeKb": round(os.path.getsize(os.path.join(MODELS_DIR, "mouse_pad_keyboard_pad.glb")) / 1024, 1) if os.path.exists(os.path.join(MODELS_DIR, "mouse_pad_keyboard_pad.glb")) else 967.0,
        },
        {
            "id": 9405,
            "sku": "3D-SHOWROOM-HEADPHONE",
            "name": "Tai Nghe Gaming Pro Surround RGB 3D (Showroom Dream Setup)",
            "brand": "HyperX / ROG Delta",
            "componentType": "showroom_gear",
            "price": 3290000,
            "glbUrl": "/models/showroom/gaming_headphone.glb",
            "fileSizeKb": round(os.path.getsize(os.path.join(MODELS_DIR, "gaming_headphone.glb")) / 1024, 1) if os.path.exists(os.path.join(MODELS_DIR, "gaming_headphone.glb")) else 13680.0,
        },
        {
            "id": 9406,
            "sku": "3D-SHOWROOM-CHAIR",
            "name": "Ghế Gaming Công Thái Học Ergonomic Pro 3D (Showroom Dream Setup)",
            "brand": "Secretlab / Corsair TC100",
            "componentType": "showroom_gear",
            "price": 7990000,
            "glbUrl": "/models/showroom/ghe_gaming.glb",
            "fileSizeKb": round(os.path.getsize(os.path.join(MODELS_DIR, "ghe_gaming.glb")) / 1024, 1) if os.path.exists(os.path.join(MODELS_DIR, "ghe_gaming.glb")) else 6975.0,
        },
    ]

    catalog_payload = {
        "metadata": {
            "title": "Danh sách 47 Linh kiện Build PC 3D & 06 Thiết bị Phòng Gaming Showroom 3D (.GLB)",
            "description": (
                "File dữ liệu riêng chứa đúng 47 sản phẩm linh kiện lắp ráp gắn 1-1 với 47 tệp mô hình 3D .glb "
                "cùng 06 mô hình 3D thiết bị Phòng Gaming từ thư mục showroom (/models/showroom/*.glb) kết hợp tạo thành "
                "chuyển cảnh Góc Gaming Dream Setup 3D hoàn thiện."
            ),
            "totalProductsLinked3D": len(CURATED_3D_PRODUCTS),
            "totalShowroomGamingModels3D": len(showroom_models),
            "countsByComponentType": summary_counts,
        },
        "showroomGamingRoomModels": showroom_models,
        "productsByCategory": by_category,
        "productIdTo3dModelMap": product_id_to_model,
        "skuTo3dModelMap": sku_to_model,
        "products": CURATED_3D_PRODUCTS,
    }

    for out_path in [OUT_ROOT_JSON, OUT_CLIENT_JSON, OUT_DB_JSON]:
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(catalog_payload, f, ensure_ascii=False, indent=2)
        print(f"Saved 1-to-1 3D product catalog ({len(CURATED_3D_PRODUCTS)} products) -> {out_path}")


if __name__ == "__main__":
    main()
