import json
import re
import sys
import os
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

def safe_float(v):
    if v is None: return 0.0
    if isinstance(v, (int, float)): return float(v)
    try:
        # Strip commas or non-numeric except dot
        clean_s = re.sub(r'[^\d\.]', '', str(v))
        return float(clean_s) if clean_s else 0.0
    except:
        return 0.0

def norm_socket(s):
    if not s: return ""
    s_up = str(s).upper().strip()
    s_up = re.sub(r'\s+', '', s_up)
    if '1700' in s_up: return 'LGA1700'
    if '1851' in s_up: return 'LGA1851'
    if '1200' in s_up: return 'LGA1200'
    if 'AM5' in s_up: return 'AM5'
    if 'AM4' in s_up: return 'AM4'
    return s_up

def norm_ram_type(r):
    if not r: return ""
    r_up = str(r).upper()
    if 'DDR5' in r_up: return 'DDR5'
    if 'DDR4' in r_up: return 'DDR4'
    if 'DDR3' in r_up: return 'DDR3'
    return ""

def norm_psu_watt(w):
    if not w: return 0
    m = re.search(r'(\d+)', str(w))
    return int(m.group(1)) if m else 0

def derive_use_cases(p, norm_type, details, price_val):
    name = (p.get('name') or '').lower()
    desc = ((p.get('short_description') or '') + ' ' + (p.get('description') or '')).lower()
    use_cases = []
    user_segments = []
    workload_ratings = {}

    # Check for AI
    vram_str = details.get('vram') or ''
    vram_num = int(re.search(r'(\d+)', vram_str).group(1)) if re.search(r'(\d+)', vram_str) else 0
    
    is_ai = False
    if 'ai' in name or 'npu' in desc or 'copilot' in desc or 'intel ai' in desc or 'ryzen ai' in desc:
        is_ai = True
    elif norm_type == 'GPU' and (vram_num >= 12 or 'rtx 4070' in name or 'rtx 4080' in name or 'rtx 4090' in name or 'rx 7800' in name or 'rx 7900' in name):
        is_ai = True
    elif norm_type == 'Laptop' and ('ultra 7' in name or 'ultra 9' in name or 'ryzen 7' in name or 'ryzen 9' in name or 'rtx 40' in name):
        is_ai = True

    if is_ai:
        use_cases.append("AI & Machine Learning / Deep Learning")
        user_segments.append("Kỹ sư AI / Data Scientist / Developer")
        workload_ratings["AI_LLM_Inference"] = "Tốt / Xuất sắc"

    # Gaming
    is_gaming = False
    if 'gaming' in name or 'esports' in desc or norm_type == 'GPU' or (norm_type == 'Monitor' and ('144hz' in name or '165hz' in name or '180hz' in name or '240hz' in name or '200hz' in name)):
        is_gaming = True
    elif norm_type in ['CPU', 'Laptop', 'Desktop_PC'] and ('rtx' in name or 'ryzen 7 7800x3d' in name or 'i7' in name or 'i9' in name):
        is_gaming = True
    elif norm_type in ['Keyboard', 'Mouse'] and ('cơ' in name or 'dpi' in desc or 'rgb' in name):
        is_gaming = True

    if is_gaming:
        use_cases.append("Gaming AAA & Esports")
        user_segments.append("Gamer chuyên nghiệp & Streamer")
        workload_ratings["Gaming_Performance"] = "Tải nặng mượt mà"

    # Graphic Design & 3D Render
    is_graphic = False
    if norm_type == 'Monitor' and ('ips' in name or '4k' in name or '2k' in name or 'srgb' in desc):
        is_graphic = True
    elif norm_type in ['CPU', 'Laptop', 'Desktop_PC', 'GPU'] and (price_val >= 15000000 or 'i7' in name or 'i9' in name or 'ryzen 7' in name or 'ryzen 9' in name or 'rtx' in name):
        is_graphic = True
    elif norm_type == 'RAM' and ('32gb' in name.lower() or '64gb' in name.lower()):
        is_graphic = True

    if is_graphic:
        use_cases.append("Đồ họa 3D & Dựng phim 4K")
        user_segments.append("Designer / Editor / Content Creator")
        workload_ratings["3D_Render_Editing"] = "Đáp ứng chuyên nghiệp"

    # Office & Study
    if price_val < 15000000 or 'văn phòng' in desc or 'office' in desc or norm_type in ['Software', 'Networking', 'Accessory']:
        use_cases.append("Văn phòng & Học tập - Làm việc hàng ngày")
        user_segments.append("Học sinh - Sinh viên & Nhân viên văn phòng")
        workload_ratings["Office_Daily_Tasks"] = "Hoàn hảo"

    if not use_cases:
        use_cases.append("Phần cứng đa dụng cho PC")
        user_segments.append("Người dùng phổ thông")

    return use_cases, user_segments, workload_ratings

def derive_performance_tier(norm_type, details, price_val):
    if price_val >= 35000000 or (norm_type == 'GPU' and price_val >= 20000000) or (norm_type == 'CPU' and price_val >= 12000000):
        return "Enthusiast / Flagship"
    elif price_val >= 18000000 or (norm_type == 'GPU' and price_val >= 10000000) or (norm_type == 'CPU' and price_val >= 6000000):
        return "High-End"
    elif price_val >= 8000000 or (norm_type == 'GPU' and price_val >= 4000000) or (norm_type == 'CPU' and price_val >= 3000000):
        return "Mid-Range"
    else:
        return "Entry-Level"

def derive_key_concepts(p, norm_type, details):
    name = (p.get('name') or '').lower()
    desc = ((p.get('short_description') or '') + ' ' + (p.get('description') or '')).lower()
    concepts = []

    if 'dlss' in desc or 'rtx' in name: concepts.append("NVIDIA DLSS 3.5 AI Frame Gen")
    if 'ray tracing' in desc or 'rtx' in name or 'rx 7' in name: concepts.append("Ray Tracing Hardware Acceleration")
    if 'ddr5' in name or 'ddr5' in desc: concepts.append("Chuẩn bộ nhớ DDR5 tốc độ cao")
    if 'pcie 5' in desc or 'pcie® 5' in desc: concepts.append("Chuẩn giao tiếp PCIe Gen 5.0")
    if 'pcie 4' in desc or 'nvme' in name or 'nvme' in desc: concepts.append("Chuẩn giao tiếp PCIe Gen 4.0 NVMe")
    if 'freesync' in name or 'freesync' in desc: concepts.append("AMD FreeSync Premium Sync")
    if 'g-sync' in name or 'g-sync' in desc: concepts.append("NVIDIA G-Sync Compatible")
    if 'atx 3.0' in desc or '12vhpwr' in desc: concepts.append("Chuẩn nguồn ATX 3.0 & 12VHPWR PCIe 5.0")
    if '80 plus' in name or '80 plus' in desc: concepts.append("Chứng nhận hiệu suất 80 Plus")
    if 'ips' in name or 'ips' in desc: concepts.append("Tấm nền IPS góc nhìn rộng 178 độ")
    if 'oled' in name or 'oled' in desc: concepts.append("Công nghệ màn hình OLED tương phản tuyệt đối")
    if 'argb' in name or 'rgb' in name: concepts.append("Đèn LED ARGB / RGB Sync")
    if 'wi-fi 6' in name or 'wi-fi 6' in desc: concepts.append("Kết nối không dây Wi-Fi 6 / 6E")
    if 'bàn phím cơ' in name or 'switch' in name: concepts.append("Công nghệ Switch cơ học tactile/linear")

    if not concepts:
        concepts.append(f"Công nghệ chuẩn hóa cho {norm_type}")

    return concepts

def main():
    json_path = 'd:/data/phongvu_products_normalized.json'
    print(f"Loading normalized products from {json_path} ...")
    with open(json_path, 'r', encoding='utf-8') as f:
        products = json.load(f)

    # Pre-index products by category and normalized attributes for relational linking
    products_by_sku = {}
    cpus_by_socket = {}
    mbs_by_socket = {}
    mbs_by_ram = {}
    rams_by_type = {}
    psus_by_watt = []
    cases_by_ff = {}
    gpus_by_tier = {}

    for p in products:
        sku = str(p.get('sku'))
        products_by_sku[sku] = p
        norm = p.get('normalized_specifications', {})
        stype = norm.get('type')
        details = norm.get('details', {})
        price_val = safe_float(p.get('price'))

        if stype == 'CPU':
            sck = norm_socket(details.get('socket'))
            if sck:
                cpus_by_socket.setdefault(sck, []).append(sku)
        elif stype == 'Mainboard':
            sck = norm_socket(details.get('socket'))
            if sck:
                mbs_by_socket.setdefault(sck, []).append(sku)
            rtype = norm_ram_type(details.get('memory_type'))
            if rtype:
                mbs_by_ram.setdefault(rtype, []).append(sku)
            ff = details.get('form_factor')
            if ff:
                cases_by_ff.setdefault(ff, []).append(sku)
        elif stype == 'RAM':
            rtype = norm_ram_type(details.get('memory_type'))
            if rtype:
                rams_by_type.setdefault(rtype, []).append(sku)
        elif stype == 'PSU':
            watt = norm_psu_watt(details.get('wattage'))
            if watt:
                psus_by_watt.append((watt, sku))
        elif stype == 'GPU':
            tier = derive_performance_tier(stype, details, price_val)
            gpus_by_tier.setdefault(tier, []).append((sku, price_val))

    print("Building Knowledge Graph and Relational Links ...")

    kb_products = []

    for p in products:
        sku = str(p.get('sku'))
        name = p.get('name', '')
        price_val = safe_float(p.get('price'))
        norm = p.get('normalized_specifications', {})
        stype = norm.get('type', 'Accessory')
        details = norm.get('details', {})

        # 1. Use-case knowledge
        use_cases, user_segments, workload_ratings = derive_use_cases(p, stype, details, price_val)

        # 2. Conceptual knowledge
        perf_tier = derive_performance_tier(stype, details, price_val)
        key_concepts = derive_key_concepts(p, stype, details)

        # 3. Relational Knowledge (SKU Graph Linking)
        relational = {
            'socket_ram_standard': '',
            'compatible_cpus_skus': [],
            'compatible_mainboards_skus': [],
            'compatible_rams_skus': [],
            'compatible_psus_skus': [],
            'compatible_coolers_skus': [],
            'compatible_cases_skus': [],
            'direct_competitor_skus': [],
            'bottleneck_synergy_notes': ''
        }

        if stype == 'CPU':
            sck = norm_socket(details.get('socket'))
            relational['socket_ram_standard'] = f"Socket {sck}" if sck else ""
            if sck and sck in mbs_by_socket:
                relational['compatible_mainboards_skus'] = mbs_by_socket[sck][:10]
            relational['bottleneck_synergy_notes'] = f"Phối ghép tối ưu với Bo mạch chủ Socket {sck} và Card đồ họa phân cấp {perf_tier}"

        elif stype == 'Mainboard':
            sck = norm_socket(details.get('socket'))
            rtype = norm_ram_type(details.get('memory_type'))
            relational['socket_ram_standard'] = f"Socket {sck} | {rtype}"
            if sck and sck in cpus_by_socket:
                relational['compatible_cpus_skus'] = cpus_by_socket[sck][:10]
            if rtype and rtype in rams_by_type:
                relational['compatible_rams_skus'] = rams_by_type[rtype][:10]
            relational['bottleneck_synergy_notes'] = f"Tương thích CPU chân cắm {sck} và RAM chuẩn {rtype}"

        elif stype == 'RAM':
            rtype = norm_ram_type(details.get('memory_type'))
            relational['socket_ram_standard'] = f"RAM {rtype}"
            if rtype and rtype in mbs_by_ram:
                relational['compatible_mainboards_skus'] = mbs_by_ram[rtype][:10]

        elif stype == 'GPU':
            rec_psu_watt = norm_psu_watt(details.get('recommended_psu')) or 650
            matching_psus = [psku for watt, psku in psus_by_watt if watt >= rec_psu_watt]
            relational['compatible_psus_skus'] = matching_psus[:10]
            
            # Competitors in same tier
            if perf_tier in gpus_by_tier:
                comps = [gsku for gsku, gprice in gpus_by_tier[perf_tier] if gsku != sku][:5]
                relational['direct_competitor_skus'] = comps

            relational['bottleneck_synergy_notes'] = f"Khuyến nghị sử dụng Bộ nguồn (PSU) từ {rec_psu_watt}W trở lên để hoạt động ổn định"

        elif stype == 'PSU':
            p_watt = norm_psu_watt(details.get('wattage'))
            relational['bottleneck_synergy_notes'] = f"Cung cấp công suất thực {p_watt}W, đáp ứng cho cấu hình phân cấp {perf_tier}"

        # 4. Lifecycle & Value Knowledge
        value_index = "Cao cấp / Hàng Flagship" if price_val > 20000000 else ("Xuất sắc / P/P Tối ưu" if price_val < 5000000 else "Cân bằng P/P")

        knowledge_base_obj = {
            'use_case_knowledge': {
                'primary_use_cases': use_cases,
                'target_user_segment': user_segments,
                'workload_ratings': workload_ratings
            },
            'conceptual_knowledge': {
                'performance_tier': perf_tier,
                'key_features_concepts': key_concepts
            },
            'relational_knowledge': relational,
            'lifecycle_value_knowledge': {
                'price_performance_index': value_index
            }
        }

        item_kb = dict(p)
        item_kb['knowledge_base'] = knowledge_base_obj
        kb_products.append(item_kb)

    # Save output Knowledge Base JSON
    output_kb_json = 'd:/data/phongvu_knowledge_base.json'
    print(f"Saving Knowledge Base JSON to {output_kb_json} ...")
    with open(output_kb_json, 'w', encoding='utf-8') as f:
        json.dump(kb_products, f, ensure_ascii=False, indent=2)

    # Save output Knowledge Base CSV
    output_kb_csv = 'd:/data/phongvu_knowledge_base.csv'
    print(f"Saving Knowledge Base CSV to {output_kb_csv} ...")

    csv_rows = []
    for item in kb_products:
        row = dict(item)
        kb = item.get('knowledge_base', {})
        uc = kb.get('use_case_knowledge', {})
        ck = kb.get('conceptual_knowledge', {})
        rk = kb.get('relational_knowledge', {})
        lk = kb.get('lifecycle_value_knowledge', {})

        # Serialize nested dicts for CSV
        row['specifications'] = json.dumps(row.get('specifications', {}), ensure_ascii=False)
        row['normalized_specifications'] = json.dumps(row.get('normalized_specifications', {}), ensure_ascii=False)
        row['knowledge_base'] = json.dumps(kb, ensure_ascii=False)

        # Extract top-level Knowledge columns for flat CSV inspection
        row['kb_primary_use_cases'] = ", ".join(uc.get('primary_use_cases', []))
        row['kb_target_user_segment'] = ", ".join(uc.get('target_user_segment', []))
        row['kb_performance_tier'] = ck.get('performance_tier', '')
        row['kb_key_features_concepts'] = ", ".join(ck.get('key_features_concepts', []))
        row['kb_socket_ram_standard'] = rk.get('socket_ram_standard', '')
        row['kb_compatible_mainboards_skus'] = ", ".join(rk.get('compatible_mainboards_skus', []))
        row['kb_compatible_cpus_skus'] = ", ".join(rk.get('compatible_cpus_skus', []))
        row['kb_compatible_psus_skus'] = ", ".join(rk.get('compatible_psus_skus', []))
        row['kb_direct_competitor_skus'] = ", ".join(rk.get('direct_competitor_skus', []))
        row['kb_bottleneck_synergy_notes'] = rk.get('bottleneck_synergy_notes', '')

        if isinstance(row.get('images'), list): row['images'] = json.dumps(row.get('images'), ensure_ascii=False)
        if isinstance(row.get('variants'), list): row['variants'] = json.dumps(row.get('variants'), ensure_ascii=False)
        if isinstance(row.get('promotions'), list): row['promotions'] = json.dumps(row.get('promotions'), ensure_ascii=False)
        if isinstance(row.get('metadata'), dict): row['metadata'] = json.dumps(row.get('metadata'), ensure_ascii=False)

        csv_rows.append(row)

    df_kb = pd.DataFrame(csv_rows)
    df_kb.to_csv(output_kb_csv, index=False, encoding='utf-8-sig')

    # Save per-category Knowledge Base files inside D:\data\knowledge_base\
    kb_out_dir = 'd:/data/knowledge_base'
    os.makedirs(kb_out_dir, exist_ok=True)
    
    cat_groups = {}
    for item in kb_products:
        stype = item.get('normalized_specifications', {}).get('type', 'other').lower()
        cat_groups.setdefault(stype, []).append(item)

    print(f"\nWriting per-category Knowledge Base files in {kb_out_dir} ...")
    for cat_name, items in cat_groups.items():
        safe_name = cat_name.replace(' ', '_').replace('/', '_')
        json_file = os.path.join(kb_out_dir, f"{safe_name}_kb.json")
        csv_file = os.path.join(kb_out_dir, f"{safe_name}_kb.csv")

        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(items, f, ensure_ascii=False, indent=2)

        cat_rows = []
        for item in items:
            row = dict(item)
            kb = item.get('knowledge_base', {})
            uc = kb.get('use_case_knowledge', {})
            ck = kb.get('conceptual_knowledge', {})
            rk = kb.get('relational_knowledge', {})

            row['specifications'] = json.dumps(row.get('specifications', {}), ensure_ascii=False)
            row['normalized_specifications'] = json.dumps(row.get('normalized_specifications', {}), ensure_ascii=False)
            row['knowledge_base'] = json.dumps(kb, ensure_ascii=False)
            row['kb_primary_use_cases'] = ", ".join(uc.get('primary_use_cases', []))
            row['kb_target_user_segment'] = ", ".join(uc.get('target_user_segment', []))
            row['kb_performance_tier'] = ck.get('performance_tier', '')
            row['kb_key_features_concepts'] = ", ".join(ck.get('key_features_concepts', []))
            row['kb_socket_ram_standard'] = rk.get('socket_ram_standard', '')
            row['kb_compatible_mainboards_skus'] = ", ".join(rk.get('compatible_mainboards_skus', []))
            row['kb_compatible_cpus_skus'] = ", ".join(rk.get('compatible_cpus_skus', []))
            row['kb_compatible_psus_skus'] = ", ".join(rk.get('compatible_psus_skus', []))
            row['kb_direct_competitor_skus'] = ", ".join(rk.get('direct_competitor_skus', []))
            row['kb_bottleneck_synergy_notes'] = rk.get('bottleneck_synergy_notes', '')

            if isinstance(row.get('images'), list): row['images'] = json.dumps(row.get('images'), ensure_ascii=False)
            if isinstance(row.get('variants'), list): row['variants'] = json.dumps(row.get('variants'), ensure_ascii=False)
            if isinstance(row.get('promotions'), list): row['promotions'] = json.dumps(row.get('promotions'), ensure_ascii=False)
            if isinstance(row.get('metadata'), dict): row['metadata'] = json.dumps(row.get('metadata'), ensure_ascii=False)

            cat_rows.append(row)

        df_cat = pd.DataFrame(cat_rows)
        df_cat.to_csv(csv_file, index=False, encoding='utf-8-sig')
        print(f"  - [{cat_name.upper()}]: {len(items)} items -> {safe_name}_kb.csv")

    print("\nKnowledge Base Generation Completed Successfully!")

if __name__ == '__main__':
    main()
