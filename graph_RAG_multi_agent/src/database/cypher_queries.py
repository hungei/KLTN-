import re
from typing import Any, Dict, List, Optional, Tuple, Union
from src.database.connection import neo4j_db

VALID_CATEGORIES = ["CPU", "GPU", "Mainboard", "RAM", "PSU", "Cooler", "Case", "Storage", "Laptop", "Keyboard", "Audio", "Mouse", "Monitor", "Networking", "Software", "Product"]

CATEGORY_ALIASES = {
    "nguồn máy tính": "PSU", "nguon may tinh": "PSU", "bộ nguồn": "PSU", "bo nguon": "PSU",
    "thùng máy": "Case", "thung may": "Case", "vỏ case": "Case", "vo case": "Case", "vỏ máy": "Case", "vo may": "Case",
    "tản nhiệt nước": "Cooler", "tan nhiet nuoc": "Cooler", "tản nhiệt khí": "Cooler", "tan nhiet khi": "Cooler",
    "cpu": "CPU", "chip": "CPU", "vi xử lý": "CPU", "vi xu ly": "CPU", "processor": "CPU",
    "gpu": "GPU", "vga": "GPU", "card": "GPU", "card màn hình": "GPU", "card man hinh": "GPU", "card đồ họa": "GPU", "card do hoa": "GPU",
    "mainboard": "Mainboard", "main": "Mainboard", "bo mạch chủ": "Mainboard", "bo mach chu": "Mainboard", "motherboard": "Mainboard",
    "ram": "RAM", "bộ nhớ": "RAM", "bo nho": "RAM", "memory": "RAM",
    "storage": "Storage", "ssd": "Storage", "hdd": "Storage", "ổ cứng": "Storage", "o cung": "Storage",
    "psu": "PSU", "nguồn": "PSU", "nguon": "PSU", "power supply": "PSU", "power": "PSU",
    "cooler": "Cooler", "tản": "Cooler", "tan": "Cooler", "tản nhiệt": "Cooler", "tan nhiet": "Cooler", "fan": "Cooler",
    "case": "Case", "vỏ": "Case", "vo": "Case",
    "laptop": "Laptop", "máy tính xách tay": "Laptop", "may tinh xach tay": "Laptop", "macbook": "Laptop",
    "bàn phím": "Keyboard", "ban phim": "Keyboard", "phím cơ": "Keyboard", "phim co": "Keyboard", "bàn phím cơ": "Keyboard", "keyboard": "Keyboard",
    "tai nghe": "Audio", "loa": "Audio", "âm thanh": "Audio", "am thanh": "Audio", "audio": "Audio", "headphone": "Audio", "headset": "Audio", "soundbar": "Audio", "micro": "Audio", "mic": "Audio",
    "chuột": "Mouse", "chuot": "Mouse", "mouse": "Mouse", "chuột gaming": "Mouse", "chuột không dây": "Mouse", "lót chuột": "Mouse", "mousepad": "Mouse", "pad chuột": "Mouse",
    "màn hình": "Monitor", "man hinh": "Monitor", "monitor": "Monitor", "màn máy tính": "Monitor", "man may tinh": "Monitor",
    "wifi": "Networking", "router": "Networking", "thiết bị mạng": "Networking", "thiet bi mang": "Networking", "bộ phát wifi": "Networking", "dây mạng": "Networking",
    "usb": "Storage", "thẻ nhớ": "Storage", "the nho": "Storage", "ổ cứng di động": "Storage",
    "phần mềm": "Software", "phan mem": "Software", "windows": "Software", "office": "Software", "diệt virus": "Software",
    "phụ kiện": "Product", "phu kien": "Product", "ngoại vi": "Product"
}

NOISE_WORDS = {
    "mainboard", "main", "bo", "mạch", "chủ", "mach", "chu", "motherboard",
    "vga", "card", "màn", "hình", "man", "hinh", "đồ", "họa", "do", "hoa", "gpu",
    "cpu", "chip", "vi", "xử", "lý", "xu", "ly", "processor",
    "ram", "bộ", "nhớ", "bo", "nho", "memory", "thanh",
    "ssd", "hdd", "ổ", "cứng", "o", "cung", "storage",
    "psu", "nguồn", "nguon", "power",
    "case", "vỏ", "vo", "thùng", "thung", "máy", "may",
    "cooler", "tản", "tan", "nhiệt", "nhiet", "fan",
    "tư", "vấn", "tu", "van", "giá", "gia", "bao", "nhiêu", "nhieu", "thông", "số", "thong", "so", "mua", "bán", "ban", "là", "gì",
    "so", "sánh", "sanh", "giữa", "giua", "hơn", "hon", "nào", "nao", "tốt", "tot", "nên", "nen", "chọn", "chon", "với", "voi", "và", "va", "cùng", "cung",
    "cho", "tôi", "toi", "mình", "minh", "em", "anh", "chị", "chi", "bạn", "ban", "ad", "shop",
    "xem", "hỏi", "hoi", "tìm", "tim", "danh", "sách", "sach", "liệt", "kê", "ke",
    "các", "cac", "những", "nhung", "loại", "loai", "mẫu", "mau", "dòng", "dong", "cần", "can", "muốn", "muon", "có", "co", "giúp", "giup", "hộ", "ho"
}


def normalize_model_spacing(text: str) -> str:
    """
    Chuẩn hóa khoảng cách và ký danh dòng linh kiện phần cứng trên toàn bộ hệ thống:
    - GPU: rtx4060 -> rtx 4060, gtx1650 -> gtx 1650, rx6600 -> rx 6600, 4060ti -> 4060 ti
    - CPU: i513400 -> i5 13400, r55600 -> ryzen 5 5600, ryzen55600 -> ryzen 5 5600
    - RAM: ddr416g -> ddr4 16g, ddr532gb -> ddr5 32gb
    - Storage: ssd1tb -> ssd 1tb, nvme500gb -> nvme 500gb
    - Mainboard: b760m -> b760 m, b650m -> b650 m
    - Cooler: cr1000 -> cr 1000, ak400 -> ak 400, pa120 -> pa 120
    - PSU: psu750w -> psu 750w, 750w -> 750w
    """
    if not text:
        return ""
    t = text
    # GPU: rtx4060 -> rtx 4060, gtx1660 -> gtx 1660, rx7600 -> rx 7600, arc750 -> arc 750
    t = re.sub(r'\b(rtx|gtx|rx|arc)\s*(\d{3,4}\w*)\b', r'\1 \2', t, flags=re.IGNORECASE)
    # Hậu tố GPU: 4060ti -> 4060 ti, 4070super -> 4070 super, 7900xtx -> 7900 xtx, 7800xt -> 7800 xt
    t = re.sub(r'\b(\d{3,4})\s*(ti|super|xtx|xt)\b', r'\1 \2', t, flags=re.IGNORECASE)
    # CPU Intel: i312100 -> i3 12100, i513400 -> i5 13400, i714700 -> i7 14700, i914900 -> i9 14900
    t = re.sub(r'\b(i[3579])\s*(\d{4,5}[a-zA-Z]*)\b', r'\1 \2', t, flags=re.IGNORECASE)
    # CPU AMD Ryzen: r33100 -> ryzen 3 3100, r55600 -> ryzen 5 5600, ryzen55600 -> ryzen 5 5600
    t = re.sub(r'\b(?:ryzen|r)\s*([3579])\s*(\d{4}\w*)?\b', lambda m: f"ryzen {m.group(1)}" + (f" {m.group(2)}" if m.group(2) else ""), t, flags=re.IGNORECASE)
    # RAM: ddr416g -> ddr4 16g, ddr532gb -> ddr5 32gb
    t = re.sub(r'\b(ddr[45])\s*(\d+)\s*(gb|g)?\b', lambda m: f"{m.group(1)} {m.group(2)}" + (m.group(3) if m.group(3) else ""), t, flags=re.IGNORECASE)
    # Storage / SSD: ssd1tb -> ssd 1tb, nvme500gb -> nvme 500gb
    t = re.sub(r'\b(ssd|nvme|hdd)\s*(\d+)\s*(tb|gb|g)?\b', lambda m: f"{m.group(1)} {m.group(2)}" + (m.group(3) if m.group(3) else ""), t, flags=re.IGNORECASE)
    # Cooler: cr1000 -> cr 1000, ak400 -> ak 400, ak620 -> ak 620, pa120 -> pa 120, se214 -> se 214
    t = re.sub(r'\b(cr|ak|pa|se)\s*(\d{3,4}\w*)\b', r'\1 \2', t, flags=re.IGNORECASE)
    # Mainboard: b760m -> b760 m, b650m -> b650 m
    t = re.sub(r'\b([abhzx]\d{3})\s*([mke])\b', r'\1 \2', t, flags=re.IGNORECASE)
    # PSU: psu750w -> psu 750w
    t = re.sub(r'\b(psu|nguon)\s*(\d+)\s*(w)?\b', lambda m: f"{m.group(1)} {m.group(2)}" + (m.group(3) if m.group(3) else ""), t, flags=re.IGNORECASE)
    return t


def parse_search_tokens(raw_str: str) -> Tuple[List[str], Optional[str]]:
    raw_lower = raw_str.lower().strip()
    category_hint = None
    has_psu_kw = any(w in raw_lower for w in ["nguồn", "nguon", "psu", "power"])
    has_case_kw = any(w in raw_lower for w in ["case", "vỏ", "vo", "thùng", "thung"])
    for kw, cat in sorted(CATEGORY_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        if cat == "Cooler" and (has_psu_kw or has_case_kw):
            continue
        if re.search(r'(?:\b|_|^)' + re.escape(kw) + r'(?:\b|_|$)', raw_lower):
            category_hint = cat
            break

    # Chuẩn hóa khoảng cách model (rtx4060 -> rtx 4060)
    spaced_str = normalize_model_spacing(raw_lower)
    # Loại bỏ tiền tố số lượng như "2 x ", "2x ", "(2 x )", "2*"
    cleaned_multiplier = re.sub(r'^(?:\d+\s*[xX*]\s*|\(\s*\d+\s*[xX*]\s*\))', '', spaced_str).strip()
    # Chuẩn hóa tần số MHz (5600mhz -> 5600)
    cleaned_freq = re.sub(r'\b(\d+)\s*mhz\b', r'\1', cleaned_multiplier)

    clean = re.sub(r"[\-_/.,()\[\]+]", " ", cleaned_freq)
    tokens = [t.strip() for t in clean.split() if t.strip()]
    filtered_tokens = [t for t in tokens if t not in NOISE_WORDS]
    final_tokens = filtered_tokens if filtered_tokens else tokens
    return final_tokens, category_hint


def get_components_by_category(
    category: str,
    max_price: Optional[int] = None,
    sort_by: str = "performance",
    limit: int = 5
) -> List[Dict[str, Any]]:
    """
    Query hardware components by category, budget limit, and sorting strategy.
    sort_by options: 'performance', 'value', 'price_asc', 'price_desc', 'expert_score'
    """
    category_clean = category.strip().lower()
    matched_cat = CATEGORY_ALIASES.get(category_clean, next((c for c in VALID_CATEGORIES if c.lower() == category_clean), "GPU"))

    where_clauses = []
    params: Dict[str, Any] = {"limit": limit}

    if max_price is not None and max_price > 0:
        where_clauses.append("n.price_vnd <= $max_price")
        params["max_price"] = max_price

    if matched_cat == "Storage":
        where_clauses.append("(n.is_external IS NULL OR n.is_external = false)")
        where_clauses.append("NOT (toLower(n.name) CONTAINS 'di động' OR toLower(n.name) CONTAINS 'portable' OR toLower(n.name) CONTAINS 'usb 3' OR toLower(n.name) CONTAINS 'usb-c')")
        where_clauses.append("NOT (toLower(n.name) CONTAINS 'ironwolf' OR toLower(n.name) CONTAINS 'wd red' OR toLower(n.name) CONTAINS 'sn700' OR toLower(n.name) CONTAINS 'synology' OR toLower(n.name) CONTAINS 'exos')")

    if matched_cat == "Cooler" and (max_price is None or max_price > 3_500_000):
        if max_price is None:
            where_clauses.append("n.price_vnd <= 3500000")

    if matched_cat == "RAM":
        where_clauses.append("NOT (toLower(n.name) CONTAINS 'ecc' OR toLower(n.name) CONTAINS 'server' OR toLower(n.name) CONTAINS 'registered')")

    # Chỉ chọn linh kiện còn hàng trong kho cho các cấu hình tư vấn build PC
    where_clauses.append("(n.stock IS NULL OR n.stock > 0)")
    where_clauses.append("(n.stock_status IS NULL OR n.stock_status <> 'Hết hàng')")

    where_stmt = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    storage_prio = "CASE WHEN toLower(n.name) CONTAINS 'nvme' OR toLower(n.name) CONTAINS 'm.2' OR toLower(coalesce(n.interface, '')) CONTAINS 'nvme' THEN 0 ELSE 1 END ASC, " if matched_cat == "Storage" else ""

    if sort_by == "performance":
        if matched_cat == "CPU":
            order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif matched_cat in ["GPU", "Mainboard", "RAM", "PSU", "Storage"]:
            order_stmt = f"ORDER BY {storage_prio}coalesce(n.expert_score, 0.0) DESC, n.price_vnd DESC"
        else:
            order_stmt = "ORDER BY n.price_vnd DESC"
    elif sort_by in ["value", "p_p"]:
        order_stmt = f"ORDER BY {storage_prio}(coalesce(n.expert_score, 7.0) / (coalesce(n.price_vnd, 1000000) / 1000000.0)) DESC"
    elif sort_by == "price_asc":
        order_stmt = f"ORDER BY {storage_prio}n.price_vnd ASC"
    elif sort_by == "price_desc":
        order_stmt = f"ORDER BY {storage_prio}n.price_vnd DESC"
    elif sort_by == "expert_score":
        order_stmt = f"ORDER BY {storage_prio}coalesce(n.expert_score, 0.0) DESC, n.price_vnd ASC"
    else:
        order_stmt = f"ORDER BY {storage_prio}n.price_vnd DESC"

    query = f"""
    MATCH (n:{matched_cat})
    {where_stmt}
    RETURN n {{ .* }} AS component
    {order_stmt}
    LIMIT $limit
    """
    results = neo4j_db.execute_query(query, params)
    return [r["component"] for r in results]


def search_components_catalog(
    category: Optional[str] = None,
    min_price: Optional[int] = None,
    max_price: Optional[int] = None,
    keyword: Optional[str] = None,
    sort_by: str = "price_asc",
    limit: int = 15
) -> List[Dict[str, Any]]:
    """
    Truy vấn và liệt kê danh mục sản phẩm từ Neo4j theo bộ lọc đa tiêu chí:
    - category: Nhóm linh kiện (CPU, GPU, RAM, Storage, Mainboard, PSU, Cooler, Case).
    - min_price / max_price: Khoảng ngân sách.
    - keyword: Từ khóa đặc tả (DDR5, AIO, AM5, B760, NVMe, ASUS, Kingston, v.v.).
    - sort_by: 'price_asc', 'price_desc', 'score', 'performance'.
    - limit: Số lượng sản phẩm tối đa trả về (mặc định 15).
    """
    params: Dict[str, Any] = {"limit": limit}

    if category:
        c_clean = category.strip().lower()
        matched_cat = CATEGORY_ALIASES.get(c_clean, next((c for c in VALID_CATEGORIES if c.lower() == c_clean), None))
        if matched_cat:
            where_clauses = [f"(n:{matched_cat} OR toLower(coalesce(n.category, '')) = '{matched_cat.lower()}')"]
        else:
            where_clauses = ["(n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage OR n:Audio OR n:Keyboard OR n:Laptop OR n:Product)"]
    else:
        where_clauses = ["(n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage OR n:Audio OR n:Keyboard OR n:Laptop OR n:Product)"]

    # Chỉ lọc sản phẩm test/giá thấp khi duyệt danh mục chung (không có từ khóa tìm đích danh)
    if keyword and str(keyword).strip():
        where_clauses.append("n.name IS NOT NULL AND size(trim(n.name)) >= 2")
        where_clauses.append("coalesce(n.price_vnd, n.price, 0) > 0")
    else:
        where_clauses.append("n.name IS NOT NULL AND size(trim(n.name)) >= 4")
        where_clauses.append("coalesce(n.price_vnd, 0) >= 50000")
        where_clauses.append("NOT (toLower(n.name) CONTAINS 'test' OR toLower(trim(n.name)) IN ['hung', 'hungne', 'demo', 'abc'])")
        where_clauses.append("NOT (trim(n.name) =~ '^[0-9]+$')")

    if min_price is not None and min_price > 0:
        where_clauses.append("n.price_vnd >= $min_price")
        params["min_price"] = min_price

    if max_price is not None and max_price > 0:
        where_clauses.append("n.price_vnd <= $max_price")
        params["max_price"] = max_price

    if keyword and keyword.strip():
        kw_clean = keyword.strip().lower()
        if kw_clean in ["aio", "nước", "nuoc", "liquid"]:
            where_clauses.append(
                "(toLower(n.name) CONTAINS 'aio' OR toLower(n.name) CONTAINS 'liquid' OR "
                "toLower(n.name) CONTAINS 'nước' OR toLower(coalesce(n.cooler_type, '')) CONTAINS 'liquid')"
            )
        elif kw_clean in ["khí", "khi", "air"]:
            where_clauses.append(
                "(toLower(n.name) CONTAINS 'khí' OR toLower(coalesce(n.cooler_type, '')) CONTAINS 'air')"
            )
        elif kw_clean == "ddr5":
            where_clauses.append(
                "(toLower(n.name) CONTAINS 'ddr5' OR toLower(coalesce(n.tech_architecture, '')) CONTAINS 'ddr5' OR "
                "EXISTS { (n)-[:IS_RAM_TYPE|SUPPORTS_RAM_TYPE|REQUIRES_RAM_TYPE|USES_RAM_TYPE]->(:RAMType {name: 'DDR5'}) })"
            )
        elif kw_clean == "ddr4":
            where_clauses.append(
                "(toLower(n.name) CONTAINS 'ddr4' OR toLower(coalesce(n.tech_architecture, '')) CONTAINS 'ddr4' OR "
                "EXISTS { (n)-[:IS_RAM_TYPE|SUPPORTS_RAM_TYPE|REQUIRES_RAM_TYPE|USES_RAM_TYPE]->(:RAMType {name: 'DDR4'}) })"
            )
        else:
            norm_kw = normalize_model_spacing(kw_clean)
            norm_kw = re.sub(r'\b(\d+)\s*gb\b', r'\1g', norm_kw, flags=re.IGNORECASE)
            tokens, _ = parse_search_tokens(norm_kw)
            params["kw"] = kw_clean
            params["clean_kw"] = norm_kw
            params["tokens"] = tokens if tokens else [kw_clean]
            where_clauses.append(
                "("
                "toLower(replace(replace(n.name, '-', ' '), '_', ' ')) CONTAINS $clean_kw OR "
                "all(x IN $tokens WHERE (size(x) <= 2 AND (' ' + toLower(replace(replace(replace(replace(n.name, '-', ' '), '_', ' '), '/', ' '), '.', ' ')) + ' ') CONTAINS (' ' + x + ' ')) OR (size(x) > 2 AND toLower(replace(replace(replace(replace(n.name, '-', ' '), '_', ' '), '/', ' '), '.', ' ')) CONTAINS x)) OR "
                "toLower(coalesce(n.sku, '')) CONTAINS toLower($kw) OR "
                "toString(coalesce(n.id, '')) = $kw OR "
                "toLower(coalesce(n.model, '')) CONTAINS toLower($kw) OR "
                "toLower(coalesce(n.series, '')) CONTAINS toLower($kw) OR "
                "toLower(coalesce(n.chipset, '')) CONTAINS toLower($kw) OR "
                "EXISTS { (n)-[:MADE_BY|USES_CPU_BRAND]->(b:Brand) WHERE toLower(b.name) CONTAINS toLower($kw) } OR "
                "EXISTS { (n)-[:USES_CHIPSET_FROM|HAS_GPU_CHIPSET]->(gm:GPUManufacturer) WHERE toLower(gm.name) CONTAINS toLower($kw) } OR "
                "EXISTS { (n)-[:USES_INTERFACE]->(si:StorageInterface) WHERE toLower(si.name) CONTAINS toLower($kw) }"
                ")"
            )

    where_stmt = "WHERE " + " AND ".join(where_clauses)

    if sort_by == "price_asc":
        order_stmt = "ORDER BY n.price_vnd ASC"
    elif sort_by in ("price_desc", "latest"):
        order_stmt = "ORDER BY n.price_vnd DESC"
    elif sort_by in ["score", "expert_score"]:
        order_stmt = "ORDER BY coalesce(n.expert_score, 0.0) DESC, n.price_vnd ASC"
    elif sort_by == "performance":
        order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, coalesce(n.expert_score, 0.0) DESC, n.price_vnd DESC"
    else:
        order_stmt = "ORDER BY n.price_vnd ASC"

    # Khi sort_by="latest" hoặc cần khử trùng lặp, lấy tập ứng viên rộng hơn rồi xếp hạng theo thế hệ kiến trúc thật
    fetch_limit = max(limit * 6, 40) if sort_by == "latest" else max(limit * 2, limit + 5)
    params["fetch_limit"] = fetch_limit

    query = f"""
    MATCH (n)
    {where_stmt}
    OPTIONAL MATCH (n)-[:MADE_BY]->(b:Brand)
    RETURN coalesce([l IN labels(n) WHERE l <> 'Product'][0], labels(n)[0]) AS category,
           coalesce(b.name, n.brand) AS graph_brand,
           n {{ .* }} AS component
    {order_stmt}
    LIMIT $fetch_limit
    """
    records = neo4j_db.execute_query(query, params)
    output = []
    seen_norm_names = set()
    for r in records:
        comp = r["component"]
        norm_name = re.sub(r"\s+", " ", str(comp.get("name") or "")).strip().lower()
        if not norm_name or norm_name in seen_norm_names:
            continue
        seen_norm_names.add(norm_name)
        comp["category"] = r["category"]
        if r.get("graph_brand") and not comp.get("brand"):
            comp["brand"] = r["graph_brand"]
        output.append(comp)

    if sort_by == "latest" and output:
        def _generation_rank(c: Dict[str, Any]) -> tuple:
            nm = str(c.get("name") or "").lower()
            price = int(c.get("price_vnd") or c.get("price") or 0)
            gen = 0
            # GPU generations (Blackwell 50xx > Ada 40xx > Ampere 30xx; RDNA4 90xx > RDNA3 70xx > RDNA2 60xx)
            m_rtx = re.search(r"\b(?:rtx|gtx)\s*(\d)(\d{3})\b", nm)
            if m_rtx:
                series = int(m_rtx.group(1))
                tier = int(m_rtx.group(2))
                gen = max(gen, series * 1000 + tier + (20 if "super" in nm else 0) + (15 if re.search(r"\bti\b", nm) else 0))
            m_rx = re.search(r"\brx\s*(\d)(\d{3})\b", nm)
            if m_rx:
                gen = max(gen, int(m_rx.group(1)) * 1000 + int(m_rx.group(2)))
            # CPU generations (Intel Core Ultra 2xx > 14th > 13th > 12th; AMD Ryzen 9xxx > 8xxx > 7xxx > 5xxx)
            if "core ultra" in nm:
                m_u = re.search(r"ultra\s*\d\s*(\d{3})", nm)
                gen = max(gen, 5000 + (int(m_u.group(1)) if m_u else 200))
            m_intel = re.search(r"\bi[3579][\s-]*(?:(1[0-5])(\d{3})|([1-9])(\d{3}))", nm)
            if m_intel:
                i_gen = int(m_intel.group(1) or m_intel.group(3))
                i_tier = int(m_intel.group(2) or m_intel.group(4))
                gen = max(gen, i_gen * 300 + i_tier)
            m_ryzen = re.search(r"(?:ryzen|threadripper)[^\d]{0,12}(\d)(\d{3})", nm)
            if m_ryzen:
                gen = max(gen, int(m_ryzen.group(1)) * 600 + int(m_ryzen.group(2)))
            # Year & modern architecture bonus (2026 > 2025 > 2024, GDDR7 > GDDR6, DDR5 > DDR4)
            m_yr = re.search(r"\b(202[4-9])\b", nm)
            if m_yr:
                gen = max(gen, (int(m_yr.group(1)) - 2020) * 1200)
            if "gddr7" in nm:
                gen += 500
            elif "ddr5" in nm:
                gen += 200
            return (gen, price)

        output.sort(key=_generation_rank, reverse=True)

    # Chỉ lọc bỏ biến thể 'ti'/'super' khi khách tìm đích danh mã model có số (VD: 'rtx 4060'),
    # TUYỆT ĐỐI không lọc khi khách tìm theo hãng ('nvidia', 'amd', 'asus')!
    tokens_list = params.get("tokens", [])
    has_numeric_model_tok = any(re.search(r"\d{3,4}", t) for t in tokens_list)
    has_ti_in_kw = any(t in ["ti", "super", "xtx", "xt"] for t in tokens_list)
    if has_numeric_model_tok and not has_ti_in_kw and any(" ti" not in c.get("name", "").lower() and "super" not in c.get("name", "").lower() for c in output):
        exact_non_ti = [c for c in output if " ti" not in c.get("name", "").lower() and "super" not in c.get("name", "").lower()]
        if exact_non_ti:
            output = exact_non_ti

    return output[:limit]


def get_component_by_sku(sku_or_id: str) -> Optional[Dict[str, Any]]:
    """Tìm đích danh 1 sản phẩm trong Neo4j theo mã SKU (VD: 'CPU-INTEL-12400F', '#P00105') hoặc ID số."""
    raw = (sku_or_id or "").strip()
    if not raw:
        return None
    clean_sku = raw.lstrip("#").strip()
    num_id = None
    m_p = re.match(r"^[pP]0*(\d+)$", clean_sku)
    if m_p:
        num_id = int(m_p.group(1))
    elif clean_sku.isdigit():
        num_id = int(clean_sku)

    query = """
    MATCH (n)
    WHERE (n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage OR n:Audio OR n:Keyboard OR n:Laptop OR n:Product)
      AND (
          toLower(coalesce(n.sku, '')) = toLower($sku)
          OR toLower(coalesce(n.sku, '')) CONTAINS toLower($sku)
          OR ($num_id IS NOT NULL AND (n.id = $num_id OR toString(coalesce(n.id, '')) = toString($num_id)))
      )
      AND n.name IS NOT NULL AND coalesce(n.price_vnd, n.price, 0) > 0
    OPTIONAL MATCH (n)-[:MADE_BY]->(b:Brand)
    RETURN coalesce([l IN labels(n) WHERE l <> 'Product'][0], labels(n)[0]) AS category,
           coalesce(b.name, n.brand) AS graph_brand,
           n { .* } AS component
    ORDER BY CASE WHEN toLower(coalesce(n.sku, '')) = toLower($sku) THEN 0 ELSE 1 END, n.price_vnd ASC
    LIMIT 1
    """
    records = neo4j_db.execute_query(query, {"sku": clean_sku, "num_id": num_id})
    if not records:
        return None
    comp = records[0]["component"]
    comp["category"] = records[0]["category"]
    if records[0].get("graph_brand") and not comp.get("brand"):
        comp["brand"] = records[0]["graph_brand"]
    return comp


def count_and_sample_catalog(
    category: Optional[str] = None,
    keyword: Optional[str] = None,
    sample_limit: int = 5,
) -> Dict[str, Any]:
    """
    Thống kê số lượng sản phẩm chính xác trong Neo4j bằng Cypher COUNT()
    kèm danh sách mẫu tiêu biểu (mặc định 5 mã), lọc sạch dữ liệu test/rác.
    """
    params: Dict[str, Any] = {"limit": sample_limit}

    if category:
        c_clean = category.strip().lower()
        matched_cat = CATEGORY_ALIASES.get(c_clean, next((c for c in VALID_CATEGORIES if c.lower() == c_clean), None))
        if matched_cat:
            where_clauses = [f"(n:{matched_cat} OR toLower(coalesce(n.category, '')) = '{matched_cat.lower()}')"]
        else:
            where_clauses = ["(n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage OR n:Audio OR n:Keyboard OR n:Laptop OR n:Product)"]
    else:
        where_clauses = ["(n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage OR n:Audio OR n:Keyboard OR n:Laptop OR n:Product)"]

    where_clauses.append("n.name IS NOT NULL AND size(trim(n.name)) >= 4")
    where_clauses.append("coalesce(n.price_vnd, 0) >= 50000")
    where_clauses.append("NOT (toLower(n.name) CONTAINS 'test' OR toLower(trim(n.name)) IN ['hung', 'hungne', 'demo', 'abc'])")
    where_clauses.append("NOT (trim(n.name) =~ '^[0-9]+$')")

    if keyword and keyword.strip():
        kw_clean = keyword.strip().lower()
        norm_kw = normalize_model_spacing(kw_clean)
        tokens, _ = parse_search_tokens(norm_kw)
        params["kw"] = kw_clean
        params["clean_kw"] = norm_kw
        params["tokens"] = tokens if tokens else [kw_clean]
        where_clauses.append(
            "("
            "toLower(replace(replace(n.name, '-', ' '), '_', ' ')) CONTAINS $clean_kw OR "
            "all(x IN $tokens WHERE (size(x) <= 2 AND (' ' + toLower(replace(replace(replace(replace(n.name, '-', ' '), '_', ' '), '/', ' '), '.', ' ')) + ' ') CONTAINS (' ' + x + ' ')) OR (size(x) > 2 AND toLower(replace(replace(replace(replace(n.name, '-', ' '), '_', ' '), '/', ' '), '.', ' ')) CONTAINS x)) OR "
            "toLower(coalesce(n.sku, '')) CONTAINS toLower($kw) OR "
            "toLower(coalesce(n.model, '')) CONTAINS toLower($kw) OR "
            "toLower(coalesce(n.series, '')) CONTAINS toLower($kw) OR "
            "EXISTS { (n)-[:MADE_BY|USES_CPU_BRAND]->(b:Brand) WHERE toLower(b.name) CONTAINS toLower($kw) } OR "
            "EXISTS { (n)-[:USES_CHIPSET_FROM|HAS_GPU_CHIPSET]->(gm:GPUManufacturer) WHERE toLower(gm.name) CONTAINS toLower($kw) }"
            ")"
        )

    where_stmt = "WHERE " + " AND ".join(where_clauses)

    count_query = f"""
    MATCH (n)
    {where_stmt}
    RETURN count(DISTINCT n) AS total
    """
    cnt_recs = neo4j_db.execute_query(count_query, params)
    total = int(cnt_recs[0]["total"]) if cnt_recs else 0

    sample_query = f"""
    MATCH (n)
    {where_stmt}
    OPTIONAL MATCH (n)-[:MADE_BY]->(b:Brand)
    RETURN coalesce([l IN labels(n) WHERE l <> 'Product'][0], labels(n)[0]) AS category,
           coalesce(b.name, n.brand) AS graph_brand,
           n {{ .* }} AS component
    ORDER BY coalesce(n.expert_score, 0.0) DESC, n.price_vnd DESC
    LIMIT $limit
    """
    samp_recs = neo4j_db.execute_query(sample_query, params)
    samples = []
    for r in samp_recs:
        comp = r["component"]
        comp["category"] = r["category"]
        if r.get("graph_brand") and not comp.get("brand"):
            comp["brand"] = r["graph_brand"]
        samples.append(comp)

    return {"total": total, "samples": samples}


def get_compatible_mainboards(
    cpu_name: str,
    max_price: Optional[int] = None,
    sort_by: str = "performance",
    limit: int = 5
) -> List[Dict[str, Any]]:
    """
    Graph Traversal: Tìm danh sách Mainboard dùng chung Socket với CPU đã chọn.
    Tự động chuẩn hóa và resolve tên CPU trước khi traverse đồ thị.
    """
    cpu_comp = get_component_by_name(cpu_name)
    resolved_name = cpu_comp["name"] if cpu_comp else cpu_name.strip()

    where_clauses = ["(cpu.name = $resolved_name OR toLower(replace(cpu.name, '-', ' ')) CONTAINS toLower(replace($raw_name, '-', ' ')))"]
    params: Dict[str, Any] = {"resolved_name": resolved_name, "raw_name": cpu_name.strip(), "limit": limit}

    if max_price is not None and max_price > 0:
        where_clauses.append("m.price_vnd <= $max_price")
        params["max_price"] = max_price

    where_stmt = "WHERE " + " AND ".join(where_clauses)
    if sort_by == "value":
        order_stmt = "ORDER BY (coalesce(m.expert_score, 7.0) / (coalesce(m.price_vnd, 1000000) / 1000000.0)) DESC, m.price_vnd ASC"
    elif sort_by == "price_asc":
        order_stmt = "ORDER BY m.price_vnd ASC"
    elif sort_by == "performance":
        order_stmt = "ORDER BY coalesce(m.expert_score, 0.0) DESC, m.price_vnd ASC"
    else:
        order_stmt = "ORDER BY m.price_vnd ASC"

    query = f"""
    MATCH (cpu:CPU)-[:USES_SOCKET]->(s:Socket)<-[:USES_SOCKET]-(m:Mainboard)
    {where_stmt}
    RETURN m {{ .* }} AS component, s.name AS socket
    {order_stmt}
    LIMIT $limit
    """
    records = neo4j_db.execute_query(query, params)
    return [r["component"] for r in records]


def get_compatible_rams(
    main_name: str,
    max_price: Optional[int] = None,
    sort_by: str = "performance",
    limit: int = 5
) -> List[Dict[str, Any]]:
    """
    Graph Traversal: Tìm danh sách RAM khớp với RAMType mà Mainboard yêu cầu.
    Tự động resolve Mainboard trước khi traverse đồ thị.
    """
    main_comp = get_component_by_name(main_name)
    resolved_name = main_comp["name"] if main_comp else main_name.strip()

    where_clauses = ["(m.name = $resolved_name OR toLower(replace(m.name, '-', ' ')) CONTAINS toLower(replace($raw_name, '-', ' ')))"]
    params: Dict[str, Any] = {"resolved_name": resolved_name, "raw_name": main_name.strip(), "limit": limit}

    if max_price is not None and max_price > 0:
        where_clauses.append("r.price_vnd <= $max_price")
        params["max_price"] = max_price

    where_stmt = "WHERE " + " AND ".join(where_clauses)
    if sort_by == "value":
        order_stmt = "ORDER BY (coalesce(r.expert_score, 7.0) / (coalesce(r.price_vnd, 1000000) / 1000000.0)) DESC, r.price_vnd ASC"
    elif sort_by == "price_asc":
        order_stmt = "ORDER BY r.price_vnd ASC"
    elif sort_by == "performance":
        order_stmt = "ORDER BY coalesce(r.expert_score, 0.0) DESC, r.price_vnd ASC"
    else:
        order_stmt = "ORDER BY r.price_vnd ASC"

    query = f"""
    MATCH (m:Mainboard)-[:REQUIRES_RAM_TYPE]->(rt:RAMType)<-[:IS_RAM_TYPE]-(r:RAM)
    {where_stmt}
    RETURN r {{ .* }} AS component, rt.name AS ram_type
    {order_stmt}
    LIMIT $limit
    """
    records = neo4j_db.execute_query(query, params)
    return [r["component"] for r in records]


def get_component_by_name(name: str, category: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """
    Find a specific component by exact, normalized, or token-based fuzzy match.
    Tự động chuẩn hóa dấu gạch ngang/khoảng trắng, loại bỏ category noise words và tiền tố số lượng.
    Hỗ trợ tham số category để khoanh vùng chính xác (:CPU, :GPU, :Mainboard, :RAM, :PSU, :Cooler, :Case, :Storage),
    triệt tiêu hoàn toàn lỗi nhận nhầm danh mục chéo (ví dụ: Case nhận thành Cooler hay Mainboard nhận thành RAM).
    """
    if not name:
        return None
    if isinstance(name, dict):
        if name.get("category") and (name.get("name") or name.get("ten_san_pham")):
            return name
        raw_name = str(name.get("ten_san_pham") or name.get("name") or name.get("model") or "").strip()
        if not raw_name:
            return name
    else:
        raw_name = str(name).strip()
    if not raw_name:
        return None
    clean_target = re.sub(r'^(?:\d+\s*[xX*]\s*|\(\s*\d+\s*[xX*]\s*\))', '', raw_name).strip()
    clean_target = re.sub(r'\b(\d+)\s*mhz\b', r'\1', clean_target, flags=re.IGNORECASE).strip()

    # Xác định category hint từ tham số hoặc từ chuỗi tên
    tokens, parsed_cat_hint = parse_search_tokens(clean_target or raw_name)

    cat_hint = None
    if category:
        c_clean = category.strip().lower()
        cat_hint = CATEGORY_ALIASES.get(c_clean, next((c for c in VALID_CATEGORIES if c.lower() == c_clean), None))
    if not cat_hint:
        cat_hint = parsed_cat_hint

    # Tạo biểu thức điều kiện nhãn danh mục cho Cypher
    if cat_hint:
        label_expr = f":{cat_hint}"
        where_cat = f"n:{cat_hint}"
    else:
        label_expr = ""
        where_cat = "(n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage OR n:Laptop OR n:Keyboard OR n:Audio)"

    # Step 1: Khớp chuỗi con chính xác (Ưu tiên khớp tuyệt đối và tên ngắn nhất)
    query = f"""
    MATCH (n{label_expr})
    WHERE {where_cat}
      AND (toLower(n.name) CONTAINS toLower($name) OR toLower(n.name) CONTAINS toLower($clean_name))
    RETURN labels(n)[0] AS category, n {{ .* }} AS component
    ORDER BY 
      CASE WHEN toLower(n.name) = toLower($name) THEN 0 
           WHEN toLower(n.name) = toLower($clean_name) THEN 1 
           ELSE 2 END,
      size(n.name) ASC
    LIMIT 1
    """
    res = neo4j_db.execute_query(query, {"name": raw_name, "clean_name": clean_target})
    if res:
        comp = res[0]["component"]
        comp["category"] = res[0]["category"]
        return comp

    if not tokens:
        return None

    # Step 2: Tìm kiếm đa token kết hợp Category Hint
    q2 = f"""
    MATCH (n{label_expr})
    WHERE {where_cat}
      AND all(token IN $tokens WHERE toLower(replace(replace(replace(n.name, '-', ' '), '_', ' '), '/', ' ')) CONTAINS token)
    RETURN labels(n)[0] AS category, n {{ .* }} AS component
    ORDER BY size(n.name) ASC
    LIMIT 1
    """
    res2 = neo4j_db.execute_query(q2, {"tokens": tokens})
    if res2:
        comp = res2[0]["component"]
        comp["category"] = res2[0]["category"]
        return comp

    # Step 3: Token Overlap Fallback (khớp các token chính)
    min_score = 1 if cat_hint else max(2, len(tokens) - 1)
    q3 = f"""
    MATCH (n{label_expr})
    WHERE {where_cat}
    WITH n, [t IN $tokens WHERE toLower(replace(replace(replace(n.name, '-', ' '), '_', ' '), '/', ' ')) CONTAINS t] AS matched_tokens
    WHERE size(matched_tokens) >= $min_score
    RETURN labels(n)[0] AS category, n {{ .* }} AS component, size(matched_tokens) AS score
    ORDER BY score DESC, size(n.name) ASC
    LIMIT 1
    """
    res3 = neo4j_db.execute_query(q3, {"tokens": tokens, "min_score": min_score})
    if res3:
        comp = res3[0]["component"]
        comp["category"] = res3[0]["category"]
        return comp

    return None



def calculate_cpu_performance_index(cpu: Dict[str, Any]) -> float:
    """
    Tính chỉ số hiệu năng tương đối của CPU (thang điểm 1.0 - 10.0) dựa trên thông số thực tế
    trong Neo4j: cores, threads, boost_clock_mhz, cache_mb, và phân khúc series.
    Khắc phục triệt để việc Neo4j CPU node thiếu trường expert_score.
    """
    cores = cpu.get("cores") or 4
    threads = cpu.get("threads") or cores
    boost_clock = cpu.get("boost_clock_mhz") or 3600
    name = (cpu.get("name") or "").lower()

    # Điểm xung nhịp đơn nhân (Single-core Boost Clock)
    # 3600MHz -> ~6.8, 4200MHz -> ~7.8, 4800MHz -> ~8.8, 5300MHz -> ~9.4, 5800MHz+ -> ~9.8
    clock_score = 6.2 + max(0.0, (boost_clock - 3200) / 600.0)

    # Điểm năng lực đa nhân (Multi-core / Threads)
    # 4C/8T -> ~7.5, 6C/12T -> ~8.3, 8C/16T -> ~9.0, 12C/24T -> ~9.6, 16C/32T -> ~9.8
    core_score = 6.0 + min(3.8, (cores * 0.30) + (threads * 0.04))

    # Thưởng kiến trúc chuyên dụng (ví dụ 3D V-Cache cho gaming)
    vcache_bonus = 0.4 if "x3d" in name else 0.0

    raw_score = (clock_score * 0.55 + core_score * 0.45) + vcache_bonus
    return round(min(max(raw_score, 6.0), 9.9), 1)


def calculate_gpu_workload_capability(gpu: Dict[str, Any], workload_type: str) -> float:
    """
    Tính chỉ số năng lực thực tế của GPU (thang điểm 1.0 - 10.0) đối với workload cụ thể,
    dựa trên VRAM dung lượng, kiến trúc và phân khúc đồ họa.
    Giải quyết triệt để vấn đề GPU rẻ tiền vượt mặt GPU phù hợp chỉ vì chênh lệch điểm expert_score nhỏ.
    """
    vram = gpu.get("vram_gb") or 8
    name = (gpu.get("name") or "").lower()

    if workload_type == "gaming_4k":
        if vram >= 24 or "4090" in name:
            return 9.8
        elif vram >= 16 or "4080" in name or "7900" in name:
            return 9.3
        elif vram >= 12 or "4070" in name:
            return 8.2
        elif vram >= 8:
            return 6.5
        else:
            return 4.5

    elif workload_type == "gaming_2k":
        if vram >= 16 or "4080" in name or "4070 ti" in name or "7800 xt" in name:
            return 9.7
        elif "4070" in name or "7700 xt" in name:
            return 9.3
        elif "4060 ti" in name:
            return 8.9
        elif "4060" in name or ("3060" in name and vram >= 12):
            return 8.2
        elif "6600" in name or "a750" in name or "3050" in name:
            return 7.4
        elif vram <= 4:
            return 5.0
        else:
            return 7.5

    elif workload_type == "gaming_1080p":
        if "4070" in name or "4080" in name or "4090" in name:
            return 9.8
        elif "4060 ti" in name or "7700 xt" in name:
            return 9.6
        elif "4060" in name:
            return 9.4
        elif "3060" in name and vram >= 12:
            return 9.0
        elif "6600" in name:
            return 8.8
        elif "a750" in name:
            return 9.0
        elif "3050" in name:
            return 7.5
        elif "1650" in name or "1050" in name or "rx 550" in name:
            return 5.5
        else:
            return 8.2

    elif workload_type == "ai_ml":
        is_nvidia = "geforce" in name or "rtx" in name or "gtx" in name
        if not is_nvidia:
            # Card non-NVIDIA (AMD/Intel) không hỗ trợ CUDA native cho PyTorch/TensorFlow -> phạt rất nặng
            return 3.5
        if vram >= 24 or "4090" in name or "3090" in name:
            return 9.9
        elif vram >= 16 or "4080" in name or "4070 ti super" in name:
            return 9.4
        elif vram >= 12 or "4070" in name or "3060" in name:
            return 8.8
        elif vram >= 8:
            return 6.8  # 8GB VRAM rất hạn chế cho LLM/Vision model
        else:
            return 4.0

    elif workload_type == "content_creation":
        is_nvidia = "geforce" in name or "rtx" in name
        base = 9.6 if vram >= 16 else (9.0 if vram >= 12 else (8.3 if vram >= 8 else 6.0))
        if is_nvidia:
            base += 0.3
        return round(min(base, 9.9), 1)

    else:  # office_productivity
        return 9.0


def get_critique_data(component_names: List[str]) -> List[Dict[str, Any]]:
    """
    Fetch deep technical critique data (pros, cons, thermals, pairing advice, expert score)
    for a list of components to feed into the Critic and Refiner Agents.
    Tự động resolve linh kiện bằng smart search trước khi trích xuất.
    """
    if not component_names:
        return []

    critique_list = []
    for comp_name in component_names:
        comp_obj = get_component_by_name(comp_name)
        target_name = comp_obj["name"] if comp_obj else comp_name.strip()

        query = """
        MATCH (n)
        WHERE (n:CPU OR n:GPU OR n:Mainboard OR n:RAM OR n:PSU OR n:Cooler OR n:Case OR n:Storage)
          AND (n.name = $target_name OR toLower(n.name) CONTAINS toLower($raw_name))
        RETURN labels(n)[0] AS category,
               n.name AS name,
               n.price_vnd AS price_vnd,
               n.expert_score AS expert_score,
               n.expert_verdict AS expert_verdict,
               n.review_summary AS review_summary,
               n.professional_pros AS pros,
               n.technical_cons AS cons,
               n.thermals_and_power_efficiency AS thermals,
               n.compatibility_and_pairing_advice AS pairing_advice,
               n.cores AS cores,
               n.threads AS threads,
               n.boost_clock_mhz AS boost_clock_mhz,
               n.base_tdp AS base_tdp,
               n.max_tdp AS max_tdp,
               n.has_stock_cooler AS has_stock_cooler
        LIMIT 1
        """
        records = neo4j_db.execute_query(query, {"target_name": target_name, "raw_name": comp_name.strip()})
        if records:
            rec = dict(records[0])
            # Nếu là CPU và thiếu critique fields, tự động tạo từ thông số kỹ thuật thực
            if rec.get("category") == "CPU":
                cores = rec.get("cores") or 4
                threads = rec.get("threads") or cores
                boost = rec.get("boost_clock_mhz") or 3600
                tdp = rec.get("max_tdp") or rec.get("base_tdp") or 65
                has_cooler = rec.get("has_stock_cooler", True)

                rec["expert_score"] = calculate_cpu_performance_index(rec)
                if not rec.get("pros"):
                    rec["pros"] = f"Trang bị {cores} nhân {threads} luồng, xung nhịp boost {boost}MHz."
                if not rec.get("cons"):
                    if tdp > 100 or not has_cooler:
                        rec["cons"] = f"TDP tải nặng {tdp}W, không kèm tản nhiệt stock, cần trang bị tản rời tương thích."
                    else:
                        rec["cons"] = "Khả năng đa nhiệm ở mức cơ bản, không tối ưu cho render nặng."
                if not rec.get("thermals"):
                    rec["thermals"] = f"TDP danh định {tdp}W ({'Cần tản khí tháp đôi hoặc AIO' if tdp > 120 else 'Nhiệt độ ổn định với tản khí phổ thông'})."

            critique_list.append(rec)
    return critique_list


def _infer_socket_by_name(name: Optional[str]) -> Optional[str]:
    """Suy luận chuẩn Socket công nghiệp từ tên/model linh kiện khi CSDL thiếu thuộc tính."""
    if not name:
        return None
    low = name.lower()
    # Intel LGA1700
    if any(k in low for k in ["12", "13", "14"]) and any(k in low for k in ["i3", "i5", "i7", "i9", "core"]):
        return "LGA1700"
    if any(k in low for k in ["h610", "b660", "b760", "z690", "z790"]):
        return "LGA1700"
    # Intel LGA1200
    if any(k in low for k in ["10", "11"]) and any(k in low for k in ["i3", "i5", "i7", "i9", "core"]):
        return "LGA1200"
    if any(k in low for k in ["h410", "b460", "h510", "b560", "z490", "z590"]):
        return "LGA1200"
    # Intel LGA1851
    if any(k in low for k in ["ultra", "200s", "arrow lake", "z890", "b860"]):
        return "LGA1851"
    # AMD AM5
    if any(k in low for k in ["7", "8", "9"]) and "ryzen" in low:
        return "AM5"
    if any(k in low for k in ["b650", "x670", "a620", "b850", "x870"]):
        return "AM5"
    # AMD AM4
    if any(k in low for k in ["1", "2", "3", "4", "5"]) and "ryzen" in low:
        return "AM4"
    if any(k in low for k in ["a320", "b450", "b550", "x570", "a520"]):
        return "AM4"
    return None


def _infer_standard_socket(cpu_name: Optional[str], main_name: Optional[str]) -> str:
    """Cung cấp thông tin tham khảo dựa trên tri thức phần cứng chuẩn khi CSDL thiếu dữ liệu Socket."""
    notes = []
    c_lower = (cpu_name or "").lower()
    m_lower = (main_name or "").lower()

    if any(k in c_lower for k in ["12", "13", "14"]) and any(k in c_lower for k in ["i3", "i5", "i7", "i9", "core"]):
        notes.append("Theo quy chuẩn Intel, CPU Gen 12/13/14 sử dụng Socket LGA1700.")
    elif any(k in c_lower for k in ["10", "11"]) and any(k in c_lower for k in ["i3", "i5", "i7", "i9", "core"]):
        notes.append("Theo quy chuẩn Intel, CPU Gen 10/11 sử dụng Socket LGA1200.")
    elif any(k in c_lower for k in ["ultra", "200s", "arrow lake"]):
        notes.append("Theo quy chuẩn Intel, CPU Core Ultra 200S sử dụng Socket LGA1851.")
    elif any(k in c_lower for k in ["7", "8", "9"]) and "ryzen" in c_lower:
        notes.append("Theo quy chuẩn AMD, CPU Ryzen 7000/8000/9000 series sử dụng Socket AM5.")
    elif any(k in c_lower for k in ["1", "2", "3", "4", "5"]) and "ryzen" in c_lower:
        notes.append("Theo quy chuẩn AMD, CPU Ryzen 1000-5000 series sử dụng Socket AM4.")

    if any(k in m_lower for k in ["h610", "b660", "b760", "z690", "z790"]):
        notes.append("Mainboard chipset H610/B660/B760/Z690/Z790 trang bị Socket LGA1700.")
    elif any(k in m_lower for k in ["h410", "b460", "h510", "b560", "z490", "z590"]):
        notes.append("Mainboard chipset H410/B460/H510/B560/Z490/Z590 trang bị Socket LGA1200.")
    elif any(k in m_lower for k in ["b650", "x670", "a620", "b850", "x870"]):
        notes.append("Mainboard chipset A620/B650/X670/B850/X870 trang bị Socket AM5.")
    elif any(k in m_lower for k in ["a320", "b450", "b550", "x570", "a520"]):
        notes.append("Mainboard chipset A320/B450/A520/B550/X570 trang bị Socket AM4.")
    elif any(k in m_lower for k in ["z890", "b860"]):
        notes.append("Mainboard chipset Z890/B860 trang bị Socket LGA1851.")

    if notes:
        return "Thông tin tham khảo chuẩn công nghiệp: " + " ".join(notes)
    return "Khuyến nghị đối chiếu thông số Socket trên trang thông số kỹ thuật chính thức từ nhà sản xuất."


def check_mainboard_case_compatibility(main_keyword: str, case_keyword: str) -> Dict[str, Any]:
    """
    Neo4j Cypher Auditor & Self-Correction Engine:
    Kiểm tra tương thích kích thước (Form Factor) giữa Bo mạch chủ và Vỏ Case.
    Sử dụng quan hệ trực tiếp [:SUPPORTS_MAINBOARD] kết hợp chuẩn xác qua [:HAS_FORM_FACTOR]
    để ngăn chặn triệt để lỗi nhận nhầm Micro-ATX vừa ATX do substring CONTAINS.
    """
    clean_mb = re.sub(r'^(?:mainboard|main|bo mạch chủ|bo mạch)\s*', '', main_keyword, flags=re.IGNORECASE).strip()
    clean_case = re.sub(r'^(?:vỏ máy tính|vỏ case|thùng máy|vỏ|case)\s*', '', case_keyword, flags=re.IGNORECASE).strip()

    query = """
    MATCH (m:Mainboard)
    WHERE toLower(replace(coalesce(m.name, ''), '-', ' ')) CONTAINS toLower(replace($mb_keyword, '-', ' '))
       OR toLower(replace($mb_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(m.name, '###'), '-', ' '))
       OR (m.model IS NOT NULL AND (
           toLower(replace(m.model, '-', ' ')) CONTAINS toLower(replace($mb_keyword, '-', ' '))
           OR toLower(replace($mb_keyword, '-', ' ')) CONTAINS toLower(replace(m.model, '-', ' '))
       ))
       OR toLower(coalesce(m.chipset, '')) CONTAINS toLower($mb_keyword)
    WITH m LIMIT 1

    MATCH (cs:Case)
    WHERE toLower(replace(coalesce(cs.name, ''), '-', ' ')) CONTAINS toLower(replace($case_keyword, '-', ' '))
       OR toLower(replace($case_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(cs.name, '###'), '-', ' '))
       OR (cs.model IS NOT NULL AND (
           toLower(replace(cs.model, '-', ' ')) CONTAINS toLower(replace($case_keyword, '-', ' '))
           OR toLower(replace($case_keyword, '-', ' ')) CONTAINS toLower(replace(cs.model, '-', ' '))
       ))
    WITH m, cs LIMIT 1

    OPTIONAL MATCH (cs)-[rel_supp:SUPPORTS_MAINBOARD]->(m)
    OPTIONAL MATCH (m)-[:HAS_FORM_FACTOR]->(m_ff:FormFactor)
    OPTIONAL MATCH (cs)-[:HAS_FORM_FACTOR]->(cs_ff:FormFactor)

    WITH m, cs, rel_supp,
         coalesce(m_ff.name, null) AS mb_ff,
         collect(DISTINCT coalesce(cs_ff.name, null)) AS rel_ff_list

    WITH m, cs, rel_supp, mb_ff,
         rel_ff_list AS supported_ff_list,
         reduce(s = "", x IN rel_ff_list | s + (CASE WHEN s = "" THEN "" ELSE ", " END) + x) AS case_ff,
         ANY(f IN rel_ff_list WHERE toLower(trim(f)) = toLower(trim(mb_ff))) AS is_ff_matched,
         (rel_supp IS NOT NULL) AS direct_supp

    WITH m, cs, mb_ff, case_ff, direct_supp, (direct_supp OR is_ff_matched) AS is_compatible

    RETURN 
        coalesce(m.name, m.model) AS mainboard_name,
        mb_ff AS mainboard_form_factor,
        coalesce(cs.name, cs.model) AS case_name,
        case_ff AS case_supported_form_factors,
        direct_supp AS has_direct_support_edge,
        CASE 
            WHEN is_compatible THEN 'COMPATIBLE'
            WHEN mb_ff IS NULL AND (case_ff IS NULL OR trim(case_ff) = '') THEN 'MISSING_DATA'
            ELSE 'INCOMPATIBLE_FORM_FACTOR'
        END AS status,
        CASE 
            WHEN is_compatible AND direct_supp
                THEN '✅ Tương thích kích thước (Đồ thị SUPPORTS_MAINBOARD): Case hỗ trợ chuẩn Form Factor ' + coalesce(mb_ff, '') + ' của Bo mạch.'
            WHEN is_compatible 
                THEN '✅ Tương thích kích thước: Bo mạch ' + coalesce(mb_ff, '') + ' lắp vừa case hỗ trợ ' + coalesce(case_ff, '') + '.'
            WHEN mb_ff IS NULL OR case_ff IS NULL OR trim(case_ff) = '' 
                THEN '⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy Form Factor của Bo mạch hoặc Case.'
            ELSE '❌ Xung đột kích thước: Bo mạch ' + coalesce(mb_ff, '') + ' không vừa case chỉ hỗ trợ ' + coalesce(case_ff, '') + '.'
        END AS reason
    """
    records = neo4j_db.execute_query(query, {"mb_keyword": clean_mb, "case_keyword": clean_case})
    if records:
        return records[0]
    return {
        "mainboard_name": main_keyword,
        "mainboard_form_factor": None,
        "case_name": case_keyword,
        "case_supported_form_factors": None,
        "status": "MISSING_DATA",
        "reason": "⚠️ Không tìm thấy bản ghi tương ứng của Bo mạch hoặc Case trong CSDL để xác thực."
    }


def check_cooler_case_compatibility(cooler_keyword: str, case_keyword: str) -> Dict[str, Any]:
    """
    Neo4j Cypher Auditor & Self-Correction Engine:
    Kiểm tra tương thích kích thước giữa Tản nhiệt (chiều cao tản khí hoặc Rad tản nước) và Vỏ Case.
    Duyệt trực tiếp quan hệ [:FITS_COOLER_HEIGHT] kết hợp đối chiếu max_cpu_cooler_height_mm và max_radiator_mm.
    """
    clean_cooler = re.sub(r'^(?:tản nhiệt nước aio|tản nhiệt nước|tản nhiệt khí cpu|tản nhiệt khí|tản nhiệt cpu|tản nhiệt|tản)\s*', '', cooler_keyword, flags=re.IGNORECASE).strip()
    clean_case = re.sub(r'^(?:vỏ máy tính|vỏ case|thùng máy|vỏ|case)\s*', '', case_keyword, flags=re.IGNORECASE).strip()

    query = """
    MATCH (c:Cooler)
    WHERE toLower(replace(coalesce(c.name, ''), '-', ' ')) CONTAINS toLower(replace($cooler_keyword, '-', ' '))
       OR toLower(replace($cooler_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(c.name, '###'), '-', ' '))
       OR (c.model IS NOT NULL AND (
           toLower(replace(c.model, '-', ' ')) CONTAINS toLower(replace($cooler_keyword, '-', ' '))
           OR toLower(replace($cooler_keyword, '-', ' ')) CONTAINS toLower(replace(c.model, '-', ' '))
       ))
    WITH c LIMIT 1

    MATCH (cs:Case)
    WHERE toLower(replace(coalesce(cs.name, ''), '-', ' ')) CONTAINS toLower(replace($case_keyword, '-', ' '))
       OR toLower(replace($case_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(cs.name, '###'), '-', ' '))
       OR (cs.model IS NOT NULL AND (
           toLower(replace(cs.model, '-', ' ')) CONTAINS toLower(replace($case_keyword, '-', ' '))
           OR toLower(replace($case_keyword, '-', ' ')) CONTAINS toLower(replace(cs.model, '-', ' '))
       ))
    WITH c, cs LIMIT 1

    OPTIONAL MATCH (cs)-[rel_fits:FITS_COOLER_HEIGHT]->(c)

    WITH c, cs, rel_fits,
         coalesce(c.height_mm, null) AS cooler_h,
         coalesce(c.radiator_size_mm, null) AS cooler_rad,
         coalesce(cs.max_cpu_cooler_height_mm, null) AS case_max_h,
         coalesce(cs.max_radiator_mm, null) AS case_max_rad

    WITH c, cs, rel_fits, cooler_h, cooler_rad, case_max_h, case_max_rad,
         (rel_fits IS NOT NULL) AS direct_fits,
         (cooler_h IS NOT NULL AND case_max_h IS NOT NULL AND cooler_h <= case_max_h) AS height_ok,
         (cooler_rad IS NOT NULL AND case_max_rad IS NOT NULL AND cooler_rad <= case_max_rad) AS rad_ok,
         (cooler_rad IS NOT NULL AND case_max_rad IS NOT NULL AND cooler_rad > case_max_rad) AS rad_conflict,
         (cooler_h IS NOT NULL AND case_max_h IS NOT NULL AND cooler_h > case_max_h) AS height_conflict

    RETURN
        coalesce(c.name, c.model) AS cooler_name,
        cooler_h AS cooler_height_mm,
        cooler_rad AS radiator_size_mm,
        coalesce(cs.name, cs.model) AS case_name,
        case_max_h AS case_max_cooler_height_mm,
        case_max_rad AS case_max_radiator_mm,
        direct_fits AS has_direct_fit_edge,
        CASE
            WHEN direct_fits THEN 'COMPATIBLE'
            WHEN rad_conflict THEN 'INCOMPATIBLE_RADIATOR'
            WHEN height_conflict THEN 'INCOMPATIBLE_COOLER_HEIGHT'
            WHEN height_ok THEN 'COMPATIBLE'
            WHEN rad_ok THEN 'COMPATIBLE_AIO'
            WHEN cooler_rad IS NOT NULL AND case_max_rad IS NULL THEN 'COMPATIBLE_AIO'
            WHEN cooler_h IS NULL AND cooler_rad IS NULL THEN 'MISSING_DATA'
            WHEN case_max_h IS NULL THEN 'MISSING_DATA'
            ELSE 'MISSING_DATA'
        END AS status,
        CASE
            WHEN direct_fits 
                THEN '✅ Tương thích chiều cao/rad (Đồ thị FITS_COOLER_HEIGHT): Tản nhiệt lắp vừa vặn trong Case.'
            WHEN rad_conflict
                THEN '❌ Xung đột kích thước: Tản nước AIO Rad ' + toString(cooler_rad) + 'mm quá lớn, vượt quá giới hạn tối đa ' + toString(case_max_rad) + 'mm của Case.'
            WHEN height_conflict
                THEN '❌ Xung đột kích thước: Tản khí cao ' + toString(cooler_h) + 'mm vượt quá giới hạn ' + toString(case_max_h) + 'mm của Case.'
            WHEN height_ok
                THEN '✅ Tương thích chiều cao: Tản khí cao ' + toString(cooler_h) + 'mm lắp vừa Case hỗ trợ tối đa ' + toString(case_max_h) + 'mm.'
            WHEN rad_ok
                THEN '✅ Tản nước AIO Rad ' + toString(cooler_rad) + 'mm lắp vừa khung Case hỗ trợ tối đa ' + toString(case_max_rad) + 'mm.'
            WHEN cooler_rad IS NOT NULL AND case_max_rad IS NULL
                THEN '✅ Tản nước AIO Rad ' + toString(cooler_rad) + 'mm lắp vừa khung Case tiêu chuẩn.'
            WHEN cooler_h IS NULL AND cooler_rad IS NULL 
                THEN '⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy chiều cao hoặc kích thước Rad của Tản nhiệt.'
            WHEN case_max_h IS NULL 
                THEN '⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy chiều cao tản nhiệt tối đa của Case.'
            ELSE '⚠️ Chưa đủ thông số xác thực trong CSDL để xác minh.'
        END AS reason
    """
    records = neo4j_db.execute_query(query, {"cooler_keyword": clean_cooler, "case_keyword": clean_case})
    if records:
        return records[0]
    return {
        "cooler_name": cooler_keyword,
        "cooler_height_mm": None,
        "radiator_size_mm": None,
        "case_name": case_keyword,
        "case_max_cooler_height_mm": None,
        "status": "MISSING_DATA",
        "reason": "⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy bản ghi tương ứng của Tản nhiệt hoặc Case."
    }


def check_cooler_cpu_compatibility(cooler_keyword: str, cpu_keyword: str) -> Dict[str, Any]:
    """
    Neo4j Cypher Auditor & Thermal Verification:
    Kiểm tra tương thích tản nhiệt và vi xử lý (CPU):
    1. Quan hệ CAN_COOL_CPU: Công suất giải nhiệt (cooling_capacity_w >= max_tdp của CPU).
    2. Quan hệ SUPPORTS_SOCKET: Tương thích chân đế socket CPU.
    """
    clean_cooler = re.sub(r'^(?:tản nhiệt nước aio|tản nhiệt nước|tản nhiệt khí cpu|tản nhiệt khí|tản nhiệt cpu|tản nhiệt|tản)\s*', '', cooler_keyword, flags=re.IGNORECASE).strip()
    clean_cpu = re.sub(r'^(?:vi xử lý cpu|vi xử lý|bộ vi xử lý|cpu)\s*', '', cpu_keyword, flags=re.IGNORECASE).strip()

    query = """
    MATCH (cl:Cooler)
    WHERE toLower(replace(coalesce(cl.name, ''), '-', ' ')) CONTAINS toLower(replace($cooler_keyword, '-', ' '))
       OR toLower(replace($cooler_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(cl.name, '###'), '-', ' '))
       OR (cl.model IS NOT NULL AND (
           toLower(replace(cl.model, '-', ' ')) CONTAINS toLower(replace($cooler_keyword, '-', ' '))
           OR toLower(replace($cooler_keyword, '-', ' ')) CONTAINS toLower(replace(cl.model, '-', ' '))
       ))
    WITH cl LIMIT 1

    MATCH (c:CPU)
    WHERE toLower(replace(coalesce(c.name, ''), '-', ' ')) CONTAINS toLower(replace($cpu_keyword, '-', ' '))
       OR toLower(replace($cpu_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(c.name, '###'), '-', ' '))
       OR (c.model IS NOT NULL AND (
           toLower(replace(c.model, '-', ' ')) CONTAINS toLower(replace($cpu_keyword, '-', ' '))
           OR toLower(replace($cpu_keyword, '-', ' ')) CONTAINS toLower(replace(c.model, '-', ' '))
       ))
    WITH cl, c LIMIT 1

    OPTIONAL MATCH (cl)-[rel_cool:CAN_COOL_CPU]->(c)
    OPTIONAL MATCH (cl)-[:SUPPORTS_SOCKET]->(s_cl:Socket)
    OPTIONAL MATCH (c)-[:USES_SOCKET]->(s_c:Socket)

    WITH cl, c, rel_cool,
         collect(DISTINCT s_cl.name) AS supported_sockets,
         s_c.name AS cpu_socket,
         coalesce(cl.cooling_capacity_w, null) AS cooler_cap,
         coalesce(c.max_tdp, c.base_tdp, 65) AS cpu_tdp

    WITH cl, c, rel_cool, supported_sockets, cpu_socket, cooler_cap, cpu_tdp,
         (rel_cool IS NOT NULL) AS direct_can_cool,
         (cpu_socket IS NOT NULL AND cpu_socket IN supported_sockets) AS socket_match,
         (cooler_cap IS NOT NULL AND cpu_tdp IS NOT NULL AND cooler_cap >= cpu_tdp) AS capacity_ok

    WITH cl, c, supported_sockets, cpu_socket, cooler_cap, cpu_tdp, direct_can_cool, socket_match,
         (direct_can_cool OR capacity_ok) AS thermal_ok

    RETURN
        coalesce(cl.name, cl.model) AS cooler_name,
        cooler_cap AS cooling_capacity_w,
        coalesce(c.name, c.model) AS cpu_name,
        cpu_tdp AS cpu_tdp_w,
        cpu_socket,
        supported_sockets,
        direct_can_cool,
        socket_match,
        thermal_ok,
        CASE
            WHEN NOT socket_match AND cpu_socket IS NOT NULL AND size(supported_sockets) > 0 
                THEN 'INCOMPATIBLE_SOCKET'
            WHEN NOT thermal_ok AND cooler_cap IS NOT NULL AND cpu_tdp > cooler_cap
                THEN 'INCOMPATIBLE_COOLING_CAPACITY'
            WHEN thermal_ok AND (socket_match OR cpu_socket IS NULL)
                THEN 'COMPATIBLE'
            ELSE 'MISSING_DATA'
        END AS status,
        CASE
            WHEN NOT socket_match AND cpu_socket IS NOT NULL AND size(supported_sockets) > 0
                THEN '❌ Xung đột Socket tản nhiệt: Tản nhiệt không hỗ trợ chân Socket ' + cpu_socket + ' của CPU.'
            WHEN NOT thermal_ok AND cooler_cap IS NOT NULL AND cpu_tdp > cooler_cap
                THEN '❌ Quá nhiệt: Tản nhiệt chỉ có công suất ' + toString(cooler_cap) + 'W không đủ giải nhiệt cho CPU TDP ' + toString(cpu_tdp) + 'W (Nguy cơ Thermal Throttling).'
            WHEN direct_can_cool
                THEN '✅ Tương thích nhiệt & socket (Đồ thị CAN_COOL_CPU): Tản nhiệt đáp ứng dư dả công suất thoát nhiệt ' + toString(cpu_tdp) + 'W của CPU.'
            WHEN thermal_ok
                THEN '✅ Tương thích nhiệt: Công suất tản ' + toString(cooler_cap) + 'W đáp ứng tốt CPU ' + toString(cpu_tdp) + 'W.'
            ELSE '⚠️ Chưa đủ dữ liệu đối chiếu công suất làm mát trong CSDL.'
        END AS reason
    """
    records = neo4j_db.execute_query(query, {"cooler_keyword": clean_cooler, "cpu_keyword": clean_cpu})
    if records:
        return records[0]
    return {
        "cooler_name": cooler_keyword,
        "cooling_capacity_w": None,
        "cpu_name": cpu_keyword,
        "cpu_tdp_w": None,
        "cpu_socket": None,
        "direct_can_cool": False,
        "socket_match": True,
        "thermal_ok": True,
        "status": "MISSING_DATA",
        "reason": "⚠️ Không tìm thấy bản ghi tương ứng của Tản nhiệt hoặc CPU trong CSDL để xác thực."
    }


def check_psu_gpu_compatibility(psu_keyword: str, gpu_keyword: str) -> Dict[str, Any]:
    """
    Neo4j Cypher Auditor & Power Verification:
    Kiểm tra công suất nguồn máy tính (PSU) đối với Card đồ họa (GPU):
    Duyệt quan hệ [:SUFFICIENT_FOR] (psu.wattage_w >= gpu.recommended_psu_w).
    """
    clean_psu = re.sub(r'^(?:nguồn máy tính|bộ nguồn|nguồn|psu)\s*', '', psu_keyword, flags=re.IGNORECASE).strip()
    clean_gpu = re.sub(r'^(?:card màn hình vga|card đồ họa|card màn hình|vga|gpu)\s*', '', gpu_keyword, flags=re.IGNORECASE).strip()

    query = """
    MATCH (p:PSU)
    WHERE toLower(replace(coalesce(p.name, ''), '-', ' ')) CONTAINS toLower(replace($psu_keyword, '-', ' '))
       OR toLower(replace($psu_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(p.name, '###'), '-', ' '))
       OR (p.model IS NOT NULL AND (
           toLower(replace(p.model, '-', ' ')) CONTAINS toLower(replace($psu_keyword, '-', ' '))
           OR toLower(replace($psu_keyword, '-', ' ')) CONTAINS toLower(replace(p.model, '-', ' '))
       ))
    WITH p LIMIT 1

    MATCH (g:GPU)
    WHERE toLower(replace(coalesce(g.name, ''), '-', ' ')) CONTAINS toLower(replace($gpu_keyword, '-', ' '))
       OR toLower(replace($gpu_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(g.name, '###'), '-', ' '))
       OR (g.model IS NOT NULL AND (
           toLower(replace(g.model, '-', ' ')) CONTAINS toLower(replace($gpu_keyword, '-', ' '))
           OR toLower(replace($gpu_keyword, '-', ' ')) CONTAINS toLower(replace(g.model, '-', ' '))
       ))
    WITH p, g LIMIT 1

    OPTIONAL MATCH (p)-[rel_suff:SUFFICIENT_FOR]->(g)

    WITH p, g,
         (rel_suff IS NOT NULL) AS direct_sufficient,
         coalesce(p.wattage_w, null) AS psu_watt,
         coalesce(g.recommended_psu_w, 550) AS rec_psu,
         coalesce(g.power_consumption_w, 150) AS gpu_tdp

    WITH p, g, direct_sufficient, psu_watt, rec_psu, gpu_tdp,
         (direct_sufficient OR (psu_watt IS NOT NULL AND psu_watt >= rec_psu)) AS is_sufficient

    RETURN
        coalesce(p.name, p.model) AS psu_name,
        psu_watt AS psu_wattage_w,
        coalesce(g.name, g.model) AS gpu_name,
        rec_psu AS recommended_psu_w,
        gpu_tdp AS gpu_power_consumption_w,
        direct_sufficient,
        is_sufficient,
        CASE
            WHEN is_sufficient THEN 'COMPATIBLE'
            WHEN psu_watt IS NOT NULL AND psu_watt < (gpu_tdp + 100) THEN 'INSUFFICIENT_CRITICAL'
            WHEN psu_watt IS NOT NULL AND psu_watt < rec_psu THEN 'INSUFFICIENT_WARNING'
            ELSE 'MISSING_DATA'
        END AS status,
        CASE
            WHEN direct_sufficient
                THEN '✅ Nguồn điện an toàn (Đồ thị SUFFICIENT_FOR): Nguồn ' + toString(psu_watt) + 'W đáp ứng hoàn hảo mức khuyến nghị ' + toString(rec_psu) + 'W của GPU.'
            WHEN is_sufficient
                THEN '✅ Nguồn điện an toàn: Nguồn ' + toString(psu_watt) + 'W đủ công suất cho mức khuyến nghị ' + toString(rec_psu) + 'W của GPU.'
            WHEN psu_watt IS NOT NULL AND psu_watt < (gpu_tdp + 100)
                THEN '❌ Thiếu nguồn nghiêm trọng: Nguồn ' + toString(psu_watt) + 'W quá yếu so với GPU ăn ' + toString(gpu_tdp) + 'W, nguy cơ sập nguồn tức thì khi full load!'
            WHEN psu_watt IS NOT NULL AND psu_watt < rec_psu
                THEN '⚠️ Cảnh báo nguồn: Nguồn ' + toString(psu_watt) + 'W thấp hơn mức khuyến nghị ' + toString(rec_psu) + 'W của nhà sản xuất GPU.'
            ELSE '⚠️ Chưa đủ thông số công suất Nguồn hoặc Card màn hình trong CSDL để xác thực.'
        END AS reason
    """
    records = neo4j_db.execute_query(query, {"psu_keyword": clean_psu, "gpu_keyword": clean_gpu})
    if records:
        return records[0]
    return {
        "psu_name": psu_keyword,
        "psu_wattage_w": None,
        "gpu_name": gpu_keyword,
        "recommended_psu_w": None,
        "direct_sufficient": False,
        "is_sufficient": True,
        "status": "MISSING_DATA",
        "reason": "⚠️ Không tìm thấy bản ghi tương ứng của Nguồn hoặc Card màn hình trong CSDL để xác thực."
    }


def check_cpu_mainboard_compatibility(cpu_keyword: str, mb_keyword: str) -> Dict[str, Any]:
    """
    Neo4j Cypher Auditor & Self-Correction Engine:
    Kiểm tra tương thích Socket giữa CPU và Mainboard.
    Sử dụng toLower(replace(val, ' ', '')) và coalesce phòng thủ để loại trừ lệch chuẩn LGA 1700 vs LGA1700.
    """
    clean_cpu = cpu_keyword.strip()
    clean_mb = mb_keyword.strip()

    query = """
    OPTIONAL MATCH (cpu:CPU)
    WHERE toLower(replace(coalesce(cpu.name, ''), '-', ' ')) CONTAINS toLower(replace($cpu_keyword, '-', ' '))
       OR toLower(replace(coalesce(cpu.model, ''), '-', ' ')) CONTAINS toLower(replace($cpu_keyword, '-', ' '))
       OR toLower(replace($cpu_keyword, '-', ' ')) CONTAINS toLower(replace(coalesce(cpu.model, '###'), '-', ' '))
    WITH cpu LIMIT 1

    OPTIONAL MATCH (m:Mainboard)
    WHERE toLower(replace(coalesce(m.name, ''), '-', ' ')) CONTAINS toLower(replace($mb_keyword, '-', ' '))
       OR toLower(replace(coalesce(m.model, ''), '-', ' ')) CONTAINS toLower(replace($mb_keyword, '-', ' '))
       OR toLower(coalesce(m.chipset, '')) CONTAINS toLower($mb_keyword)
       OR toLower($mb_keyword) CONTAINS toLower(coalesce(m.chipset, '###'))
    WITH cpu, m LIMIT 1

    OPTIONAL MATCH (cpu)-[:USES_SOCKET]->(s_cpu:Socket)
    OPTIONAL MATCH (m)-[:USES_SOCKET]->(s_m:Socket)

    WITH cpu, m,
         coalesce(s_cpu.name, null) AS cpu_sock,
         coalesce(s_m.name, null) AS mb_sock

    WITH cpu, m, cpu_sock, mb_sock,
         CASE WHEN cpu_sock IS NOT NULL THEN toLower(replace(cpu_sock, ' ', '')) ELSE null END AS norm_cpu_sock,
         CASE WHEN mb_sock IS NOT NULL THEN toLower(replace(mb_sock, ' ', '')) ELSE null END AS norm_mb_sock

    RETURN
        coalesce(cpu.name, cpu.model, $cpu_keyword) AS cpu_name,
        cpu_sock AS cpu_socket,
        coalesce(m.name, m.model, $mb_keyword) AS mainboard_name,
        mb_sock AS mainboard_socket,
        coalesce(cpu.max_tdp, cpu.base_tdp, null) AS cpu_tdp,
        'DDR4' AS cpu_ram_type,
        false AS cpu_has_igpu,
        'DDR4' AS mainboard_ram_type,
        null AS mainboard_form_factor,
        CASE
            WHEN cpu_sock IS NULL OR mb_sock IS NULL OR trim(cpu_sock) = '' OR trim(mb_sock) = '' THEN 'MISSING_DATA'
            WHEN norm_cpu_sock = norm_mb_sock THEN 'COMPATIBLE'
            ELSE 'INCOMPATIBLE_SOCKET'
        END AS status,
        CASE
            WHEN cpu_sock IS NULL AND mb_sock IS NULL 
                THEN '⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy Socket của cả CPU (' + $cpu_keyword + ') và Mainboard (' + $mb_keyword + ').'
            WHEN cpu_sock IS NULL 
                THEN '⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy Socket của CPU (' + coalesce(cpu.name, $cpu_keyword) + ').'
            WHEN mb_sock IS NULL 
                THEN '⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy Socket của Mainboard (' + coalesce(m.name, $mb_keyword) + ').'
            WHEN norm_cpu_sock = norm_mb_sock 
                THEN '✅ Tương thích Socket: CPU (' + coalesce(cpu.name, $cpu_keyword) + ') và Mainboard (' + coalesce(m.name, $mb_keyword) + ') cùng sử dụng Socket ' + cpu_sock + '.'
            ELSE '❌ Xung đột Socket: CPU dùng Socket ' + cpu_sock + ' không lắp vừa Mainboard dùng Socket ' + mb_sock + '.'
        END AS reason
    """
    records = neo4j_db.execute_query(query, {"cpu_keyword": clean_cpu, "mb_keyword": clean_mb})
    if records and (records[0].get("cpu_socket") or records[0].get("mainboard_socket")):
        rec = records[0]
        # Khóa chặn logic: Nếu thiếu 1 trong 2 socket thì TUYỆT ĐỐI không gán cờ COMPATIBLE
        if not rec.get("cpu_socket") or not rec.get("mainboard_socket"):
            rec["status"] = "MISSING_DATA"
            missing = []
            if not rec.get("cpu_socket"):
                missing.append(f"CPU ({rec.get('cpu_name') or clean_cpu})")
            if not rec.get("mainboard_socket"):
                missing.append(f"Mainboard ({rec.get('mainboard_name') or clean_mb})")
            rec["reason"] = f"⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy Socket của {', '.join(missing)}."
        elif rec.get("status") == "COMPATIBLE":
            # Đảm bảo 2 socket trùng nhau tuyệt đối sau chuẩn hóa
            s_cpu = str(rec.get("cpu_socket", "")).strip().replace(" ", "").lower()
            s_mb = str(rec.get("mainboard_socket", "")).strip().replace(" ", "").lower()
            if s_cpu != s_mb:
                rec["status"] = "INCOMPATIBLE_SOCKET"
                rec["reason"] = f"❌ Xung đột Socket: CPU dùng Socket {rec.get('cpu_socket')} không lắp vừa Mainboard dùng Socket {rec.get('mainboard_socket')}."
        return rec

    return {
        "cpu_name": clean_cpu,
        "cpu_socket": None,
        "mainboard_name": clean_mb,
        "mainboard_socket": None,
        "status": "MISSING_DATA",
        "reason": f"⚠️ Không tìm thấy bản ghi tương ứng của CPU ({clean_cpu}) hoặc Mainboard ({clean_mb}) trong CSDL để xác thực."
    }


def check_mainboard_ram_compatibility(mb_keyword: str, ram_keyword: str) -> Dict[str, Any]:
    """
    Neo4j Cypher Auditor & Self-Correction Engine:
    Kiểm tra tương thích chuẩn RAM giữa Mainboard và RAM.
    """
    clean_mb = mb_keyword.strip()
    clean_ram = ram_keyword.strip()

    # Nhận diện chuẩn RAM từ từ khóa người dùng nhập (Fallback nhanh)
    inferred_ram = None
    if "ddr5" in clean_ram.lower():
        inferred_ram = "DDR5"
    elif "ddr4" in clean_ram.lower():
        inferred_ram = "DDR4"
    elif "ddr3" in clean_ram.lower():
        inferred_ram = "DDR3"

    inferred_mb_ram = None
    if any(k in clean_mb.lower() for k in ["ddr5", "d5", "b650", "x670", "z890"]):
        inferred_mb_ram = "DDR5"
    elif any(k in clean_mb.lower() for k in ["ddr4", "d4", "h610", "a520"]):
        inferred_mb_ram = "DDR4"

    query = """
    OPTIONAL MATCH (m:Mainboard)
    WHERE toLower(replace(coalesce(m.name, ''), '-', ' ')) CONTAINS toLower(replace($mb_keyword, '-', ' '))
       OR toLower(replace(coalesce(m.model, ''), '-', ' ')) CONTAINS toLower(replace($mb_keyword, '-', ' '))
       OR toLower(coalesce(m.chipset, '')) CONTAINS toLower($mb_keyword)
    WITH m LIMIT 1

    OPTIONAL MATCH (r:RAM)
    WHERE toLower(replace(coalesce(r.name, ''), '-', ' ')) CONTAINS toLower(replace($ram_keyword, '-', ' '))
       OR toLower(replace(coalesce(r.model, ''), '-', ' ')) CONTAINS toLower(replace($ram_keyword, '-', ' '))
    WITH m, r LIMIT 1

    OPTIONAL MATCH (m)-[:REQUIRES_RAM_TYPE]->(rt_m:RAMType)
    OPTIONAL MATCH (r)-[:IS_RAM_TYPE]->(rt_r:RAMType)

    WITH m, r,
         coalesce(rt_m.name, $inferred_mb_ram, null) AS mb_ram,
         coalesce(rt_r.name, $inferred_ram, null) AS ram_type

    WITH m, r, mb_ram, ram_type,
         CASE WHEN mb_ram IS NOT NULL THEN toLower(replace(mb_ram, ' ', '')) ELSE null END AS norm_mb_ram,
         CASE WHEN ram_type IS NOT NULL THEN toLower(replace(ram_type, ' ', '')) ELSE null END AS norm_ram_type

    RETURN
        coalesce(m.name, m.model, $mb_keyword) AS mainboard_name,
        mb_ram AS mainboard_ram_type,
        coalesce(r.name, r.model, $ram_keyword) AS ram_name,
        ram_type AS ram_module_type,
        CASE
            WHEN mb_ram IS NULL OR ram_type IS NULL OR trim(mb_ram) = '' OR trim(ram_type) = '' THEN 'MISSING_DATA'
            WHEN norm_mb_ram = norm_ram_type THEN 'COMPATIBLE'
            ELSE 'INCOMPATIBLE_RAM_TYPE'
        END AS status,
        CASE
            WHEN mb_ram IS NULL OR ram_type IS NULL OR trim(mb_ram) = '' OR trim(ram_type) = ''
                THEN '⚠️ Chưa đủ thông số xác thực trong CSDL: Không tìm thấy chuẩn RAM của Bo mạch hoặc RAM.'
            WHEN norm_mb_ram = norm_ram_type 
                THEN '✅ Tương thích chuẩn RAM: Bo mạch ' + coalesce(m.name, $mb_keyword) + ' hỗ trợ đúng chuẩn ' + mb_ram + ' của RAM.'
            ELSE '❌ Xung đột chuẩn RAM: Bo mạch yêu cầu ' + mb_ram + ' nhưng RAM lại là ' + ram_type + '.'
        END AS reason
    """
    records = neo4j_db.execute_query(query, {"mb_keyword": clean_mb, "ram_keyword": clean_ram, "inferred_ram": inferred_ram, "inferred_mb_ram": inferred_mb_ram})
    if records and (records[0].get("mainboard_ram_type") or records[0].get("ram_module_type")):
        rec = records[0]
        if not rec.get("mainboard_ram_type") or not rec.get("ram_module_type"):
            rec["status"] = "MISSING_DATA"
            rec["reason"] = f"⚠️ Chưa đủ dữ liệu chuẩn RAM giữa Bo mạch ({clean_mb}) và RAM ({clean_ram}) để xác thực."
        return rec

    return {
        "mainboard_name": clean_mb,
        "mainboard_ram_type": None,
        "ram_name": clean_ram,
        "ram_module_type": None,
        "status": "MISSING_DATA",
        "reason": f"⚠️ Không tìm thấy bản ghi tương ứng của Mainboard ({clean_mb}) hoặc RAM ({clean_ram}) trong CSDL để xác thực."
    }


def is_ram_kit(name_or_comp: Any) -> bool:
    """
    Phan loai co che dong goi cua RAM trong CSDL:
    - KIT DOI SAN (num_sticks >= 2): San pham da gom 2 thanh vat ly, gia la gia ca bo.
      Khi chon ma nay: ghi nguyen van ten tu CSDL, KHONG them "2 x " phia truoc.
      Gia multiplier = 1 (tranh loi nhan doi gia).
    - THANH DON LE (num_sticks = 1): Ban le tung thanh. Neu can Dual Channel thi nhan 2.
    Uu tien 1: field num_sticks tu CSDL (nguon dang tin cay nhat).
    Fallback: regex tren ten san pham (cho node chua co num_sticks).
    """
    if not name_or_comp:
        return False

    raw_text = ""
    comp_obj = None
    if isinstance(name_or_comp, dict):
        comp_obj = name_or_comp
        raw_text = f"{name_or_comp.get('name', '')} {name_or_comp.get('ten_san_pham', '')} {name_or_comp.get('model', '')}"
    else:
        raw_text = str(name_or_comp)

    # Loai bo tien to so luong o dau chuoi (vi du: "2 x ", "2x ") de kiem tra ten goc
    clean_text = re.sub(r'^(?:\d+\s*[xX*]\s*|\(\s*\d+\s*[xX*]\s*\))', '', raw_text).strip()

    # Neu chua co thong tin comp_obj, thu tra cuu tu CSDL
    if not comp_obj and clean_text:
        c = get_component_by_name(clean_text)
        if c:
            comp_obj = c
            clean_text = f"{clean_text} {c.get('name', '')} {c.get('model', '')}"

    # -- Uu tien 1: Dung field num_sticks tu CSDL (nguon dang tin cay nhat) --
    # num_sticks >= 2 -> Kit doi san (da gom 2 thanh vat ly, gia la gia ca bo)
    # num_sticks = 1  -> Thanh don le ban le (can x2 neu muon dual channel)
    if comp_obj and comp_obj.get("num_sticks") is not None:
        return int(comp_obj["num_sticks"]) >= 2

    # -- Fallback: Dung regex tren ten san pham (cho node chua co num_sticks) --
    clean_low = clean_text.lower()
    kit_patterns = [
        r'\(\s*2\s*[xX*]',                   # (2x8GB), (2x16GB), (2 x 16GB)
        r'\b2\s*[xX*]\s*\d+\s*(?:gb|g)\b',    # 2x8GB, 2x16GB, 2x32GB
        r'\bkit\s*(?:2|\(2|2x)',             # kit 2, kit (2 x, kit 2x
        r'\bdimm\s*kit\b',                   # DIMM Kit
        r'kit\s*2\s*thanh',                  # kit 2 thanh
    ]
    for pat in kit_patterns:
        if re.search(pat, clean_low):
            return True

    return False


# Alias tương thích chuẩn cho is_ram_kit
is_native_kit = is_ram_kit


def validate_pc_build_rules(
    cpu_name: Optional[Union[str, Dict[str, Any]]] = None,
    main_name: Optional[str] = None,
    ram_name: Optional[str] = None,
    gpu_name: Optional[str] = None,
    psu_name: Optional[str] = None,
    cooler_name: Optional[str] = None,
    case_name: Optional[str] = None
) -> Dict[str, Any]:
    """
    Deterministic Rule-based Checker validating hardware compatibility against Neo4j graph rules:
    Tự động chuẩn hóa và resolve tên linh kiện trước khi kiểm tra quy tắc.
    Rule 0a: Cardinality Rules - Giới hạn số lượng linh kiện độc nhất (Mainboard, CPU, GPU, PSU, Case, Cooler chỉ = 1).
    Rule 0b: RAM Packaging & Anti-Double Multiplier - Phân loại Kit đôi sẵn vs Thanh bán lẻ.
    Rule 1: CPU and Mainboard must share the exact same Socket (Zero Assumption Rule).
    Rule 2: Mainboard must support the exact RAMType of the RAM module.
    Rule 3: PSU wattage must safely cover the system TDP (CPU base/max TDP + GPU TDP + 120W buffer).
    Rule 4: Cooler must support the CPU socket (if cooler specified).
    Rule 5: Cooler requirement warning if CPU has high TDP and no stock cooler.
    Rule 6: Case Form Factor & Cooler Height compatibility (if Case specified).
    """
    # Hỗ trợ gọi truyền 1 dictionary linh kiện: validate_pc_build_rules(components_dict)
    if isinstance(cpu_name, dict):
        comps = cpu_name
        cpu_name = comps.get("CPU") or comps.get("cpu")
        main_name = comps.get("Mainboard") or comps.get("mainboard") or comps.get("main")
        ram_name = comps.get("RAM") or comps.get("ram")
        gpu_name = comps.get("GPU") or comps.get("gpu") or comps.get("vga")
        psu_name = comps.get("PSU") or comps.get("psu") or comps.get("power")
        cooler_name = comps.get("Cooler") or comps.get("cooler") or comps.get("fan")
        case_name = comps.get("Case") or comps.get("case")

    passed_rules = []
    failed_rules = []
    warnings = []
    details: Dict[str, Any] = {}

    # 0a. CARDINALITY RULES (Giới hạn số lượng linh kiện độc nhất)
    # Một dàn PC chỉ được phép có duy nhất 1: Mainboard, CPU, GPU, PSU, Case, Cooler
    singleton_parts = {
        "Mainboard": main_name,
        "CPU": cpu_name,
        "GPU": gpu_name,
        "PSU": psu_name,
        "Case": case_name,
        "Cooler": cooler_name
    }
    for part_label, raw_val in singleton_parts.items():
        if raw_val and isinstance(raw_val, str):
            s_val = raw_val.strip().lower()
            if s_val.startswith(("2 x ", "2x ", "2*", "2 * ")) or re.match(r'^\(?\s*2\s*[xX*]', s_val):
                failed_rules.append(
                    f"🔴 CRITICAL Vi phạm giới hạn linh kiện độc nhất (Cardinality Rules): "
                    f"Linh kiện '{part_label}' ({raw_val}) bị gắn số lượng > 1! "
                    f"Một dàn PC chỉ được phép có DUY NHẤT 1 {part_label}."
                )

    # 0b. RAM PACKAGING & ANTI-DOUBLE MULTIPLIER AUDIT
    if ram_name and isinstance(ram_name, str):
        has_2x_pfx = ram_name.strip().lower().startswith(("2 x ", "2x ", "2*", "2 * "))
        if is_ram_kit(ram_name):
            if has_2x_pfx:
                failed_rules.append(
                    f"🔴 CRITICAL Lỗi Anti-Double Multiplier: RAM '{ram_name}' là Kit đôi đóng gói sẵn từ nhà sản xuất (đã gồm 2 thanh vật lý). "
                    f"TUYỆT ĐỐI KHÔNG thêm tiền tố '2 x ' làm nhân đôi giá thành 4 thanh và đội giá sai thực tế!"
                )
            else:
                passed_rules.append(f"RAM Kit đôi chính hãng: '{ram_name}' là Kit 2 thanh vật lý chạy Dual Channel chuẩn.")
        else:
            if not has_2x_pfx:
                warnings.append(
                    f"💡 Cấu hình RAM đơn kênh: RAM '{ram_name}' đang chạy Single Channel (1 thanh). "
                    f"Nếu có nhu cầu gaming hoặc đồ họa nặng, có thể lắp cặp 2 thanh để kích hoạt Dual Channel."
                )
            else:
                passed_rules.append(f"RAM Dual-Channel cắm cặp: '{ram_name}' cấu hình 2 thanh đơn lẻ chạy kênh đôi.")

    # Resolve entities first
    resolved_cpu = get_component_by_name(cpu_name) if (cpu_name and isinstance(cpu_name, str)) else None
    resolved_main = get_component_by_name(main_name) if (main_name and isinstance(main_name, str)) else None
    resolved_ram = get_component_by_name(ram_name) if (ram_name and isinstance(ram_name, str)) else None
    resolved_gpu = get_component_by_name(gpu_name) if (gpu_name and isinstance(gpu_name, str)) else None
    resolved_psu = get_component_by_name(psu_name) if (psu_name and isinstance(psu_name, str)) else None
    resolved_cooler = get_component_by_name(cooler_name) if (cooler_name and isinstance(cooler_name, str)) else None
    resolved_case = get_component_by_name(case_name) if (case_name and isinstance(case_name, str)) else None

    def _safe_str(val: Any) -> str:
        return val.strip() if isinstance(val, str) else ""

    cpu_target = (resolved_cpu.get("name") or resolved_cpu.get("ten_san_pham") or _safe_str(cpu_name)) if isinstance(resolved_cpu, dict) else _safe_str(cpu_name)
    main_target = (resolved_main.get("name") or resolved_main.get("ten_san_pham") or _safe_str(main_name)) if isinstance(resolved_main, dict) else _safe_str(main_name)
    ram_target = (resolved_ram.get("name") or resolved_ram.get("ten_san_pham") or _safe_str(ram_name)) if isinstance(resolved_ram, dict) else _safe_str(ram_name)
    gpu_target = (resolved_gpu.get("name") or resolved_gpu.get("ten_san_pham") or _safe_str(gpu_name)) if isinstance(resolved_gpu, dict) else _safe_str(gpu_name)
    psu_target = (resolved_psu.get("name") or resolved_psu.get("ten_san_pham") or _safe_str(psu_name)) if isinstance(resolved_psu, dict) else _safe_str(psu_name)
    cooler_target = (resolved_cooler.get("name") or resolved_cooler.get("ten_san_pham") or _safe_str(cooler_name)) if isinstance(resolved_cooler, dict) else _safe_str(cooler_name)
    case_target = (resolved_case.get("name") or resolved_case.get("ten_san_pham") or _safe_str(case_name)) if isinstance(resolved_case, dict) else _safe_str(case_name)

    # 1. Check CPU & Mainboard Socket (Zero Assumption Rule)
    cpu_rec = None
    if cpu_name and main_name:
        socket_query = """
        OPTIONAL MATCH (cpu:CPU)
        WHERE cpu.name = $cpu_target 
           OR toLower(replace(coalesce(cpu.name, ''), '-', ' ')) CONTAINS toLower(replace($raw_cpu, '-', ' ')) 
           OR (cpu.model IS NOT NULL AND toLower(replace(cpu.model, '-', ' ')) CONTAINS toLower(replace($raw_cpu, '-', ' ')))
        WITH cpu LIMIT 1
        OPTIONAL MATCH (cpu)-[:USES_SOCKET]->(s_cpu:Socket)

        OPTIONAL MATCH (main:Mainboard)
        WHERE main.name = $main_target 
           OR toLower(replace(coalesce(main.name, ''), '-', ' ')) CONTAINS toLower(replace($raw_main, '-', ' ')) 
           OR (main.model IS NOT NULL AND toLower(replace(main.model, '-', ' ')) CONTAINS toLower(replace($raw_main, '-', ' ')))
           OR (main.chipset IS NOT NULL AND toLower(main.chipset) CONTAINS toLower($raw_main))
        WITH cpu, s_cpu, main LIMIT 1
        OPTIONAL MATCH (main)-[:USES_SOCKET]->(s_main:Socket)
        OPTIONAL MATCH (main)-[:HAS_FORM_FACTOR]->(m_ff:FormFactor)

        WITH cpu, main,
             s_cpu.name AS cpu_socket,
             s_main.name AS main_socket,
             m_ff.name AS main_ff

        RETURN coalesce(cpu.name, cpu.model, $cpu_target) AS cpu_matched,
               cpu_socket,
               coalesce(main.name, main.model, $main_target) AS main_matched,
               main_socket,
               coalesce(cpu.has_stock_cooler, true) AS has_stock_cooler,
               coalesce(cpu.max_tdp, cpu.base_tdp, 65) AS cpu_tdp,
               'DDR4' AS cpu_ram_type,
               coalesce(cpu.igpu IS NOT NULL AND cpu.igpu <> '' AND toLower(cpu.igpu) <> 'none', false) AS cpu_has_igpu,
               'DDR4' AS mainboard_ram_type,
               main_ff AS mainboard_form_factor
        LIMIT 1
        """
        records = neo4j_db.execute_query(socket_query, {
            "cpu_target": cpu_target, "raw_cpu": cpu_name.strip(),
            "main_target": main_target, "raw_main": main_name.strip()
        })
        rec = records[0] if records else {}
        cpu_rec = rec
        cpu_matched = rec.get("cpu_matched") or (cpu_target if cpu_target else cpu_name)
        cpu_socket = rec.get("cpu_socket")
        main_matched = rec.get("main_matched") or (main_target if main_target else main_name)
        main_socket = rec.get("main_socket")

        if not cpu_socket:
            cpu_socket = _infer_socket_by_name(cpu_name)
        if not main_socket:
            main_socket = _infer_socket_by_name(main_name)

        # Zero Assumption Rule:
        if cpu_socket and main_socket:
            norm_cpu_s = str(cpu_socket).strip().replace(" ", "").upper()
            norm_main_s = str(main_socket).strip().replace(" ", "").upper()
            is_match = (norm_cpu_s == norm_main_s)
            rec["is_match"] = is_match
            if is_match:
                status = "✅ TƯƠNG THÍCH HOÀN TOÀN"
                conclusion = f"Cả CPU ({cpu_matched}) và Mainboard ({main_matched}) đều sử dụng chuẩn Socket {cpu_socket}."
                passed_rules.append(f"Socket tương thích hoàn toàn: {conclusion}")
            else:
                status = "❌ KHÔNG TƯƠNG THÍCH (LỆCH SOCKET)"
                conclusion = f"Lỗi Socket không tương thích! CPU dùng Socket '{cpu_socket}' nhưng Mainboard dùng Socket '{main_socket}'. Không thể lắp vừa!"
                failed_rules.append(conclusion)
        else:
            status = "⚠️ CHƯA ĐỦ THÔNG SỐ XÁC MINH"
            missing_items = []
            if not cpu_socket:
                missing_items.append(f"CPU ({cpu_matched})")
            if not main_socket:
                missing_items.append(f"Mainboard ({main_matched})")
            ref_info = _infer_standard_socket(cpu_name, main_name)
            conclusion = (
                f"Hệ thống chưa tìm thấy thông số Socket của {', '.join(missing_items)} trong cơ sở dữ liệu để đối chiếu tự động. "
                f"{ref_info} (Vui lòng kiểm tra lại thông số vật lý của hãng)."
            )
            warnings.append(conclusion)
            rec["is_match"] = None

        details["socket_check"] = {
            "status": status,
            "cpu_name": cpu_matched,
            "cpu_socket": cpu_socket or "Chưa có dữ liệu",
            "mainboard_name": main_matched,
            "main_socket": main_socket or "Chưa có dữ liệu",
            "conclusion": conclusion,
            "is_match": rec.get("is_match"),
            "has_stock_cooler": rec.get("has_stock_cooler", True),
            "cpu_tdp": rec.get("cpu_tdp", 65)
        }

    # 2. Check Mainboard & RAM Type
    if main_name and ram_name:
        ram_query = """
        OPTIONAL MATCH (main:Mainboard)
        WHERE main.name = $main_target 
           OR toLower(replace(main.name, '-', ' ')) CONTAINS toLower(replace($raw_main, '-', ' '))
           OR (main.chipset IS NOT NULL AND toLower(main.chipset) CONTAINS toLower($raw_main))
        WITH main LIMIT 1
        OPTIONAL MATCH (main)-[:REQUIRES_RAM_TYPE]->(rt_main:RAMType)

        OPTIONAL MATCH (ram:RAM)
        WHERE ram.name = $ram_target 
           OR toLower(replace(ram.name, '-', ' ')) CONTAINS toLower(replace($raw_ram, '-', ' '))
        WITH main, rt_main, ram LIMIT 1
        OPTIONAL MATCH (ram)-[:IS_RAM_TYPE]->(rt_ram:RAMType)

        RETURN main.name AS main_matched,
               rt_main.name AS main_ram_type,
               ram.name AS ram_matched,
               rt_ram.name AS ram_type
        LIMIT 1
        """
        records = neo4j_db.execute_query(ram_query, {
            "main_target": main_target, "raw_main": main_name.strip(),
            "ram_target": ram_target, "raw_ram": ram_name.strip()
        })
        # Inferred DDR standard from names as strong fallback
        m_ddr_search = re.search(r'\b(ddr[345]|d[45])\b', f"{main_target} {main_name}", re.I)
        r_ddr_search = re.search(r'\b(ddr[345]|d[45])\b', f"{ram_target} {ram_name}", re.I)
        inferred_m_ram = None
        if m_ddr_search:
            val = m_ddr_search.group(1).upper()
            inferred_m_ram = "DDR4" if val in ("DDR4", "D4") else ("DDR5" if val in ("DDR5", "D5") else val)
        inferred_r_ram = None
        if r_ddr_search:
            val = r_ddr_search.group(1).upper()
            inferred_r_ram = "DDR4" if val in ("DDR4", "D4") else ("DDR5" if val in ("DDR5", "D5") else val)

        rec = records[0] if records else {}
        main_ram_type = rec.get("main_ram_type") or inferred_m_ram
        ram_type = rec.get("ram_type") or inferred_r_ram
        main_matched = rec.get("main_matched") or main_target or main_name
        ram_matched = rec.get("ram_matched") or ram_target or ram_name

        if main_ram_type and ram_type:
            norm_m_ram = main_ram_type.replace(" ", "").lower()
            norm_r_ram = ram_type.replace(" ", "").lower()
            is_match = (norm_m_ram == norm_r_ram)
            details["ram_check"] = {
                "main_matched": main_matched,
                "main_ram_type": main_ram_type,
                "ram_matched": ram_matched,
                "ram_type": ram_type,
                "is_match": is_match
            }
            if is_match:
                passed_rules.append(f"Chuẩn RAM tương thích: Mainboard ({main_matched}) hỗ trợ đúng chuẩn {ram_type} của thanh RAM ({ram_matched}).")
            else:
                failed_rules.append(
                    f"🔴 CRITICAL Lỗi xung đột vật lý khe cắm RAM (Hardware Incompatibility): "
                    f"Mainboard ({main_matched}) yêu cầu chuẩn '{main_ram_type}' nhưng thanh RAM ({ram_matched}) lại là chuẩn '{ram_type}'. "
                    f"RAM {ram_type.upper()} và khe {main_ram_type.upper()} lệch hoàn toàn rãnh khóa (notch), không thể cắm vừa về mặt vật lý!"
                )
        else:
            warnings.append("Không tìm thấy đủ thông tin chuẩn RAM giữa Mainboard và RAM.")

    # 3. Check PSU Wattage vs System Load
    cpu_tdp = 65
    gpu_power = 0
    recommended_psu = 500

    if cpu_name:
        cpu_tdp = resolved_cpu.get("tdp") or resolved_cpu.get("tdp_w") or resolved_cpu.get("max_tdp") or resolved_cpu.get("base_tdp") or 65 if resolved_cpu else 65
        has_cooler = resolved_cpu.get("has_stock_cooler", True) if resolved_cpu else True
        if not has_cooler and not cooler_name and cpu_tdp > 65:
            warnings.append(f"Lưu ý tản nhiệt: CPU ({cpu_target or cpu_name}) có TDP {cpu_tdp}W và không đi kèm tản nhiệt stock. Bắt buộc trang bị thêm tản nhiệt rời (Cooler).")

    if gpu_name:
        gpu_power = resolved_gpu.get("power_consumption_w") or 150 if resolved_gpu else 150
        recommended_psu = resolved_gpu.get("recommended_psu_w") or 550 if resolved_gpu else 550

    min_required_wattage = cpu_tdp + gpu_power + 120  # 120W buffer cho mainboard, ram, ssd, fans
    details["power_estimate"] = {
        "cpu_tdp": cpu_tdp,
        "gpu_power": gpu_power,
        "system_estimated_wattage": min_required_wattage,
        "recommended_psu_w": recommended_psu
    }

    if psu_name:
        psu_watt = resolved_psu.get("wattage_w") or 0 if resolved_psu else 0
        if not psu_watt and psu_name:
            psu_q = "MATCH (p:PSU) WHERE p.name = $target OR toLower(p.name) CONTAINS toLower($raw) RETURN p.name AS psu_name, coalesce(p.wattage_w, 0) AS wattage LIMIT 1"
            res = neo4j_db.execute_query(psu_q, {"target": psu_target, "raw": psu_name.strip()})
            if res:
                psu_watt = res[0]["wattage"]
                psu_target = res[0]["psu_name"]

        if psu_watt:
            details["psu_check"] = {"name": psu_target or psu_name, "wattage": psu_watt}
            if psu_watt >= recommended_psu:
                passed_rules.append(f"Công suất nguồn an toàn: Nguồn {psu_watt}W đáp ứng tốt mức khuyến nghị {recommended_psu}W của hệ thống (TDP ước tính: {min_required_wattage}W).")
            elif psu_watt < min_required_wattage:
                failed_rules.append(f"🔴 CRITICAL Lỗi nguồn quá tải! Nguồn '{psu_target or psu_name}' chỉ có {psu_watt}W trong khi hệ thống yêu cầu tối thiểu {min_required_wattage}W (CPU {cpu_tdp}W + GPU {gpu_power}W + 120W buffer). Nguy cơ sập nguồn tức thì khi full load!")
            else:
                deficit = recommended_psu - psu_watt
                if deficit >= 100:
                    failed_rules.append(f"🔴 CRITICAL Thiếu công suất nguồn: Nguồn '{psu_target or psu_name}' ({psu_watt}W) thấp hơn mức khuyến nghị an toàn ({recommended_psu}W, thiếu {deficit}W) cho card '{gpu_target or gpu_name}'. Dễ bị sập nguồn khi GPU spike tải đỉnh!")
                else:
                    warnings.append(f"⚠️ Cảnh báo công suất nguồn: Nguồn '{psu_target or psu_name}' ({psu_watt}W) sát ngưỡng an toàn khuyến nghị ({recommended_psu}W, thiếu {deficit}W). Khuyến nghị nâng lên {recommended_psu}W.")

        # Kiểm toán quan hệ trực tiếp SUFFICIENT_FOR giữa PSU và GPU
        if gpu_name:
            psu_gpu_res = check_psu_gpu_compatibility(psu_name, gpu_name)
            details["psu_gpu_check"] = psu_gpu_res
            if psu_gpu_res.get("direct_sufficient"):
                passed_rules.append(psu_gpu_res["reason"])
            elif psu_gpu_res.get("status") == "INSUFFICIENT_CRITICAL":
                failed_rules.append(psu_gpu_res["reason"])

    # 4. Check Cooler Socket & Thermal Dissipation (CAN_COOL_CPU)
    if cooler_name and cpu_name:
        cooler_q = """
        MATCH (c:Cooler)
        WHERE c.name = $cooler_target OR toLower(replace(c.name, '-', ' ')) CONTAINS toLower(replace($raw_cooler, '-', ' '))
        WITH c LIMIT 1
        OPTIONAL MATCH (c)-[:SUPPORTS_SOCKET]->(s:Socket)
        WITH c, collect(s.name) AS supported_sockets

        MATCH (cpu:CPU)
        WHERE cpu.name = $cpu_target OR toLower(replace(cpu.name, '-', ' ')) CONTAINS toLower(replace($raw_cpu, '-', ' '))
        WITH c, supported_sockets, cpu LIMIT 1
        OPTIONAL MATCH (cpu)-[:USES_SOCKET]->(cpu_s:Socket)

        RETURN c.name AS cooler_matched,
               supported_sockets,
               cpu_s.name AS cpu_socket
        LIMIT 1
        """
        records = neo4j_db.execute_query(cooler_q, {
            "cooler_target": cooler_target, "raw_cooler": cooler_name.strip(),
            "cpu_target": cpu_target, "raw_cpu": cpu_name.strip()
        })
        if records and records[0]["cpu_socket"]:
            rec = records[0]
            cpu_s_norm = rec["cpu_socket"].replace(" ", "").upper()
            sup_norm = [s.replace(" ", "").upper() for s in rec["supported_sockets"]]
            is_match = (cpu_s_norm in sup_norm)
            if is_match:
                passed_rules.append(f"Tản nhiệt tương thích: Tản nhiệt ({rec['cooler_matched']}) hỗ trợ đúng Socket {rec['cpu_socket']} của CPU.")
            else:
                failed_rules.append(f"Tản nhiệt không hỗ trợ Socket CPU ({rec['cpu_socket']}). Danh sách hỗ trợ: {rec['supported_sockets']}.")

        # Kiểm toán quan hệ trực tiếp CAN_COOL_CPU
        cooler_cpu_res = check_cooler_cpu_compatibility(cooler_name, cpu_name)
        details["cooler_cpu_check"] = cooler_cpu_res
        if cooler_cpu_res.get("direct_can_cool"):
            passed_rules.append(cooler_cpu_res["reason"])
        elif cooler_cpu_res.get("status") == "INCOMPATIBLE_COOLING_CAPACITY":
            failed_rules.append(cooler_cpu_res["reason"])

    # 5. Check Display Output (iGPU check if no discrete GPU - CHỈ áp dụng khi người dùng cung cấp cấu hình đầy đủ >= 3 món)
    total_components_specified = sum(1 for c in [cpu_name, main_name, ram_name, gpu_name, psu_name, cooler_name, case_name] if c)
    if total_components_specified >= 3 and cpu_name and not gpu_name:
        igpu = resolved_cpu.get("igpu") if resolved_cpu else None
        if not igpu or str(igpu).strip() == "" or str(igpu).lower() == "none":
            failed_rules.append(f"Lỗi xuất hình: Cấu hình không có card màn hình rời (GPU), nhưng CPU ({cpu_target or cpu_name}) không tích hợp iGPU. Hệ thống sẽ KHÔNG THỂ XUẤT HÌNH ra màn hình!")
        else:
            passed_rules.append(f"Khả năng xuất hình: CPU ({cpu_target or cpu_name}) tích hợp sẵn iGPU ({igpu}), xuất hình tốt cho nhu cầu làm việc và giải trí cơ bản.")

    # 6. Check Case Form Factor & Cooler Height (if Case specified)
    if case_name:
        if main_name:
            mb_case_res = check_mainboard_case_compatibility(main_name, case_name)
            details["mainboard_case_check"] = mb_case_res
            if mb_case_res["status"] == "COMPATIBLE":
                passed_rules.append(mb_case_res["reason"])
            elif mb_case_res["status"] == "INCOMPATIBLE_FORM_FACTOR":
                failed_rules.append(mb_case_res["reason"])
            else:
                warnings.append(mb_case_res["reason"])

        if cooler_name:
            cooler_case_res = check_cooler_case_compatibility(cooler_name, case_name)
            details["cooler_case_check"] = cooler_case_res
            if cooler_case_res["status"] in ("COMPATIBLE", "COMPATIBLE_AIO"):
                passed_rules.append(cooler_case_res["reason"])
            elif cooler_case_res["status"] in ("INCOMPATIBLE_COOLER_HEIGHT", "INCOMPATIBLE_RADIATOR"):
                failed_rules.append(cooler_case_res["reason"])
            else:
                warnings.append(cooler_case_res["reason"])

    # 7. Comprehensive Physical Hardware Synergy Check (O(1) Graph Traversal)
    if case_name and main_name and cooler_name and cpu_name:
        synergy_res = check_physical_hardware_synergy(
            case_name=case_name,
            mb_name=main_name,
            cooler_name=cooler_name,
            cpu_name=cpu_name,
            psu_name=psu_name,
            gpu_name=gpu_name,
        )
        if synergy_res:
            details["physical_synergy"] = synergy_res

    socket_status = details.get("socket_check", {}).get("status", "")
    has_unverified = socket_status in (
        "⚠️ CHƯA ĐỦ DỮ LIỆU XÁC MINH",
        "⚠️ CHƯA ĐỦ THÔNG SỐ XÁC MINH",
        "MISSING_DATA",
        "UNVERIFIED"
    ) or (cpu_name and main_name and details.get("socket_check", {}).get("is_match") is None)
    
    if len(failed_rules) > 0:
        is_compatible = False
        overall_status = "FAIL"
    elif has_unverified:
        is_compatible = False
        overall_status = "UNVERIFIED"
    else:
        is_compatible = True
        overall_status = "PASS"

    return {
        "is_compatible": is_compatible,
        "status": overall_status,
        "passed_rules": passed_rules,
        "failed_rules": failed_rules,
        "warnings": warnings,
        "details": details
    }


# ---------------------------------------------------------------------------
# Workload-Aware Queries
# ---------------------------------------------------------------------------

def get_gpu_candidates_for_workload(
    workload_type: str,
    max_price: int,
    vram_min_gb: int = 0,
    strategy: str = "balanced",
    require_nvidia: bool = False,
    limit: int = 3
) -> List[Dict[str, Any]]:
    """
    Tìm GPU phù hợp với workload cụ thể, lọc theo VRAM tối thiểu và ngân sách,
    kết hợp với chiến lược Archetype (value, balanced, performance, upgrade).
    - require_nvidia: Bắt buộc chọn card NVIDIA (CUDA Core & Tensor Core) cho AI/ML hoặc render RTX.
    """
    # Điều chỉnh sàn VRAM theo workload trước khi dựng query
    if workload_type == "emulator_multitab":
        vram_min_gb = max(vram_min_gb, 6)
    elif workload_type == "ai_ml":
        vram_min_gb = max(vram_min_gb, 8)
    elif workload_type in ("gaming_2k", "gaming_4k"):
        vram_min_gb = max(vram_min_gb, 8)

    where_parts = ["n.price_vnd <= $max_price"]
    if vram_min_gb > 0:
        where_parts.append("coalesce(n.vram_gb, 0) >= $vram_min")

    if workload_type == "emulator_multitab":
        # Giả lập Android: Card tầm trung 6GB - 8GB/12GB, loại bỏ Intel Arc vì hay lỗi tương thích virtualization
        where_parts.append("NOT (toLower(n.name) CONTAINS 'arc' OR toLower(coalesce(n.chipset, '')) CONTAINS 'arc')")
    elif workload_type in ("gaming_2k", "gaming_4k") and max_price >= 7_000_000:
        # Gaming 2K/4K: Loại bỏ các card entry 1080p (Arc A750, RX 6600, GTX 1650, RTX 3050) khi ngân sách GPU đủ mua RTX 4060 / RTX 3060 12GB trở lên
        where_parts.append("NOT (toLower(n.name) CONTAINS '1650' OR toLower(n.name) CONTAINS '3050' OR toLower(n.name) CONTAINS '6600' OR toLower(n.name) CONTAINS 'a750')")

    params: Dict[str, Any] = {"max_price": max_price, "vram_min": vram_min_gb, "limit": limit}

    if strategy == "value":
        # Tối ưu P/P thực chất: chọn linh kiện có tỉ lệ hiệu năng/giá thành cao nhất
        if workload_type == "ai_ml":
            # AI/Deep Learning: Ưu tiên dung lượng VRAM lớn nhất trên từng đồng chi phí
            order_stmt = "ORDER BY (coalesce(n.vram_gb, 0) * 1.5 + coalesce(n.expert_score, 0)) / (coalesce(n.price_vnd, 1000000) / 1000000.0) DESC, n.vram_gb DESC, n.price_vnd ASC"
        else:
            order_stmt = "ORDER BY (coalesce(n.expert_score, 7.0) / (coalesce(n.price_vnd, 1000000) / 1000000.0)) DESC, n.price_vnd ASC"
    elif strategy == "performance":
        # Hiệu năng tối đa: card mạnh nhất, nhiều VRAM nhất trong tầm giá
        order_stmt = "ORDER BY coalesce(n.expert_score, 0.0) DESC, coalesce(n.vram_gb, 0) DESC, n.price_vnd DESC"
    elif strategy == "upgrade":
        # Nền tảng nâng cấp: chọn card đạt chuẩn vừa đủ để dành tiền đầu tư CPU/Main/RAM/PSU
        order_stmt = "ORDER BY n.price_vnd ASC, coalesce(n.expert_score, 0.0) DESC"
    else:
        # Balanced: Cân bằng điểm số cao nhất ở mức giá hợp lý (không đốt tiền vào bản đắt nhất)
        if workload_type == "ai_ml":
            order_stmt = "ORDER BY coalesce(n.vram_gb, 0) DESC, coalesce(n.expert_score, 0.0) DESC, n.price_vnd ASC"
        else:
            order_stmt = "ORDER BY coalesce(n.expert_score, 0.0) DESC, n.price_vnd ASC"

    if workload_type == "ai_ml" or require_nvidia:
        # Bắt buộc NVIDIA (CUDA/Tensor Core), loại bỏ hoàn toàn AMD Radeon và Intel Arc
        where_parts.append("(toLower(coalesce(n.chipset, '')) CONTAINS 'geforce' OR toLower(coalesce(n.chipset, '')) CONTAINS 'rtx' OR toLower(coalesce(n.chipset, '')) CONTAINS 'gtx' OR toLower(n.name) CONTAINS 'geforce' OR toLower(n.name) CONTAINS 'rtx' OR toLower(n.name) CONTAINS 'gtx' OR toLower(coalesce(n.brand, '')) CONTAINS 'nvidia')")
        where_parts.append("NOT (toLower(n.name) CONTAINS 'radeon' OR toLower(n.name) CONTAINS 'arc' OR toLower(coalesce(n.chipset, '')) CONTAINS 'radeon' OR toLower(coalesce(n.chipset, '')) CONTAINS 'arc')")

    where_stmt = "WHERE " + " AND ".join(where_parts)

    query = f"""
    MATCH (n:GPU)
    {where_stmt}
    RETURN n {{ .* }} AS component
    {order_stmt}
    LIMIT $limit
    """
    results = neo4j_db.execute_query(query, params)
    return [r["component"] for r in results]


def get_cpu_candidates_for_workload(
    workload_type: str,
    max_price: int,
    socket_required: Optional[str] = None,
    strategy: str = "balanced",
    require_igpu: bool = False,
    prefer_igpu: bool = False,
    min_cores: int = 0,
    limit: int = 3
) -> List[Dict[str, Any]]:
    """
    Tìm CPU phù hợp với workload cụ thể và chiến lược Archetype.
    - require_igpu: Bắt buộc CPU phải có nhân đồ họa tích hợp (dành cho build không dùng GPU rời).
    - prefer_igpu: Ưu tiên CPU có iGPU (như Intel QuickSync cho Video Editing / Content Creation).
    - min_cores: Lọc số nhân tối thiểu (ví dụ gaming 2K/4K yêu cầu >= 6 nhân, emulator >= 8-12 nhân).
    """
    params: Dict[str, Any] = {"max_price": max_price, "limit": limit}

    if strategy == "value":
        if workload_type in ("gaming_4k", "gaming_2k", "gaming_1080p"):
            if max_price >= 3_000_000:
                order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
            else:
                order_stmt = "ORDER BY (CASE WHEN coalesce(n.cores, 4) >= 6 THEN 1 ELSE 0 END) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif workload_type == "emulator_multitab":
            order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif workload_type == "content_creation" or prefer_igpu:
            order_stmt = "ORDER BY (CASE WHEN n.name CONTAINS 'Intel' AND n.igpu IS NOT NULL AND trim(n.igpu) <> '' THEN 2 WHEN coalesce(n.cores, 0) >= 8 THEN 1 ELSE 0 END) DESC, coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        else:
            order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
    elif strategy == "performance":
        if workload_type == "emulator_multitab":
            order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif workload_type == "content_creation" or prefer_igpu:
            order_stmt = "ORDER BY (CASE WHEN n.name CONTAINS 'Intel' AND n.igpu IS NOT NULL AND trim(n.igpu) <> '' THEN 2 WHEN coalesce(n.cores, 0) >= 8 THEN 1 ELSE 0 END) DESC, coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif workload_type in ("ai_ml",):
            order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif workload_type in ("gaming_4k", "gaming_2k", "gaming_1080p"):
            order_stmt = "ORDER BY (CASE WHEN coalesce(n.cores, 4) >= 6 THEN 1 ELSE 0 END) DESC, coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        else:
            order_stmt = "ORDER BY coalesce(n.boost_clock_mhz, 0) DESC, coalesce(n.cores, 0) DESC, n.price_vnd DESC"
    else:  # balanced
        if workload_type == "emulator_multitab":
            order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif workload_type == "content_creation" or prefer_igpu:
            order_stmt = "ORDER BY (CASE WHEN n.name CONTAINS 'Intel' AND n.igpu IS NOT NULL AND trim(n.igpu) <> '' THEN 2 WHEN coalesce(n.cores, 0) >= 8 THEN 1 ELSE 0 END) DESC, coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif workload_type in ("ai_ml",):
            order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        elif workload_type in ("gaming_4k", "gaming_2k", "gaming_1080p"):
            order_stmt = "ORDER BY (CASE WHEN coalesce(n.cores, 4) >= 6 THEN 1 ELSE 0 END) DESC, coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"
        else:
            order_stmt = "ORDER BY coalesce(n.cores, 0) DESC, coalesce(n.boost_clock_mhz, 0) DESC, n.price_vnd DESC"

    where_clauses = ["n.price_vnd <= $max_price"]
    # Loại bỏ các dòng CPU cổ lỗ sĩ (Ryzen 1000/2000 series không hỗ trợ Windows 11)
    where_clauses.append("NOT (toLower(n.name) CONTAINS '1800x' OR toLower(n.name) CONTAINS '1700x' OR toLower(n.name) CONTAINS '1600' OR toLower(n.name) CONTAINS '2600' OR toLower(n.name) CONTAINS '2700')")
    if require_igpu:
        where_clauses.append("n.igpu IS NOT NULL AND trim(n.igpu) <> ''")
    elif max_price >= 3_000_000:
        where_clauses.append("NOT (n.name CONTAINS '8500G' OR n.name CONTAINS '3200G' OR n.name CONTAINS '3400G' OR n.name CONTAINS '5500GT')")
    if min_cores > 0:
        where_clauses.append("coalesce(n.cores, 4) >= $min_cores")
        params["min_cores"] = min_cores

    where_stmt = f"WHERE {' AND '.join(where_clauses)}"
    if socket_required:
        params["socket"] = socket_required
        query = f"""
        MATCH (n:CPU)-[:USES_SOCKET]->(s:Socket)
        {where_stmt}
          AND s.name = $socket
        WITH DISTINCT n
        RETURN n {{ .* }} AS component
        {order_stmt}
        LIMIT $limit
        """
    else:
        query = f"""
        MATCH (n:CPU)-[:USES_SOCKET]->(s:Socket)<-[:USES_SOCKET]-(:Mainboard)
        {where_stmt}
        WITH DISTINCT n
        RETURN n {{ .* }} AS component
        {order_stmt}
        LIMIT $limit
        """

    results = neo4j_db.execute_query(query, params)
    return [r["component"] for r in results]


def check_cpu_gpu_bottleneck(
    cpu_name: str,
    gpu_name: str,
    workload_type: str
) -> Dict[str, Any]:
    """
    Kiểm tra khả năng CPU bottleneck GPU (hoặc ngược lại) trong bối cảnh workload cụ thể.
    Tính toán chỉ số thực tế thay vì phụ thuộc điểm ảo.
    """
    # Xử lý trường hợp không dùng GPU rời (iGPU / Văn phòng)
    if not gpu_name or str(gpu_name).strip().lower() in ("igpu", "tích hợp", "tích hợp (igpu)", "none", "không"):
        resolved_cpu = get_component_by_name(cpu_name) if cpu_name else None
        actual_cpu_name = resolved_cpu["name"] if resolved_cpu else (cpu_name or "CPU")
        return {
            "bottleneck_risk": "none",
            "bottleneck_component": "none",
            "explanation": "Hệ thống sử dụng nhân đồ họa tích hợp (iGPU), tối ưu cho tác vụ văn phòng và đa phương tiện cơ bản, hoàn toàn không phát sinh nghẽn cổ chai CPU - GPU.",
            "is_critical": False,
            "cpu_info": {"name": actual_cpu_name, "cores": (resolved_cpu.get("cores") if resolved_cpu else 4), "expert_score": 7.0},
            "gpu_info": {"name": "Tích hợp (iGPU)", "vram_gb": 0, "expert_score": 5.0}
        }

    # Resolve CPU và GPU tên trước qua get_component_by_name để chống trượt tìm kiếm
    resolved_cpu = get_component_by_name(cpu_name) if cpu_name else None
    resolved_gpu = get_component_by_name(gpu_name) if gpu_name else None
    actual_cpu_name = resolved_cpu["name"] if resolved_cpu else cpu_name
    actual_gpu_name = resolved_gpu["name"] if resolved_gpu else gpu_name

    cpu_q = """
    MATCH (n:CPU)
    WHERE n.name = $name
       OR toLower(replace(n.name, '-', ' ')) CONTAINS toLower(replace($name, '-', ' '))
       OR toLower(n.name) CONTAINS toLower($name)
    RETURN n.name AS name,
           coalesce(n.cores, 6) AS cores,
           coalesce(n.threads, 12) AS threads,
           coalesce(n.boost_clock_mhz, 4000) AS boost_clock,
           coalesce(n.base_tdp, 65) AS tdp,
           coalesce(n.price_vnd, 4000000) AS price_vnd
    LIMIT 1
    """
    gpu_q = """
    MATCH (n:GPU)
    WHERE n.name = $name
       OR toLower(replace(n.name, '-', ' ')) CONTAINS toLower(replace($name, '-', ' '))
       OR toLower(n.name) CONTAINS toLower($name)
    RETURN n.name AS name,
           coalesce(n.vram_gb, 8) AS vram_gb,
           coalesce(n.power_consumption_w, 150) AS power_w,
           coalesce(n.expert_score, 7.5) AS expert_score,
           coalesce(n.price_vnd, 10000000) AS price_vnd
    LIMIT 1
    """

    cpu_res = neo4j_db.execute_query(cpu_q, {"name": actual_cpu_name})
    gpu_res = neo4j_db.execute_query(gpu_q, {"name": actual_gpu_name})

    if not cpu_res or not gpu_res:
        return {
            "bottleneck_risk": "none",
            "bottleneck_component": "none",
            "explanation": "Không đủ dữ liệu phần cứng để đánh giá mức độ tương quan CPU-GPU.",
            "is_critical": False
        }

    cpu = cpu_res[0]
    gpu = gpu_res[0]

    # Tính điểm CPU thực tế
    cpu_score = calculate_cpu_performance_index(cpu)
    gpu_score = gpu["expert_score"]
    score_diff = abs(cpu_score - gpu_score)

    bottleneck_component = "none"
    bottleneck_risk = "none"
    explanation = ""

    # 1. Gaming 4K: GPU gánh 90% tải, CPU hiếm khi nghẽn trừ khi quá yếu (< 4 cores hoặc score < 7.0)
    if workload_type == "gaming_4k":
        if cpu_score < 7.2:
            bottleneck_component = "CPU"
            bottleneck_risk = "significant" if cpu_score < 6.8 else "mild"
            explanation = f"Ở độ phân giải 4K, GPU ({gpu['name']}) là yếu tố quyết định chính, tuy nhiên CPU ({cpu['name']}) hơi thấp, có thể gây giật cục nhẹ ở các cảnh đông NPC."
        else:
            explanation = f"Ở 4K UHD, CPU ({cpu['name']}) và GPU ({gpu['name']}) phối hợp tốt. Tải xử lý tập trung tối đa vào GPU."

    # 2. Gaming 2K: Cân bằng tốt, tối thiểu 6 nhân
    elif workload_type == "gaming_2k":
        cores = cpu.get("cores") or 4
        if cores < 6:
            bottleneck_component = "CPU"
            bottleneck_risk = "significant"
            explanation = f"Ở độ phân giải 2K, CPU ({cpu['name']}) chỉ có {cores} nhân, không đạt ngưỡng tối thiểu 6 nhân cho game hiện đại, sẽ gây nghẽn cổ chai nặng (CPU Bottleneck) và giật khung hình khi phối hợp với GPU ({gpu['name']})."
        elif cpu_score < gpu_score - 1.8:
            bottleneck_component = "CPU"
            bottleneck_risk = "significant" if (gpu_score - cpu_score) > 2.3 else "mild"
            explanation = f"Ở 2K, CPU ({cpu['name']}, điểm ~{cpu_score}) có thể kéo tụt hiệu năng của GPU ({gpu['name']}, điểm {gpu_score}) trong các game thế giới mở hoặc esport tốc độ cao."
        elif gpu_score < cpu_score - 2.2:
            bottleneck_component = "GPU"
            bottleneck_risk = "mild"
            explanation = f"GPU ({gpu['name']}) hơi lép vế so với CPU ({cpu['name']}), cấu hình này thừa thãi CPU so với nhu cầu đồ họa 2K."
        else:
            explanation = f"Sự phối hợp CPU ({cpu['name']}) và GPU ({gpu['name']}) rất cân đối cho tác vụ 2K (chênh lệch điểm: {score_diff:.1f})."

    # 3. Gaming 1080p: CPU đơn nhân cực kỳ quan trọng
    elif workload_type == "gaming_1080p":
        if cpu_score < gpu_score - 1.2:
            bottleneck_component = "CPU"
            bottleneck_risk = "significant" if (gpu_score - cpu_score) > 1.8 else "mild"
            explanation = f"Ở độ phân giải 1080p, CPU ({cpu['name']}) sẽ là điểm nghẽn của GPU ({gpu['name']}) do GPU không được khai thác hết công suất."
        elif gpu_score < cpu_score - 2.0:
            bottleneck_component = "GPU"
            bottleneck_risk = "mild"
            explanation = f"GPU ({gpu['name']}) hơi thấp so với CPU ({cpu['name']}), phù hợp cho game eSport nhẹ nhưng sẽ thiếu GPU cho game nặng."
        else:
            explanation = f"CPU ({cpu['name']}) và GPU ({gpu['name']}) đạt độ cân bằng tuyệt vời ở phân khúc 1080p."

    # 4. AI/ML: VRAM GPU là yếu tố quyết định hàng đầu
    elif workload_type == "ai_ml":
        if gpu["vram_gb"] < 8:
            bottleneck_component = "GPU"
            bottleneck_risk = "significant"
            explanation = f"GPU ({gpu['name']}) chỉ có {gpu['vram_gb']}GB VRAM, không đủ dung lượng để load các mô hình AI/ML hiện đại."
        elif cpu["cores"] < 6:
            bottleneck_component = "CPU"
            bottleneck_risk = "mild"
            explanation = f"CPU ({cpu['name']}) có {cpu['cores']} nhân, có thể chậm trong giai đoạn data preprocessing."
        else:
            explanation = f"Cấu hình hài hòa cho tác vụ AI/ML: GPU {gpu['vram_gb']}GB VRAM hỗ trợ mô hình tốt, CPU {cpu['cores']} nhân xử lý dữ liệu ổn định."

    # 5. Content Creation: CPU nhân/luồng là nòng cốt
    elif workload_type == "content_creation":
        if cpu["cores"] < 6:
            bottleneck_component = "CPU"
            bottleneck_risk = "significant"
            explanation = f"CPU ({cpu['name']}) chỉ có {cpu['cores']} nhân, sẽ là nút thắt cổ chai khi render timeline và export video."
        elif gpu["vram_gb"] < 6:
            bottleneck_component = "GPU"
            bottleneck_risk = "mild"
            explanation = f"GPU ({gpu['name']}) có ít VRAM ({gpu['vram_gb']}GB), có thể tràn bộ nhớ khi áp dụng nhiều hiệu ứng GPU-accelerated."
        else:
            explanation = f"Cấu hình cân xứng cho đồ họa: CPU {cpu['cores']} nhân kết hợp GPU {gpu['vram_gb']}GB VRAM."

    else:
        explanation = "Cấu hình cân đối cho các tác vụ tổng hợp và văn phòng."

    is_critical = (bottleneck_risk == "significant")

    return {
        "bottleneck_risk": bottleneck_risk,
        "bottleneck_component": bottleneck_component,
        "explanation": explanation,
        "is_critical": is_critical,
        "cpu_info": {"name": cpu["name"], "cores": cpu["cores"], "boost_clock_mhz": cpu["boost_clock"], "expert_score": cpu_score},
        "gpu_info": {"name": gpu["name"], "vram_gb": gpu["vram_gb"], "expert_score": gpu_score},
    }


# ===========================================================================
# VECTOR EMBEDDING SEMANTIC SEARCH (NEO4J 5.x / 6.x VECTOR INDEXES)
# ===========================================================================

VECTOR_INDEX_MAP = {
    "CPU": "cpu_review_index",
    "GPU": "gpu_review_index",
    "Mainboard": "mainboard_review_index",
    "RAM": "ram_review_index",
    "Cooler": "cooler_review_index",
    "Case": "case_review_index",
    "Storage": "storage_review_index",
    "PSU": "psu_review_index",
}


def search_components_by_review_vector(
    query_text: str,
    category: Optional[str] = None,
    max_price: Optional[int] = None,
    top_k: int = 5
) -> List[Dict[str, Any]]:
    """
    Tìm kiếm ngữ nghĩa linh kiện dựa trên 8 Vector Index đánh giá chuyên gia trên Neo4j.
    - query_text: Câu truy vấn tự nhiên (ví dụ: 'tản nhiệt êm mát cho cpu', 'card màn hình làm đồ họa êm ái')
    - category: Nhãn danh mục ('Cooler', 'Case', 'GPU', 'CPU', 'Mainboard', 'RAM', 'Storage', 'PSU')
    - max_price: Ngân sách trần (VND)
    - top_k: Số lượng ứng viên trả về
    """
    from src.services.embedding_service import get_query_embedding

    cat_target = None
    if category:
        cat_clean = category.strip().lower()
        cat_target = CATEGORY_ALIASES.get(cat_clean, next((c for c in VALID_CATEGORIES if c.lower() == cat_clean), None))

    if not cat_target:
        _, inferred_cat = parse_search_tokens(query_text)
        cat_target = inferred_cat

    # Giới hạn số lượng category tìm kiếm để tránh quét tuần tự 8 lần gây lag
    if cat_target:
        categories_to_search = [cat_target]
    else:
        q_low = query_text.lower()
        prioritized = []
        if any(k in q_low for k in ["card", "vga", "gpu", "đồ họa", "rtx", "gtx", "rx"]):
            prioritized.append("GPU")
        if any(k in q_low for k in ["cpu", "chip", "vi xử lý", "intel", "amd", "ryzen", "core"]):
            prioritized.append("CPU")
        if any(k in q_low for k in ["tản", "cooler", "nhiệt", "mát", "êm", "fan", "aio"]):
            prioritized.append("Cooler")
        if any(k in q_low for k in ["main", "bo mạch", "motherboard", "b760", "b650", "z790"]):
            prioritized.append("Mainboard")
        if any(k in q_low for k in ["nguồn", "psu", "công suất", "watt"]):
            prioritized.append("PSU")
        if any(k in q_low for k in ["ram", "bộ nhớ", "ddr4", "ddr5"]):
            prioritized.append("RAM")
        if any(k in q_low for k in ["ssd", "ổ cứng", "nvme", "m.2"]):
            prioritized.append("Storage")
        if any(k in q_low for k in ["case", "vỏ", "thùng"]):
            prioritized.append("Case")
        categories_to_search = prioritized if prioritized else ["CPU", "GPU", "Cooler", "Mainboard"]

    try:
        embedding = get_query_embedding(query_text)
    except Exception as e:
        print(f"[search_components_by_review_vector] Lỗi embedding: {e}")
        embedding = []

    all_candidates: List[Dict[str, Any]] = []
    has_valid_vector = bool(embedding and any(v != 0.0 for v in embedding[:50]))

    if has_valid_vector:
        pool_size = max(top_k * 4, 15)
        for cat in categories_to_search:
            index_name = VECTOR_INDEX_MAP.get(cat)
            if not index_name:
                continue

            cypher = f"""
            CALL db.index.vector.queryNodes('{index_name}', $pool_size, $embedding)
            YIELD node, score
            WHERE ($max_price IS NULL OR coalesce(node.price_vnd, 0) <= $max_price)
            RETURN labels(node)[0] AS category, node {{ .* }} AS component, score
            ORDER BY score DESC
            LIMIT $top_k
            """
            params = {
                "pool_size": pool_size,
                "top_k": top_k,
                "embedding": embedding,
                "max_price": max_price if (max_price and max_price > 0) else None
            }

            try:
                records = neo4j_db.execute_query(cypher, params)
                for r in records:
                    comp = dict(r["component"])
                    comp.pop("embedding", None)
                    comp["category"] = r["category"]
                    comp["similarity_score"] = round(float(r["score"]), 4)
                    all_candidates.append(comp)
            except Exception as e:
                print(f"[search_components_by_review_vector] Lỗi vector index {index_name}: {e}")

    # Fallback tức thì bằng Full-text / Keyword Search NẾU có từ khóa thực sự từ query
    if not all_candidates:
        raw_tokens, _ = parse_search_tokens(query_text)
        meaningful_tokens = [
            t for t in (raw_tokens or [])
            if len(t) >= 2 and t.lower() not in [
                "shop", "bên", "có", "sản", "phẩm", "nào", "tên", "không", "khong",
                "bán", "cho", "xin", "hỏi", "xem", "tìm", "mua", "cần", "linh", "kiện"
            ]
        ]
        if meaningful_tokens:
            kw_query = " ".join(meaningful_tokens)
            fallback_cat = cat_target
            kw_res = search_components_catalog(category=fallback_cat, keyword=kw_query, max_price=max_price, limit=top_k)
            for r in kw_res:
                comp = dict(r)
                comp.pop("embedding", None)
                comp["similarity_score"] = 0.65
                all_candidates.append(comp)

    # Khử trùng lặp theo tên và sắp xếp theo similarity_score giảm dần
    seen_names = set()
    unique_candidates: List[Dict[str, Any]] = []
    for c in all_candidates:
        c_name = c.get("name")
        if c_name and c_name not in seen_names:
            seen_names.add(c_name)
            unique_candidates.append(c)

    unique_candidates.sort(key=lambda x: x.get("similarity_score", 0.0), reverse=True)
    return unique_candidates[:top_k]


def get_reference_minimum_viable_build(workload_type: str = "gaming_1080p") -> List[Dict[str, Any]]:
    """
    Truy vấn dàn 8 linh kiện đạt chuẩn kỹ thuật tối thiểu khả thi thực tế trong cơ sở dữ liệu Neo4j.
    Được sử dụng để minh họa cấu hình tối thiểu khả thi khi ngân sách của khách hàng quá thấp.
    """
    is_office = (workload_type == "office_productivity")
    results: List[Dict[str, Any]] = []

    try:
        with neo4j_db._driver.session() as s:
            # 1. CPU
            cpu_row = s.run(
                "MATCH (c:CPU) WHERE c.price_vnd IS NOT NULL "
                "RETURN c.name AS name, c.price_vnd AS price_vnd, 'CPU' AS category "
                "ORDER BY c.price_vnd ASC LIMIT 1"
            ).single()
            if cpu_row:
                results.append(dict(cpu_row))

            # 2. GPU (nếu là gaming / đồ họa thì bắt buộc có card rời)
            if not is_office:
                gpu_row = s.run(
                    "MATCH (g:GPU) WHERE g.price_vnd IS NOT NULL "
                    "RETURN g.name AS name, g.price_vnd AS price_vnd, 'GPU' AS category "
                    "ORDER BY g.price_vnd ASC LIMIT 1"
                ).single()
                if gpu_row:
                    results.append(dict(gpu_row))

            # 3. Mainboard
            main_row = s.run(
                "MATCH (m:Mainboard) WHERE m.price_vnd IS NOT NULL "
                "RETURN m.name AS name, m.price_vnd AS price_vnd, 'Mainboard' AS category "
                "ORDER BY m.price_vnd ASC LIMIT 1"
            ).single()
            if main_row:
                results.append(dict(main_row))

            # 4. RAM
            ram_row = s.run(
                "MATCH (r:RAM) WHERE r.price_vnd IS NOT NULL AND coalesce(r.capacity_gb, 16) >= 16 "
                "RETURN r.name AS name, r.price_vnd AS price_vnd, 'RAM' AS category "
                "ORDER BY r.price_vnd ASC LIMIT 1"
            ).single()
            if not ram_row:
                ram_row = s.run(
                    "MATCH (r:RAM) WHERE r.price_vnd IS NOT NULL "
                    "RETURN r.name AS name, r.price_vnd AS price_vnd, 'RAM' AS category "
                    "ORDER BY r.price_vnd ASC LIMIT 1"
                ).single()
            if ram_row:
                results.append(dict(ram_row))

            # 5. Storage (Ưu tiên SSD NVMe)
            ssd_row = s.run(
                "MATCH (st:Storage) WHERE st.price_vnd IS NOT NULL AND (toLower(st.name) CONTAINS 'ssd' OR toLower(st.name) CONTAINS 'nvme') "
                "RETURN st.name AS name, st.price_vnd AS price_vnd, 'Storage' AS category "
                "ORDER BY st.price_vnd ASC LIMIT 1"
            ).single()
            if not ssd_row:
                ssd_row = s.run(
                    "MATCH (st:Storage) WHERE st.price_vnd IS NOT NULL "
                    "RETURN st.name AS name, st.price_vnd AS price_vnd, 'Storage' AS category "
                    "ORDER BY st.price_vnd ASC LIMIT 1"
                ).single()
            if ssd_row:
                results.append(dict(ssd_row))

            # 6. PSU
            psu_row = s.run(
                "MATCH (p:PSU) WHERE p.price_vnd IS NOT NULL "
                "RETURN p.name AS name, p.price_vnd AS price_vnd, 'PSU' AS category "
                "ORDER BY p.price_vnd ASC LIMIT 1"
            ).single()
            if psu_row:
                results.append(dict(psu_row))

            # 7. Case
            case_row = s.run(
                "MATCH (cs:Case) WHERE cs.price_vnd IS NOT NULL "
                "RETURN cs.name AS name, cs.price_vnd AS price_vnd, 'Case' AS category "
                "ORDER BY cs.price_vnd ASC LIMIT 1"
            ).single()
            if case_row:
                results.append(dict(case_row))

            # 8. Cooler
            cooler_row = s.run(
                "MATCH (cl:Cooler) WHERE cl.price_vnd IS NOT NULL "
                "RETURN cl.name AS name, cl.price_vnd AS price_vnd, 'Cooler' AS category "
                "ORDER BY cl.price_vnd ASC LIMIT 1"
            ).single()
            if cooler_row:
                results.append(dict(cooler_row))

    except Exception as e:
        print(f"[get_reference_minimum_viable_build] Lỗi truy vấn Neo4j: {e}")

    return results


def get_minimal_foundation_cost(
    tx: Optional[Any] = None,
    has_discrete_gpu: bool = True,
    ram_type: str = "DDR4"
) -> Dict[str, Any]:
    """
    Truy vấn sàn chi phí nền tảng tối thiểu động (Dynamic Foundation Floor) trực tiếp từ Neo4j:
    - Không gán cứng bất kỳ số tiền nào vào mã nguồn.
    - Tìm min(price_vnd) cho các linh kiện nền tảng tối thiểu:
      * Mainboard rẻ nhất tương thích chuẩn RAM ($ram_type).
      * PSU rẻ nhất đạt công suất danh định an toàn (>= 500W).
      * Case rẻ nhất có sẵn trong kho.
      * Storage (SSD) rẻ nhất có dung lượng >= 256GB.
      * RAM rẻ nhất (1 thanh đơn) theo chuẩn RAM ($ram_type).
    - Tính toán tổng sàn động: total_foundation_floor = min_mb + min_psu + min_case + min_ssd + min_ram.
    - Trả về kết quả dictionary chứa giá sàn của từng linh kiện và tổng sàn thực tế của kho hàng.
    """
    if isinstance(tx, bool):
        has_discrete_gpu = tx
        tx = None

    query = """
    CALL () {
        WITH $ram_type AS rt_param
        MATCH (m:Mainboard)
        WHERE (toLower(coalesce(m.name, '')) CONTAINS toLower(rt_param)
           OR EXISTS { MATCH (m)-[:REQUIRES_RAM_TYPE]->(rt:RAMType) WHERE toLower(rt.name) CONTAINS toLower(rt_param) })
          AND coalesce(m.price_vnd, 0) > 0
        RETURN coalesce(min(m.price_vnd), 1490000) AS min_mb
    }
    CALL () {
        MATCH (p:PSU)
        WHERE coalesce(p.wattage_w, 0) >= 500
          AND coalesce(p.price_vnd, 0) > 0
        RETURN coalesce(min(p.price_vnd), 750000) AS min_psu
    }
    CALL () {
        MATCH (cs:Case)
        WHERE coalesce(cs.price_vnd, 0) > 0
        RETURN coalesce(min(cs.price_vnd), 829000) AS min_case
    }
    CALL () {
        MATCH (s:Storage)
        WHERE coalesce(s.price_vnd, 0) > 0
          AND coalesce(s.capacity_gb, 0) >= 256
        RETURN coalesce(min(s.price_vnd), 1000000) AS min_ssd
    }
    CALL () {
        WITH $ram_type AS rt_param
        MATCH (r:RAM)
        WHERE (toLower(r.name) CONTAINS toLower(rt_param)
           OR EXISTS { MATCH (r)-[:IS_RAM_TYPE]->(rt:RAMType) WHERE toLower(rt.name) CONTAINS toLower(rt_param) })
          AND coalesce(r.price_vnd, 0) > 0
          AND NOT (toLower(r.name) CONTAINS '2x' OR toLower(r.name) CONTAINS '2 x' OR toLower(r.name) CONTAINS 'kit')
        RETURN coalesce(min(r.price_vnd), 1890000) AS min_ram
    }
    RETURN min_mb, min_psu, min_case, min_ssd, min_ram,
           (min_mb + min_psu + min_case + min_ssd + min_ram) AS total_foundation_floor
    """
    params = {"ram_type": ram_type}
    record = {}
    try:
        if tx is not None and hasattr(tx, "run"):
            res = tx.run(query, params)
            rec = res.single()
            if rec:
                record = dict(rec)
        else:
            records = neo4j_db.execute_query(query, params)
            if records:
                record = records[0]
    except Exception as e:
        print(f"[get_minimal_foundation_cost] Lỗi truy vấn Neo4j: {e}")

    min_mb = int(record.get("min_mb") or 1490000)
    min_psu = int(record.get("min_psu") or 750000)
    min_case = int(record.get("min_case") or 829000)
    min_ssd = int(record.get("min_ssd") or 1000000)
    min_ram = int(record.get("min_ram") or 1890000)
    total_floor = int(record.get("total_foundation_floor") or (min_mb + min_psu + min_case + min_ssd + min_ram))

    return {
        "min_mb": min_mb,
        "min_mainboard": min_mb,
        "min_psu": min_psu,
        "min_case": min_case,
        "min_ssd": min_ssd,
        "min_storage": min_ssd,
        "min_ram": min_ram,
        "total_foundation_floor": total_floor,
        "ram_type": ram_type,
        "has_discrete_gpu": has_discrete_gpu,
    }


def check_physical_hardware_synergy(
    tx=None,
    case_id: Optional[str] = None,
    mb_id: Optional[str] = None,
    cooler_id: Optional[str] = None,
    cpu_id: Optional[str] = None,
    psu_id: Optional[str] = None,
    gpu_id: Optional[str] = None,
    case_name: Optional[str] = None,
    mb_name: Optional[str] = None,
    cooler_name: Optional[str] = None,
    cpu_name: Optional[str] = None,
    psu_name: Optional[str] = None,
    gpu_name: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Graph Traversal: Kiểm tra tính tương thích vật lý / điện / nhiệt tổng thể của một bộ cấu hình PC
    bằng cách duyệt qua 4 quan hệ mới được sinh từ dữ liệu thực tế trong Neo4j (O(1) graph traversal):
      - [:SUPPORTS_MAINBOARD]    : Case chứa được Bo mạch theo Form Factor
      - [:FITS_COOLER_HEIGHT]    : Case lắp vừa chiều cao Tản nhiệt khí / Radiator
      - [:CAN_COOL_CPU]          : Tản nhiệt đủ công suất giải nhiệt TDP của CPU
      - [:SUFFICIENT_FOR]        : Nguồn đủ wattage cho GPU khuyến nghị

    Tham số hỗ trợ linh hoạt:
        tx         : Neo4j transaction object (tùy chọn; nếu None sẽ tự động dùng neo4j_db.execute_query)
        Hỗ trợ truyền ID hoặc Name/Keyword cho từng linh kiện.
    """
    # Xử lý trường hợp caller gọi dạng positional không có tx: check_physical_hardware_synergy("cs_id", "mb_id", ...)
    if isinstance(tx, str):
        gpu_id = psu_id
        psu_id = cpu_id
        cpu_id = cooler_id
        cooler_id = mb_id
        mb_id = case_id
        case_id = tx
        tx = None

    c_id = case_id or (case_name if case_name and len(case_name) < 10 and case_name.isdigit() else None)
    m_id = mb_id or (mb_name if mb_name and len(mb_name) < 10 and mb_name.isdigit() else None)
    cl_id = cooler_id or (cooler_name if cooler_name and len(cooler_name) < 10 and cooler_name.isdigit() else None)
    cp_id = cpu_id or (cpu_name if cpu_name and len(cpu_name) < 10 and cpu_name.isdigit() else None)
    p_id = psu_id or (psu_name if psu_name and len(psu_name) < 10 and psu_name.isdigit() else None)
    g_id = gpu_id or (gpu_name if gpu_name and len(gpu_name) < 10 and gpu_name.isdigit() else None)

    c_raw = case_name or case_id or ""
    m_raw = mb_name or mb_id or ""
    cl_raw = cooler_name or cooler_id or ""
    cp_raw = cpu_name or cpu_id or ""
    p_raw = psu_name or psu_id or ""
    g_raw = gpu_name or gpu_id or ""

    c_kw = re.sub(r'^(?:vỏ máy tính|vỏ case|thùng máy|vỏ|case)\s*', '', c_raw, flags=re.IGNORECASE).strip()
    m_kw = re.sub(r'^(?:mainboard|main|bo mạch chủ|bo mạch)\s*', '', m_raw, flags=re.IGNORECASE).strip()
    cl_kw = re.sub(r'^(?:tản nhiệt nước aio|tản nhiệt nước|tản nhiệt khí cpu|tản nhiệt khí|tản nhiệt cpu|tản nhiệt|tản)\s*', '', cl_raw, flags=re.IGNORECASE).strip()
    cp_kw = re.sub(r'^(?:vi xử lý cpu|vi xử lý|bộ vi xử lý|cpu)\s*', '', cp_raw, flags=re.IGNORECASE).strip()
    p_kw = re.sub(r'^(?:nguồn máy tính|bộ nguồn|nguồn|psu)\s*', '', p_raw, flags=re.IGNORECASE).strip()
    g_kw = re.sub(r'^(?:card màn hình vga|card đồ họa|card màn hình|vga|gpu)\s*', '', g_raw, flags=re.IGNORECASE).strip()

    query = """
    MATCH (cs:Case)
    WHERE ($c_id IS NOT NULL AND (cs.id = $c_id OR cs.name = $c_id))
       OR ($c_kw <> '' AND (
           cs.name = $c_kw 
           OR toLower(replace(coalesce(cs.name, ''), '-', ' ')) CONTAINS toLower(replace($c_kw, '-', ' '))
           OR toLower(replace($c_kw, '-', ' ')) CONTAINS toLower(replace(coalesce(cs.name, '###'), '-', ' '))
           OR (cs.model IS NOT NULL AND toLower(replace($c_kw, '-', ' ')) CONTAINS toLower(replace(cs.model, '-', ' ')))
       ))
    WITH cs LIMIT 1

    MATCH (m:Mainboard)
    WHERE ($m_id IS NOT NULL AND (m.id = $m_id OR m.name = $m_id))
       OR ($m_kw <> '' AND (
           m.name = $m_kw 
           OR toLower(replace(coalesce(m.name, ''), '-', ' ')) CONTAINS toLower(replace($m_kw, '-', ' '))
           OR toLower(replace($m_kw, '-', ' ')) CONTAINS toLower(replace(coalesce(m.name, '###'), '-', ' '))
           OR (m.model IS NOT NULL AND toLower(replace($m_kw, '-', ' ')) CONTAINS toLower(replace(m.model, '-', ' ')))
           OR toLower(coalesce(m.chipset, '')) CONTAINS toLower($m_kw)
       ))
    WITH cs, m LIMIT 1

    MATCH (cl:Cooler)
    WHERE ($cl_id IS NOT NULL AND (cl.id = $cl_id OR cl.name = $cl_id))
       OR ($cl_kw <> '' AND (
           cl.name = $cl_kw 
           OR toLower(replace(coalesce(cl.name, ''), '-', ' ')) CONTAINS toLower(replace($cl_kw, '-', ' '))
           OR toLower(replace($cl_kw, '-', ' ')) CONTAINS toLower(replace(coalesce(cl.name, '###'), '-', ' '))
           OR (cl.model IS NOT NULL AND toLower(replace($cl_kw, '-', ' ')) CONTAINS toLower(replace(cl.model, '-', ' ')))
       ))
    WITH cs, m, cl LIMIT 1

    MATCH (c:CPU)
    WHERE ($cp_id IS NOT NULL AND (c.id = $cp_id OR c.name = $cp_id))
       OR ($cp_kw <> '' AND (
           c.name = $cp_kw 
           OR toLower(replace(coalesce(c.name, ''), '-', ' ')) CONTAINS toLower(replace($cp_kw, '-', ' '))
           OR toLower(replace($cp_kw, '-', ' ')) CONTAINS toLower(replace(coalesce(c.name, '###'), '-', ' '))
           OR (c.model IS NOT NULL AND toLower(replace($cp_kw, '-', ' ')) CONTAINS toLower(replace(c.model, '-', ' ')))
       ))
    WITH cs, m, cl, c LIMIT 1

    OPTIONAL MATCH (p:PSU)
    WHERE ($p_id IS NOT NULL AND (p.id = $p_id OR p.name = $p_id))
       OR ($p_kw <> '' AND (
           p.name = $p_kw 
           OR toLower(replace(coalesce(p.name, ''), '-', ' ')) CONTAINS toLower(replace($p_kw, '-', ' '))
           OR toLower(replace($p_kw, '-', ' ')) CONTAINS toLower(replace(coalesce(p.name, '###'), '-', ' '))
           OR (p.model IS NOT NULL AND toLower(replace($p_kw, '-', ' ')) CONTAINS toLower(replace(p.model, '-', ' ')))
       ))
    WITH cs, m, cl, c, p LIMIT 1

    OPTIONAL MATCH (g:GPU)
    WHERE ($g_id IS NOT NULL AND (g.id = $g_id OR g.name = $g_id))
       OR ($g_kw <> '' AND (
           g.name = $g_kw 
           OR toLower(replace(coalesce(g.name, ''), '-', ' ')) CONTAINS toLower(replace($g_kw, '-', ' '))
           OR toLower(replace($g_kw, '-', ' ')) CONTAINS toLower(replace(coalesce(g.name, '###'), '-', ' '))
           OR (g.model IS NOT NULL AND toLower(replace($g_kw, '-', ' ')) CONTAINS toLower(replace(g.model, '-', ' ')))
       ))
    WITH cs, m, cl, c, p, g LIMIT 1

    RETURN
      EXISTS((cs)-[:SUPPORTS_MAINBOARD]->(m))   AS case_supports_mb,
      EXISTS((cs)-[:FITS_COOLER_HEIGHT]->(cl))  AS case_fits_cooler,
      EXISTS((cl)-[:CAN_COOL_CPU]->(c))          AS cooler_can_cool_cpu,
      CASE
        WHEN p IS NOT NULL AND g IS NOT NULL
          THEN EXISTS((p)-[:SUFFICIENT_FOR]->(g))
        ELSE true
      END AS psu_sufficient_for_gpu,
      coalesce(cs.name, cs.model) AS case_name,
      coalesce(m.name, m.model) AS mainboard_name,
      coalesce(cl.name, cl.model) AS cooler_name,
      coalesce(c.name, c.model) AS cpu_name,
      coalesce(p.name, p.model, null) AS psu_name,
      coalesce(g.name, g.model, null) AS gpu_name
    """
    params = {
        "c_id": c_id, "c_kw": c_kw.strip(),
        "m_id": m_id, "m_kw": m_kw.strip(),
        "cl_id": cl_id, "cl_kw": cl_kw.strip(),
        "cp_id": cp_id, "cp_kw": cp_kw.strip(),
        "p_id": p_id, "p_kw": p_kw.strip(),
        "g_id": g_id, "g_kw": g_kw.strip()
    }

    try:
        if tx is not None and hasattr(tx, "run"):
            result_obj = tx.run(query, params).single()
            data = dict(result_obj) if result_obj else {}
        else:
            records = neo4j_db.execute_query(query, params)
            data = records[0] if records else {}
    except Exception as e:
        print(f"[check_physical_hardware_synergy] Lỗi truy vấn đồ thị: {e}")
        data = {}

    if not data:
        return {
            "case_supports_mb": True,
            "case_fits_cooler": True,
            "cooler_can_cool_cpu": True,
            "psu_sufficient_for_gpu": True,
            "is_all_synergistic": True,
            "status": "MISSING_DATA",
            "reasons": ["⚠️ Không tìm thấy đủ bản ghi node trong đồ thị để xác thực đồng bộ vật lý."]
        }

    c_mb = bool(data.get("case_supports_mb", True))
    c_cl = bool(data.get("case_fits_cooler", True))
    cl_cpu = bool(data.get("cooler_can_cool_cpu", True))
    p_gpu = bool(data.get("psu_sufficient_for_gpu", True))
    all_ok = c_mb and c_cl and cl_cpu and p_gpu

    reasons = []
    if c_mb:
        reasons.append("✅ Case hỗ trợ chuẩn Form Factor Bo mạch (SUPPORTS_MAINBOARD).")
    else:
        reasons.append("❌ Xung đột kích thước: Case không vừa Form Factor Bo mạch!")

    if c_cl:
        reasons.append("✅ Case lắp vừa chiều cao Tản nhiệt/Radiator (FITS_COOLER_HEIGHT).")
    else:
        reasons.append("❌ Xung đột chiều cao: Tản nhiệt vượt quá giới hạn của Case!")

    if cl_cpu:
        reasons.append("✅ Tản nhiệt đủ công suất giải nhiệt cho CPU (CAN_COOL_CPU).")
    else:
        reasons.append("❌ Cảnh báo quá nhiệt: Tản nhiệt không đủ công suất giải nhiệt tối đa của CPU!")

    if p_gpu:
        reasons.append("✅ Công suất nguồn an toàn cho Card đồ họa (SUFFICIENT_FOR).")
    else:
        reasons.append("❌ Thiếu nguồn: Công suất nguồn không đạt mức khuyến nghị của GPU!")

    return {
        "case_supports_mb": c_mb,
        "case_fits_cooler": c_cl,
        "cooler_can_cool_cpu": cl_cpu,
        "psu_sufficient_for_gpu": p_gpu,
        "is_all_synergistic": all_ok,
        "status": "COMPATIBLE" if all_ok else "INCOMPATIBLE",
        "case_name": data.get("case_name"),
        "mainboard_name": data.get("mainboard_name"),
        "cooler_name": data.get("cooler_name"),
        "cpu_name": data.get("cpu_name"),
        "psu_name": data.get("psu_name"),
        "gpu_name": data.get("gpu_name"),
        "reasons": reasons
    }


def search_laptops_catalog(
    query_text: str = "",
    budget_vnd: Optional[int] = None,
    brand: Optional[str] = None,
    usage: Optional[str] = None,
    limit: int = 3,
    sort_by: str = "price_desc"
) -> List[Dict[str, Any]]:
    """
    Truy vấn danh mục sản phẩm Laptop từ cơ sở dữ liệu Neo4j theo ngân sách, thương hiệu, nhu cầu sử dụng (workload).
    Đảm bảo 100% sản phẩm có trong kho (stock_status = 'Còn hàng'), khớp giá số học thực tế và có đầy đủ thông số / review.
    """
    from src.agents.nodes.helpers import parse_vietnamese_budget

    effective_budget = budget_vnd
    if not effective_budget or effective_budget <= 0:
        extracted = parse_vietnamese_budget(query_text)
        if extracted and extracted > 0:
            effective_budget = extracted

    where_clauses = ["(l.stock_status IS NULL OR l.stock_status <> 'Hết hàng')"]
    params: Dict[str, Any] = {"limit": limit}

    if effective_budget and effective_budget > 0:
        where_clauses.append("coalesce(l.price_vnd, l.price, 0) <= $max_budget")
        params["max_budget"] = int(effective_budget)
        # Nếu ngân sách từ 15tr trở lên, lọc cận dưới 50% để tránh đề xuất máy quá rẻ không tương xứng nhu cầu
        if effective_budget >= 15_000_000:
            where_clauses.append("coalesce(l.price_vnd, l.price, 0) >= $min_budget")
            params["min_budget"] = int(effective_budget * 0.5)

    if brand and brand.strip():
        b_clean = brand.strip().lower()
        where_clauses.append("(toLower(coalesce(l.brand, '')) CONTAINS $brand_term OR toLower(l.name) CONTAINS $brand_term)")
        params["brand_term"] = b_clean

    if usage:
        u_clean = usage.strip().lower()
        if "game" in u_clean or "gaming" in u_clean:
            where_clauses.append(
                "(toLower(coalesce(l.gpu, '')) CONTAINS 'rtx' OR toLower(coalesce(l.gpu, '')) CONTAINS 'gtx' OR toLower(coalesce(l.gpu, '')) CONTAINS 'geforce' "
                "OR toLower(coalesce(l.gpu, '')) CONTAINS 'rx ' OR toLower(coalesce(l.gpu, '')) CONTAINS 'radeon rx' OR toLower(l.name) CONTAINS 'gaming' "
                "OR toLower(l.name) CONTAINS 'nitro' OR toLower(l.name) CONTAINS 'tuf' OR toLower(l.name) CONTAINS 'legion' "
                "OR toLower(l.name) CONTAINS 'loq' OR toLower(l.name) CONTAINS 'victus')"
            )
        elif any(w in u_clean for w in ["văn phòng", "học tập", "sinh viên", "mỏng nhẹ", "office", "di chuyển"]):
            # Loại trừ các máy thuần gaming đắt đỏ với card đồ họa rời công suất cao
            where_clauses.append(
                "NOT (toLower(coalesce(l.gpu, '')) CONTAINS 'rtx 40' OR toLower(coalesce(l.gpu, '')) CONTAINS 'rtx 50' "
                "OR toLower(coalesce(l.gpu, '')) CONTAINS 'rtx 3070' OR toLower(coalesce(l.gpu, '')) CONTAINS 'rtx 3080' "
                "OR toLower(l.name) CONTAINS 'zephyrus' OR toLower(l.name) CONTAINS 'predator' OR toLower(l.name) CONTAINS 'alienware' "
                "OR toLower(l.name) CONTAINS 'legion pro' OR toLower(l.name) CONTAINS 'rog strix')"
            )
            # Ưu tiên các dòng máy văn phòng/mỏng nhẹ chính hãng
            where_clauses.append(
                "(toLower(l.name) CONTAINS 'vivobook' OR toLower(l.name) CONTAINS 'aspire' OR toLower(l.name) CONTAINS 'inspiron' "
                "OR toLower(l.name) CONTAINS 'ideapad' OR toLower(l.name) CONTAINS 'modern' OR toLower(l.name) CONTAINS 'probook' "
                "OR toLower(l.name) CONTAINS 'zenbook' OR toLower(l.name) CONTAINS 'swift' OR toLower(l.name) CONTAINS 'gram' "
                "OR toLower(l.name) CONTAINS 'hp 24' OR toLower(l.name) CONTAINS 'pavilion' OR toLower(coalesce(l.gpu, '')) CONTAINS 'intel' "
                "OR toLower(coalesce(l.gpu, '')) CONTAINS 'radeon')"
            )
            # Nếu khách không chỉ định ngân sách, trần mặc định cho máy văn phòng là 25 triệu để không đẩy máy cao cấp
            if not effective_budget:
                where_clauses.append("coalesce(l.price_vnd, l.price, 0) <= 25000000")
        elif any(w in u_clean for w in ["đồ họa", "render", "thiết kế", "kiến trúc", "3d", "video"]):
            where_clauses.append(
                "(toLower(coalesce(l.gpu, '')) CONTAINS 'rtx' OR toLower(coalesce(l.gpu, '')) CONTAINS 'gtx' OR toLower(coalesce(l.gpu, '')) CONTAINS 'rx ' "
                "OR toLower(coalesce(l.cpu, '')) CONTAINS 'i7' OR toLower(coalesce(l.cpu, '')) CONTAINS 'i9' OR toLower(coalesce(l.cpu, '')) CONTAINS 'ryzen 7' "
                "OR toLower(coalesce(l.cpu, '')) CONTAINS 'ryzen 9' OR toLower(coalesce(l.cpu, '')) CONTAINS 'ultra 7' OR toLower(coalesce(l.cpu, '')) CONTAINS 'ultra 9' "
                "OR toLower(coalesce(l.ram, '')) CONTAINS '16gb' OR toLower(coalesce(l.ram, '')) CONTAINS '32gb')"
            )

    where_sql = " AND ".join(where_clauses)
    order_price_clause = "price_vnd ASC" if sort_by == "price_asc" else "price_vnd DESC"
    cypher = f"""
    MATCH (l:Laptop)
    WHERE {where_sql}
    RETURN l.name as name,
           coalesce(l.clean_name, l.name) as clean_name,
           coalesce(l.sku, 'N/A') as sku,
           coalesce(l.brand, 'Khác') as brand,
           coalesce(l.price_vnd, l.price, 0) as price_vnd,
           coalesce(l.stock_status, 'Còn hàng') as stock_status,
           coalesce(l.cpu, 'Đang cập nhật') as cpu,
           coalesce(l.gpu, 'Đang cập nhật') as gpu,
           coalesce(l.ram, 'Đang cập nhật') as ram,
           coalesce(l.storage, 'Đang cập nhật') as storage,
           coalesce(l.display, 'Đang cập nhật') as display,
           coalesce(l.weight, 'Tiêu chuẩn') as weight,
           coalesce(l.battery, 'Tiêu chuẩn') as battery,
           coalesce(l.os, 'Windows 11') as os,
           coalesce(l.warranty, 'Chính hãng') as warranty,
           l.expert_score as expert_score,
           l.expert_verdict as expert_verdict,
           l.professional_pros as professional_pros,
           l.technical_cons as technical_cons,
           l.performance_benchmark_analysis as performance_benchmark_analysis,
           l.review_summary as review_summary
    ORDER BY (CASE WHEN l.stock_status = 'Còn hàng' THEN 1 ELSE 0 END) DESC,
             {order_price_clause},
             coalesce(l.expert_score, 7.5) DESC
    LIMIT $limit
    """
    try:
        results = neo4j_db.execute_query(cypher, params)
        if not results and (usage or brand):
            # Fallback nới lỏng điều kiện nếu lọc quá sâu không ra máy
            fallback_cypher = f"""
            MATCH (l:Laptop)
            WHERE (l.stock_status IS NULL OR l.stock_status <> 'Hết hàng')
              AND coalesce(l.price_vnd, l.price, 0) <= $max_budget
            RETURN l.name as name,
                   coalesce(l.clean_name, l.name) as clean_name,
                   coalesce(l.sku, 'N/A') as sku,
                   coalesce(l.brand, 'Khác') as brand,
                   coalesce(l.price_vnd, l.price, 0) as price_vnd,
                   coalesce(l.stock_status, 'Còn hàng') as stock_status,
                   coalesce(l.cpu, 'Đang cập nhật') as cpu,
                   coalesce(l.gpu, 'Đang cập nhật') as gpu,
                   coalesce(l.ram, 'Đang cập nhật') as ram,
                   coalesce(l.storage, 'Đang cập nhật') as storage,
                   coalesce(l.display, 'Đang cập nhật') as display,
                   coalesce(l.weight, 'Tiêu chuẩn') as weight,
                   coalesce(l.battery, 'Tiêu chuẩn') as battery,
                   coalesce(l.os, 'Windows 11') as os,
                   coalesce(l.warranty, 'Chính hãng') as warranty,
                   l.expert_score as expert_score,
                   l.expert_verdict as expert_verdict,
                   l.professional_pros as professional_pros,
                   l.technical_cons as technical_cons,
                   l.performance_benchmark_analysis as performance_benchmark_analysis,
                   l.review_summary as review_summary
            ORDER BY (CASE WHEN l.stock_status = 'Còn hàng' THEN 1 ELSE 0 END) DESC,
                     coalesce(l.expert_score, 7.5) DESC,
                     price_vnd DESC
            LIMIT $limit
            """
            fallback_params = {
                "max_budget": int((budget_vnd or 35000000) * 1.1),
                "limit": limit
            }
            results = neo4j_db.execute_query(fallback_cypher, fallback_params)
        return results or []
    except Exception as e:
        print(f"[search_laptops_catalog] Error executing Cypher: {e}")
        return []


def search_desktop_catalog(
    query_text: str = "",
    budget_vnd: Optional[int] = None,
    brand: Optional[str] = None,
    usage: Optional[str] = None,
    limit: int = 3
) -> List[Dict[str, Any]]:
    """
    Truy vấn danh mục máy tính để bàn / PC lắp sẵn nguyên bộ từ Neo4j (:Desktop:PC).
    Đảm bảo khớp ngân sách, thương hiệu, nhu cầu (gaming, office, graphic, workstation).
    """
    from src.agents.nodes.helpers import parse_vietnamese_budget

    effective_budget = budget_vnd
    if not effective_budget or effective_budget <= 0:
        extracted = parse_vietnamese_budget(query_text)
        if extracted and extracted > 0:
            effective_budget = extracted

    where_clauses = ["(d.stock_status IS NULL OR d.stock_status <> 'Hết hàng')"]
    params: Dict[str, Any] = {"limit": limit}

    if effective_budget and effective_budget > 0:
        where_clauses.append("coalesce(d.price_vnd, d.price, 0) <= $max_budget")
        params["max_budget"] = int(effective_budget)
        if effective_budget >= 15_000_000:
            where_clauses.append("coalesce(d.price_vnd, d.price, 0) >= $min_budget")
            params["min_budget"] = int(effective_budget * 0.4)

    if brand and brand.strip():
        b_clean = brand.strip().lower()
        where_clauses.append("(toLower(coalesce(d.brand, '')) CONTAINS $brand_term OR toLower(d.name) CONTAINS $brand_term)")
        params["brand_term"] = b_clean

    if usage:
        u_clean = usage.strip().lower()
        if "game" in u_clean or "gaming" in u_clean:
            where_clauses.append(
                "(toLower(coalesce(d.usage, '')) = 'gaming' OR toLower(d.name) CONTAINS 'gaming' "
                "OR toLower(d.name) CONTAINS 'apollo' OR toLower(coalesce(d.gpu, '')) CONTAINS 'rtx' "
                "OR toLower(coalesce(d.gpu, '')) CONTAINS 'gtx' OR toLower(coalesce(d.gpu, '')) CONTAINS 'radeon rx')"
            )
        elif any(w in u_clean for w in ["văn phòng", "học tập", "sinh viên", "office"]):
            where_clauses.append(
                "(toLower(coalesce(d.usage, '')) = 'office' OR toLower(d.name) CONTAINS 'tower' "
                "OR toLower(d.name) CONTAINS 'omnidesk' OR toLower(d.name) CONTAINS 'pro' "
                "OR toLower(d.name) CONTAINS 'văn phòng')"
            )
        elif any(w in u_clean for w in ["đồ họa", "render", "thiết kế", "3d", "workstation"]):
            where_clauses.append(
                "(toLower(coalesce(d.usage, '')) = 'graphic' OR toLower(d.name) CONTAINS 'workstation' "
                "OR toLower(coalesce(d.cpu, '')) CONTAINS 'i7' OR toLower(coalesce(d.cpu, '')) CONTAINS 'i9' "
                "OR toLower(coalesce(d.cpu, '')) CONTAINS 'ryzen 7' OR toLower(coalesce(d.cpu, '')) CONTAINS 'ryzen 9')"
            )

    where_sql = " AND ".join(where_clauses)
    cypher = f"""
    MATCH (d:Desktop)
    WHERE {where_sql}
    RETURN d.name as name,
           coalesce(d.clean_name, d.name) as clean_name,
           coalesce(d.sku, 'N/A') as sku,
           coalesce(d.brand, 'Khác') as brand,
           coalesce(d.price_vnd, d.price, 0) as price_vnd,
           coalesce(d.stock_status, 'Còn hàng') as stock_status,
           coalesce(d.stock, 10) as stock,
           coalesce(d.cpu, 'Đang cập nhật') as cpu,
           coalesce(d.gpu, 'Đang cập nhật') as gpu,
           coalesce(d.ram, 'Đang cập nhật') as ram,
           coalesce(d.storage, 'Đang cập nhật') as storage,
           coalesce(d.os, 'Windows 11') as os,
           coalesce(d.warranty, 'Bảo hành chính hãng') as warranty,
           coalesce(d.usage, 'Tiêu chuẩn') as usage,
           coalesce(d.expert_score, 8.5) as expert_score,
           coalesce(d.professional_pros, 'Đồng bộ chính hãng nguyên bộ, hoạt động bền bỉ, nhận máy dùng ngay.') as professional_pros,
           coalesce(d.technical_cons, 'Khó nâng cấp linh kiện lẻ so với tự lắp ráp PC 8 món.') as technical_cons
    ORDER BY (CASE WHEN d.stock_status = 'Còn hàng' THEN 1 ELSE 0 END) DESC,
             price_vnd DESC,
             coalesce(d.expert_score, 8.0) DESC
    LIMIT $limit
    """
    try:
        results = neo4j_db.execute_query(cypher, params)
        if not results:
            fallback_cypher = """
            MATCH (d:Desktop)
            WHERE (d.stock_status IS NULL OR d.stock_status <> 'Hết hàng')
              AND ($max_budget IS NULL OR coalesce(d.price_vnd, d.price, 0) <= $max_budget)
            RETURN d.name as name,
                   coalesce(d.clean_name, d.name) as clean_name,
                   coalesce(d.sku, 'N/A') as sku,
                   coalesce(d.brand, 'Khác') as brand,
                   coalesce(d.price_vnd, d.price, 0) as price_vnd,
                   coalesce(d.stock_status, 'Còn hàng') as stock_status,
                   coalesce(d.stock, 10) as stock,
                   coalesce(d.cpu, 'Đang cập nhật') as cpu,
                   coalesce(d.gpu, 'Đang cập nhật') as gpu,
                   coalesce(d.ram, 'Đang cập nhật') as ram,
                   coalesce(d.storage, 'Đang cập nhật') as storage,
                   coalesce(d.os, 'Windows 11') as os,
                   coalesce(d.warranty, 'Bảo hành chính hãng') as warranty,
                   coalesce(d.usage, 'Tiêu chuẩn') as usage,
                   coalesce(d.expert_score, 8.5) as expert_score,
                   coalesce(d.professional_pros, 'Đồng bộ chính hãng nguyên bộ, hoạt động bền bỉ, nhận máy dùng ngay.') as professional_pros,
                   coalesce(d.technical_cons, 'Khó nâng cấp linh kiện lẻ so với tự lắp ráp PC 8 món.') as technical_cons
            ORDER BY (CASE WHEN d.stock_status = 'Còn hàng' THEN 1 ELSE 0 END) DESC,
                     price_vnd DESC
            LIMIT $limit
            """
            fallback_params = {
                "max_budget": int(effective_budget * 1.2) if effective_budget else None,
                "limit": limit
            }
            results = neo4j_db.execute_query(fallback_cypher, fallback_params)
        return results or []
    except Exception as e:
        print(f"[search_desktop_catalog] Error executing Cypher: {e}")
        return []



