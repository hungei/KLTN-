import json
import re
import sys
import os
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

def fmt_price(v):
    if isinstance(v, (int, float)) and v > 0:
        return f"{int(v):,} VNĐ"
    return "Liên hệ"

def main():
    kb_json_path = 'd:/data/phongvu_knowledge_base.json'
    base_dir = 'd:/data/ai_knowledge_modules'
    dir_use_case = os.path.join(base_dir, '1_use_case_knowledge')
    dir_recommend = os.path.join(base_dir, '2_recommendation_knowledge')
    dir_concept = os.path.join(base_dir, '3_conceptual_knowledge')

    os.makedirs(dir_use_case, exist_ok=True)
    os.makedirs(dir_recommend, exist_ok=True)
    os.makedirs(dir_concept, exist_ok=True)

    print(f"Loading Knowledge Base from {kb_json_path} ...")
    with open(kb_json_path, 'r', encoding='utf-8') as f:
        products = json.load(f)

    # Index products by category & type
    by_type = {}
    for p in products:
        stype = p.get('normalized_specifications', {}).get('type', 'Other')
        by_type.setdefault(stype, []).append(p)

    # =========================================================================
    # MODULE 1: KIẾN THỨC THEO NHU CẦU SỬ DỤNG (USE-CASE KNOWLEDGE MODULE)
    # =========================================================================
    print("Building Module 1: Use-Case Knowledge ...")

    # 1.1 AI & Deep Learning
    ai_prods = [p for p in products if 'AI & Machine Learning' in str(p.get('knowledge_base', {}).get('use_case_knowledge', {}).get('primary_use_cases', []))]
    
    ai_md = f"""# Tri Thức AI: Nhu Cầu AI, Machine Learning & Deep Learning (LLM)

## 1. Bản Chất Yêu Cầu Phần Cứng Cho AI
- **GPU (Card Đồ Họa)**: Là linh kiện QUAN TRỌNG NHẤT. Yêu cầu VRAM tối thiểu 12GB GDDR6/GDDR6X trở lên (ví dụ RTX 4070, RTX 4070 Ti, RTX 4080, RTX 4090, RX 7800 XT). VRAM quyết định kích thước mô hình (LLM parameter count) có thể nạp vào bộ nhớ.
- **CPU & RAM**: Cần tối thiểu 32GB RAM để xử lý dữ liệu (Dataset preprocessing). CPU cần có nhân xử lý AI (NPU) hoặc tối thiểu 8 nhân (Core i7 / Ryzen 7).
- **Ổ Cứng**: SSD NVMe Gen4 tốc độ đọc >= 5000 MB/s để nạp Model Checkpoint nhanh chóng.

## 2. Danh Sách Linh Kiện Tối Ưu Cho AI Đã Xác Nhận Từ Dataset ({len(ai_prods)} sản phẩm)
"""
    ai_jsonl = []
    for p in ai_prods:
        sku = p.get('sku')
        name = p.get('name')
        price = p.get('price')
        p_str = fmt_price(price)
        details = p.get('normalized_specifications', {}).get('details', {})
        ai_md += f"- **[{sku}] {name}** | Giá: {p_str}\n  - Thông số: {json.dumps(details, ensure_ascii=False)}\n"
        ai_jsonl.append({
            "use_case": "AI & Deep Learning",
            "sku": sku,
            "product_name": name,
            "price": price,
            "ai_suitability_reason": f"Sản phẩm {name} có thông số {json.dumps(details, ensure_ascii=False)}, đáp ứng tốt tác vụ huấn luyện và chạy mô hình AI/LLM Local."
        })

    with open(os.path.join(dir_use_case, 'ai_deep_learning_kb.md'), 'w', encoding='utf-8') as f:
        f.write(ai_md)
    with open(os.path.join(dir_use_case, 'ai_deep_learning_kb.jsonl'), 'w', encoding='utf-8') as f:
        for item in ai_jsonl: f.write(json.dumps(item, ensure_ascii=False) + '\n')

    # 1.2 Gaming AAA & Esports
    gaming_prods = [p for p in products if 'Gaming AAA' in str(p.get('knowledge_base', {}).get('use_case_knowledge', {}).get('primary_use_cases', []))]
    gaming_md = f"""# Tri Thức AI: Nhu Cầu Gaming AAA & Esports High-FPS

## 1. Nguyên Lý Tối Ưu Cấu Hình Gaming
- **CPU (Bộ Vi Xử Lý)**: Yêu cầu Xung nhịp đơn nhân cao (Boost Clock > 4.4GHz) và Bộ nhớ đệm L3 Cache lớn (như AMD Ryzen 7 7800X3D với 3D V-Cache).
- **GPU (Card Màn Hình)**: Quyết định độ phân giải và FPS (FHD 1080p, 2K 1440p, 4K 2160p). Cần hỗ trợ công nghệ dựng hình AI như NVIDIA DLSS 3.5 Frame Generation và Ray Tracing.
- **Màn Hình**: Tần số quét (Refresh Rate) tối thiểu 144Hz trở lên, thời gian phản hồi (Response Time) <= 1ms, hỗ trợ công nghệ đồng bộ AMD FreeSync / NVIDIA G-Sync.

## 2. Danh Sách Linh Kiện Gaming Đã Xác Nhận ({len(gaming_prods)} sản phẩm)
"""
    gaming_jsonl = []
    for p in gaming_prods:
        sku = p.get('sku')
        name = p.get('name')
        price = p.get('price')
        p_str = fmt_price(price)
        details = p.get('normalized_specifications', {}).get('details', {})
        gaming_md += f"- **[{sku}] {name}** | Giá: {p_str}\n  - Thông số: {json.dumps(details, ensure_ascii=False)}\n"
        gaming_jsonl.append({
            "use_case": "Gaming AAA & Esports",
            "sku": sku,
            "product_name": name,
            "price": price,
            "gaming_feature": f"Sản phẩm {name} đáp ứng tuyệt vời cho trải nghiệm chơi game mượt mà."
        })

    with open(os.path.join(dir_use_case, 'gaming_aaa_esports_kb.md'), 'w', encoding='utf-8') as f:
        f.write(gaming_md)
    with open(os.path.join(dir_use_case, 'gaming_aaa_esports_kb.jsonl'), 'w', encoding='utf-8') as f:
        for item in gaming_jsonl: f.write(json.dumps(item, ensure_ascii=False) + '\n')

    # 1.3 Graphic Design & 3D Render
    graphic_prods = [p for p in products if 'Đồ họa 3D' in str(p.get('knowledge_base', {}).get('use_case_knowledge', {}).get('primary_use_cases', []))]
    graphic_md = f"""# Tri Thức AI: Nhu Cầu Thiết Kế Đồ Họa 3D, Render & Dựng Phim 4K

## 1. Yêu Cầu Linh Kiện Cho Dựng Phim & Render
- **CPU**: Cần số lượng nhân/luồng lớn (từ 12-24 luồng như Core i7/i9, Ryzen 7/9) và tích hợp iGPU QuickSync cho Render Video.
- **RAM**: Tối thiểu 32GB hoặc 64GB DDR4/DDR5 để tránh tràn RAM khi preview After Effects, Premiere, Maya, Blender.
- **Màn Hình**: Tấm nền IPS/OLED, chuẩn độ phủ màu cao (>= 99% sRGB, 95% DCI-P3, Delta E < 2) đảm bảo màu sắc chuẩn xác.

## 2. Danh Sách Linh Kiện Đồ Họa Đã Xác Nhận ({len(graphic_prods)} sản phẩm)
"""
    graphic_jsonl = []
    for p in graphic_prods:
        sku = p.get('sku')
        name = p.get('name')
        price = p.get('price')
        p_str = fmt_price(price)
        details = p.get('normalized_specifications', {}).get('details', {})
        graphic_md += f"- **[{sku}] {name}** | Giá: {p_str}\n  - Thông số: {json.dumps(details, ensure_ascii=False)}\n"
        graphic_jsonl.append({
            "use_case": "Graphic Design & 3D Render",
            "sku": sku,
            "product_name": name,
            "price": price
        })

    with open(os.path.join(dir_use_case, 'graphic_design_3d_render_kb.md'), 'w', encoding='utf-8') as f:
        f.write(graphic_md)
    with open(os.path.join(dir_use_case, 'graphic_design_3d_render_kb.jsonl'), 'w', encoding='utf-8') as f:
        for item in graphic_jsonl: f.write(json.dumps(item, ensure_ascii=False) + '\n')

    # =========================================================================
    # MODULE 2: KIẾN THỨC RECOMMENDATION & PHỐI GHÉP (RECOMMENDATION MODULE)
    # =========================================================================
    print("Building Module 2: Recommendation Knowledge ...")

    # 2.1 PC Build Combos Recommendations
    combos_md = """# Tri Thức AI: Gợi Ý Các Bộ Combo PC Tối Ưu Theo Ngân Sách

## 1. Cấu Hình PC Văn Phòng / Học Tập (Ngân Sách ~10 - 15 Triệu)
- **CPU**: AMD Ryzen 5 5600G (Tích hợp Radeon Graphics) hoặc Intel Core i5-13400
- **Mainboard**: Bo mạch chủ Chipset B550M / B760M (Socket AM4 / LGA1700)
- **RAM**: 16GB DDR4 3200MHz (2x8GB Dual Channel)
- **Storage**: 512GB NVMe M.2 SSD
- **PSU**: 500W - 650W 80 Plus Bronze
- **Case**: Mid Tower tiêu chuẩn

## 2. Cấu Hình PC Gaming AAA & AI Starter (Ngân Sách ~25 - 35 Triệu)
- **CPU**: AMD Ryzen 5 7600 hoặc Intel Core i5-13600K
- **Mainboard**: Bo mạch chủ Chipset B650M / B760M (Socket AM5 / LGA1700)
- **RAM**: 32GB DDR5 5600MHz (2x16GB)
- **GPU**: NVIDIA GeForce RTX 4060 Ti 16GB / RTX 4070 12GB
- **Storage**: 1TB PCIe Gen4 NVMe SSD (Read >= 5000MB/s)
- **PSU**: 750W 80 Plus Gold ATX 3.0
- **Cooler**: Tản nhiệt khí Dual Tower / Tản nước AIO 240mm

## 3. Cấu Hình PC High-End AI / Workstation (Ngân Sách > 60 Triệu)
- **CPU**: AMD Ryzen 9 7950X / Intel Core i9-14900K
- **Mainboard**: Bo mạch chủ Chipset X670E / Z790 High-End
- **RAM**: 64GB - 128GB DDR5 6000MHz
- **GPU**: NVIDIA GeForce RTX 4080 Super 16GB / RTX 4090 24GB
- **Storage**: 2TB PCIe Gen4x4 NVMe SSD
- **PSU**: 1000W - 1200W 80 Plus Platinum ATX 3.0 12VHPWR
- **Cooler**: Tản nhiệt nước AIO 360mm ARGB
"""
    with open(os.path.join(dir_recommend, 'pc_build_combos_recommendation.md'), 'w', encoding='utf-8') as f:
        f.write(combos_md)

    # 2.2 Hardware Compatibility Matrix Rules
    compat_md = """# Tri Thức AI: Ma Trận Quy Tắc Tương Thích Linh Kiện Tuyệt Đối

## 1. Quy Tắc Chân Cắm CPU & Mainboard (Socket Rule)
- **Socket AM5**: CHỈ tương thích với CPU AMD Ryzen 7000, 8000, 9000 Series. KHÔNG cắm vừa AM4 hay Intel.
- **Socket AM4**: CHỈ tương thích với CPU AMD Ryzen 1000, 2000, 3000, 4000, 5000 Series.
- **Socket LGA1700**: CHỈ tương thích với CPU Intel Core Thế hệ 12, 13, 14 (12th, 13th, 14th Gen).
- **Socket LGA1851**: CHỈ tương thích với CPU Intel Core Ultra (Series 2).

## 2. Quy Tắc Bộ Nhớ RAM & Mainboard (RAM Compatibility Rule)
- **Mainboard hỗ trợ DDR5**: CHỈ lắp được thanh RAM chuẩn DDR5. Chân cắm DDR5 có vị trí gờ khóa lệch so với DDR4.
- **Mainboard hỗ trợ DDR4**: CHỈ lắp được thanh RAM chuẩn DDR4.

## 3. Quy Tắc Nguồn Điện PSU & Card Đồ Họa GPU (Power Requirement Rule)
- **GPU RTX 4090 / RX 7900 XTX**: Khuyến nghị PSU từ 850W - 1000W trở lên (Chuẩn ATX 3.0 có dây 12VHPWR).
- **GPU RTX 4070 / RTX 4070 Ti / RX 7800 XT**: Khuyến nghị PSU từ 650W - 750W trở lên.
- **GPU RTX 3060 / RTX 4060 / RX 6600**: Khuyến nghị PSU từ 550W - 650W trở lên.
"""
    with open(os.path.join(dir_recommend, 'hardware_compatibility_matrix.md'), 'w', encoding='utf-8') as f:
        f.write(compat_md)

    # =========================================================================
    # MODULE 3: KIẾN THỨC KHÁI NIỆM & KIẾN TRÚC (CONCEPTUAL KNOWLEDGE MODULE)
    # =========================================================================
    print("Building Module 3: Conceptual Knowledge ...")

    # 3.1 CPU Architecture Concepts
    cpu_concept_md = """# Tri Thức AI: Giải Thích Các Khái Niệm Kiến Trúc CPU

## 1. Socket (Chân Cắm CPU)
Là bề mặt tiếp xúc vật lý và điện năng giữa CPU và Bo mạch chủ. Mỗi thế hệ kiến trúc CPU sử dụng một chuẩn Socket nhất định. Ví dụ: AM5 (AMD), LGA1700 (Intel).

## 2. Cores & Threads (Số Nhân và Số Luồng)
- **Cores (Số Nhân)**: Là các bộ vi xử lý vật lý độc lập bên trong CPU. Càng nhiều nhân, CPU càng xử lý được nhiều tác vụ đồng thời.
- **Threads (Số Luồng)**: Là số luồng dữ liệu ảo mà hệ điều hành nhìn thấy. Nhờ công nghệ Hyper-Threading (Intel) hoặc SMT (AMD), mỗi nhân vật lý có thể xử lý 2 luồng dữ liệu.

## 3. Base Clock & Boost Clock (Xung Nhịp Cơ Bản & Xung Tối Đa)
- **Base Clock**: Tốc độ xử lý tính bằng GHz mà CPU vận hành ổn định ở mức tải tiêu chuẩn.
- **Boost Clock**: Tốc độ tối đa CPU tự động tăng tốc (Overclock tự động) khi gặp tác vụ nặng.

## 4. Cache (Bộ Nhớ Đệm L2 / L3)
Là bộ nhớ siêu tốc tích hợp ngay trên nhân CPU. Cache L3 lớn (như 3D V-Cache 96MB-144MB) giúp giảm độ trễ truy xuất dữ liệu cực kỳ hiệu quả trong game AAA.

## 5. TDP (Thermal Design Power)
Là công suất tỏa nhiệt tối đa của CPU (tính bằng Watt), quyết định mức công suất nguồn cần cấp và loại tản nhiệt CPU cần trang bị.
"""
    with open(os.path.join(dir_concept, 'cpu_architecture_concepts.md'), 'w', encoding='utf-8') as f:
        f.write(cpu_concept_md)

    # 3.2 GPU Architecture Concepts
    gpu_concept_md = """# Tri Thức AI: Giải Thích Các Khái Niệm Kiến Trúc GPU (VGA)

## 1. VRAM (Video RAM - Bộ Nhớ Đồ Họa)
Là bộ nhớ RAM tốc độ cao chuyên dụng của card màn hình. VRAM chứa hình ảnh 3D, Texture game, và Weights của mô hình AI/LLM. VRAM 12GB - 24GB là điều kiện tiên quyết để chạy AI Local và Game 4K.

## 2. Ray Tracing (Dựng Hình Theo Vệt Sáng)
Công nghệ mô phỏng ánh sáng vật lý trong thời gian thực, tạo hiệu ứng phản chiếu, bóng đổ chân thực trên bề mặt nước, kính, kim loại.

## 3. NVIDIA DLSS 3.5 (Deep Learning Super Sampling)
Công nghệ thuật toán AI của NVIDIA sử dụng nhân Tensor Core để tự động sinh thêm khung hình (Frame Generation), giúp tăng FPS từ 2x đến 3x trong game mà không làm giảm chất lượng hình ảnh.
"""
    with open(os.path.join(dir_concept, 'gpu_architecture_concepts.md'), 'w', encoding='utf-8') as f:
        f.write(gpu_concept_md)

    print("\nAll 3 AI Knowledge Modules Generated Successfully in D:\\data\\ai_knowledge_modules\\!")

if __name__ == '__main__':
    main()
