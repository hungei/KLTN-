"""Helper calculation and scoring utilities."""
from __future__ import annotations

from typing import Dict, Any, List, Optional, Tuple
from src.database.cypher_queries import (
    get_component_by_name,
    get_compatible_mainboards,
    get_compatible_rams,
    get_components_by_category,
    calculate_cpu_performance_index,
    calculate_gpu_workload_capability,
    is_ram_kit,
    is_native_kit,
    check_cpu_mainboard_compatibility,
    check_mainboard_ram_compatibility,
    check_mainboard_case_compatibility,
    check_cooler_case_compatibility,
    check_cooler_cpu_compatibility,
    check_psu_gpu_compatibility,
    check_physical_hardware_synergy,
    validate_pc_build_rules,
)


import re


def parse_vietnamese_budget(text: str) -> Optional[int]:
    """
    Hàm chuẩn hóa bóc tách ngân sách tiếng Việt toàn diện trên toàn bộ hệ thống:
    - Xử lý số tiền đầy đủ: '20.000.000', '20,000,000 VND', '20000000d'
    - Xử lý khẩu ngữ 'chục':
      + '20 chục củ' / '20 chục triệu' -> khẩu ngữ nhầm của '20 củ' / '2 chục củ' -> 20,000,000
      + '2 chục củ', '3 chục củ', '5 chục triệu' -> 20tr, 30tr, 50tr
      + 'chục củ', 'chục triệu', 'một chục củ' -> 10,000,000
    - Xử lý 'rưỡi', 'nửa': 'củ rưỡi', 'triệu rưỡi' (1.5tr), 'nửa củ' (500k), '15 củ rưỡi' (15.5tr)
    - Xử lý số ghép: '15tr5', '15 củ 5', '20tr5' -> 15.5tr, 20.5tr
    - Xử lý số thập phân / đơn vị: '15.5 triệu', '20 củ', '20tr', '20m', '500k', '800 nghìn'
    - Xử lý khoảng giá: '15 - 20 triệu', 'tầm 15 đến 20 củ' -> lấy cận trên 20,000,000
    - Xử lý số đứng sau ngữ cảnh: 'laptop 20', 'pc 15', 'tầm 20' -> 20,000,000
    """
    if not text:
        return None
    q = text.lower().strip()
    # Loại bỏ ký hiệu độ phân giải màn hình (2k, 4k, 8k) để không bao giờ nhận nhầm "4k" thành 4,000 VND!
    q_no_res = re.sub(r'\b(?:2k|4k|8k)\b', ' ', q)

    # 1. Trường hợp số tiền đầy đủ có dấu chấm/phẩy (e.g. '20.000.000', '20,000,000', '20000000')
    full_money = re.search(r'\b(\d{1,3}(?:[.,]\d{3}){1,3})\s*(?:vnd|đ|dong|đồng)?\b', q_no_res)
    if full_money:
        clean_num = re.sub(r'[.,]', '', full_money.group(1))
        if clean_num.isdigit() and int(clean_num) >= 10000:
            return int(clean_num)

    # 2. Đặc biệt 'chục'
    chuc_pattern = re.search(r'(\d+)\s*chục\s*(?:củ|triệu|tr)\b', q_no_res)
    if chuc_pattern:
        num = int(chuc_pattern.group(1))
        if num == 20:  # Khẩu ngữ phổ biến nói nhầm giữa 20 củ và 2 chục củ
            return 20_000_000
        elif 1 <= num <= 9:
            return num * 10_000_000
        else:
            return num * 10_000_000

    chuc_words = re.search(r'\b(một|hai|ba|bốn|năm|sáu|bảy|tám|chín)?\s*chục\s*(?:củ|triệu|tr)\b', q_no_res)
    if chuc_words:
        word_map = {'một': 1, 'hai': 2, 'ba': 3, 'bốn': 4, 'năm': 5, 'sáu': 6, 'bảy': 7, 'tám': 8, 'chín': 9}
        w = chuc_words.group(1)
        mult = word_map.get(w, 1)
        return mult * 10_000_000

    # 3. củ rưỡi / triệu rưỡi / X củ rưỡi / cu ruoi / trieu ruoi
    ruoi_pattern = re.search(r'(\d+)?\s*(?:củ|cu|triệu|trieu|tr)\s*(?:rưỡi|ruoi)\b', q_no_res)
    if ruoi_pattern:
        base = int(ruoi_pattern.group(1)) if ruoi_pattern.group(1) else 1
        return int(base * 1_000_000 + 500_000)

    # 4. nửa củ / nửa triệu / nua cu / nua trieu -> 500,000
    if re.search(r'\b(?:nửa|nua)\s*(?:củ|cu|triệu|trieu|tr)\b', q_no_res):
        return 500_000

    # 5. Dạng XtrY (15tr5, 15 củ 5, 20tr5, 1trieu5, 1cu5)
    compound_pattern = re.search(r'(\d+)\s*(?:tr|củ|cu|triệu|trieu)\s*(\d+)\b', q_no_res)
    if compound_pattern:
        p1 = int(compound_pattern.group(1))
        p2_str = compound_pattern.group(2)
        if len(p2_str) == 1:
            p2 = int(p2_str) * 100_000
        elif len(p2_str) == 2:
            p2 = int(p2_str) * 10_000
        elif len(p2_str) == 3:
            p2 = int(p2_str) * 1_000
        else:
            p2 = int(p2_str)
        return p1 * 1_000_000 + p2

    # 6. Dạng số đơn vị: ưu tiên đơn vị triệu (triệu/tr/củ/m) trước nghìn/k; với 'k' chỉ nhận >= 50k
    # Lưu ý: (?<![a-zA-Z0-9]) để tránh bẫy hậu tố model linh kiện như b760m, h610m, b650m
    million_pattern = re.search(r'(?<![a-zA-Z0-9])(\d+(?:[.,]\d+)?)\s*(triệu|trieu|tr|củ|cu|m)\b', q_no_res)
    if million_pattern:
        val = float(million_pattern.group(1).replace(',', '.'))
        if val >= 1:
            return int(val * 1_000_000)

    unit_pattern = re.search(r'(?<![a-zA-Z0-9])(\d+(?:[.,]\d+)?)\s*(tram k|trăm k|trăm nghìn|tram nghin|tram|trăm|k|nghìn|nghin|ngàn|ngan|vnd|đ)\b', q_no_res)
    if unit_pattern:
        val = float(unit_pattern.group(1).replace(',', '.'))
        u = unit_pattern.group(2).lower()
        if any(x in u for x in ['tram k', 'trăm k', 'trăm nghìn', 'tram nghin']):
            return int(val * 100_000)
        elif any(x in u for x in ['k', 'nghìn', 'nghin', 'ngàn', 'ngan']):
            if val >= 50:
                return int(val * 1_000)
        elif u in ['tram', 'trăm']:
            return int(val * 100_000)
        elif u in ['vnd', 'đ']:
            if val >= 100_000:
                return int(val)
            elif val <= 200:
                return int(val * 1_000_000)

    # 7. Khoảng giá (15 - 20 triệu, tầm 15 đến 20 củ, 1-2tr, 28–30 triệu) -> lấy cận trên
    range_pattern = re.search(r'(?<![a-zA-Z0-9])(\d+(?:[.,]\d+)?)\s*(?:[-–—~]|đến|tới|den|toi)\s*(\d+(?:[.,]\d+)?)\s*(triệu|trieu|tr|củ|cu|m|k)\b', q)
    if range_pattern:
        upper = float(range_pattern.group(2).replace(',', '.'))
        u = range_pattern.group(3).lower()
        if u in ['k']:
            return int(upper * 1_000)
        return int(upper * 1_000_000)

    # 8. Số đứng sau ngữ cảnh PC/Laptop/Linh kiện: 'laptop 20', 'pc 15', 'tầm 20', 'khoảng 20', 'tầm 1'
    # Tránh bẫy model linh kiện i5, r5, ryzen 5, b760
    ctx_num = re.search(r'(?<![a-zA-Z0-9])(?:laptop|máy\s+tính|may\s+tinh|pc|dàn\s+máy|dan\s+may|phím|phim|chuột|chuot|tai\s+nghe|tầm|tam|khoảng|khoang|ngân\s+sách|ngan\s+sach|giá|gia)\s+(\d{1,3})\b', q)
    if ctx_num:
        num = int(ctx_num.group(1))
        if 5 <= num <= 200:
            return num * 1_000_000

    return None


def _extract_price_from_dict(d: Optional[Dict[str, Any]]) -> Optional[int]:
    """Trích xuất đơn giá từ dictionary linh kiện, xử lý an toàn các key và định dạng."""
    if not d or not isinstance(d, dict):
        return None
    for key in ("price_vnd", "price", "don_gia", "unit_price", "gia"):
        val = d.get(key)
        if val is not None:
            try:
                if isinstance(val, (int, float)):
                    p = int(val)
                    if p > 0:
                        return p
                elif isinstance(val, str):
                    clean_val = re.sub(r"[^\d]", "", val)
                    if clean_val.isdigit() and int(clean_val) > 0:
                        return int(clean_val)
            except (ValueError, TypeError):
                continue
    return None


def get_component_price(item: Any, category: Optional[str] = None) -> int:
    """
    Hàm chuẩn hóa bóc tách và tính giá linh kiện DUY NHẤT trong codebase:
    - Bóc tách an toàn các giá trị price_vnd, price, don_gia dù ở dạng int, float hay chuỗi ("2.690.000", "2,690,000 VND").
    - CHỈ NHÂN ĐÔI GIÁ ĐỐI VỚI RAM KHI CÓ TIỀN TỐ '2 x ', '2x ' (hoặc '2*', '2 * ') VÀ KHÔNG PHẢI LÀ KIT 2 THANH ĐÓNG SẴN.
    - Mọi linh kiện khác (Mainboard, CPU, GPU, Case, PSU, Cooler, Storage/SSD): CỐ ĐỊNH HỆ SỐ MULTIPLIER = 1.
    """
    if not item:
        return 0

    if isinstance(item, (int, float)):
        return int(item)

    multiplier = 1
    unit_price = 0
    raw_name = ""
    cat = category

    if isinstance(item, dict):
        unit_price = _extract_price_from_dict(item) or 0
        raw_name = item.get("ten_san_pham") or item.get("name") or item.get("model") or ""
        cat = category or item.get("category") or item.get("loai_linh_kien")
        qty = item.get("quantity") or item.get("so_luong")
        if qty is not None:
            try:
                q_int = int(qty)
                if q_int > 1 and str(cat).upper() == "RAM":
                    multiplier = q_int
            except (ValueError, TypeError):
                pass
        elif item.get("is_dual_channel") and str(cat).upper() == "RAM":
            multiplier = 2
    elif isinstance(item, str):
        raw_str = item.strip()
        # Kiểm tra nếu là chuỗi thuần số tiền (ví dụ: "2.690.000", "2,690,000 VND")
        if re.match(r"^[\d.,\s]+(?:vnd|đ|k)?$", raw_str, re.IGNORECASE):
            digits = re.sub(r"[^\d]", "", raw_str)
            if digits.isdigit():
                return int(digits)
        raw_name = raw_str
        cat = category
    else:
        return 0

    # Nếu chưa có unit_price (ví dụ item là chuỗi tên sản phẩm hoặc dict không có sẵn giá)
    if not unit_price and raw_name:
        # Bóc tách tên chuẩn không có tiền tố 2x
        unprefixed = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', raw_name).strip()
        comp = get_component_by_name(unprefixed, category=cat)
        if comp:
            unit_price = _extract_price_from_dict(comp) or 0

        # Nếu vẫn chưa có, thử tìm xem trong chuỗi có ghi giá dạng (xxx VND) không
        if not unit_price:
            p_matches = re.findall(r'(\d{1,3}(?:[.,]\d{3})+|\d{6,10})\s*(?:vnd|đ)?', raw_name, re.IGNORECASE)
            if p_matches:
                digits = re.sub(r"[^\d]", "", p_matches[-1])
                if digits.isdigit():
                    unit_price = int(digits)

    # QUY TẮC BẮT BUỘC:
    # 1. Mọi linh kiện khác (Main, CPU, GPU, Case, PSU, Cooler, Storage/SSD): CỐ ĐỊNH HỆ SỐ = 1.
    # 2. CHỈ NHÂN ĐÔI GIÁ ĐỐI VỚI RAM KHI CÓ TIỀN TỐ '2 x ', '2x ' VÀ KHÔNG PHẢI LÀ KIT 2 THANH ĐÓNG SẴN.
    is_ram_cat = (
        (cat and str(cat).upper() == "RAM")
        or (comp and (comp.get("category") or "").upper() == "RAM")
        or any(k in raw_name.lower() for k in ["ram", "ddr4", "ddr5", "ddr3", "dimm", "sodimm", "apacer", "fury", "vengeance", "t-force"])
    )
    if not is_ram_cat:
        multiplier = 1
    else:
        is_dual_prefix = bool(re.match(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', raw_name.strip(), re.IGNORECASE))
        if is_dual_prefix or multiplier > 1:
            unprefixed = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', raw_name.strip(), re.IGNORECASE)
            comp_check = item if isinstance(item, dict) else get_component_by_name(unprefixed, category="RAM")
            if is_native_kit(comp_check or unprefixed) or is_ram_kit(comp_check or unprefixed):
                multiplier = 1
            else:
                multiplier = 2
        else:
            multiplier = 1

    return int(unit_price * multiplier)


# Aliases đồng bộ tương thích ngược duy nhất trỏ về get_component_price
_get_comp_price = get_component_price
_get_clean_price = get_component_price
parse_price = get_component_price


def categorize_owned_component(comp_str: str) -> Optional[str]:
    """Nhận diện danh mục phần cứng chuẩn (CPU, GPU, Mainboard, RAM, PSU, Storage, Cooler, Case) từ chuỗi linh kiện có sẵn."""
    if not comp_str:
        return None
    c = str(comp_str).lower().strip()
    if any(k in c for k in ["rtx", "gtx", "rx 6", "rx 7", "card", "vga", "gpu", "đồ họa", "geforce", "radeon", "intel arc", "arc a"]):
        return "GPU"
    if any(k in c for k in ["ryzen", "core i", "cpu", "vi xử lý", "intel i", "i3", "i5", "i7", "i9", "12400", "13400", "14400", "12100", "5600", "7500"]):
        return "CPU"
    if any(k in c for k in ["main", "mainboard", "bo mạch", "b450", "b550", "b650", "b760", "h610", "z690", "z790", "a520", "x670", "h510"]):
        return "Mainboard"
    if any(k in c for k in ["ram", "ddr4", "ddr5", "thanh ram", "bộ nhớ"]):
        return "RAM"
    if any(k in c for k in ["nguồn", "psu", "power", "watt", "80 plus"]):
        return "PSU"
    if any(k in c for k in ["ssd", "hdd", "ổ cứng", "nvme", "m.2"]):
        return "Storage"
    if any(k in c for k in ["tản", "cooler", "fan", "aio", "cr-", "ak400", "ak620", "tản nhiệt", "nước"]):
        return "Cooler"
    if any(k in c for k in ["case", "vỏ", "thùng máy"]):
        return "Case"
    return None


def validate_and_repair_build(
    build: Dict[str, Any],
    budget_vnd: int,
    neo4j_driver: Optional[Any] = None,
    workload_type: str = "gaming_1080p",
    strategy: str = "balanced",
    fixed_categories: Optional[Any] = None,
    brand_preferences: Optional[Dict[str, str]] = None,
    owned_categories: Optional[Any] = None
) -> Dict[str, Any]:
    """
    Bộ kiểm toán và tự sửa lỗi tiền định bằng Python & Neo4j (Deterministic Guardrail):
    1. Bóc tách giá số học an toàn (Safe Price Parser) qua parse_price / _get_clean_price.
    2. Kiểm toán tương thích vật lý 2 chiều (Bidirectional Physical Guard):
       - Socket CPU vs Bo mạch chủ:
         Nếu lệch: Tìm Mainboard trong Neo4j có socket = cpu.socket.
         Nếu kho không có Mainboard khớp: Tự động đảo chiều tìm CPU có socket = mb.socket.
       - Chuẩn RAM vs Bo mạch chủ (kho B760 hầu hết là DDR4):
         Nếu lệch chuẩn: Tìm RAM khớp chuẩn mb_ram (DDR4/DDR5) có cùng dung lượng.
         Nếu không có RAM thay thế: Đảo chiều tìm Mainboard hỗ trợ ram_type và khớp Socket CPU.
    3. Vòng lặp hạ giá vét cạn không ngắt sớm (Exhaustive Budget Downgrade Loop):
       - Thứ tự ưu tiên: ['Case', 'Cooler', 'Storage', 'RAM', 'GPU', 'CPU']
       - Nếu một món chạm đáy kho: Bỏ qua và continue sang linh kiện tiếp theo, TUYỆT ĐỐI KHÔNG break cho đến khi actual_total <= budget_vnd hoặc toàn bộ chạm đáy.
    """
    # 1. Nếu build được bọc trong dict chứa key "components", unwrap an toàn
    if isinstance(build, dict) and isinstance(build.get("components"), dict):
        build = build["components"]

    # 1. Chuẩn hóa tên linh kiện và chuẩn hóa key (chấp nhận chữ thường, chữ hoa, từ đồng nghĩa)
    normalized_keys = {
        "cpu": "CPU", "processor": "CPU", "vi xử lý": "CPU",
        "mainboard": "Mainboard", "main": "Mainboard", "bo mạch chủ": "Mainboard", "motherboard": "Mainboard",
        "ram": "RAM", "bộ nhớ": "RAM", "memory": "RAM",
        "gpu": "GPU", "vga": "GPU", "card": "GPU", "card màn hình": "GPU", "card đồ họa": "GPU",
        "storage": "Storage", "ssd": "Storage", "hdd": "Storage", "ổ cứng": "Storage",
        "psu": "PSU", "nguồn": "PSU", "power": "PSU",
        "case": "Case", "vỏ máy": "Case", "vỏ case": "Case", "thùng máy": "Case",
        "cooler": "Cooler", "tản nhiệt": "Cooler", "tản": "Cooler",
    }
    repaired_build = {}
    for k, v in build.items():
        std_key = normalized_keys.get(str(k).lower().strip(), str(k).strip())
        val_name = v
        if isinstance(v, dict):
            val_name = v.get("ten_san_pham") or v.get("name") or v.get("model") or ""
        repaired_build[std_key] = str(val_name).strip() if val_name else ""

    cpu_name = str(repaired_build.get("CPU") or "").strip()
    mb_name = str(repaired_build.get("Mainboard") or "").strip()
    ram_name = str(repaired_build.get("RAM") or "").strip()

    # 2. Kiểm toán tương thích vật lý 2 chiều qua Neo4j Graph Traversal (Bidirectional Physical Guard)
    # a. Socket CPU vs Bo mạch chủ & Xung đột chéo nền tảng Intel vs AMD
    if cpu_name and mb_name:
        c_low = cpu_name.lower()
        m_low = mb_name.lower()
        is_intel_cpu = any(k in c_low for k in ["intel", "core i", "i3", "i5", "i7", "i9", "12100", "12400", "13400", "13500", "13600", "14400", "14600", "14700", "12600", "12700", "12900", "13700", "13900", "14900"])
        is_amd_cpu = any(k in c_low for k in ["amd", "ryzen", "r3", "r5", "r7", "r9", "5600", "7500", "7600", "7700", "7800", "5700", "5800", "5900"])
        is_amd_mb = any(k in m_low for k in ["a320", "b450", "b550", "x570", "a520", "a620", "b650", "x670", "b850", "x870", "am4", "am5"])
        is_intel_mb = any(k in m_low for k in ["h410", "h510", "h610", "b660", "b760", "z690", "z790", "z890", "b860", "lga1700", "lga1200", "lga1851"])
        
        cross_platform_mismatch = (is_intel_cpu and is_amd_mb) or (is_amd_cpu and is_intel_mb)
        compat_sock = check_cpu_mainboard_compatibility(cpu_name, mb_name)
        is_sock_incompat = (
            cross_platform_mismatch
            or compat_sock.get("status") == "INCOMPATIBLE_SOCKET"
            or (compat_sock.get("status") == "MISSING_DATA" and cross_platform_mismatch)
        )

        if is_sock_incompat:
            # Lệch socket: Tìm Mainboard thay thế có cùng socket với CPU
            ram_str = str(repaired_build.get("RAM") or "").upper()
            target_ram_type = "DDR5" if "DDR5" in ram_str else "DDR4"

            other_cost = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
            max_mb_budget = max(budget_vnd - other_cost, get_component_price(mb_name, category="Mainboard"))

            compat_mains = get_compatible_mainboards(cpu_name, max_price=None, sort_by="price_asc", limit=20)
            if compat_mains:
                # Ưu tiên mainboard hỗ trợ cùng chuẩn RAM (DDR4/DDR5) với RAM hiện tại
                ram_matched = [
                    m for m in compat_mains
                    if target_ram_type in (m.get("loai_ram_ho_tro") or "").upper()
                    or target_ram_type in (m.get("name") or "").upper()
                    or (target_ram_type == "DDR4" and "D4" in (m.get("name") or "").upper())
                    or (target_ram_type == "DDR5" and any(k in (m.get("name") or "").upper() for k in ["D5", "DDR5"]))
                ] or compat_mains

                within_budget = [m for m in ram_matched if (m.get("price_vnd") or 0) <= max_mb_budget]
                if within_budget:
                    within_budget.sort(key=lambda x: x.get("price_vnd", 0), reverse=True)
                    chosen_m = within_budget[0]
                else:
                    ram_matched.sort(key=lambda x: x.get("price_vnd", 0))
                    chosen_m = ram_matched[0]

                repaired_build["Mainboard"] = chosen_m.get("ten_san_pham") or chosen_m.get("name")
                mb_name = repaired_build["Mainboard"]
            else:
                # Đảo chiều: Tìm CPU có cùng socket với Mainboard
                all_cpus = get_components_by_category("CPU", max_price=None, sort_by="performance", limit=25)
                for cand_c in all_cpus:
                    c_cand_name = cand_c.get("ten_san_pham") or cand_c.get("name")
                    rev_check = check_cpu_mainboard_compatibility(c_cand_name, mb_name)
                    if rev_check.get("status") == "COMPATIBLE":
                        repaired_build["CPU"] = c_cand_name
                        cpu_name = c_cand_name
                        break

    # b. Chuẩn RAM vs Bo mạch chủ
    if mb_name and ram_name:
        clean_ram = ram_name
        for pfx in ["2 x ", "2x ", "2*", "2 * "]:
            if clean_ram.lower().startswith(pfx):
                clean_ram = clean_ram[len(pfx):].strip()
                break

        ram_compat = check_mainboard_ram_compatibility(mb_name, clean_ram)
        if ram_compat.get("status") == "INCOMPATIBLE_RAM_TYPE":
            compat_rams = get_compatible_rams(mb_name, max_price=None, sort_by="value", limit=10)
            if compat_rams:
                chosen_r = compat_rams[0]
                r_display = chosen_r.get("ten_san_pham") or chosen_r.get("name")
                if ram_name.lower().startswith(("2 x ", "2x ", "2*", "2 * ")) and not is_ram_kit(chosen_r):
                    repaired_build["RAM"] = f"2 x {r_display}"
                else:
                    repaired_build["RAM"] = r_display
                ram_name = repaired_build["RAM"]
            else:
                # Đảo chiều: Tìm Mainboard hỗ trợ chuẩn RAM hiện tại và khớp Socket CPU
                compat_mains = get_compatible_mainboards(cpu_name, max_price=None, sort_by="price_asc", limit=20)
                for alt_m in compat_mains:
                    m_cand_name = alt_m.get("ten_san_pham") or alt_m.get("name")
                    check_r = check_mainboard_ram_compatibility(m_cand_name, clean_ram)
                    if check_r.get("status") == "COMPATIBLE":
                        repaired_build["Mainboard"] = m_cand_name
                        mb_name = m_cand_name
                        break

    # c. Tản nhiệt vs CPU & Case (Quan hệ CAN_COOL_CPU, SUPPORTS_SOCKET & FITS_COOLER_HEIGHT)
    curr_cooler = str(repaired_build.get("Cooler") or "").strip()
    curr_case = str(repaired_build.get("Case") or "").strip()
    if curr_cooler and cpu_name:
        cool_check = check_cooler_cpu_compatibility(curr_cooler, cpu_name)
        case_cool_check = check_cooler_case_compatibility(curr_cooler, curr_case) if curr_case else {"status": "COMPATIBLE"}
        needs_cool_fix = (
            cool_check.get("status") in ("INCOMPATIBLE_COOLING_CAPACITY", "INCOMPATIBLE_SOCKET")
            or (not cool_check.get("direct_can_cool", False) and not cool_check.get("thermal_ok", True))
            or case_cool_check.get("status") in ("INCOMPATIBLE_COOLER_HEIGHT", "INCOMPATIBLE_RADIATOR")
        )
        if needs_cool_fix:
            cpu_comp = get_component_by_name(cpu_name, category="CPU") if cpu_name else None
            c_tdp = (cpu_comp.get("max_tdp") or cpu_comp.get("base_tdp") or 65) if cpu_comp else 65
            is_hot_cpu = c_tdp >= 125 or any(k in (cpu_name or "").lower() for k in ["14700", "14900", "13700", "13900", "7900", "7950"])
            max_cl_price = None if (is_hot_cpu and budget_vnd >= 35_000_000) else 800_000
            all_coolers = get_components_by_category("Cooler", max_price=max_cl_price, sort_by="price_asc" if max_cl_price else "performance", limit=30)
            for cand_cl in all_coolers:
                cl_name = cand_cl.get("ten_san_pham") or cand_cl.get("name")
                c_test = check_cooler_cpu_compatibility(cl_name, cpu_name)
                cs_test = check_cooler_case_compatibility(cl_name, curr_case) if curr_case else {"status": "COMPATIBLE"}
                if c_test.get("status") == "COMPATIBLE" and cs_test.get("status") in ("COMPATIBLE", "COMPATIBLE_AIO"):
                    repaired_build["Cooler"] = cl_name
                    curr_cooler = cl_name
                    break

    # d. Nguồn (PSU) vs GPU & Hệ thống (Quan hệ SUFFICIENT_FOR & System Load)
    curr_psu = str(repaired_build.get("PSU") or "").strip()
    curr_gpu = str(repaired_build.get("GPU") or "").strip()
    curr_gpu_clean = curr_gpu.lower()
    has_disc_gpu = bool(curr_gpu and curr_gpu_clean not in ("", "n/a", "none") and not any(k in curr_gpu_clean for k in ["igpu", "đồ họa tích hợp", "tích hợp"]))
    gpu_comp = get_component_by_name(curr_gpu, category="GPU") if has_disc_gpu else None
    cpu_comp = get_component_by_name(cpu_name, category="CPU") if cpu_name else None
    c_tdp = (cpu_comp.get("max_tdp") or cpu_comp.get("base_tdp") or 65) if cpu_comp else 65
    g_tdp = (gpu_comp.get("power_consumption_w") or 150) if gpu_comp else 0
    rec_w = (gpu_comp.get("recommended_psu_w") or 550) if gpu_comp else 450
    needed_psu_w = max(rec_w, c_tdp + g_tdp + 120)

    if curr_psu:
        psu_comp = get_component_by_name(curr_psu, category="PSU")
        p_watt = (psu_comp.get("wattage_w") or 0) if psu_comp else 0
        psu_check = check_psu_gpu_compatibility(curr_psu, curr_gpu) if has_disc_gpu else {"is_sufficient": True}
        if p_watt < needed_psu_w or psu_check.get("status") in ("INSUFFICIENT_CRITICAL", "INSUFFICIENT_WARNING") or not psu_check.get("is_sufficient", True):
            adequate_psus = [
                p for p in get_components_by_category("PSU", max_price=None, sort_by="price_asc", limit=20)
                if (p.get("wattage_w") or 0) >= needed_psu_w
                and (not has_disc_gpu or check_psu_gpu_compatibility(p.get("name", ""), curr_gpu).get("is_sufficient", True))
            ]
            if adequate_psus:
                repaired_build["PSU"] = adequate_psus[0].get("ten_san_pham") or adequate_psus[0].get("name")
                curr_psu = repaired_build["PSU"]

    # e. Vỏ Case vs Bo mạch chủ & Tản nhiệt (Quan hệ SUPPORTS_MAINBOARD & FITS_COOLER_HEIGHT)
    curr_case = str(repaired_build.get("Case") or "").strip()
    if curr_case and mb_name:
        mb_case_chk = check_mainboard_case_compatibility(mb_name, curr_case)
        cl_case_chk = check_cooler_case_compatibility(curr_cooler, curr_case) if curr_cooler else {"status": "COMPATIBLE"}
        needs_case_fix = (
            mb_case_chk.get("status") == "INCOMPATIBLE_FORM_FACTOR"
            or cl_case_chk.get("status") in ("INCOMPATIBLE_COOLER_HEIGHT", "INCOMPATIBLE_RADIATOR")
        )
        if needs_case_fix:
            all_cases = get_components_by_category("Case", max_price=None, sort_by="price_asc", limit=20)
            for cand_cs in all_cases:
                cs_name = cand_cs.get("ten_san_pham") or cand_cs.get("name")
                m_ok = check_mainboard_case_compatibility(mb_name, cs_name).get("status") == "COMPATIBLE"
                cl_ok = check_cooler_case_compatibility(curr_cooler, cs_name).get("status") in ("COMPATIBLE", "COMPATIBLE_AIO") if curr_cooler else True
                if m_ok and cl_ok:
                    repaired_build["Case"] = cs_name
                    curr_case = cs_name
                    break

    # f. Vỏ Case vs Tản nhiệt (Nếu vẫn còn xung đột FITS_COOLER_HEIGHT)
    if curr_case and curr_cooler:
        cl_cs_chk = check_cooler_case_compatibility(curr_cooler, curr_case)
        if cl_cs_chk.get("status") in ("INCOMPATIBLE_COOLER_HEIGHT", "INCOMPATIBLE_RADIATOR"):
            compat_coolers = get_components_by_category("Cooler", max_price=None, sort_by="price_asc", limit=20)
            cooler_repaired = False
            for cand_cl in compat_coolers:
                cl_name = cand_cl.get("ten_san_pham") or cand_cl.get("name")
                fit_test = check_cooler_case_compatibility(cl_name, curr_case)
                cool_test = check_cooler_cpu_compatibility(cl_name, cpu_name) if cpu_name else {"status": "COMPATIBLE"}
                if fit_test.get("status") in ("COMPATIBLE", "COMPATIBLE_AIO") and cool_test.get("status") == "COMPATIBLE":
                    repaired_build["Cooler"] = cl_name
                    curr_cooler = cl_name
                    cooler_repaired = True
                    break
            if not cooler_repaired:
                for cand_cs in get_components_by_category("Case", max_price=None, sort_by="price_asc", limit=20):
                    cs_name = cand_cs.get("ten_san_pham") or cand_cs.get("name")
                    if check_cooler_case_compatibility(curr_cooler, cs_name).get("status") in ("COMPATIBLE", "COMPATIBLE_AIO") and check_mainboard_case_compatibility(mb_name, cs_name).get("status") == "COMPATIBLE":
                        repaired_build["Case"] = cs_name
                        curr_case = cs_name
                        break

    # 3. Vòng lặp hạ giá vét cạn không ngắt sớm (Exhaustive Downgrade Loop)
    owned_set = set(owned_categories or [])
    fixed_set = (set(fixed_categories) if fixed_categories else set()) | owned_set

    def _calc_current_total(bld):
        return sum(
            get_component_price(bld.get(c), category=c)
            for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"]
            if c not in owned_set
        )

    actual_total = _calc_current_total(repaired_build)

    # 2.5 Cooler Sanity Check: Tránh tình trạng dàn máy tầm trung bị nhét tản AIO đắt tiền dẫn đến bị downgrade thảm hại CPU/GPU
    curr_c_price = get_component_price(curr_cooler, category="Cooler")
    cpu_comp = get_component_by_name(cpu_name, category="CPU") if cpu_name else None
    c_tdp = (cpu_comp.get("max_tdp") or cpu_comp.get("base_tdp") or 65) if cpu_comp else 65
    is_demanding_cpu = c_tdp >= 125 or any(k in (cpu_name or "").lower() for k in ["14700", "14900", "13700", "13900", "7900", "7950"])
    if actual_total > budget_vnd and curr_c_price > 800_000 and (not is_demanding_cpu or budget_vnd <= 30_000_000):
        budget_coolers = [
            "Tản nhiệt khí CPU ID-Cooling SE-214-XT ARGB",
            "Tản Nhiệt Khí CPU Cooler Master Hyper 620S ARGB",
            "Tản Nhiệt Khí CPU Deepcool AK400"
        ]
        for b_cl in budget_coolers:
            cl_cand = get_component_by_name(b_cl, category="Cooler")
            if cl_cand:
                chk = check_cooler_cpu_compatibility(cl_cand["name"], cpu_name) if cpu_name else {"status": "COMPATIBLE"}
                if chk.get("status") == "COMPATIBLE":
                    repaired_build["Cooler"] = cl_cand.get("ten_san_pham") or cl_cand.get("name")
                    curr_cooler = repaired_build["Cooler"]
                    actual_total = _calc_current_total(repaired_build)
                    break

    downgrade_order = ["Case", "Cooler", "Storage", "Mainboard", "RAM", "GPU", "CPU"]

    loop_limit = 30
    while actual_total > budget_vnd and loop_limit > 0:
        loop_limit -= 1
        downgraded_in_pass = False

        for cat in downgrade_order:
            if cat in fixed_set:
                continue
            curr_item = repaired_build.get(cat)
            if not curr_item:
                continue

            curr_price = get_component_price(curr_item, category=cat)
            if curr_price <= 0:
                continue

            # Xử lý trường hợp RAM đang là '2 x ' bán lẻ
            if cat == "RAM" and curr_item.strip().lower().startswith(("2 x ", "2x ", "2*", "2 * ")) and budget_vnd < 15_000_000:
                single_r = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', curr_item).strip()
                repaired_build["RAM"] = single_r
                actual_total = _calc_current_total(repaired_build)
                downgraded_in_pass = True
                if actual_total <= budget_vnd:
                    break

            # Xử lý chuyên biệt cho RAM trong downgrade loop (Bảo vệ dung lượng 32GB và tính chuẩn giá 2 thanh)
            if cat == "RAM":
                has_2x = curr_item.strip().lower().startswith(("2 x ", "2x ", "2*", "2 * "))
                clean_r_cur = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', curr_item).strip()
                r_db_cur = get_component_by_name(clean_r_cur, category="RAM")
                cur_single_cap = (r_db_cur.get("capacity_gb") or 8) if r_db_cur else 8
                cur_total_cap = cur_single_cap * (2 if has_2x and not is_ram_kit(r_db_cur) else 1)
                must_keep_32gb = (budget_vnd >= 18_000_000 and cur_total_cap >= 32)

                ram_candidates = []
                all_rams = get_components_by_category("RAM", max_price=None, sort_by="price_desc", limit=30)
                for r_it in all_rams:
                    r_p = r_it.get("price_vnd") or 0
                    if r_p <= 0:
                        continue
                    r_cap = r_it.get("capacity_gb") or 0
                    r_name = r_it.get("ten_san_pham") or r_it.get("name")
                    if repaired_build.get("Mainboard"):
                        if check_mainboard_ram_compatibility(repaired_build["Mainboard"], r_name).get("status") == "INCOMPATIBLE_RAM_TYPE":
                            continue

                    if is_ram_kit(r_it):
                        if must_keep_32gb and r_cap < 32:
                            continue
                        if r_p < curr_price:
                            ram_candidates.append((r_name, r_p))
                    else:
                        if must_keep_32gb:
                            if r_cap * 2 >= 32 and (r_p * 2) < curr_price:
                                ram_candidates.append((f"2 x {r_name}", r_p * 2))
                        elif has_2x:
                            if (r_p * 2) < curr_price:
                                ram_candidates.append((f"2 x {r_name}", r_p * 2))
                        else:
                            if r_p < curr_price:
                                ram_candidates.append((r_name, r_p))

                # Tôn trọng yêu cầu thương hiệu RAM của khách (ví dụ Kingston, Corsair, G.Skill)
                pref_ram_brand = (brand_preferences or {}).get("RAM")
                if pref_ram_brand:
                    b_rams = [rc for rc in ram_candidates if pref_ram_brand in rc[0].lower()]
                    if b_rams:
                        ram_candidates = b_rams
                    else:
                        continue

                if ram_candidates:
                    ram_candidates.sort(key=lambda x: x[1], reverse=True)
                    repaired_build["RAM"] = ram_candidates[0][0]
                    actual_total = _calc_current_total(repaired_build)
                    downgraded_in_pass = True
                    if actual_total <= budget_vnd:
                        break
                continue

            # Lấy danh sách linh kiện rẻ hơn cùng loại
            all_cat_items = get_components_by_category(cat, max_price=curr_price - 10_000, sort_by="price_desc", limit=15)
            # BUG FIX #6: Loại trừ external storage, HDD, SATA III cũ, SSD mini 2230 (handheld) trong downgrade loop
            if cat == "Storage":
                nas_dg_kw = ["wd red", "sn700", "ironwolf", "nas", "enterprise", "synology", "exos", "wd purple", "2230", "lnmplay"]
                sata_dg_kw = ["sata", "2.5\"", "2.5 inch", "3.5\"", "hdd", "860 evo", "870 evo", "bx500", "a400", "su650"]
                def _dg_cap(it_obj):
                    c = it_obj.get("capacity_gb")
                    if c and int(c) > 0:
                        return int(c)
                    nl = (it_obj.get("name") or "").lower()
                    mt = re.search(r"(\d+)\s*tb\b", nl)
                    if mt:
                        return int(mt.group(1)) * 1000
                    mg = re.search(r"(\d+)\s*g(?:b)?\b", nl)
                    return int(mg.group(1)) if mg else 0

                all_cat_items = [
                    it for it in all_cat_items
                    if it.get("is_external") is not True
                    and not any(nk in (it.get("name") or "").lower() for nk in nas_dg_kw)
                    and "hdd" not in (it.get("name") or "").lower()
                ]
                if budget_vnd >= 22_000_000:
                    all_cat_items = [it for it in all_cat_items if _dg_cap(it) >= 1000]
                elif budget_vnd >= 12_000_000:
                    all_cat_items = [it for it in all_cat_items if _dg_cap(it) >= 500]
                # Luôn ưu tiên SSD NVMe PCIe thực thụ, loại trừ SSD SATA 2.5" / HDD
                nvme_dg = [
                    it for it in all_cat_items
                    if (
                        any(k in (it.get("name") or "").lower() for k in ["nvme", "pcie", "gen3", "gen4", "sn350", "sn5000", "nv3", "wave", "p300", "p320", "p400", "exceria", "nm800"])
                        or "nvme" in (it.get("interface") or "").lower()
                        or ("m.2" in (it.get("name") or "").lower() and not any(sk in (it.get("name") or "").lower() for sk in sata_dg_kw))
                    )
                    and not (any(sk in (it.get("name") or "").lower() for sk in sata_dg_kw) and "nvme" not in (it.get("name") or "").lower())
                ]
                if nvme_dg:
                    all_cat_items = nvme_dg

            elif cat == "GPU":
                if budget_vnd >= 20_000_000:
                    all_cat_items = [
                        it for it in all_cat_items
                        if (it.get("vram_gb") or 0) >= 8
                        and not any(k in (it.get("name") or "").lower() for k in ["1650", "1660", "1050", "rx 550", "gt 730"])
                    ]
                elif budget_vnd >= 15_000_000:
                    all_cat_items = [
                        it for it in all_cat_items
                        if not any(k in (it.get("name") or "").lower() for k in ["1650", "rx 550", "gt 730"])
                    ]
                if workload_type == "emulator_multitab":
                    all_cat_items = [it for it in all_cat_items if not any(k in (it.get("name") or "").lower() for k in ["arc"])]
                elif workload_type == "ai_ml":
                    all_cat_items = [it for it in all_cat_items if not any(k in (it.get("name") or "").lower() for k in ["radeon", "arc"])]
                elif workload_type in ("gaming_2k", "gaming_4k") and budget_vnd >= 22_000_000:
                    all_cat_items = [it for it in all_cat_items if not any(k in (it.get("name") or "").lower() for k in ["1650", "3050", "6600", "a750"])]

            # Tôn trọng thương hiệu yêu cầu của khách hàng đối với danh mục này
            pref_cat_brand = (brand_preferences or {}).get(cat)
            if not pref_cat_brand and cat == "GPU":
                pref_cat_brand = (brand_preferences or {}).get("GPU_vendor")
            if pref_cat_brand:
                def _match_brand_item(it_name: str, b_pref: str, c_type: str) -> bool:
                    nl = (it_name or "").lower()
                    bp = b_pref.lower()
                    if c_type == "GPU" and bp == "nvidia":
                        return any(k in nl for k in ("rtx", "gtx", "geforce", "nvidia")) and not any(k in nl for k in ("radeon", "rx ", "amd", "arc"))
                    if c_type == "GPU" and bp == "amd":
                        return any(k in nl for k in ("radeon", "rx ", "amd")) and not any(k in nl for k in ("rtx", "gtx", "geforce", "nvidia"))
                    if c_type == "CPU" and bp == "intel":
                        return any(k in nl for k in ("intel", "core i", "core ultra", "i3-", "i5-", "i7-", "i9-"))
                    if c_type == "CPU" and bp == "amd":
                        return any(k in nl for k in ("amd", "ryzen"))
                    return bp in nl

                b_items = [it for it in all_cat_items if _match_brand_item(it.get("name") or "", pref_cat_brand, cat)]
                if b_items:
                    all_cat_items = b_items
                else:
                    # Không có mã rẻ hơn cùng hãng -> Không đổi hãng, bỏ qua để hạ món khác
                    continue

            # Lọc linh kiện tương thích đa chiều
            valid_candidates = []
            for item in all_cat_items:
                item_name = item.get("ten_san_pham") or item.get("name")
                if not item_name:
                    continue

                if cat == "CPU" and repaired_build.get("Mainboard"):
                    compat = check_cpu_mainboard_compatibility(item_name, repaired_build["Mainboard"])
                    if compat.get("status") == "INCOMPATIBLE_SOCKET":
                        continue
                    if any(k in (item_name or "").lower() for k in ["1800x", "1700x", "1600", "2600", "2700", "i7-8700", "i7-7700", "i7-6700", "i5-8400", "i5-9400"]):
                        continue
                    if not has_disc_gpu and (not item.get("igpu") or str(item.get("igpu")).lower() == "none"):
                        continue
                    if has_disc_gpu and budget_vnd >= 15_000_000 and any(k in (item_name or "").lower() for k in ["8500g", "3200g", "3400g", "5500gt"]):
                        continue
                    if repaired_build.get("Cooler"):
                        c_cool = check_cooler_cpu_compatibility(repaired_build["Cooler"], item_name)
                        if c_cool.get("status") in ("INCOMPATIBLE_COOLING_CAPACITY", "INCOMPATIBLE_SOCKET"):
                            continue
                elif cat == "Mainboard":
                    if repaired_build.get("CPU"):
                        compat = check_cpu_mainboard_compatibility(repaired_build["CPU"], item_name)
                        if compat.get("status") == "INCOMPATIBLE_SOCKET":
                            continue
                    if repaired_build.get("Case"):
                        mb_cs = check_mainboard_case_compatibility(item_name, repaired_build["Case"])
                        if mb_cs.get("status") == "INCOMPATIBLE_FORM_FACTOR":
                            continue
                    if repaired_build.get("RAM"):
                        compat_r = check_mainboard_ram_compatibility(item_name, repaired_build["RAM"])
                        if compat_r.get("status") == "INCOMPATIBLE_RAM_TYPE":
                            continue
                elif cat == "RAM" and repaired_build.get("Mainboard"):
                    compat = check_mainboard_ram_compatibility(repaired_build["Mainboard"], item_name)
                    if compat.get("status") == "INCOMPATIBLE_RAM_TYPE":
                        continue
                elif cat == "Case":
                    if repaired_build.get("Mainboard"):
                        cs_mb = check_mainboard_case_compatibility(repaired_build["Mainboard"], item_name)
                        if cs_mb.get("status") == "INCOMPATIBLE_FORM_FACTOR":
                            continue
                    if repaired_build.get("Cooler"):
                        cs_cl = check_cooler_case_compatibility(repaired_build["Cooler"], item_name)
                        if cs_cl.get("status") in ("INCOMPATIBLE_COOLER_HEIGHT", "INCOMPATIBLE_RADIATOR"):
                            continue
                elif cat == "Cooler":
                    if repaired_build.get("CPU"):
                        cl_cpu = check_cooler_cpu_compatibility(item_name, repaired_build["CPU"])
                        if cl_cpu.get("status") in ("INCOMPATIBLE_COOLING_CAPACITY", "INCOMPATIBLE_SOCKET"):
                            continue
                    if repaired_build.get("Case"):
                        cl_cs = check_cooler_case_compatibility(item_name, repaired_build["Case"])
                        if cl_cs.get("status") in ("INCOMPATIBLE_COOLER_HEIGHT", "INCOMPATIBLE_RADIATOR"):
                            continue
                elif cat == "PSU" and repaired_build.get("GPU"):
                    psu_g = check_psu_gpu_compatibility(item_name, repaired_build["GPU"])
                    if psu_g.get("status") == "INSUFFICIENT_CRITICAL" or not psu_g.get("is_sufficient", True):
                        continue

                valid_candidates.append(item)

            if valid_candidates:
                cheaper_item = valid_candidates[0]
                ch_name = cheaper_item.get("ten_san_pham") or cheaper_item.get("name")
                if cat == "RAM" and curr_item.strip().lower().startswith(("2 x ", "2x ", "2*", "2 * ")) and not is_ram_kit(cheaper_item):
                    repaired_build["RAM"] = f"2 x {ch_name}"
                else:
                    repaired_build[cat] = ch_name
                actual_total = _calc_current_total(repaired_build)
                downgraded_in_pass = True
                if actual_total <= budget_vnd:
                    break
            else:
                continue

        if not downgraded_in_pass:
            # Nếu chạm đáy toàn bộ linh kiện mà vẫn vượt ngân sách (ví dụ budget < 14M khi chọn GPU rời):
            if actual_total > budget_vnd and budget_vnd < 14_000_000 and repaired_build.get("GPU"):
                apu_candidates = [
                    "CPU AMD Ryzen 5 3400G MPK",
                    "CPU AMD Ryzen 3 3200G MPK",
                    "CPU AMD Ryzen 5 5500GT MPK",
                ]
                for apu in apu_candidates:
                    apu_obj = get_component_by_name(apu, category="CPU")
                    if apu_obj:
                        repaired_build["CPU"] = apu_obj["name"]
                        repaired_build["GPU"] = f"Đồ họa tích hợp ({apu_obj.get('igpu', 'Radeon Vega')})"
                        mb_name = repaired_build.get("Mainboard", "")
                        if check_cpu_mainboard_compatibility(apu_obj["name"], mb_name).get("status") != "COMPATIBLE":
                            compat_m = get_compatible_mainboards(apu_obj["name"], max_price=1_600_000, sort_by="price_asc", limit=5)
                            if compat_m:
                                repaired_build["Mainboard"] = compat_m[0]["name"]
                        actual_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                        downgraded_in_pass = True
                        break
            if not downgraded_in_pass:
                break

    # 4. Vòng lặp nâng cấp tận dụng tối đa ngân sách (Opportunistic Budget Maximization Pass)
    actual_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])

    if budget_vnd > 0 and (budget_vnd - actual_total) >= 200_000:
        remaining_budget = budget_vnd - actual_total

        # 4a. Nâng cấp GPU nếu còn đủ tiền (Đảm bảo PSU đủ công suất SUFFICIENT_FOR)
        curr_gpu = repaired_build.get("GPU", "")
        curr_gpu_p = get_component_price(curr_gpu, category="GPU")
        curr_gpu_clean = str(curr_gpu).strip().lower()
        has_discrete_gpu = bool(curr_gpu and curr_gpu_clean not in ("", "n/a", "none") and not any(k in curr_gpu_clean for k in ["igpu", "đồ họa tích hợp", "tích hợp"]))
        
        # Chỉ nâng cấp GPU khi không phải chiến lược "value" (để bảo vệ khoản tiết kiệm cho khách)
        # và không phải tác vụ "emulator_multitab" (giả lập ưu tiên dồn tiền nâng cấp CPU/RAM), và KHÔNG ghi đè GPU khách đã khóa cứng
        skip_gpu_upgrade = (strategy in ("value", "upgrade")) or (workload_type == "emulator_multitab") or ("GPU" in fixed_set)
        gpu_brand_pref = ((brand_preferences or {}).get("GPU") or "").lower()
        if has_discrete_gpu and remaining_budget >= 400_000 and not skip_gpu_upgrade:
            curr_gpu_comp = get_component_by_name(curr_gpu, category="GPU")
            curr_vram = (curr_gpu_comp.get("vram_gb") or 0) if curr_gpu_comp else 0
            curr_gpu_score = float(curr_gpu_comp.get("expert_score") or 0.0) if curr_gpu_comp else 0.0

            all_better_gpus = [
                g for g in get_components_by_category("GPU", max_price=curr_gpu_p + remaining_budget, sort_by="performance", limit=15)
                if (g.get("price_vnd") or 0) > curr_gpu_p
                and ((g.get("price_vnd") or 0) - curr_gpu_p) <= remaining_budget
                # Nâng cấp PHẢI CÓ HIỆU NĂNG CAO HƠN THỰC SỰ: expert_score cao hơn, hoặc cùng điểm nhưng VRAM nhiều hơn
                and (
                    float(g.get("expert_score") or 0.0) > curr_gpu_score
                    or (float(g.get("expert_score") or 0.0) == curr_gpu_score and (g.get("vram_gb") or 0) > curr_vram)
                )
                # Tuyệt đối không coi RTX 3050 là bản nâng cấp từ bất kỳ card nào (ngoại trừ card cỏ dưới 6GB)
                and not ("3050" in (g.get("name") or "").lower() and curr_vram >= 8)
                # Tuyệt đối không hạ dung lượng VRAM khi nâng cấp (ví dụ không đổi RTX 3060 12GB lấy RTX 4060 Ti 8GB trong AI/Đồ họa)
                and ((g.get("vram_gb") or 0) >= curr_vram if curr_vram >= 12 else True)
                # Tác vụ AI hoặc khách yêu cầu hãng NVIDIA -> BẮT BUỘC giữ GPU NVIDIA
                and (not ((workload_type == "ai_ml" or gpu_brand_pref == "nvidia") and (any(k in (g.get("name") or "").lower() for k in ["radeon", "rx ", "amd", "arc"]) or not any(k in (g.get("name") or "").lower() for k in ["rtx", "gtx", "geforce", "nvidia"]))))
                # Khách yêu cầu hãng AMD -> BẮT BUỘC giữ GPU AMD
                and (not (gpu_brand_pref == "amd" and not any(k in (g.get("name") or "").lower() for k in ["radeon", "rx ", "amd"])))
                # Tác vụ giả lập loại bỏ Intel Arc
                and (not (workload_type == "emulator_multitab" and any(k in (g.get("name") or "").lower() for k in ["arc"])))
            ]
            if all_better_gpus:
                # Sắp xếp theo hiệu năng thực tế (expert_score) và VRAM, sau đó mới đến giá
                all_better_gpus.sort(key=lambda x: (float(x.get("expert_score") or 0), x.get("vram_gb") or 0, x.get("price_vnd", 0)), reverse=True)
                for cand_gpu in all_better_gpus:
                    rec_psu_w = cand_gpu.get("recommended_psu_w") or 500
                    curr_psu_comp = get_component_by_name(repaired_build.get("PSU"), category="PSU")
                    curr_psu_w = (curr_psu_comp.get("wattage_w") or 500) if curr_psu_comp else 500
                    psu_suff = check_psu_gpu_compatibility(repaired_build.get("PSU", ""), cand_gpu.get("name", "")).get("is_sufficient", True)
                    if curr_psu_w >= rec_psu_w and psu_suff:
                        repaired_build["GPU"] = cand_gpu.get("ten_san_pham") or cand_gpu.get("name")
                        actual_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                        remaining_budget = budget_vnd - actual_total
                        break

        # 4b. Nâng cấp CPU nếu còn dư tiền (Tương thích Socket, VRM Mainboard và Tản nhiệt CAN_COOL_CPU)
        curr_cpu = repaired_build.get("CPU", "")
        curr_cpu_p = get_component_price(curr_cpu, category="CPU")
        curr_mb_low = (repaired_build.get("Mainboard") or "").lower()
        is_entry_mb = any(k in curr_mb_low for k in ("h610", "a520", "a320", "h510"))
        if curr_cpu and "CPU" not in fixed_set and remaining_budget >= 500_000 and repaired_build.get("Mainboard"):
            curr_cpu_comp = get_component_by_name(curr_cpu, category="CPU")
            curr_cpu_score = float(curr_cpu_comp.get("expert_score") or 0.0) if curr_cpu_comp else 0.0
            curr_cpu_mark = int(curr_cpu_comp.get("passmark_cpu_mark") or 0) if curr_cpu_comp else 0

            outdated_cpu_kws = ["1600", "1700", "1800", "2600", "2700", "3600", "3700", "i3-8100", "i5-8400", "i5-9400", "i7-8700", "i7-7700", "i7-6700"]
            all_better_cpus = [
                c for c in get_components_by_category("CPU", max_price=curr_cpu_p + remaining_budget, sort_by="performance", limit=15)
                if (c.get("price_vnd") or 0) > curr_cpu_p
                and ((c.get("price_vnd") or 0) - curr_cpu_p) <= remaining_budget
                and not any(k in (c.get("name") or "").lower() for k in outdated_cpu_kws)
                # Dàn đã có GPU rời: TUYỆT ĐỐI KHÔNG chọn các CPU APU dòng G (5500GT, 5600G, 8500G) bị cắt giảm PCIe lane
                and (not (has_discrete_gpu and any(k in (c.get("name") or "").lower() for k in ["5500gt", "5600g", "8500g", "3200g", "3400g", "5700g"])))
                # Nâng cấp CPU PHẢI mạnh hơn thực sự theo PassMark / Expert Score (tránh CPU cũ định giá ảo)
                and (
                    float(c.get("expert_score") or 0.0) > curr_cpu_score
                    or int(c.get("passmark_cpu_mark") or 0) > max(curr_cpu_mark, 1)
                )
                and check_cpu_mainboard_compatibility(c.get("name", ""), repaired_build["Mainboard"]).get("status") == "COMPATIBLE"
                and (has_discrete_gpu or (c.get("igpu") and str(c.get("igpu")).strip() != "" and str(c.get("igpu")).lower() != "none"))
            ]
            if all_better_cpus:
                all_better_cpus.sort(key=lambda x: (float(x.get("expert_score") or 0), int(x.get("passmark_cpu_mark") or 0), x.get("price_vnd", 0)), reverse=True)
                for cand_c in all_better_cpus:
                    c_name = cand_c.get("ten_san_pham") or cand_c.get("name")
                    is_k = any(k in c_name.lower() for k in ["12600k", "13600k", "14600k", "13700k", "14700k", "12900k", "13900k", "14900k", "5800x", "5900x", "7700x", "7800x3d", "7900x", "7950x"])
                    tdp = cand_c.get("max_tdp") or cand_c.get("base_tdp") or 65
                    # Tuyệt đối không ép CPU dòng K / TDP cao lên bo mạch chủ cỏ H610 / A520 không có tản VRM
                    if is_entry_mb and (is_k or tdp >= 105):
                        continue
                    if (is_k or tdp >= 125) and remaining_budget < 400_000:
                        continue
                    old_cpu = repaired_build.get("CPU")
                    old_cooler = repaired_build.get("Cooler")
                    repaired_build["CPU"] = c_name
                    cooler_changed = False
                    if is_k or tdp >= 125:
                        curr_cooler = repaired_build.get("Cooler", "")
                        c_cool_test = check_cooler_cpu_compatibility(curr_cooler, c_name)
                        if c_cool_test.get("status") != "COMPATIBLE":
                            max_cl_p = None if budget_vnd >= 35_000_000 else 800_000
                            for alt_cl in get_components_by_category("Cooler", max_price=max_cl_p, sort_by="price_asc" if max_cl_p else "performance", limit=15):
                                alt_cl_n = alt_cl.get("ten_san_pham") or alt_cl.get("name")
                                if check_cooler_cpu_compatibility(alt_cl_n, c_name).get("status") == "COMPATIBLE":
                                     repaired_build["Cooler"] = alt_cl_n
                                     cooler_changed = True
                                     break
                    temp_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                    if temp_total > budget_vnd:
                        repaired_build["CPU"] = old_cpu
                        if cooler_changed:
                            repaired_build["Cooler"] = old_cooler
                        continue
                    actual_total = temp_total
                    remaining_budget = budget_vnd - actual_total
                    break

        # 4c. Nâng cấp RAM (từ 16GB lên 32GB kit nếu còn dư tiền)
        curr_ram = repaired_build.get("RAM", "")
        clean_r = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', curr_ram).strip()
        r_comp = get_component_by_name(clean_r, category="RAM")
        r_cap = (r_comp.get("capacity_gb") or 8) * (2 if "2 x " in curr_ram.lower() or "2x" in curr_ram.lower() else 1) if r_comp else 16
        if r_cap < 32 and remaining_budget >= 600_000 and repaired_build.get("Mainboard"):
            c_rams = get_compatible_rams(repaired_build["Mainboard"], max_price=None, sort_by="price_asc", limit=15)
            cands_32 = []
            curr_ram_p = get_component_price(curr_ram, category="RAM")
            for r in c_rams:
                cap = r.get("capacity_gb") or 0
                if is_ram_kit(r) and cap >= 32:
                    p = get_component_price(r, category="RAM")
                    diff = p - curr_ram_p
                    if 0 < diff <= remaining_budget:
                        cands_32.append((r.get("ten_san_pham") or r.get("name"), diff))
                elif not is_ram_kit(r) and cap >= 16:
                    p = get_component_price(f"2 x {r.get('name')}", category="RAM")
                    diff = p - curr_ram_p
                    if 0 < diff <= remaining_budget:
                        cands_32.append((f"2 x {r.get('ten_san_pham') or r.get('name')}", diff))
            if cands_32:
                cands_32.sort(key=lambda x: x[1], reverse=True)
                repaired_build["RAM"] = cands_32[0][0]
                actual_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                remaining_budget = budget_vnd - actual_total

        # 4d. Nâng cấp SSD (từ dung lượng thấp lên 1TB NVMe thực thụ — tuyệt đối không chọn HDD/SATA III)
        curr_ssd = repaired_build.get("Storage", "")
        curr_ssd_p = get_component_price(curr_ssd, category="Storage")
        ssd_comp = get_component_by_name(curr_ssd, category="Storage")
        def _up_ssd_cap(s_obj, fallback_name=""):
            c = s_obj.get("capacity_gb") if s_obj else None
            if c and int(c) > 0:
                return int(c)
            nl = ((s_obj.get("name") if s_obj else "") or fallback_name).lower()
            mt = re.search(r"(\d+)\s*tb\b", nl)
            if mt:
                return int(mt.group(1)) * 1000
            mg = re.search(r"(\d+)\s*g(?:b)?\b", nl)
            return int(mg.group(1)) if mg else 500
        s_cap = _up_ssd_cap(ssd_comp, curr_ssd)
        if s_cap < 1000 and remaining_budget >= 400_000:
            nas_kw_upgrade = ["nas", "sn700", "ironwolf", "enterprise", "portable", "passport", "usb", "hdd", "sata", "2.5\"", "3.5\"", "860 evo", "870 evo"]
            max_ssd_upgrade_price = min(
                curr_ssd_p + remaining_budget,
                max(3_500_000, curr_ssd_p + 1_200_000)
            )
            ssds_1tb = [
                s for s in get_components_by_category("Storage", max_price=max_ssd_upgrade_price, sort_by="price_asc", limit=25)
                if _up_ssd_cap(s) >= 1000
                and (s.get("price_vnd") or 0) > curr_ssd_p
                and ((s.get("price_vnd") or 0) - curr_ssd_p) <= remaining_budget
                and s.get("is_external") is not True
                and not any(nk in (s.get("name") or "").lower() for nk in nas_kw_upgrade)
                and (
                    any(k in (s.get("name") or "").lower() for k in ["nvme", "pcie", "gen3", "gen4", "sn350", "nm800", "m.2"])
                    or "nvme" in (s.get("interface") or "").lower()
                )
            ]
            if ssds_1tb:
                repaired_build["Storage"] = ssds_1tb[0].get("ten_san_pham") or ssds_1tb[0].get("name")
                actual_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                remaining_budget = budget_vnd - actual_total

        # 4e. Nâng cấp Bo mạch chủ (Mainboard): đảm bảo tương thích Case (SUPPORTS_MAINBOARD)
        curr_mb = repaired_build.get("Mainboard", "")
        curr_mb_p = get_component_price(curr_mb, category="Mainboard")
        is_entry_mb = any(k in curr_mb.lower() for k in ["h610", "h510", "h410", "a520", "a320", "a620", "b760m-k", "b660m-k"])
        if is_entry_mb and remaining_budget >= 400_000 and repaired_build.get("CPU"):
            compat_mains = get_compatible_mainboards(repaired_build["CPU"], max_price=curr_mb_p + remaining_budget, sort_by="performance", limit=15)
            better_mains = [
                m for m in compat_mains
                if (m.get("price_vnd") or 0) > curr_mb_p
                and ((m.get("price_vnd") or 0) - curr_mb_p) <= remaining_budget
                and any(k in (m.get("name") or "").lower() for k in ["b760", "b650", "b550", "mortar", "pro rs", "tuf", "aorus"])
                and check_mainboard_ram_compatibility(m.get("name", ""), repaired_build.get("RAM", "")).get("status") == "COMPATIBLE"
                and (not repaired_build.get("Case") or check_mainboard_case_compatibility(m.get("name", ""), repaired_build["Case"]).get("status") == "COMPATIBLE")
            ]
            if better_mains:
                better_mains.sort(key=lambda x: x.get("price_vnd", 0), reverse=True)
                repaired_build["Mainboard"] = better_mains[0].get("ten_san_pham") or better_mains[0].get("name")
                actual_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                remaining_budget = budget_vnd - actual_total

        # 4f. Nâng cấp Nguồn (PSU)
        curr_psu = repaired_build.get("PSU", "")
        curr_psu_p = get_component_price(curr_psu, category="PSU")
        is_basic_psu = not any(k in curr_psu.lower() for k in ["bronze", "gold", "platinum", "80 plus bronze", "80 plus gold"])
        psu_price_ceiling = 3_600_000 if budget_vnd >= 45_000_000 else (2_000_000 if budget_vnd >= 28_000_000 else 1_400_000)
        if remaining_budget >= 150_000 and (is_basic_psu or remaining_budget >= 500_000):
            better_psus = [
                p for p in get_components_by_category("PSU", max_price=min(curr_psu_p + remaining_budget, psu_price_ceiling), sort_by="performance", limit=15)
                if (p.get("price_vnd") or 0) > curr_psu_p
                and ((p.get("price_vnd") or 0) - curr_psu_p) <= remaining_budget
                and any(k in (p.get("name") or "").lower() for k in ["bronze", "gold", "80 plus", "pk", "a650bn", "mwe", "tg750"])
            ]
            if better_psus:
                better_psus.sort(key=lambda x: x.get("price_vnd", 0), reverse=True)
                repaired_build["PSU"] = better_psus[0].get("ten_san_pham") or better_psus[0].get("name")
                actual_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                remaining_budget = budget_vnd - actual_total

        # 4g. Nâng cấp Tản nhiệt (Cooler) nếu ngân sách còn dôi dư và tản hiện tại chưa tối ưu
        curr_cl = repaired_build.get("Cooler", "")
        curr_cl_p = get_component_price(curr_cl, category="Cooler")
        cpu_obj = get_component_by_name(repaired_build.get("CPU", ""), category="CPU")
        cpu_tdp_val = (cpu_obj.get("max_tdp") or cpu_obj.get("base_tdp") or 65) if cpu_obj else 65
        is_high_heat_cpu = cpu_tdp_val >= 95 or any(k in (repaired_build.get("CPU", "") or "").lower() for k in ["k", "x", "13600", "14600", "13700", "14700", "7700", "7800", "7900"])

        # Nâng cấp tản nhiệt tận dụng ngân sách dôi dư (không để tản nhiệt rẻ 319k khi ngân sách còn dồi dào)
        if remaining_budget >= 200_000 and (curr_cl_p < 1_500_000 or is_high_heat_cpu or budget_vnd >= 18_000_000):
            cl_max_p = min(curr_cl_p + remaining_budget, 2_500_000 if budget_vnd >= 28_000_000 else 1_400_000)
            better_coolers = [
                c for c in get_components_by_category("Cooler", max_price=cl_max_p, sort_by="performance", limit=20)
                if (c.get("price_vnd") or 0) > curr_cl_p
                and ((c.get("price_vnd") or 0) - curr_cl_p) <= remaining_budget
                and "ice200" not in (c.get("name") or "").lower()
            ]
            # Ưu tiên tản nhiệt hiệu năng cao (expert_score) và tận dụng tốt ngân sách (giá cao hơn)
            better_coolers.sort(
                key=lambda x: (
                    float(x.get("expert_score") or 0),
                    int(x.get("price_vnd") or 0)
                ),
                reverse=True
            )
            for b_cl in better_coolers:
                cl_name_cand = b_cl.get("ten_san_pham") or b_cl.get("name")
                chk_cpu = check_cooler_cpu_compatibility(cl_name_cand, repaired_build.get("CPU", ""))
                chk_case = check_cooler_case_compatibility(cl_name_cand, repaired_build.get("Case", ""))
                if chk_cpu.get("status") == "COMPATIBLE" and chk_case.get("status") in ("COMPATIBLE", "COMPATIBLE_AIO"):
                    repaired_build["Cooler"] = cl_name_cand
                    actual_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                    remaining_budget = budget_vnd - actual_total
                    break

    # 5. Khóa chốt kiểm toán an toàn tuyệt đối (Final Convergence Guardrail)
    # Triệt tiêu 100% mọi xung đột phần cứng khi lắp ráp hoàn thiện
    rule_res = validate_pc_build_rules(repaired_build)
    if not rule_res.get("is_compatible"):
        final_details = rule_res.get("details", {})

        # a. Sửa Case nếu lỗi SUPPORTS_MAINBOARD hoặc FITS_COOLER_HEIGHT
        mb_chk = final_details.get("mainboard_case_check", {})
        cl_cs_chk = final_details.get("cooler_case_check", {})
        if mb_chk.get("status") == "INCOMPATIBLE_FORM_FACTOR" or cl_cs_chk.get("status") in ("INCOMPATIBLE_COOLER_HEIGHT", "INCOMPATIBLE_RADIATOR"):
            for cs in get_components_by_category("Case", max_price=None, sort_by="price_asc", limit=20):
                cs_n = cs.get("ten_san_pham") or cs.get("name")
                m_compat = check_mainboard_case_compatibility(repaired_build.get("Mainboard", ""), cs_n).get("status") == "COMPATIBLE"
                cl_compat = check_cooler_case_compatibility(repaired_build.get("Cooler", ""), cs_n).get("status") in ("COMPATIBLE", "COMPATIBLE_AIO")
                if m_compat and cl_compat:
                    repaired_build["Case"] = cs_n
                    break

        # b. Nếu vẫn lỗi Bo mạch vs Case: Đổi Bo mạch chủ tương thích với Case và CPU
        if check_mainboard_case_compatibility(repaired_build.get("Mainboard", ""), repaired_build.get("Case", "")).get("status") == "INCOMPATIBLE_FORM_FACTOR":
            for m in get_compatible_mainboards(repaired_build.get("CPU", ""), max_price=None, sort_by="price_asc", limit=15):
                m_n = m.get("ten_san_pham") or m.get("name")
                if check_mainboard_case_compatibility(m_n, repaired_build.get("Case", "")).get("status") == "COMPATIBLE":
                    if check_mainboard_ram_compatibility(m_n, repaired_build.get("RAM", "")).get("status") == "COMPATIBLE":
                        repaired_build["Mainboard"] = m_n
                        break

        # c. Sửa Cooler nếu lỗi CAN_COOL_CPU, SUPPORTS_SOCKET hoặc FITS_COOLER_HEIGHT
        cl_cpu_chk = final_details.get("cooler_cpu_check", {})
        cl_cs_now = check_cooler_case_compatibility(repaired_build.get("Cooler", ""), repaired_build.get("Case", ""))
        if cl_cpu_chk.get("status") in ("INCOMPATIBLE_COOLING_CAPACITY", "INCOMPATIBLE_SOCKET") or cl_cs_now.get("status") in ("INCOMPATIBLE_COOLER_HEIGHT", "INCOMPATIBLE_RADIATOR"):
            max_c_p = None if budget_vnd >= 35_000_000 else 800_000
            for cl in get_components_by_category("Cooler", max_price=max_c_p, sort_by="price_asc" if max_c_p else "performance", limit=25):
                cl_n = cl.get("ten_san_pham") or cl.get("name")
                if check_cooler_cpu_compatibility(cl_n, repaired_build.get("CPU", "")).get("status") == "COMPATIBLE":
                    if check_cooler_case_compatibility(cl_n, repaired_build.get("Case", "")).get("status") in ("COMPATIBLE", "COMPATIBLE_AIO"):
                        repaired_build["Cooler"] = cl_n
                        break

        # d. Sửa PSU nếu lỗi SUFFICIENT_FOR
        psu_chk = final_details.get("psu_gpu_check", {})
        if psu_chk.get("status") in ("INSUFFICIENT_CRITICAL", "INSUFFICIENT_WARNING") or not psu_chk.get("is_sufficient", True):
            for p in get_components_by_category("PSU", max_price=None, sort_by="price_asc", limit=20):
                p_n = p.get("ten_san_pham") or p.get("name")
                if check_psu_gpu_compatibility(p_n, repaired_build.get("GPU", "")).get("is_sufficient", True):
                    repaired_build["PSU"] = p_n
                    break

        # e. Sửa RAM nếu lỗi chuẩn DDR
        ram_chk = final_details.get("ram_check", {})
        if ram_chk and not ram_chk.get("is_match"):
            comp_rams = get_compatible_rams(repaired_build.get("Mainboard", ""), max_price=None, sort_by="value", limit=10)
            if comp_rams:
                c_ram = comp_rams[0]
                r_n = c_ram.get("ten_san_pham") or c_ram.get("name")
                repaired_build["RAM"] = r_n if is_ram_kit(c_ram) else f"2 x {r_n}"

    # 6. Final Budget Guardrail: Đảm bảo sau tất cả các bước sửa/nâng cấp, tổng tiền không bao giờ vượt ngân sách quy định
    final_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
    if final_total > budget_vnd:
        # Ưu tiên hạ giá Case, Cooler, Storage để ép tổng chi phí về dưới ngân sách
        for cat in ["Case", "Cooler", "Storage"]:
            curr_item = repaired_build.get(cat)
            if not curr_item:
                continue
            curr_p = get_component_price(curr_item, category=cat)
            over = final_total - budget_vnd
            alts = get_components_by_category(cat, max_price=max(100_000, curr_p - over), sort_by="price_asc", limit=15)
            for a in alts:
                a_n = a.get("ten_san_pham") or a.get("name")
                if cat == "Cooler" and check_cooler_cpu_compatibility(a_n, repaired_build.get("CPU", "")).get("status") != "COMPATIBLE":
                    continue
                if cat == "Case" and check_mainboard_case_compatibility(repaired_build.get("Mainboard", ""), a_n).get("status") != "COMPATIBLE":
                    continue
                if cat == "Storage" and (a.get("is_external") is True or any(k in (a.get("name") or "").lower() for k in ["hdd", "ironwolf", "red plus", "wd red", "di động"])):
                    continue
                repaired_build[cat] = a_n
                final_total = sum(get_component_price(repaired_build.get(c), category=c) for c in ["CPU", "Mainboard", "RAM", "GPU", "Storage", "PSU", "Case", "Cooler"])
                if final_total <= budget_vnd:
                    break
            if final_total <= budget_vnd:
                break

    return repaired_build


class RenderedTable(str):
    """Lớp chuỗi đa hình cho bảng Markdown, hỗ trợ cả unpack (table, total) và dùng trực tiếp như str."""
    def __new__(cls, content: str, actual_total: int):
        obj = str.__new__(cls, content)
        obj.actual_total = actual_total
        return obj

    def __iter__(self):
        yield str(self)
        yield self.actual_total

    def __getitem__(self, item):
        if item == 0:
            return str(self)
        elif item == 1:
            return self.actual_total
        return super().__getitem__(item)


def render_deterministic_markdown_table(
    build: Dict[str, Any],
    budget_vnd: int,
    owned_categories: Optional[Any] = None
) -> RenderedTable:
    """
    Hàm sinh bảng Markdown bằng Python thuần (Deterministic Markdown Generator):
    - Đọc trực tiếp dữ liệu từ dictionary 8 linh kiện đã qua validate_and_repair_build.
    - Lấy chính xác chuỗi ten_san_pham và giá thực tế.
    - Dòng TỔNG CỘNG luôn bằng tổng số học thực tế của 8 dòng phía trên (khấu trừ 0đ với linh kiện có sẵn).
    - Trả về tuple (markdown_table_string, actual_total).
    """
    order = [
        ("CPU", "🔲", "Vi xử lý (CPU)"),
        ("Mainboard", "🔌", "Bo mạch chủ (Mainboard)"),
        ("RAM", "💾", "Bộ nhớ trong (RAM)"),
        ("GPU", "🎮", "Card màn hình (GPU)"),
        ("Storage", "💽", "Ổ cứng (SSD)"),
        ("PSU", "⚡", "Nguồn máy tính (PSU)"),
        ("Case", "🖥️", "Vỏ thùng máy (Case)"),
        ("Cooler", "❄️", "Tản nhiệt (Cooler)"),
    ]

    lines = [
        "| STT | Linh kiện | Tên sản phẩm chính xác | Đơn giá (VND) | Tình trạng |",
        "| :---: | :--- | :--- | :---: | :---: |",
    ]

    normalized_keys = {
        "cpu": "CPU", "processor": "CPU", "vi xử lý": "CPU",
        "mainboard": "Mainboard", "main": "Mainboard", "bo mạch chủ": "Mainboard", "motherboard": "Mainboard",
        "ram": "RAM", "bộ nhớ": "RAM", "memory": "RAM",
        "gpu": "GPU", "vga": "GPU", "card": "GPU", "card màn hình": "GPU", "card đồ họa": "GPU",
        "storage": "Storage", "ssd": "Storage", "hdd": "Storage", "ổ cứng": "Storage",
        "psu": "PSU", "nguồn": "PSU", "power": "PSU",
        "case": "Case", "vỏ máy": "Case", "vỏ case": "Case", "thùng máy": "Case",
        "cooler": "Cooler", "tản nhiệt": "Cooler", "tản": "Cooler",
    }
    norm_build = {}
    for k, v in build.items():
        std_key = normalized_keys.get(str(k).lower().strip(), str(k).strip())
        norm_build[std_key] = v

    owned_set = set(owned_categories or [])
    actual_total = 0
    stt = 1

    for cat, icon, label in order:
        raw_val = norm_build.get(cat)
        clean_name = "N/A"
        price = 0
        if raw_val:
            if isinstance(raw_val, dict):
                clean_name = raw_val.get("ten_san_pham") or raw_val.get("name") or raw_val.get("model") or "N/A"
            else:
                clean_name = str(raw_val).strip()

        # Linh kiện khách hàng đã có sẵn -> Ghi nhận 0 VND và gắn nhãn rõ ràng
        if cat in owned_set:
            lines.append(f"| {stt} | **{cat}** | {clean_name} *(Đã có sẵn)* | 0 VND | Có sẵn |")
            stt += 1
            continue

        # Xử lý hiển thị chuẩn hóa cho GPU tích hợp (iGPU) hoặc không có GPU rời
        if cat == "GPU" and (
            not raw_val
            or clean_name.lower() in ("n/a", "none", "", "igpu", "đồ họa tích hợp", "đồ họa tích hợp (igpu)", "onboard", "không có")
            or "tích hợp" in clean_name.lower()
        ):
            disp_name = "Đồ họa tích hợp (iGPU)"
            price = 0
            lines.append(f"| {stt} | **{cat}** | {disp_name} | 0 VND | Tích hợp CPU |")
            stt += 1
            continue

        # Tra cứu component object một lần duy nhất, tái sử dụng cho cả giá lẫn tên hiển thị
        is_dual = clean_name.lower().startswith(("2 x ", "2x ", "2*", "2 * "))
        unprefixed = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', clean_name).strip()
        comp_obj = get_component_by_name(unprefixed, category=cat)
        official_name = (comp_obj.get("ten_san_pham") or comp_obj.get("name") or unprefixed) if comp_obj else unprefixed

        if clean_name and clean_name != "N/A":
            # Dùng get_component_price với đầy đủ category để tính chuẩn cả multiplier x2 khi RAM chạy Dual-Channel
            price = get_component_price(clean_name, category=cat)
            if price <= 0 and comp_obj:
                raw_p = _extract_price_from_dict(comp_obj) or 0
                multiplier = 2 if (cat == "RAM" and is_dual and not is_ram_kit(comp_obj or official_name)) else 1
                price = raw_p * multiplier

        # Xử lý tên hiển thị chuẩn hóa
        disp_name = clean_name
        if cat == "RAM":
            if is_ram_kit(comp_obj or official_name):
                disp_name = official_name
            elif is_dual:
                disp_name = f"2 x {official_name}"
            else:
                disp_name = official_name
        elif cat in ("CPU", "Mainboard", "GPU", "PSU", "Case", "Cooler", "Storage"):
            disp_name = official_name

        actual_total += price
        lines.append(f"| {stt} | **{cat}** | {disp_name} | {price:,} VND | Chính hãng |")
        stt += 1

    status_note = "Đạt ngân sách" if actual_total <= budget_vnd else f"Vượt {actual_total - budget_vnd:,} VND"
    if owned_set:
        remaining_count = max(0, 8 - len(owned_set))
        lines.append(f"| - | **TỔNG CỘNG CẦN MUA THÊM** | **{remaining_count} linh kiện còn thiếu** | **{actual_total:,} VND** | {status_note} |")
    else:
        lines.append(f"| - | **TỔNG CỘNG** | **8 linh kiện** | **{actual_total:,} VND** | {status_note} |")

    return RenderedTable("\n".join(lines), actual_total)


def calculate_total_price(components: Dict[str, Any], owned_categories: Optional[Any] = None) -> int:
    """Tính tổng chi phí chính xác của bộ cấu hình (tổng từng dòng đơn giá thực tế, khấu trừ 0đ cho linh kiện có sẵn)."""
    owned_set = set(owned_categories or [])
    total = 0
    for cat, name in components.items():
        if name and cat not in owned_set:
            total += get_component_price(name, category=cat)
    return total


_calculate_total_price = calculate_total_price


def _reconcile_markdown_prices(text: str, budget_vnd: Optional[int] = None) -> str:
    """
    Rà soát và đồng bộ hóa tính toán số học & dữ liệu thực tế trong bảng Markdown của báo cáo:
    1. Neo vào CSDL Neo4j (Grounding): Đối chiếu mã linh kiện thực tế, thay thế giá ảo giác (hallucination).
    2. Kiểm soát xung đột vật lý RAM (DDR4 vs DDR5): Tự động sửa thanh RAM khớp với chuẩn khe cắm bo mạch chủ.
    3. Tự động nhân đôi (x2) đơn giá RAM khi cấu hình kênh đôi (Dual-Channel 2 thanh) và không phải kit đóng gói sẵn.
    4. Khóa khớp số học 100% dòng TỔNG CỘNG bằng tổng thực tế (actual_total) của các dòng linh kiện bên trên.
    5. Đảm bảo cấu trúc Markdown chuẩn cho thư viện marked.js hiển thị không bị vỡ.
    """
    # Nếu bảng đã được xuất từ render_deterministic_markdown_table -> BẢO TOÀN NGUYÊN VẸN 100%
    if "**TỔNG CỘNG" in text or "TỔNG CỘNG CẦN MUA THÊM" in text:
        return text

    lines = text.split("\n")
    new_lines = []
    current_table_items: List[int] = []

    comp_keywords = [
        "cpu", "gpu", "vga", "card", "đồ họa", "vi xử lý", "processor",
        "mainboard", "main", "bo mạch", "motherboard",
        "ram", "bộ nhớ", "memory",
        "storage", "ssd", "hdd", "ổ cứng", "nvme",
        "psu", "nguồn", "power",
        "case", "vỏ", "thùng",
        "cooler", "tản", "heatsink", "fan"
    ]

    # Pre-scan: Phát hiện chuẩn RAM của Mainboard trong từng khối bảng
    table_main_name = ""
    for line in lines:
        if "|" in line:
            l_low = line.lower()
            if any(k in l_low for k in ["mainboard", "bo mạch chủ", "main"]):
                cols = [c.strip() for c in line.split("|")[1:-1]]
                if len(cols) >= 2:
                    table_main_name = cols[2] if (cols[0].isdigit() and len(cols) >= 3) else cols[1]

    is_ddr4_mb = False
    if table_main_name:
        is_ddr4_mb = any(k in table_main_name.lower() for k in ["ddr4", "d4"])

    last_real_sum = 0
    seen_singletons_in_table = set()

    for line in lines:
        if "|" in line:
            lower = line.lower()
            # Dòng phân cách hoặc tiêu đề cột
            if "---" in line or ("linh kiện" in lower and any(p in lower for p in ["giá", "đơn giá", "price"])):
                new_lines.append(line)
                continue

            # Dòng TỔNG CỘNG
            if any(k in lower for k in ["tổng cộng", "tong cong", "tổng", "total"]):
                cols = [c.strip() for c in line.split("|")[1:-1]]
                if not current_table_items:
                    # Fallback: Quét chính xác các dòng linh kiện bên trên bằng Regex r'(\d{1,3}(?:[.,]\d{3})+)'
                    for prev_l in reversed(new_lines):
                        if "---" in prev_l or ("linh kiện" in prev_l.lower() and any(p in prev_l.lower() for p in ["giá", "đơn giá"])):
                            break
                        if "|" in prev_l and not any(k in prev_l.lower() for k in ["tổng", "total"]):
                            p_m = re.findall(r"(\d{1,3}(?:[.,]\d{3})+)", prev_l)
                            if p_m:
                                clean_p = int(re.sub(r"[^\d]", "", p_m[-1]))
                                if clean_p > 0:
                                    current_table_items.append(clean_p)
                if current_table_items and sum(current_table_items) > 0:
                    actual_total = sum(current_table_items)
                    real_sum = actual_total
                    if budget_vnd and actual_total > budget_vnd:
                        print(f"[RECONCILE WARNING] actual_total ({actual_total:,} VND) > budget_vnd ({budget_vnd:,} VND)!")
                    # Cập nhật ngay dòng header chi phí ước tính tương ứng phía trước bảng này
                    for b_idx in range(len(new_lines) - 1, -1, -1):
                        b_line = new_lines[b_idx]
                        if "tổng chi phí ước tính" in b_line.lower():
                            m_hdr = re.search(r'(\*\*?Tổng chi phí ước tính:\*\*?)\s*\*\*?([\d.,]+(?:\s*VND)?)\*\*?(.*?)$', b_line)
                            if m_hdr:
                                pfx = m_hdr.group(1)
                                sub_text = m_hdr.group(3)
                                ceiling_m = re.search(r'trần ngân sách\s*([\d.,]+)', sub_text)
                                new_note = sub_text
                                if ceiling_m:
                                    ceiling_val = int(re.sub(r'[^\d]', '', ceiling_m.group(1)))
                                    sav = ceiling_val - real_sum
                                    if sav > 1_000_000:
                                        new_note = f" *(Tiết kiệm **{sav:,} VND** so với trần ngân sách {ceiling_val:,} VND)*"
                                    elif sav >= 0:
                                        new_note = f" *(Trong phạm vi trần ngân sách {ceiling_val:,} VND)*"
                                    else:
                                        new_note = f" *(Cần cân nhắc: vượt ngân sách {-sav:,} VND)*"
                                new_lines[b_idx] = f"{pfx} **{real_sum:,} VND**{new_note}"
                            break

                    has_stt_in_table = any(l.strip().startswith(("| 1 |", "| 1. |", "|1|")) for l in new_lines) or (len(cols) >= 5)
                    if has_stt_in_table:
                        new_lines.append(
                            f"| 💰 | **TỔNG CỘNG** | **8 linh kiện hoàn chỉnh (8 bộ phận)** | **{real_sum:,} VND** | ✅ Đạt chuẩn kỹ thuật |"
                        )
                    elif len(cols) >= 4:
                        new_lines.append(
                            f"| **TỔNG CỘNG** | **Toàn bộ cấu hình hoàn chỉnh (8 bộ phận)** | **{real_sum:,} VND** | **Đạt chuẩn kỹ thuật & tối ưu ngân sách** |"
                        )
                    elif len(cols) == 3:
                        new_lines.append(f"| **TỔNG CỘNG** | **Toàn bộ cấu hình hoàn chỉnh (8 bộ phận)** | **{real_sum:,} VND** |")
                    elif len(cols) == 2:
                        new_lines.append(f"| **TỔNG CỘNG** | **{real_sum:,} VND** |")
                    else:
                        price_col_idx = 2
                        for idx, c in enumerate(cols):
                            if any(u in c.lower() for u in ["vnd", "đ"]) or re.search(r"\d{1,3}(?:[.,]\d{3})+|\d{6,9}", c):
                                price_col_idx = idx
                                break
                        cols[0] = "**TỔNG CỘNG**"
                        if len(cols) > 1 and cols[1] != "":
                            cols[1] = "**Toàn bộ cấu hình hoàn chỉnh**"
                        cols[price_col_idx] = f"**{real_sum:,} VND**"
                        new_lines.append("| " + " | ".join(cols) + " |")
                    current_table_items = []
                    seen_singletons_in_table.clear()
                else:
                    new_lines.append(line)
                continue

            # Dòng linh kiện trong bảng
            cols = [c.strip() for c in line.split("|")[1:-1]]
            has_price_match = re.search(r"(\d{1,3}(?:[.,]\d{3})+|\d{6,9}|\b0\b)\s*(?:vnd|đ)?", line, re.IGNORECASE)
            is_comp_row = any(k in lower for k in comp_keywords) or (len(cols) >= 3 and has_price_match)

            if is_comp_row and len(cols) >= 3:
                has_stt = False
                stt_col = ""
                # Kiểm tra nếu cột 0 là STT (số thứ tự 1, 2, 3...)
                if cols[0].isdigit() or re.match(r'^\d+\.?$', cols[0]):
                    has_stt = True
                    stt_col = cols[0]
                    cat_col = cols[1] if len(cols) >= 2 else ""
                    name_col = cols[2] if len(cols) >= 3 else ""
                    price_col = cols[3] if len(cols) >= 4 else ""
                    reason_col = cols[4] if len(cols) >= 5 else ""
                else:
                    cat_col = cols[0]
                    name_col = cols[1]
                    price_col = cols[2]
                    reason_col = cols[3] if len(cols) >= 4 else ""

                cat_low = cat_col.lower()
                name_low = name_col.lower()
                is_ram_row = any(k in cat_low for k in ["ram", "bộ nhớ", "memory"]) or any(k in name_low for k in ["ram", "ddr4", "ddr5"])
                is_ssd_row = any(k in cat_low for k in ["ssd", "storage", "ổ cứng", "hdd", "nvme"])

                # Xử lý RAM: Nếu Mainboard DDR4 mà dòng RAM bị nhầm sang DDR5, tự động tìm RAM DDR4 tương thích từ CSDL
                if is_ram_row and is_ddr4_mb and ("ddr5" in name_low) and table_main_name:
                    c_rams = get_compatible_rams(table_main_name, max_price=None, sort_by="value", limit=3)
                    if c_rams:
                        r_match = c_rams[0]
                        name_col = f"2 x {r_match['name']}" if not is_ram_kit(r_match) else r_match['name']
                        name_low = name_col.lower()
                        if reason_col:
                            reason_col = "Chuẩn DDR4 khớp 100% khe cắm Mainboard, Dual-Channel tối ưu băng thông"

                # Nhận diện chính xác loại linh kiện
                is_mb_row = any(k in cat_low for k in ["mainboard", "bo mạch", "main", "motherboard"])
                is_cpu_row = any(k in cat_low for k in ["cpu", "vi xử lý", "processor"])
                is_gpu_row = any(k in cat_low for k in ["gpu", "vga", "card", "đồ họa"])
                is_psu_row = any(k in cat_low for k in ["psu", "nguồn", "power"])
                is_case_row = any(k in cat_low for k in ["case", "vỏ", "thùng"])
                is_cooler_row = any(k in cat_low for k in ["cooler", "tản", "heatsink", "fan"])
                is_singleton = is_mb_row or is_cpu_row or is_gpu_row or is_psu_row or is_case_row or is_cooler_row

                target_cat = None
                if is_cpu_row:
                    target_cat = "CPU"
                elif is_gpu_row:
                    target_cat = "GPU"
                elif is_mb_row:
                    target_cat = "Mainboard"
                elif is_ram_row:
                    target_cat = "RAM"
                elif is_ssd_row:
                    target_cat = "Storage"
                elif is_psu_row:
                    target_cat = "PSU"
                elif is_cooler_row:
                    target_cat = "Cooler"
                elif is_case_row:
                    target_cat = "Case"

                # Chống lỗi nhân bản linh kiện độc nhất trong 1 bảng (Mainboard, CPU)
                if target_cat in ("Mainboard", "CPU"):
                    if target_cat in seen_singletons_in_table:
                        # Bỏ qua dòng bị trùng lặp
                        continue
                    seen_singletons_in_table.add(target_cat)

                # Chống nhầm lẫn SSD chuyên dụng NAS/Server sang PC cá nhân
                if is_ssd_row and any(k in name_low for k in ["wd red", "sn700", "ironwolf"]):
                    name_col = "SSD Kingston NV2 1TB PCIe 4.0 x4 NVMe M.2"
                    name_low = name_col.lower()
                    if reason_col:
                        reason_col = "SSD NVMe M.2 phổ thông tốc độ cao tối ưu chi phí cho máy tính cá nhân"

                # Chuẩn hóa tên bỏ tiền tố số lượng trước khi tra cứu CSDL
                clean_target = re.sub(r'^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))', '', name_col).strip()
                matched_comp = get_component_by_name(clean_target, category=target_cat)
                name_clean = (matched_comp.get("name") or matched_comp.get("ten_san_pham") or clean_target) if matched_comp else clean_target

                multiplier = 1

                # 1. CARDINALITY RULES (Linh kiện độc nhất):
                # Mainboard, CPU, GPU, PSU, Case, Cooler TUYỆT ĐỐI chỉ = 1 (TUYỆT ĐỐI KHÔNG x2)
                if is_singleton:
                    name_col = name_clean
                    multiplier = 1

                # 2. QUY TẮC NHẬN DIỆN VÀ CHỈ ĐỊNH RAM (DUAL-CHANNEL & PACKAGING AUDIT):
                elif is_ram_row:
                    comp_is_kit = is_ram_kit(name_col) or is_ram_kit(clean_target) or (matched_comp and is_ram_kit(matched_comp))
                    has_dual_prefix = name_low.startswith(("2 x ", "2x ", "2*", "2 * "))
                    if comp_is_kit:
                        # Nhóm KIT ĐÔI SẴN: Tên/model đã là 2 thanh và giá đã là cả kit.
                        # TUYỆT ĐỐI KHÔNG thêm tiền tố "2 x " và multiplier = 1 (tránh lỗi nhân 4 thanh).
                        name_col = name_clean
                        multiplier = 1
                    else:
                        # Nhóm BÁN LẺ (SINGLE STICK):
                        # Chỉ áp dụng multiplier = 2 khi tên sản phẩm trong bảng có tiền tố cắm 2 thanh ("2 x ")
                        if has_dual_prefix:
                            name_col = f"2 x {name_clean}"
                            multiplier = 2
                        else:
                            # Thanh đơn lẻ bình thường: Giữ nguyên 1 thanh, multiplier = 1
                            name_col = name_clean
                            multiplier = 1

                # 3. STORAGE & OTHER SINGLETONS:
                else:
                    name_col = name_clean
                    multiplier = 1

                # Grounding linh kiện từ CSDL Neo4j qua get_component_price
                line_price = get_component_price(name_col, category=target_cat)
                if line_price <= 0 and matched_comp:
                    base_price = _extract_price_from_dict(matched_comp)
                    if base_price:
                        line_price = base_price * multiplier

                if line_price <= 0:
                    # Fallback 1: trích xuất giá từ price_col
                    matches = re.findall(r"(\d{1,3}(?:[.,]\d{3})+|\d{6,9}|\b0\b)\s*(?:vnd|đ)?", price_col, re.IGNORECASE)
                    if matches:
                        raw_p = re.sub(r"[^\d]", "", matches[-1])
                        if raw_p.isdigit() and int(raw_p) > 0:
                            line_price = int(raw_p)

                if line_price is None:
                    # Fallback 2: trích xuất giá từ toàn bộ dòng nếu price_col không bắt được
                    line_matches = re.findall(r"(\d{1,3}(?:[.,]\d{3})+|\d{6,9})\s*(?:vnd|đ)?", line, re.IGNORECASE)
                    if line_matches:
                        raw_lp = re.sub(r"[^\d]", "", line_matches[-1])
                        if raw_lp.isdigit() and int(raw_lp) > 0:
                            line_price = int(raw_lp)

                if line_price is not None:
                    current_table_items.append(line_price)
                    new_price_str = f"{line_price:,} VND"
                    if has_stt:
                        cols[0] = stt_col
                        cols[1] = cat_col
                        cols[2] = name_col
                        if len(cols) >= 4:
                            cols[3] = new_price_str
                        else:
                            cols.append(new_price_str)
                        if reason_col and len(cols) >= 5:
                            cols[4] = reason_col
                        new_lines.append("| " + " | ".join(cols) + " |")
                    elif len(cols) == 3:
                        new_lines.append(f"| {cat_col} | {name_col} | {new_price_str} |")
                    elif len(cols) == 4:
                        new_lines.append(f"| {cat_col} | {name_col} | {new_price_str} | {reason_col} |")
                    else:
                        cols[0] = cat_col
                        cols[1] = name_col
                        cols[2] = new_price_str
                        new_lines.append("| " + " | ".join(cols) + " |")
                    continue

            new_lines.append(line)
        else:
            current_table_items = []
            seen_singletons_in_table.clear()
            new_lines.append(line)

    return "\n".join(new_lines)


def calculate_holistic_score(
    build: Dict[str, Any],
    workload_profile: Dict[str, Any],
    budget_vnd: int
) -> float:
    """
    Kích hoạt Hàm mục tiêu toàn diện (Holistic Score Engine):
    TotalScore = (S_Workload * 0.45) + (S_Balance * w_bal * 1.5) + (S_Value * w_val * 1.5) + (S_Reliability * 0.10)

    Trong đó:
    - S_Workload (0 - 10): Đánh giá mức độ CPU, GPU, RAM đáp ứng độ phân giải và tác vụ mục tiêu.
    - S_Balance (0 - 10): Phạt điểm nếu CPU quá mạnh kéo GPU quá yếu hoặc ngược lại:
      S_Balance = max(4.0, 10.0 - max(0.0, (|P_GPU - P_CPU| - 1.2) * 0.8))
    - S_Value (0 - 10) - CƠ CHẾ TRIỆT TIÊU BẪY TIẾT KIỆM GIẢ TẠO:
      * Nếu S_Workload < 8.0: S_Value = max(2.0, S_Workload * 0.6)
      * Nếu S_Workload >= 8.3: S_Value = min(10.0, 8.5 + (tiền dư / budget_vnd) * 3.0)
    - S_Reliability (0 - 10):
      * Trừ 2.5 điểm nếu CPU tải nặng/TDP >= 125W cắm trên Mainboard không có heatsink VRM.
      * Trừ 3.0 điểm nếu chọn Nguồn non-80 Plus giá rẻ hoặc PSU Headroom < 20%.
    """
    cand = build
    wp = workload_profile
    budget_ceiling = budget_vnd

    comp = cand.get("components") if isinstance(cand, dict) and "components" in cand else cand
    if not isinstance(comp, dict):
        comp = {}
    rule = cand.get("rule_check", {}) if isinstance(cand, dict) else {}
    total_price = cand.get("total_price") if isinstance(cand, dict) and "total_price" in cand else _calculate_total_price(comp)
    workload_type = wp.get("workload_type", "gaming_1080p")
    constraints = wp.get("constraints", {})
    if not isinstance(constraints, dict):
        constraints = vars(constraints) if hasattr(constraints, "__dict__") else {}
    require_gpu = constraints.get("require_dedicated_gpu", True)

    # 1. S_Workload (0 - 10)
    cpu_comp = get_component_by_name(comp.get("CPU"), category="CPU") if comp.get("CPU") else {}
    gpu_comp = get_component_by_name(comp.get("GPU"), category="GPU") if comp.get("GPU") else {}
    ram_comp = get_component_by_name(comp.get("RAM"), category="RAM") if comp.get("RAM") else {}
    ssd_comp = get_component_by_name(comp.get("Storage"), category="Storage") if comp.get("Storage") else {}

    cpu_score = calculate_cpu_performance_index(cpu_comp) if cpu_comp else 6.0
    if gpu_comp:
        gpu_capability = calculate_gpu_workload_capability(gpu_comp, workload_type)
    else:
        gpu_capability = 9.0 if not require_gpu else 3.0

    actual_ram_gb = (ram_comp.get("capacity_gb") or 16) if ram_comp else 16
    ram_raw_str = str(comp.get("RAM") or "")
    if ram_raw_str.strip().lower().startswith(("2 x ", "2x ", "2*")):
        actual_ram_gb *= 2
    req_ram_gb = constraints.get("ram_min_gb", 16)
    if actual_ram_gb >= req_ram_gb:
        ram_score = min(10.0, 7.5 + max(0.0, (actual_ram_gb - req_ram_gb) / 16.0 * 2.5))
    else:
        ram_score = max(3.0, 7.0 - (req_ram_gb - actual_ram_gb) / 8.0 * 3.5)

    ssd_score = 8.5 if ssd_comp else 7.0

    scoring_w = wp.get("scoring", {})
    if not isinstance(scoring_w, dict):
        scoring_w = vars(scoring_w) if hasattr(scoring_w, "__dict__") else {}
    w_gpu = scoring_w.get("gpu_performance", 0.35)
    w_cpu = scoring_w.get("cpu_performance", 0.25)
    w_ram = scoring_w.get("ram_capacity", 0.15)
    w_ssd = scoring_w.get("storage_speed", 0.05)
    w_bal = scoring_w.get("system_balance", 0.10)
    w_val = scoring_w.get("value_for_money", 0.10)

    core_w_sum = w_gpu + w_cpu + w_ram + w_ssd
    if core_w_sum > 0:
        s_workload = (gpu_capability * w_gpu + cpu_score * w_cpu + ram_score * w_ram + ssd_score * w_ssd) / core_w_sum
    else:
        s_workload = (gpu_capability * 0.50 + cpu_score * 0.35 + ram_score * 0.15)
    s_workload = max(1.0, min(10.0, s_workload))

    # 2. S_Balance (0 - 10)
    p_gpu = gpu_capability
    p_cpu = cpu_score
    if workload_type.startswith("gaming") or workload_type == "ai_ml":
        # Tác vụ Gaming & AI: GPU mạnh hơn CPU là ưu điểm vàng (GPU-bound), KHÔNG ĐƯỢC PHẠT!
        # Chỉ phạt nếu CPU quá mạnh mà GPU quá yếu gây nghẽn đồ họa (p_cpu - p_gpu > 1.2)
        balance_penalty = max(0.0, (p_cpu - p_gpu - 1.2) * 1.0) if p_cpu > p_gpu else 0.0
    elif workload_type == "emulator_multitab":
        # Tác vụ Giả lập: CPU nhiều nhân và RAM nhiều là chính. Chỉ phạt nếu GPU quá đắt mà CPU quá yếu
        balance_penalty = max(0.0, (p_gpu - p_cpu - 1.2) * 1.0) if p_gpu > p_cpu else 0.0
    else:
        balance_penalty = max(0.0, (abs(p_gpu - p_cpu) - 1.2) * 0.8)
    s_balance = max(4.0, 10.0 - balance_penalty)

    # 3. S_Value (0 - 10) - Triệt tiêu bẫy tiết kiệm giả tạo & tối ưu hóa ngân sách
    surplus = max(0, budget_ceiling - total_price) if budget_ceiling > 0 else 0
    utilization_rate = (total_price / float(budget_ceiling)) if budget_ceiling > 0 else 1.0
    surplus_ratio = (surplus / float(budget_ceiling)) if budget_ceiling > 0 else 0.0

    if budget_ceiling > 0 and total_price > budget_ceiling:
        s_value = 1.0  # Vượt trần ngân sách
    elif s_workload < 8.0:
        # Chưa đạt chuẩn tải: phạt tỷ lệ thuận với phần ngân sách bị bỏ trống
        s_value = max(1.0, s_workload * 0.6 * min(1.0, utilization_rate + 0.15))
    else:
        # Đạt chuẩn tải (s_workload >= 8.0):
        # Nếu ngân sách >= 18 triệu mà để dư > 15%, giảm điểm tuyến tính theo tỷ lệ bỏ phí ngân sách
        # (không kẹp sàn ảo 4.0 để cấu hình bỏ trống 50-65% ngân sách không thể thắng cấu hình cân xứng).
        if budget_ceiling >= 18_000_000 and surplus_ratio > 0.15:
            s_value = max(1.0, 9.0 - (surplus_ratio - 0.15) * 14.0)
        else:
            # Tận dụng tốt ngân sách (từ 88% - 100%): điểm cao tối đa
            if 0.88 <= utilization_rate <= 1.0:
                s_value = 9.5 + min(0.5, (utilization_rate - 0.88) / 0.12 * 0.5)
            elif utilization_rate < 0.88:
                s_value = max(5.0, 7.5 + utilization_rate * 2.0)
            else:
                s_value = 9.0

    # 4. S_Reliability (0 - 10)
    base_rel = 9.5 if rule.get("is_compatible", True) else 3.0
    reliability_score = base_rel

    # a. VRM & Thermal audit: CPU tải nặng / TDP >= 125W cắm trên Mainboard không có heatsink VRM
    c_name_low = str(comp.get("CPU") or "").lower()
    cpu_tdp = (cpu_comp.get("base_tdp") or cpu_comp.get("tdp_w") or 65) if cpu_comp else 65
    is_k_series = any(k in c_name_low for k in ["13600k", "14600k", "13700k", "14700k", "13900k", "14900k", "12600k", "12700k", "12900k"])
    is_heavy_cpu = is_k_series or (cpu_tdp >= 125) or any(k in c_name_low for k in [
        "13500", "13600", "14500", "14600", "13700", "14700", "13900", "14900",
        "7700", "7800", "7900", "7950", "5700x", "5800x", "5900x"
    ])
    m_name_low = str(comp.get("Mainboard") or "").lower()
    is_entry_main = any(h in m_name_low for h in ["h610", "h510", "h410", "a520", "a320", "a620", "b760m-k", "b760m-e", "b660m-k", "b660m-e", "prime b760m-k", "b650m-k", "h-hdv"])
    if is_heavy_cpu and is_entry_main:
        reliability_score -= 2.5

    # a2. Cooler Thermal Dissipation (CAN_COOL_CPU audit)
    if comp.get("Cooler") and comp.get("CPU"):
        c_cool = check_cooler_cpu_compatibility(str(comp.get("Cooler")), str(comp.get("CPU")))
        if c_cool.get("status") == "INCOMPATIBLE_COOLING_CAPACITY":
            reliability_score -= 2.5

    # b. PSU quality & headroom audit: Nguồn non-80 Plus hoặc Headroom < 20%
    psu_comp = get_component_by_name(comp.get("PSU"), category="PSU") if comp.get("PSU") else {}
    psu_w = (psu_comp.get("wattage_w") or psu_comp.get("wattage") or psu_comp.get("power_w") or 0) if psu_comp else 0
    if psu_w == 0 and comp.get("PSU"):
        w_match = re.search(r'(\d{3,4})\s*w\b', str(comp.get("PSU")), re.IGNORECASE)
        if w_match:
            psu_w = int(w_match.group(1))
    rec_psu_w = (gpu_comp.get("recommended_psu_w") or 0) if gpu_comp else 0
    gpu_power = (gpu_comp.get("power_consumption_w") or gpu_comp.get("tdp_w") or 0) if gpu_comp else 0
    if gpu_comp and gpu_power > 0:
        he_so = 1.40 if gpu_power >= 300 else (1.35 if gpu_power >= 200 else 1.25)
        min_safe_psu = max(rec_psu_w, int((cpu_tdp + gpu_power + 100) * he_so))
    else:
        min_safe_psu = max(350, int((cpu_tdp + 50) * 1.20))

    p_text = f"{comp.get('PSU') or ''} {psu_comp.get('name', '') if psu_comp else ''} {psu_comp.get('certification', '') if psu_comp else ''}".lower()
    has_80_plus = any(k in p_text for k in ["80 plus", "80plus", "bronze", "gold", "platinum", "silver"])
    has_headroom_20 = (psu_w >= min_safe_psu) if psu_w > 0 and min_safe_psu > 0 else True
    if (not has_80_plus and budget_ceiling >= 20_000_000) or not has_headroom_20:
        reliability_score -= 3.0

    # b2. PSU vs GPU sufficiency (SUFFICIENT_FOR audit)
    if comp.get("PSU") and comp.get("GPU"):
        c_psu_gpu = check_psu_gpu_compatibility(str(comp.get("PSU")), str(comp.get("GPU")))
        if c_psu_gpu.get("status") == "INSUFFICIENT_CRITICAL":
            reliability_score -= 3.0

    # c. Cardinality violation penalty
    cardinality_penalty = 0.0
    for s_cat in ("Mainboard", "CPU", "GPU", "PSU", "Case", "Cooler"):
        s_val = str(comp.get(s_cat) or "").strip().lower()
        if s_val.startswith(("2 x ", "2x ", "2*", "2 * ")) or re.match(r'^\(?\s*2\s*[xX*]', s_val):
            cardinality_penalty += 10.0

    s_reliability = max(1.0, min(10.0, reliability_score))

    # 5. Tổng điểm toàn diện (Holistic Score)
    total_score = (
        (s_workload * 0.45) +
        (s_balance * w_bal * 1.5) +
        (s_value * w_val * 1.5) +
        (s_reliability * 0.10)
    )
    if cardinality_penalty > 0:
        total_score -= cardinality_penalty

    return round(total_score, 2)


def _calculate_holistic_score(cand: Dict[str, Any], wp: Dict[str, Any], budget_ceiling: int) -> float:
    """Hàm wrapper tương thích ngược cho các node nội bộ."""
    return calculate_holistic_score(cand, wp, budget_ceiling)
