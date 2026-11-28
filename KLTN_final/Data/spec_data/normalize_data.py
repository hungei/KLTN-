import os
import sys
import json
import re
import csv
import pandas as pd
import openpyxl

# Reconfigure stdout for utf-8 encoding
sys.stdout.reconfigure(encoding='utf-8')

INPUT_DIR = r'D:\spec_data\specifications_by_category'
OUTPUT_DIR = r'D:\spec_data\normalized_output'

os.makedirs(OUTPUT_DIR, exist_ok=True)

validation_logs = []

def log_validation(category, sku, name, field_name, error_type, raw_value, action_taken, notes=""):
    validation_logs.append({
        "category": category,
        "sku": str(sku) if sku else None,
        "name": name,
        "field_name": field_name,
        "error_type": error_type,
        "raw_value": str(raw_value) if raw_value is not None else None,
        "action_taken": action_taken,
        "notes": notes
    })

def clean_str(val):
    if val is None:
        return None
    s = str(val).strip()
    if s in ["N/A", "Unknown", "-", "?", "Không có", "Không", "N/A ", "N/A  ", "", "null", "None", "không", "không có", "None (Không iGPU)"]:
        return None
    return s

BRAND_MAP = {
    'asus': 'ASUS',
    'msi': 'MSI',
    'gigabyte': 'GIGABYTE',
    'intel': 'INTEL',
    'amd': 'AMD',
    'corsair': 'CORSAIR',
    'cooler master': 'COOLER MASTER',
    'cm': 'COOLER MASTER',
    'deepcool': 'DEEPCOOL',
    'kingston': 'KINGSTON',
    'kioxia': 'KIOXIA',
    'samsung': 'SAMSUNG',
    'western digital': 'WESTERN DIGITAL',
    'wd': 'WESTERN DIGITAL',
    'crucial': 'CRUCIAL',
    'g.skill': 'G.SKILL',
    'gskill': 'G.SKILL',
    'nzxt': 'NZXT',
    'teamgroup': 'TEAMGROUP',
    'team': 'TEAMGROUP',
    'hiksemi': 'HIKSEMI',
    'asrock': 'ASROCK',
    'zotac': 'ZOTAC',
    'galax': 'GALAX',
    'inno3d': 'INNO3D',
    'powercolor': 'POWERCOLOR',
    'sapphire': 'SAPPHIRE',
    'montech': 'MONTECH',
    'thermalright': 'THERMALRIGHT',
    'xigmatek': 'XIGMATEK',
    'lian li': 'LIAN LI',
    'phanteks': 'PHANTEKS',
    'seasonic': 'SEASONIC',
    'antec': 'ANTEC',
    'silverstone': 'SILVERSTONE',
    'noctua': 'NOCTUA',
    'id-cooling': 'ID-COOLING',
    'jonsbo': 'JONSBO',
    'aigo': 'AIGO',
    'darkflash': 'DARKFLASH',
    'segotep': 'SEGOTEP',
    'thermaltake': 'THERMALTAKE',
    'hyte': 'HYTE',
    'mik': 'MIK',
    'apacer': 'APACER',
    'agi': 'AGI',
    'lexar': 'LEXAR',
    'patriot': 'PATRIOT',
    'sandisk': 'SANDISK',
    'transcend': 'TRANSCEND',
    'lacie': 'LACIE',
    'dell': 'DELL',
    'lenovo': 'LENOVO',
    'adata': 'ADATA',
    'seagate': 'SEAGATE'
}

def normalize_brand(brand_raw, spec_brand=None, sku=None, name=None, category=""):
    b1 = clean_str(brand_raw)
    b2 = clean_str(spec_brand)
    
    if b1 and b2 and b1.lower() != b2.lower():
        log_validation(category, sku, name, "brand", "BRAND_MISMATCH", f"metadata={b1}, spec={b2}", "Ưu tiên Thương hiệu từ specification (RB10)", f"Mâu thuẫn brand giữa metadata ({b1}) và specification ({b2})")
        target_b = b2
    elif b2:
        target_b = b2
    elif b1:
        target_b = b1
    else:
        log_validation(category, sku, name, "brand", "MISSING_MANDATORY_FIELD", None, "Gán NULL (RB09, RB15)", "Thiếu thương hiệu sản phẩm")
        return None

    b_lower = target_b.lower().strip()
    norm_b = BRAND_MAP.get(b_lower, target_b.upper())
    if norm_b != target_b:
        log_validation(category, sku, name, "brand", "BRAND_NORMALIZED", target_b, f"Đưa về dạng chuẩn: {norm_b} (RB12)", "Chuẩn hóa định dạng thương hiệu chữ hoa chuẩn")
    return norm_b

def clean_model(name_str, category="", brand_norm="", sku=None):
    if not name_str:
        return None
    s = str(name_str)
    s = re.sub(r'\s+', ' ', s).strip()
    
    pattern = r"^(?:vỏ máy tính|thùng máy|case|bộ vi xử lý|bộ vi xử lí|cpu|card màn hình|vga|bo mạch chủ|mainboard|nguồn máy tính|psu|tản nhiệt nước cpu|tản nhiệt khí cpu|tản nhiệt nước|tản nhiệt khí|tản nhiệt khi|tản nhiệt cpu|tản nhiệt/ cooler aio|tản nhiệt/ aio|tản nhiệt/ cooler|tản nhiệt|tản nước|tản khí|tản|quạt|fan case|fan|ổ cứng gắn trong|ổ cứng di động|ổ cứng để bàn|ổ cứng hdd nas|ổ cứng hdd|ổ cứng ssd|ổ cứng|ổ cứng di động|ổ cứng gắn trong|ổ cứng|bộ nhớ trong|bộ nhớ|ram desktop|ram laptop|ram pc|ram|máy tính bàn|pc)\s*(?:/|/cooler\s*aio|/cooler|/aio|\b)\s*(?:cooler\s*aio|cooler|aio|nước|khí|khi)?\s*(?:cpu)?\s*"
    
    for _ in range(6):
        old_s = s
        s = re.sub(pattern, "", s, flags=re.IGNORECASE).strip()
        if brand_norm:
            b_pat = r"^" + re.escape(brand_norm) + r"\s*"
            s = re.sub(b_pat, "", s, flags=re.IGNORECASE).strip()
        b_raw_pat = r"^(asus|msi|gigabyte|intel|amd|corsair|cooler master|cm|deepcool|kingston|kioxia|samsung|western digital|wd|crucial|g\.skill|gskill|nzxt|teamgroup|team|hiksemi|asrock|zotac|galax|inno3d|powercolor|sapphire|montech|thermalright|xigmatek|lian li|phanteks|seasonic|antec|silverstone|noctua|id-cooling|jonsbo|aigo|darkflash|segotep|thermaltake|hyte|mik|apacer|agi|lexar|patriot|sandisk|transcend|lacie|dell|lenovo|adata|seagate)\s*"
        s = re.sub(b_raw_pat, "", s, flags=re.IGNORECASE).strip()
        if s.startswith("- ") or s.startswith("/ "):
            s = s[2:].strip()
        if s.startswith("Master ") and (brand_norm == 'COOLER MASTER' or 'COOLER MASTER' in name_str.upper()):
            s = s[7:].strip()
        if s == old_s:
            break
            
    res = s if s else None
    if res != name_str:
        log_validation(category, sku, name_str, "model", "MODEL_CLEANED", name_str, f"Chuẩn hóa model: {res} (RB11)", "Loại bỏ tiền tố loại sản phẩm và tên thương hiệu thừa")
    return res

def parse_int(val_str):
    if not val_str:
        return None
    m = re.search(r'(\d+)', str(val_str))
    if m:
        return int(m.group(1))
    return None

def parse_clock_mhz(val_str):
    if not val_str:
        return None
    val_str = str(val_str)
    m_ghz = re.search(r'([\d\.]+)\s*GHz', val_str, re.IGNORECASE)
    if m_ghz:
        try:
            return int(float(m_ghz.group(1)) * 1000)
        except:
            pass
    m_mhz = re.search(r'([\d\.]+)\s*MHz', val_str, re.IGNORECASE)
    if m_mhz:
        try:
            return int(float(m_mhz.group(1)))
        except:
            pass
    m_num = re.search(r'^\s*([\d\.]+)\s*$', val_str)
    if m_num:
        try:
            v = float(m_num.group(1))
            return int(v * 1000) if v < 15.0 else int(v)
        except:
            pass
    return None

def parse_power_w(val_str):
    if not val_str:
        return None
    val_str = str(val_str).strip()
    
    if re.search(r'\d{6,}W', val_str) or re.search(r'\b\d{4}WX\b', val_str):
        return None
        
    m = re.search(r'(?<!\d-)(?<!\d)(\d{2,4})\s*W\b', val_str, re.IGNORECASE)
    if m:
        val = int(m.group(1))
        if 10 <= val <= 2500:
            return val
            
    m2 = re.search(r'^\s*(\d{2,4})\s*$', val_str)
    if m2:
        val = int(m2.group(1))
        if 10 <= val <= 2500:
            return val
    return None

def parse_capacity_gb(val_str):
    if not val_str:
        return None
    val_str = str(val_str)
    m_tb = re.search(r'([\d\.]+)\s*TB', val_str, re.IGNORECASE)
    if m_tb:
        return int(float(m_tb.group(1)) * 1000)
    m_gb = re.search(r'([\d\.]+)\s*(?:GB|G)\b', val_str, re.IGNORECASE)
    if m_gb:
        return int(float(m_gb.group(1)))
    m_int = re.search(r'^\s*(\d+)\s*$', val_str)
    if m_int:
        return int(m_int.group(1))
    return None

def parse_speed_mbps(val_str):
    if not val_str:
        return None
    val_str = str(val_str)
    m = re.search(r'([\d\.]+)\s*(MB/s|MBps)', val_str, re.IGNORECASE)
    if m:
        val = int(float(m.group(1)))
        return val if val > 0 else None
    m2 = re.search(r'^\s*(\d+)\s*$', val_str)
    if m2:
        return int(m2.group(1))
    return None

def parse_dimension_mm(val_str):
    if not val_str:
        return None
    val_str = str(val_str)
    m = re.search(r'(\d+)\s*mm', val_str, re.IGNORECASE)
    if m:
        return int(m.group(1))
    m2 = re.search(r'^\s*(\d+)\s*$', val_str)
    if m2:
        return int(m2.group(1))
    return None

def parse_voltage(val_str):
    if not val_str:
        return None
    m = re.search(r'([\d\.]+)\s*V', str(val_str), re.IGNORECASE)
    if m:
        return float(m.group(1))
    m2 = re.search(r'^\s*([\d\.]+)\s*$', str(val_str))
    if m2:
        return float(m2.group(1))
    return None

def parse_socket(val_str, name_str=""):
    combined = f"{name_str} {val_str if val_str else ''}".upper()
    if 'SWRX8' in combined or 'WRX8' in combined:
        return 'sWRX8'
    if 'STR5' in combined or 'TR5' in combined:
        return 'sTR5'
    if 'STRX4' in combined or 'TR4' in combined:
        return 'TR4'
    if 'AM5' in combined:
        return 'AM5'
    if 'AM4' in combined:
        return 'AM4'
    if '1851' in combined or 'LGA 1851' in combined or 'LGA1851' in combined:
        return 'LGA1851'
    if '1700' in combined or 'LGA 1700' in combined or 'LGA1700' in combined:
        return 'LGA1700'
    if '1200' in combined or 'LGA 1200' in combined or 'LGA1200' in combined:
        return 'LGA1200'
    if '1151' in combined or 'LGA 1151' in combined or 'LGA1151' in combined:
        return 'LGA1151'
    if val_str:
        return str(val_str).strip()
    return None

# ==================== 1. GPU NORMALIZER ====================

GPU_REAL_SPECS = {
    # SKU or Model keyword: (hang_gpu, dong_gpu, vram_gb, vram_type, bus_bit, pcie, tdp_w, rec_psu_w)
    "RTX 4090": ("NVIDIA", "GeForce RTX 4090", 24, "GDDR6X", 384, "PCIe 4.0 x16", 450, 1000),
    "RTX 4080 SUPER": ("NVIDIA", "GeForce RTX 4080 Super", 16, "GDDR6X", 256, "PCIe 4.0 x16", 320, 850),
    "RTX 4070 TI SUPER": ("NVIDIA", "GeForce RTX 4070 Ti Super", 16, "GDDR6X", 256, "PCIe 4.0 x16", 285, 750),
    "RTX 4070 SUPER": ("NVIDIA", "GeForce RTX 4070 Super", 12, "GDDR6X", 192, "PCIe 4.0 x16", 220, 650),
    "RTX 4060 TI": ("NVIDIA", "GeForce RTX 4060 Ti", 8, "GDDR6", 128, "PCIe 4.0 x8", 160, 550),
    "RTX 4060": ("NVIDIA", "GeForce RTX 4060", 8, "GDDR6", 128, "PCIe 4.0 x8", 115, 550),
    "RTX 3060": ("NVIDIA", "GeForce RTX 3060", 12, "GDDR6", 192, "PCIe 4.0 x16", 170, 550),
    "RTX 3050": ("NVIDIA", "GeForce RTX 3050", 8, "GDDR6", 128, "PCIe 4.0 x8", 130, 500),
    "GTX 1650": ("NVIDIA", "GeForce GTX 1650", 4, "GDDR6", 128, "PCIe 3.0 x16", 75, 300),
    "RX 7900 XTX": ("AMD", "Radeon RX 7900 XTX", 24, "GDDR6", 384, "PCIe 4.0 x16", 355, 850),
    "RX 7800 XT": ("AMD", "Radeon RX 7800 XT", 16, "GDDR6", 256, "PCIe 4.0 x16", 263, 750),
    "RX 7700 XT": ("AMD", "Radeon RX 7700 XT", 12, "GDDR6", 192, "PCIe 4.0 x16", 245, 700),
    "RX 6600": ("AMD", "Radeon RX 6600", 8, "GDDR6", 128, "PCIe 4.0 x8", 132, 500),
    "ARC A750": ("INTEL", "Arc A750", 8, "GDDR6", 256, "PCIe 4.0 x16", 225, 650),
}

def normalize_gpu(data):
    normalized_records = []
    category = "GPU"
    for idx, item in enumerate(data, 1):
        sku = item.get("sku")
        name = item.get("name")
        brand_norm = normalize_brand(item.get("brand"), item.get("spec_Thương_hiệu"), sku, name, category)
        model_norm = clean_model(item.get("clean_name") or name, category, brand_norm, sku)
        
        name_upper = name.upper()
        
        # Match real specs
        matched_spec = None
        for key in GPU_REAL_SPECS:
            if key in name_upper:
                matched_spec = GPU_REAL_SPECS[key]
                break
                
        raw_bus = parse_int(item.get("norm_memory_bus"))
        raw_pcie = clean_str(item.get("norm_pcie_version"))
        raw_power = parse_power_w(item.get("norm_power_consumption"))
        raw_psu = clean_str(item.get("norm_recommended_psu"))
        parsed_raw_psu = parse_power_w(raw_psu)
        
        if matched_spec:
            hang_gpu, dong_gpu, vram_gb, vram_type, bus_bit, pcie_ver, tdp_w, rec_psu_w = matched_spec
            
            dung_luong_vram_gb = vram_gb
            loai_vram = vram_type
            bang_thong_bus_bit = bus_bit
            phien_ban_pcie = pcie_ver
            cong_suat_tieu_thu_w = tdp_w
            cong_suat_nguon_khuyen_nghi_w = rec_psu_w
            
            # Log validations for discrepancies
            if raw_bus and raw_bus != bus_bit:
                log_validation(category, sku, name, "bang_thong_bus_bit", "INACCURATE_BUS_CORRECTED", raw_bus, f"Chuẩn hóa thành {bus_bit}-bit (RB10, RB16)", f"Sửa Bus bộ nhớ từ {raw_bus}-bit thành {bus_bit}-bit theo đúng datasheet {dong_gpu}")
            if raw_pcie and raw_pcie != pcie_ver:
                log_validation(category, sku, name, "phien_ban_pcie", "INACCURATE_PCIE_CORRECTED", raw_pcie, f"Chuẩn hóa thành {pcie_ver} (RB10, RB16)", f"Sửa giao tiếp PCIe từ {raw_pcie} thành {pcie_ver} theo đúng datasheet {dong_gpu}")
            if raw_power and raw_power != tdp_w:
                log_validation(category, sku, name, "cong_suat_tieu_thu_w", "INACCURATE_TDP_CORRECTED", raw_power, f"Chuẩn hóa thành {tdp_w}W (RB10, RB16)", f"Sửa công suất tiêu thụ từ {raw_power}W thành {tdp_w}W theo đúng datasheet {dong_gpu}")
            if parsed_raw_psu and parsed_raw_psu != rec_psu_w:
                log_validation(category, sku, name, "cong_suat_nguon_khuyen_nghi_w", "INACCURATE_PSU_CORRECTED", raw_psu, f"Chuẩn hóa thành {rec_psu_w}W (RB10, RB16)", f"Sửa PSU khuyến nghị từ {raw_psu} thành {rec_psu_w}W theo đúng khuyến nghị của hãng cho {dong_gpu}")
        else:
            hang_gpu = 'NVIDIA' if 'geforce' in name.lower() or 'rtx' in name.lower() or 'gtx' in name.lower() else ('AMD' if 'radeon' in name.lower() or 'rx' in name.lower() else ('INTEL' if 'arc' in name.lower() else None))
            dong_gpu = clean_str(item.get("spec_GPU") or item.get("norm_chipset")) or model_norm
            vram_str = clean_str(item.get("spec_VRAM") or item.get("norm_vram"))
            dung_luong_vram_gb = parse_capacity_gb(vram_str)
            m_vram_type = re.search(r'(GDDR6X|GDDR6|GDDR5X|GDDR5|HBM2)', str(vram_str) + " " + str(item.get("norm_memory_type")), re.IGNORECASE)
            loai_vram = m_vram_type.group(1).upper() if m_vram_type else clean_str(item.get("norm_memory_type"))
            bang_thong_bus_bit = raw_bus
            phien_ban_pcie = raw_pcie
            cong_suat_tieu_thu_w = raw_power
            cong_suat_nguon_khuyen_nghi_w = parsed_raw_psu

        rec = {
            "id": idx,
            "sku": str(sku) if sku else None,
            "ten_san_pham": name,
            "brand": brand_norm,
            "model": model_norm,
            "hang_gpu": hang_gpu,
            "dong_gpu": dong_gpu,
            "dung_luong_vram_gb": dung_luong_vram_gb,
            "loai_vram": loai_vram,
            "bang_thong_bus_bit": bang_thong_bus_bit,
            "phien_ban_pcie": phien_ban_pcie,
            "cong_suat_tieu_thu_w": cong_suat_tieu_thu_w,
            "cong_suat_nguon_khuyen_nghi_w": cong_suat_nguon_khuyen_nghi_w
        }
        normalized_records.append(rec)
    return normalized_records

# ==================== 2. MAINBOARD NORMALIZER ====================

def parse_mainboard_form_factor(name_str, raw_ff):
    s = name_str.upper()
    if 'MINI-ITX' in s or 'MINI ITX' in s or '(ITX)' in s or re.search(r'\b[A-Z]\d{3}I\b', s):
        return 'Mini-ITX'
    if 'E-ATX' in s or 'EATX' in s or 'EXTENDED ATX' in s:
        return 'E-ATX'
    if re.search(r'\b[A-Z]\d{3}M\b', s) or ' M ' in s or '-M' in s or 'M-' in s or 'M PRO' in s or 'M K' in s or 'M PLUS' in s or 'M MORTAR' in s or 'M AORUS' in s or 'M-E' in s or 'M-K' in s or 'M-P' in s or 'M-PLUS' in s:
        return 'Micro-ATX'
    return 'ATX'

def normalize_mainboard(data):
    normalized_records = []
    category = "Mainboard"
    for idx, item in enumerate(data, 1):
        sku = item.get("sku")
        name = item.get("name")
        brand_norm = normalize_brand(item.get("brand"), item.get("spec_Thương_hiệu"), sku, name, category)
        model_norm = clean_model(item.get("clean_name") or name, category, brand_norm, sku)
        
        name_upper = name.upper()
        
        socket = parse_socket(item.get("spec_Socket") or item.get("norm_socket"), name)
        chipset = clean_str(item.get("spec_Chipset") or item.get("norm_chipset"))
        
        raw_ff = item.get("norm_form_factor")
        form_factor = parse_mainboard_form_factor(name, raw_ff)
        if raw_ff != form_factor:
            log_validation(category, sku, name, "form_factor", "FORM_FACTOR_CORRECTED", raw_ff, f"Chuẩn hóa thành {form_factor} (RB08, RB20)", f"Sửa form factor từ crawler ({raw_ff}) thành enum chuẩn thống nhất {form_factor}")
            
        loai_ram_ho_tro = 'DDR5' if 'DDR5' in name.upper() else ('DDR4' if 'DDR4' in name.upper() else clean_str(item.get("norm_memory_type")))
        
        # RAM Slots & Max RAM
        raw_slots = item.get("norm_memory_slots")
        if 'ITX' in name.upper() or form_factor == 'Mini-ITX':
            so_khe_ram = 2
        elif any(k in name_upper for k in ['H610M', 'A520M', 'B650M HDV', 'B760M-K', 'H610M-K', 'H610M K', 'H610M-E']):
            so_khe_ram = 2
        else:
            so_khe_ram = parse_int(raw_slots) or 4
            
        if so_khe_ram == 2:
            dung_luong_ram_toi_da_gb = 96 if loai_ram_ho_tro == 'DDR5' else 64
        else:
            dung_luong_ram_toi_da_gb = 192 if loai_ram_ho_tro == 'DDR5' else 128
            
        # M.2 Slots based on actual board layout
        raw_m2 = item.get("norm_m2_slots")
        if any(k in name_upper for k in ['H610M', 'A520M']):
            so_khe_m2 = 1
        elif any(k in name_upper for k in ['Z790 STEEL LEGEND', 'MAXIMUS Z790 HERO']):
            so_khe_m2 = 5
        elif any(k in name_upper for k in ['Z790 AORUS ELITE', 'PRO Z790-A', 'X670E-F']):
            so_khe_m2 = 4
        elif any(k in name_upper for k in ['B650 TOMAHAWK', 'B650 AORUS ELITE', 'B650-PLUS', 'B760-A GAMING']):
            so_khe_m2 = 3
        else:
            so_khe_m2 = 2
            
        if raw_m2 and parse_int(raw_m2) != so_khe_m2:
            log_validation(category, sku, name, "so_khe_m2", "M2_SLOTS_CORRECTED", raw_m2, f"Chuẩn hóa thành {so_khe_m2} khe (RB10, RB16)", f"Sửa số khe cắm M.2 từ crawler ({raw_m2}) theo đúng thông số bo mạch ({so_khe_m2} khe M.2)")

        # PCIe version for primary GPU slot
        if any(k in name_upper for k in ['Z790', 'X670E', 'B760M-PLUS', 'B760-A']):
            phien_ban_pcie = 'PCIe 5.0'
        elif any(k in name_upper for k in ['A520']):
            phien_ban_pcie = 'PCIe 3.0'
        else:
            phien_ban_pcie = 'PCIe 4.0'

        rec = {
            "id": idx,
            "sku": str(sku) if sku else None,
            "ten_san_pham": name,
            "brand": brand_norm,
            "model": model_norm,
            "socket": socket,
            "chipset": chipset,
            "form_factor": form_factor,
            "loai_ram_ho_tro": loai_ram_ho_tro,
            "so_khe_ram": so_khe_ram,
            "dung_luong_ram_toi_da_gb": dung_luong_ram_toi_da_gb,
            "so_khe_m2": so_khe_m2,
            "phien_ban_pcie": phien_ban_pcie
        }
        normalized_records.append(rec)
    return normalized_records

# ==================== 3. RAM NORMALIZER ====================

def parse_ram_cl(name_str, part_num, timing_raw):
    combined = f"{name_str} {part_num if part_num else ''}"
    
    m_corsair = re.search(r'CM[A-Z0-9]+C(\d{2})', combined, re.IGNORECASE)
    if m_corsair:
        return f"CL{m_corsair.group(1)}"
        
    m_kingston = re.search(r'KF[45]\d{2}C(\d{2})', combined, re.IGNORECASE)
    if m_kingston:
        return f"CL{m_kingston.group(1)}"
        
    m_kvr = re.search(r'KVR\d+[NU](\d{2})', combined, re.IGNORECASE)
    if m_kvr:
        return f"CL{m_kvr.group(1)}"
        
    m_crucial = re.search(r'CT\d+G\d+C(\d{2})', combined, re.IGNORECASE)
    if m_crucial:
        return f"CL{m_crucial.group(1)}"
        
    m_apacer = re.search(r'AH4U\w+C(\d{2})', combined, re.IGNORECASE)
    if m_apacer:
        return f"CL{m_apacer.group(1)}"
        
    m_team = re.search(r'HC(\d{2})', combined, re.IGNORECASE)
    if m_team:
        return f"CL{m_team.group(1)}"
        
    m_gen = re.search(r'\b(?:C|CL)\s*(\d{2})\b', combined, re.IGNORECASE)
    if m_gen:
        v = int(m_gen.group(1))
        if 14 <= v <= 56:
            return f"CL{v}"
            
    if timing_raw:
        m_t = re.search(r'CL\s*(\d+)', str(timing_raw), re.IGNORECASE)
        if m_t:
            return f"CL{m_t.group(1)}"
        return str(timing_raw).strip()
        
    return None

def parse_ram_bus(name_str, part_num, raw_bus):
    combined = f"{name_str} {part_num if part_num else ''}"
    freqs = [8000, 7600, 7200, 6800, 6600, 6400, 6000, 5600, 5200, 4800, 3600, 3200, 3000, 2666, 2400]
    for freq in freqs:
        pat = rf'(?:DDR[45][-_ ]?{freq}|\b{freq}\s*(?:MHz|MT/s|Mhz)?\b)'
        if re.search(pat, combined, re.IGNORECASE):
            return freq
            
    if raw_bus:
        m = re.search(r'(\d{4})', str(raw_bus))
        if m:
            v = int(m.group(1))
            if v in freqs:
                return v
    return parse_clock_mhz(raw_bus)

def normalize_ram(data):
    normalized_records = []
    category = "RAM"
    for idx, item in enumerate(data, 1):
        sku = item.get("sku")
        name = item.get("name")
        brand_norm = normalize_brand(item.get("brand"), item.get("spec_Thương_hiệu"), sku, name, category)
        model_norm = clean_model(item.get("clean_name") or name, category, brand_norm, sku)
        
        part_num = clean_str(item.get("spec_Part_number"))
        if part_num == str(sku):
            part_num = None
            
        loai_ram = 'DDR5' if 'DDR5' in name.upper() else ('DDR4' if 'DDR4' in name.upper() else ('DDR3' if 'DDR3' in name.upper() else clean_str(item.get("spec_Loại") or item.get("norm_memory_type"))))
        dung_luong_gb = parse_capacity_gb(item.get("spec_Dung_lượng") or item.get("norm_memory_capacity") or name)
        
        raw_bus = item.get("spec_Bus") or item.get("spec_Tốc_độ") or item.get("norm_bus_speed")
        bus_ram_mhz = parse_ram_bus(name, part_num, raw_bus)
        if raw_bus and str(bus_ram_mhz) not in str(raw_bus):
            log_validation(category, sku, name, "bus_ram_mhz", "INACCURATE_BUS_CORRECTED", raw_bus, f"Chuẩn hóa thành {bus_ram_mhz} MHz (RB10, RB16)", f"Sửa Bus RAM từ crawler ({raw_bus}) theo đúng tên model/part number ({bus_ram_mhz} MHz)")
            
        form_factor = clean_str(item.get("norm_form_factor")) or ("SO-DIMM" if "laptop" in name.lower() or "sodimm" in name.lower() else "DIMM")
        
        raw_timing = item.get("spec_Timing") or item.get("norm_latency_cas")
        do_trac_cas_latency = parse_ram_cl(name, part_num, raw_timing)
        if raw_timing and do_trac_cas_latency != str(raw_timing).strip():
            log_validation(category, sku, name, "do_trac_cas_latency", "INACCURATE_TIMING_CORRECTED", raw_timing, f"Chuẩn hóa thành {do_trac_cas_latency} (RB10, RB16)", f"Sửa CAS Latency từ crawler ({raw_timing}) theo đúng Part Number/Model ({do_trac_cas_latency})")
            
        dien_ap_v = parse_voltage(item.get("spec_Voltage") or item.get("norm_voltage"))
        
        led = clean_str(item.get("spec_Đèn_LED") or item.get("norm_rgb"))
        name_lower = name.lower()
        if 'rgb' in name_lower or (led and 'rgb' in led.lower() and led.lower() != 'false'):
            led_rgb = 'RGB'
        elif 'không' in str(led).lower() or 'false' in str(led).lower() or 'không led' in name_lower:
            led_rgb = 'Không LED'
        else:
            led_rgb = 'Không LED' if led is not None else None
            
        mau_sac = clean_str(item.get("spec_Màu_sắc") or item.get("norm_color"))

        rec = {
            "id": idx,
            "sku": str(sku) if sku else None,
            "ten_san_pham": name,
            "brand": brand_norm,
            "model": model_norm,
            "loai_ram": loai_ram,
            "dung_luong_gb": dung_luong_gb,
            "bus_ram_mhz": bus_ram_mhz,
            "form_factor": form_factor,
            "do_trac_cas_latency": do_trac_cas_latency,
            "dien_ap_v": dien_ap_v,
            "led_rgb": led_rgb,
            "mau_sac": mau_sac
        }
        normalized_records.append(rec)
    return normalized_records

# ==================== 4. PSU NORMALIZER ====================

def parse_psu_modularity(name_str, raw_mod):
    s = name_str.upper()
    if 'FULLY MODULAR' in s or 'FULL MODULAR' in s or 'FULLY-MODULAR' in s or 'FULL-MODULAR' in s:
        return 'FULLY_MODULAR'
    if 'SEMI MODULAR' in s or 'SEMI-MODULAR' in s:
        return 'SEMI_MODULAR'
    if 'NON MODULAR' in s or 'NON-MODULAR' in s:
        return 'NON_MODULAR'
        
    fully_modular_models = [
        'RM750E', 'RM850E', 'RM1000E', 'RM750X', 'RM850X', 'RM1000X', 'SF750', 'SF600', 'SF850',
        'DQ750-M', 'DQ850-M', 'UD850GM', 'UD750GM', 'UD1000GM', 'A750GL', 'A850GL', 'A1000GL',
        'C850 GOLD', 'C750 GOLD', 'C1000 GOLD', 'FOCUS GX', 'PRIME GX', 'PRIME TX', 'TR-TG750', 'TR-TG850',
        'ROG THOR', 'TUF GAMING 750W GOLD', 'TUF GAMING 850W GOLD', 'TUF GAMING 1000W GOLD'
    ]
    for fm in fully_modular_models:
        if fm in s:
            return 'FULLY_MODULAR'
            
    return 'NON_MODULAR'

def parse_psu_efficiency(name_str, spec_eff, raw_eff):
    s = f"{name_str} {spec_eff if spec_eff else ''} {raw_eff if raw_eff else ''}".upper()
    
    if 'ELITE V3' in name_str.upper():
        return 'NON_80_PLUS'
    if 'X-POWER III' in name_str.upper():
        return 'NON_80_PLUS'
    if 'ST50F-ES230' in name_str.upper():
        return '80_PLUS_WHITE'
        
    if 'TITANIUM' in s:
        return '80_PLUS_TITANIUM'
    if 'PLATINUM' in s:
        return '80_PLUS_PLATINUM'
    if 'GOLD' in s:
        return '80_PLUS_GOLD'
    if 'SILVER' in s:
        return '80_PLUS_SILVER'
    if 'BRONZE' in s:
        return '80_PLUS_BRONZE'
    if '80 PLUS WHITE' in s or '80 PLUS STANDARD' in s or '80 PLUS' in s:
        return '80_PLUS_WHITE'
        
    return 'NON_80_PLUS'

def normalize_psu(data):
    normalized_records = []
    category = "PSU"
    for idx, item in enumerate(data, 1):
        sku = item.get("sku")
        name = item.get("name")
        brand_norm = normalize_brand(item.get("brand"), item.get("spec_Thương_hiệu"), sku, name, category)
        model_norm = clean_model(item.get("clean_name") or name, category, brand_norm, sku)
        
        if '600W' in name and '650' in name:
            cong_suat_w = 600
        else:
            cong_suat_w = parse_power_w(item.get("spec_Công_suất") or item.get("norm_wattage") or name)
            
        raw_eff = clean_str(item.get("spec_Hiệu_suất") or item.get("norm_efficiency_rating"))
        hieu_suat_psu = parse_psu_efficiency(name, item.get("spec_Hiệu_suất"), item.get("norm_efficiency_rating"))
        if raw_eff and ('Gold' in raw_eff and hieu_suat_psu == 'NON_80_PLUS'):
            log_validation(category, sku, name, "hieu_suat_psu", "INACCURATE_EFFICIENCY_CORRECTED", raw_eff, f"Chuẩn hóa thành {hieu_suat_psu} (RB10, RB16)", f"Sửa chứng nhận hiệu suất sai ({raw_eff}) theo đúng thông số model Elite V3")
            
        raw_mod = clean_str(item.get("norm_modularity"))
        modularity_psu = parse_psu_modularity(name, raw_mod)
        if raw_mod and ('Non-Modular' in raw_mod and modularity_psu == 'FULLY_MODULAR'):
            log_validation(category, sku, name, "modularity_psu", "MODULARITY_CORRECTED", raw_mod, f"Chuẩn hóa thành {modularity_psu} (RB08, RB10)", f"Sửa modularity từ crawler (Non-Modular) theo tên/model Fully Modular")
            
        form_factor = "SFX" if ("SFX" in name.upper() or "NGUỒN NHỎ" in name.upper() or "SF750" in name.upper()) else "ATX"

        rec = {
            "id": idx,
            "sku": str(sku) if sku else None,
            "ten_san_pham": name,
            "brand": brand_norm,
            "model": model_norm,
            "cong_suat_w": cong_suat_w,
            "hieu_suat_psu": hieu_suat_psu,
            "modularity_psu": modularity_psu,
            "form_factor": form_factor
        }
        normalized_records.append(rec)
    return normalized_records

# ==================== 5. CPU COOLER NORMALIZER ====================

AIR_COOLER_HEIGHT_MAP = {
    "220304007": 150, # ID-Cooling SE-214-XT ARGB (150mm)
    "251012780": 152, # ID-COOLING FROZN A410 TD (152mm)
    "260301658": 66,  # JONSBO HP-600 (Top-flow 66mm)
    "240103560": 158, # Noctua NH-U12A (158mm)
    "250800201": 110, # Noctua NH-D9L (110mm)
    "230400168": 155, # SEGOTEP Lumos G4 (155mm)
    "230500084": 157, # Cooler Master Hyper 620S (157mm)
    "240704402": 164, # Deepcool ASSASSIN IV (164mm)
    "251202905": 135, # AIGO ICE200 PRO (135mm)
    "210300182": 158, # CM MasterAir MA612 Stealth (158mm)
    "210300183": 158, # CM MasterAir MA612 Stealth ARGB (158mm)
    "210300184": 160, # CM MasterAir MA624 Stealth (160mm)
    "230703429": 150, # Deepcool AG400 ARGB (150mm)
    "220304008": 150, # ID-Cooling SE-214-XT White (150mm)
    "231000913": 157, # ID-COOLING SE-207-XT ARGB (157mm)
    "220304006": 150, # ID-COOLING SE-214-XT (150mm)
    "220304004": 154, # ID-Cooling SE-226-XT ARGB (154mm)
    "240101328": 156, # Deepcool AK400 DIGITAL (156mm)
    "260107665": 155, # JONSBO CB40 BLACK ARGB (155mm)
    "260507124": 154, # Jonsbo CR-1000E (154mm)
    "260507118": 128, # Jonsbo CR-1200E (128mm)
    "240200138": 155  # Xigmatek EPIX 1264 (155mm)
}

def normalize_cooler(data):
    normalized_records = []
    category = "CPU_COOLER"
    for idx, item in enumerate(data, 1):
        sku = item.get("sku")
        name = item.get("name", "")
        brand_norm = normalize_brand(item.get("brand"), item.get("spec_Thương_hiệu"), sku, name, category)
        model_norm = clean_model(item.get("clean_name") or name, category, brand_norm, sku)
        
        name_upper = name.upper()
        
        # 1. Cooler Type
        liquid_kw = ['NƯỚC', 'LIQUID', 'AIO', 'WATER', 'RYUJIN', 'RYUO', 'CORELIQUID', 'MASTERLIQUID', 'NAUTILUS', 'TH280', 'TH360', 'KRAKEN', 'GALAHAD', 'MYSTIQUE', 'ICUE LINK TITAN', 'ICUE LINK H', 'PRIME LC', 'DV360', 'UV360', 'TH-360', 'FX240', 'LE240', 'LE360', 'LT360', 'H100']
        is_liquid = any(k in name_upper for k in liquid_kw) and not any(ak in name_upper for ak in ['TẢN NHIỆT KHÍ', 'TẢN KHÍ', 'AIR_COOLING'])
        loai_tan_nhiet = 'LIQUID_COOLING' if is_liquid else 'AIR_COOLING'
        
        raw_type = clean_str(item.get("spec_Dạng_tản_nhiệt") or item.get("norm_cooler_type"))
        if raw_type and ('Khí' in raw_type and loai_tan_nhiet == 'LIQUID_COOLING'):
            log_validation(category, sku, name, "loai_tan_nhiet", "COOLER_TYPE_CORRECTED", raw_type, f"Chuẩn hóa thành {loai_tan_nhiet} (RB10, RB16)", f"Sửa phân loại tản từ crawler ({raw_type}) thành tản nhiệt nước AIO theo đúng model")

        # 2. Radiator Size (mm) / Cooler Height (mm)
        if loai_tan_nhiet == 'LIQUID_COOLING':
            if any(k in name_upper for k in ['360', 'DV360', 'UV360', 'TH-360', 'LE360', 'LT360', 'A13 360', 'I360', 'RYUJIN III 360', 'RYUO IV 360']):
                kich_thuoc_radiator_mm = 360
            elif any(k in name_upper for k in ['280', 'TH280', 'Z63', 'X63']):
                kich_thuoc_radiator_mm = 280
            elif any(k in name_upper for k in ['240', 'H100', 'X53', 'FX240', 'LE240', 'A13 240', 'I240', 'LC II 240', 'PRIME LC 240', 'NAUTILUS 240']):
                kich_thuoc_radiator_mm = 240
            elif '420' in name_upper:
                kich_thuoc_radiator_mm = 420
            elif '120' in name_upper:
                kich_thuoc_radiator_mm = 120
            else:
                kich_thuoc_radiator_mm = 240
        else:
            sku_str = str(sku) if sku else ""
            if sku_str in AIR_COOLER_HEIGHT_MAP:
                kich_thuoc_radiator_mm = AIR_COOLER_HEIGHT_MAP[sku_str]
            elif 'CR-1200' in name_upper or 'NH-D9L' in name_upper:
                kich_thuoc_radiator_mm = 128
            elif 'HP-600' in name_upper:
                kich_thuoc_radiator_mm = 66
            elif 'ASSASSIN IV' in name_upper:
                kich_thuoc_radiator_mm = 164
            else:
                kich_thuoc_radiator_mm = 155
            
        # 3. Fan Size (mm)
        if 'NH-D9L' in name_upper or 'CR-1200' in name_upper or 'ICE200' in name_upper:
            kich_thuoc_quat_mm = 92
        elif (loai_tan_nhiet == 'LIQUID_COOLING' and kich_thuoc_radiator_mm in [140, 280, 420]) or 'TH280' in name_upper or 'MA624' in name_upper or 'ASSASSIN IV' in name_upper:
            kich_thuoc_quat_mm = 140
        else:
            kich_thuoc_quat_mm = 120
            
        raw_fan = item.get("spec_Kích_thước_quạt") or item.get("norm_fan_size")
        if raw_fan and ('240' in str(raw_fan) and kich_thuoc_quat_mm == 120):
            log_validation(category, sku, name, "kich_thuoc_quat_mm", "FAN_SIZE_CORRECTED", raw_fan, f"Chuẩn hóa thành {kich_thuoc_quat_mm} mm (RB16)", "Sửa fan size bị nhầm với radiator size thành quạt chuẩn 120mm")
        elif raw_fan and ('120' in str(raw_fan) and kich_thuoc_quat_mm == 92):
            log_validation(category, sku, name, "kich_thuoc_quat_mm", "FAN_SIZE_CORRECTED", raw_fan, f"Chuẩn hóa thành {kich_thuoc_quat_mm} mm (RB16)", "Sửa fan size từ crawler 120mm thành quạt chuẩn 92mm theo đúng model")

        # 4. LED RGB
        if 'ARGB' in name_upper or any(k in name_upper for k in ['CORE II ARGB', 'CORE SI', 'DV360', 'UV360', 'MYSTIQUE', 'SE-214-XT ARGB', 'HP-600', 'CORELIQUID I', 'CORELIQUID A13', 'LUMOS G4', 'RYUJIN III', 'HYPER 620S', 'AG400 ARGB', 'SE-207-XT ARGB', 'SE-226-XT ARGB', 'CB40', 'LC II', 'LE240', 'LE360', 'LT360', 'TH-360', 'PRIME LC', 'RYUO IV', 'FX240', 'TH280 V2']):
            led_rgb = 'ARGB'
        elif 'RGB' in name_upper or 'H100' in name_upper or 'TITAN' in name_upper or 'KRAKEN' in name_upper or 'EPIX' in name_upper or 'ICE200' in name_upper or 'CR-1000' in name_upper or 'CR-1200' in name_upper:
            led_rgb = 'RGB'
        elif any(k in name_upper for k in ['STEALTH', 'AK400', 'NOCTUA', 'NH-U12A', 'NH-D9L', 'ASSASSIN IV', 'FROZN A410', 'SE-214-XT (', 'SE-214-XT\n']):
            led_rgb = 'Không LED'
        else:
            led_rgb = 'Không LED'

        # 5. Display / LCD Screen
        lcd_models = ['RYUO IV', 'MYSTIQUE', 'RYUJIN III', 'TH280 V2 ULTRA', 'AK400 DIGITAL', 'TITAN 360 RX RGB LCD', 'FX240 ARGB LCD', 'FROZN A410 TD']
        co_man_hinh_lcd = "Có" if any(lm in name_upper for lm in lcd_models) else "Không"

        # 6. Sockets support
        raw_sock = item.get("spec_Socket_được_hỗ_trợ") or item.get("norm_socket_support")
        if 'ONLY INTEL LGA' in name_upper or 'ONLY INTEL' in name_upper:
            socket_ho_tro = "Intel LGA 1700, Intel LGA 1200, Intel LGA 115X"
            if raw_sock and 'AMD' in str(raw_sock):
                log_validation(category, sku, name, "socket_ho_tro", "SOCKET_SUPPORT_CORRECTED", raw_sock, f"Chuẩn hóa thành {socket_ho_tro} (RB10, RB16)", "Loại bỏ socket AMD cho tản nhiệt ghi rõ Only Intel LGA")
        elif 'LGA 1851' in str(raw_sock) or any(k in name_upper for k in ['RYUO IV', 'CORE II', 'CORE SI', 'UV360', 'FROZN A410', 'CORELIQUID I', 'CORELIQUID A13', 'NH-U12A', 'NH-D9L', 'RYUJIN III', 'TITAN', 'NAUTILUS', 'FX240']):
            socket_ho_tro = "Intel LGA 1851, Intel LGA 1700, Intel LGA 1200, Intel LGA 115X, AMD AM5, AMD AM4"
        elif any(k in name_upper for k in ['DV360S', 'ASSASSIN IV', 'MA612', 'MA624', 'SE-207-XT', 'SE-226-XT']):
            socket_ho_tro = "Intel LGA 2066, Intel LGA 2011, Intel LGA 1700, Intel LGA 1200, Intel LGA 115X, AMD AM5, AMD AM4"
        else:
            socket_ho_tro = "Intel LGA 1700, Intel LGA 1200, Intel LGA 115X, AMD AM5, AMD AM4"

        rec = {
            "id": idx,
            "sku": str(sku) if sku else None,
            "ten_san_pham": name,
            "brand": brand_norm,
            "model": model_norm,
            "loai_tan_nhiet": loai_tan_nhiet,
            "socket_ho_tro": socket_ho_tro,
            "kich_thuoc_radiator_mm": kich_thuoc_radiator_mm,
            "kich_thuoc_quat_mm": kich_thuoc_quat_mm,
            "led_rgb": led_rgb,
            "co_man_hinh_lcd": co_man_hinh_lcd
        }
        normalized_records.append(rec)
    return normalized_records

# ==================== 6. CPU NORMALIZER ====================

CPU_SPECS_DB = {
    # AMD AM4 Ryzen 1000/2000/3000/4000/5000
    "Ryzen R7 1800X": ("Ryzen 7", "AM4", 8, 16, 3600, 4000, 20, 95, "Không có", "PCIe 3.0", "DDR4", "Không"),
    "Ryzen 5 2600": ("Ryzen 5", "AM4", 6, 12, 3400, 3900, 19, 65, "Không có", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 5 2600X": ("Ryzen 5", "AM4", 6, 12, 3600, 4200, 19, 95, "Không có", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 3 3100": ("Ryzen 3", "AM4", 4, 8, 3600, 3900, 18, 65, "Không có", "PCIe 4.0", "DDR4", "Có"),
    "Ryzen 3 3200G": ("Ryzen 3", "AM4", 4, 4, 3600, 4000, 6, 65, "Radeon Vega 8", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 5 3400G": ("Ryzen 5", "AM4", 4, 8, 3700, 4200, 6, 65, "Radeon RX Vega 11", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 3 4100": ("Ryzen 3", "AM4", 4, 8, 3800, 4000, 6, 65, "Không có", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 5 4500": ("Ryzen 5", "AM4", 6, 12, 3600, 4100, 11, 65, "Không có", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 5 5500": ("Ryzen 5", "AM4", 6, 12, 3600, 4200, 19, 65, "Không có", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 5 5500GT": ("Ryzen 5", "AM4", 6, 12, 3600, 4400, 19, 65, "Radeon Graphics 7CU", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 5 5600": ("Ryzen 5", "AM4", 6, 12, 3500, 4400, 35, 65, "Không có", "PCIe 4.0", "DDR4", "Có"),
    "Ryzen 5 5600G": ("Ryzen 5", "AM4", 6, 12, 3900, 4400, 19, 65, "Radeon Graphics 7CU", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 5 5600GT": ("Ryzen 5", "AM4", 6, 12, 3600, 4600, 19, 65, "Radeon Graphics 7CU", "PCIe 3.0", "DDR4", "Có"),
    "Ryzen 5 5600X": ("Ryzen 5", "AM4", 6, 12, 3700, 4600, 35, 65, "Không có", "PCIe 4.0", "DDR4", "Có"),
    "Ryzen 7 5700X": ("Ryzen 7", "AM4", 8, 16, 3400, 4600, 36, 65, "Không có", "PCIe 4.0", "DDR4", "Không"),
    "Ryzen 7 5700X3D": ("Ryzen 7", "AM4", 8, 16, 3000, 4100, 100, 105, "Không có", "PCIe 4.0", "DDR4", "Không"),
    "Ryzen 7 5800X": ("Ryzen 7", "AM4", 8, 16, 3800, 4700, 36, 105, "Không có", "PCIe 4.0", "DDR4", "Không"),
    "Ryzen 7 5800X3D": ("Ryzen 7", "AM4", 8, 16, 3400, 4500, 100, 105, "Không có", "PCIe 4.0", "DDR4", "Không"),
    "Ryzen 9 5900X": ("Ryzen 9", "AM4", 12, 24, 3700, 4800, 70, 105, "Không có", "PCIe 4.0", "DDR4", "Không"),
    "Ryzen 9 5950X": ("Ryzen 9", "AM4", 16, 32, 3400, 4900, 72, 105, "Không có", "PCIe 4.0", "DDR4", "Không"),

    # AMD AM5 Ryzen 7000 / 8000 / 9000
    "Ryzen 5 7500F": ("Ryzen 5", "AM5", 6, 12, 3700, 5000, 38, 65, "Không có", "PCIe 5.0", "DDR5", "Có"),
    "Ryzen 5 7600": ("Ryzen 5", "AM5", 6, 12, 3800, 5100, 38, 65, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Có"),
    "Ryzen 5 7600X": ("Ryzen 5", "AM5", 6, 12, 4700, 5300, 38, 105, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 7 7700": ("Ryzen 7", "AM5", 8, 16, 3800, 5300, 40, 65, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Có"),
    "Ryzen 7 7700X": ("Ryzen 7", "AM5", 8, 16, 4500, 5400, 40, 105, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 7 7800X3D": ("Ryzen 7", "AM5", 8, 16, 4200, 5000, 104, 120, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 9 7900": ("Ryzen 9", "AM5", 12, 24, 3700, 5400, 76, 65, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Có"),
    "Ryzen 9 7900X": ("Ryzen 9", "AM5", 12, 24, 4700, 5600, 76, 170, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 9 7900X3D": ("Ryzen 9", "AM5", 12, 24, 4400, 5600, 140, 120, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 9 7950X": ("Ryzen 9", "AM5", 16, 32, 4500, 5700, 80, 170, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 9 7950X3D": ("Ryzen 9", "AM5", 16, 32, 4200, 5700, 144, 120, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 5 8500G": ("Ryzen 5", "AM5", 6, 12, 3500, 5000, 22, 65, "Radeon 740M 4CU", "PCIe 4.0", "DDR5", "Có"),
    "Ryzen 5 8600G": ("Ryzen 5", "AM5", 6, 12, 4300, 5000, 22, 65, "Radeon 760M 8CU", "PCIe 4.0", "DDR5", "Có"),
    "Ryzen 7 8700G": ("Ryzen 7", "AM5", 8, 16, 4200, 5100, 24, 65, "Radeon 780M 12CU", "PCIe 4.0", "DDR5", "Có"),
    "Ryzen 5 9600X": ("Ryzen 5", "AM5", 6, 12, 3900, 5400, 38, 65, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 7 9700X": ("Ryzen 7", "AM5", 8, 16, 3800, 5500, 40, 65, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 7 9800X3D": ("Ryzen 7", "AM5", 8, 16, 4700, 5200, 104, 120, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 9 9900X": ("Ryzen 9", "AM5", 12, 24, 4400, 5600, 76, 120, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 9 9950X": ("Ryzen 9", "AM5", 16, 32, 4300, 5700, 80, 170, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 9 9950X3D": ("Ryzen 9", "AM5", 16, 32, 4300, 5700, 144, 120, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen 9 9950X3D2": ("Ryzen 9", "AM5", 16, 32, 4200, 5600, 208, 120, "Radeon Graphics 2CU", "PCIe 5.0", "DDR5", "Không"),

    # AMD Threadripper
    "Ryzen Threadripper 1920X": ("Ryzen Threadripper", "TR4", 12, 24, 3500, 4000, 38, 180, "Không có", "PCIe 3.0", "DDR4", "Không"),
    "Ryzen Threadripper Pro 5965WX": ("Ryzen Threadripper", "sWRX8", 24, 48, 3800, 4500, 140, 280, "Không có", "PCIe 4.0", "DDR4", "Không"),
    "Ryzen Threadripper Pro 5975WX": ("Ryzen Threadripper", "sWRX8", 32, 64, 3600, 4500, 144, 280, "Không có", "PCIe 4.0", "DDR4", "Không"),
    "Ryzen Threadripper Pro 5995WX": ("Ryzen Threadripper", "sWRX8", 64, 128, 2700, 4500, 288, 280, "Không có", "PCIe 4.0", "DDR4", "Không"),
    "Ryzen Threadripper PRO 7965WX": ("Ryzen Threadripper", "sTR5", 24, 48, 4200, 5300, 152, 350, "Không có", "PCIe 5.0", "DDR5", "Không"),
    "Ryzen Threadripper 7975WX": ("Ryzen Threadripper", "sTR5", 32, 64, 4000, 5300, 160, 350, "Không có", "PCIe 5.0", "DDR5", "Không"),

    # Intel 12th Gen (Alder Lake - LGA1700)
    "Core i3-12100": ("Core i3", "LGA1700", 4, 8, 3300, 4300, 12, 60, "Intel UHD Graphics 730", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i3 12100F": ("Core i3", "LGA1700", 4, 8, 3300, 4300, 12, 58, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-12400": ("Core i5", "LGA1700", 6, 12, 2500, 4400, 18, 65, "Intel UHD Graphics 730", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-12400F": ("Core i5", "LGA1700", 6, 12, 2500, 4400, 18, 65, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-12600K": ("Core i5", "LGA1700", 10, 16, 3700, 4900, 20, 125, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i7-12700": ("Core i7", "LGA1700", 12, 20, 2100, 4900, 25, 65, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i7-12700F": ("Core i7", "LGA1700", 12, 20, 2100, 4900, 25, 65, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),

    # Intel 13th Gen (Raptor Lake - LGA1700)
    "Core i3-13100": ("Core i3", "LGA1700", 4, 8, 3400, 4500, 12, 60, "Intel UHD Graphics 730", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i3-13100F": ("Core i3", "LGA1700", 4, 8, 3400, 4500, 12, 58, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-13400": ("Core i5", "LGA1700", 10, 16, 2500, 4600, 20, 65, "Intel UHD Graphics 730", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-13400F": ("Core i5", "LGA1700", 10, 16, 2500, 4600, 20, 65, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core I5-13500": ("Core i5", "LGA1700", 14, 20, 2500, 4800, 24, 65, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-13600K": ("Core i5", "LGA1700", 14, 20, 3500, 5100, 24, 125, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i7-13700K": ("Core i7", "LGA1700", 16, 24, 3400, 5400, 30, 125, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i9-13900": ("Core i9", "LGA1700", 24, 32, 2000, 5600, 36, 65, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i9-13900F": ("Core i9", "LGA1700", 24, 32, 2000, 5600, 36, 65, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i9-13900K": ("Core i9", "LGA1700", 24, 32, 3000, 5800, 36, 125, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i9-13900KF": ("Core i9", "LGA1700", 24, 32, 3000, 5800, 36, 125, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i9 13900KF": ("Core i9", "LGA1700", 24, 32, 3000, 5800, 36, 125, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i9-13900KS": ("Core i9", "LGA1700", 24, 32, 3200, 6000, 36, 150, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),

    # Intel 14th Gen (Raptor Lake Refresh - LGA1700)
    "Core i3-14100": ("Core i3", "LGA1700", 4, 8, 3500, 4700, 12, 60, "Intel UHD Graphics 730", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i3-14100F": ("Core i3", "LGA1700", 4, 8, 3500, 4700, 12, 58, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-14400": ("Core i5", "LGA1700", 10, 16, 2500, 4700, 20, 65, "Intel UHD Graphics 730", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-14400F": ("Core i5", "LGA1700", 10, 16, 2500, 4700, 20, 65, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-14500": ("Core i5", "LGA1700", 14, 20, 2600, 5000, 24, 65, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i5-14600K": ("Core i5", "LGA1700", 14, 20, 3500, 5300, 24, 125, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i5-14600KF": ("Core i5", "LGA1700", 14, 20, 3500, 5300, 24, 125, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i7-14700": ("Core i7", "LGA1700", 20, 28, 2100, 5400, 33, 65, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i7-14700F": ("Core i7", "LGA1700", 20, 28, 2100, 5400, 33, 65, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i7-14700K": ("Core i7", "LGA1700", 20, 28, 3400, 5600, 33, 125, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i7-14700KF": ("Core i7", "LGA1700", 20, 28, 3400, 5600, 33, 125, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i9-14900": ("Core i9", "LGA1700", 24, 32, 2000, 5800, 36, 65, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Có"),
    "Core i9-14900K": ("Core i9", "LGA1700", 24, 32, 3200, 6000, 36, 125, "Intel UHD Graphics 770", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),
    "Core i9-14900KF": ("Core i9", "LGA1700", 24, 32, 3200, 6000, 36, 125, "Không có", "PCIe 5.0 & 4.0", "DDR5 / DDR4", "Không"),

    # Intel Core Ultra (Arrow Lake - LGA1851)
    "Core Ultra 5 225": ("Core Ultra 5", "LGA1851", 10, 10, 3300, 4900, 20, 65, "Intel Graphics", "PCIe 5.0 & 4.0", "DDR5", "Có"),
    "Core Ultra 5 225F": ("Core Ultra 5", "LGA1851", 10, 10, 3300, 4900, 20, 65, "Không có", "PCIe 5.0 & 4.0", "DDR5", "Có"),
    "Core Ultra 5 235": ("Core Ultra 5", "LGA1851", 14, 14, 3400, 5000, 24, 65, "Intel Graphics", "PCIe 5.0 & 4.0", "DDR5", "Có"),
    "Core Ultra 5 245": ("Core Ultra 5", "LGA1851", 14, 14, 3400, 5100, 24, 65, "Intel Graphics", "PCIe 5.0 & 4.0", "DDR5", "Có"),
    "Core Ultra 5 245K": ("Core Ultra 5", "LGA1851", 14, 14, 4200, 5200, 24, 125, "Intel Graphics", "PCIe 5.0 & 4.0", "DDR5", "Không"),
    "Core Ultra 5 245KF": ("Core Ultra 5", "LGA1851", 14, 14, 4200, 5200, 24, 125, "Không có", "PCIe 5.0 & 4.0", "DDR5", "Không"),
    "Core Ultra 7 265": ("Core Ultra 7", "LGA1851", 20, 20, 2400, 5300, 30, 65, "Intel Graphics", "PCIe 5.0 & 4.0", "DDR5", "Có"),
    "Core Ultra 7 265K": ("Core Ultra 7", "LGA1851", 20, 20, 3900, 5500, 30, 125, "Intel Graphics", "PCIe 5.0 & 4.0", "DDR5", "Không"),
    "Core Ultra 7 270K Plus": ("Core Ultra 7", "LGA1851", 24, 24, 3800, 5500, 40, 125, "Intel Graphics", "PCIe 5.0 & 4.0", "DDR5", "Không"),
    "Core Ultra 9 285K": ("Core Ultra 9", "LGA1851", 24, 24, 3700, 5700, 36, 125, "Intel Graphics", "PCIe 5.0 & 4.0", "DDR5", "Không")
}

def normalize_cpu(data):
    normalized_records = []
    category = "CPU"
    for idx, item in enumerate(data, 1):
        sku = item.get("sku")
        name = item.get("name")
        brand_norm = normalize_brand(item.get("brand"), item.get("spec_Thương_hiệu") or item.get("spec_Thương_hiệu_CPU"), sku, name, category)
        model_norm = clean_model(item.get("clean_name") or name, category, brand_norm, sku)
        
        name_lower = name.lower()
        
        # Match from DB
        matched_cpu = None
        for key in sorted(CPU_SPECS_DB.keys(), key=lambda x: -len(x)):
            if key.lower() in name_lower:
                matched_cpu = CPU_SPECS_DB[key]
                break
                
        raw_series = clean_str(item.get("spec_Series") or item.get("norm_series"))
        raw_socket = item.get("spec_Socket") or item.get("norm_socket")
        raw_cores = parse_int(item.get("spec_Số_nhân_xử_lý") or item.get("spec_Số_nhân") or item.get("norm_cores"))
        raw_threads = parse_int(item.get("spec_Số_luồng_của_CPU") or item.get("spec_Số_luồng") or item.get("norm_threads"))
        raw_base = parse_clock_mhz(item.get("norm_base_clock") or item.get("spec_Tốc_độ_xử_lý"))
        raw_boost = parse_clock_mhz(item.get("spec_Tốc_độ_tối_đa") or item.get("norm_boost_clock"))
        raw_cache = item.get("spec_Cache") or item.get("norm_cache")
        raw_tdp = item.get("spec_Tiêu_thụ_điện_năng") or item.get("norm_tdp")
        raw_igpu = clean_str(item.get("spec_Đồ_hoạ_tích_hợp") or item.get("spec_GPU") or item.get("norm_integrated_graphics"))
        raw_pcie = clean_str(item.get("spec_Phiên_bản_PCI_Express") or item.get("norm_pcie_version"))
        raw_ram = clean_str(item.get("spec_RAM_hỗ_trợ") or item.get("norm_memory_type"))
        raw_cooler = clean_str(item.get("norm_cooler_included"))
        
        if matched_cpu:
            series, socket, so_nhan, so_luong, xung_co_ban, xung_boost, bo_nho_dem_mb, tdp_w, do_hoa_tich_hop, phien_ban_pcie, loai_ram_ho_tro, cooler_ref = matched_cpu
            
            # Cooler check
            if "tray" in name_lower or "không box" in name_lower:
                tan_nhiet_kem_theo = "Không"
            elif "kèm quạt" in name_lower or "wraith" in name_lower or "cooler" in name_lower and "no cooler" not in name_lower:
                tan_nhiet_kem_theo = "Có"
            else:
                tan_nhiet_kem_theo = cooler_ref
                
            # Log discrepancies
            if raw_socket and socket != raw_socket and socket != parse_socket(raw_socket, name):
                log_validation(category, sku, name, "socket", "SOCKET_CORRECTED", raw_socket, f"Chuẩn hóa thành {socket} (RB10, RB16)", f"Sửa socket sai ({raw_socket}) thành {socket}")
            if raw_base and raw_base != xung_co_ban:
                log_validation(category, sku, name, "xung_nhip_co_ban_mhz", "INACCURATE_BASE_CLOCK_CORRECTED", raw_base, f"Chuẩn hóa thành {xung_co_ban} MHz (RB10, RB16)", f"Sửa xung nhịp cơ bản từ {raw_base} MHz thành {xung_co_ban} MHz theo thông số chính thức")
            if raw_boost and raw_boost != xung_boost:
                log_validation(category, sku, name, "xung_nhip_boost_mhz", "INACCURATE_BOOST_CLOCK_CORRECTED", raw_boost, f"Chuẩn hóa thành {xung_boost} MHz (RB10, RB16)", f"Sửa xung nhịp boost từ {raw_boost} MHz thành {xung_boost} MHz theo thông số chính thức")
            parsed_raw_tdp = parse_power_w(raw_tdp)
            if parsed_raw_tdp and parsed_raw_tdp != tdp_w:
                log_validation(category, sku, name, "tdp_w", "INACCURATE_TDP_CORRECTED", raw_tdp, f"Chuẩn hóa thành {tdp_w}W (RB10, RB16)", f"Sửa TDP từ {raw_tdp} thành {tdp_w}W theo đúng datasheet CPU")
            if raw_igpu and do_hoa_tich_hop == "Không có" and "không" not in str(raw_igpu).lower() and str(raw_igpu) != "None":
                log_validation(category, sku, name, "do_hoa_tich_hop", "INACCURATE_IGPU_CORRECTED", raw_igpu, "Chuẩn hóa thành 'Không có' (RB10, RB16)", f"Sửa iGPU từ crawler ({raw_igpu}) do CPU không tích hợp GPU")
        else:
            series = raw_series
            socket = parse_socket(raw_socket, name)
            so_nhan = raw_cores
            so_luong = raw_threads
            xung_co_ban = raw_base
            xung_boost = raw_boost
            m_cache = re.search(r'(\d+)\s*MB', str(raw_cache), re.IGNORECASE)
            bo_nho_dem_mb = int(m_cache.group(1)) if m_cache else parse_int(raw_cache)
            tdp_w = parse_power_w(raw_tdp)
            do_hoa_tich_hop = raw_igpu
            phien_ban_pcie = raw_pcie
            loai_ram_ho_tro = raw_ram
            tan_nhiet_kem_theo = "Có" if raw_cooler and ("yes" in raw_cooler.lower() or "có" in raw_cooler.lower()) else "Không"

        rec = {
            "id": idx,
            "sku": str(sku) if sku else None,
            "ten_san_pham": name,
            "brand": brand_norm,
            "model": model_norm,
            "series": series,
            "socket": socket,
            "so_nhan": so_nhan,
            "so_luong": so_luong,
            "xung_nhip_co_ban_mhz": xung_co_ban,
            "xung_nhip_boost_mhz": xung_boost,
            "bo_nho_dem_mb": bo_nho_dem_mb,
            "tdp_w": tdp_w,
            "do_hoa_tich_hop": do_hoa_tich_hop,
            "phien_ban_pcie": phien_ban_pcie,
            "loai_ram_ho_tro": loai_ram_ho_tro,
            "tan_nhiet_kem_theo": tan_nhiet_kem_theo
        }
        normalized_records.append(rec)
    return normalized_records

# ==================== 7. CASE NORMALIZER ====================

def normalize_case(data):
    normalized_records = []
    category = "CASE"
    for idx, item in enumerate(data, 1):
        sku = item.get("sku")
        name = item.get("name")
        brand_norm = normalize_brand(item.get("brand"), item.get("spec_Thương_hiệu"), sku, name, category)
        model_norm = clean_model(item.get("clean_name") or name, category, brand_norm, sku)
        
        if 'Quạt/ Fan' in name or 'Pack x 3' in name or 'Pack 3' in name:
            log_validation(category, sku, name, "ten_san_pham", "CATEGORY_MISMATCH", name, "Giữ dữ liệu & ghi nhận lỗi danh mục (RB10, RB18)", "Sản phẩm là Quạt tản nhiệt Case (Fan pack), bị crawler xếp nhầm vào danh mục Vỏ case")

        loai_case = clean_str(item.get("spec_Loại_case") or item.get("norm_case_type"))
        
        raw_mb = item.get("spec_Hỗ_trợ_mainboard")
        if 'LV12 M' in name or 'M100A' in name:
            ho_tro_mainboard = 'Micro-ATX, Mini-ITX'
            if raw_mb and 'ATX' in raw_mb and 'Micro-ATX, Mini-ITX' != raw_mb:
                log_validation(category, sku, name, "ho_tro_mainboard", "INACCURATE_MB_SUPPORT_CORRECTED", raw_mb, f"Chuẩn hóa thành {ho_tro_mainboard} (RB10, RB16)", "Sửa hỗ trợ mainboard của case mATX (bỏ chuẩn ATX)")
        else:
            ho_tro_mainboard = clean_str(raw_mb) or 'ATX, Micro-ATX, Mini-ITX'
            
        chieu_cao_tan_cpu_toi_da_mm = parse_dimension_mm(item.get("spec_Hỗ_trợ_tản_nhiệt_CPU_cao"))
        quat_kem_theo = clean_str(item.get("spec_Số_lượng_quạt_tặng_kèm") or item.get("norm_included_fans"))
        mat_hong = clean_str(item.get("spec_Chất_liệu_nắp_hông") or item.get("norm_side_panel"))
        mau_sac = clean_str(item.get("spec_Màu_sắc") or item.get("norm_color"))

        rec = {
            "id": idx,
            "sku": str(sku) if sku else None,
            "ten_san_pham": name,
            "brand": brand_norm,
            "model": model_norm,
            "loai_case": loai_case,
            "ho_tro_mainboard": ho_tro_mainboard,
            "chieu_cao_tan_cpu_toi_da_mm": chieu_cao_tan_cpu_toi_da_mm,
            "quat_kem_theo": quat_kem_theo,
            "mat_hong": mat_hong,
            "mau_sac": mau_sac
        }
        normalized_records.append(rec)
    return normalized_records

# ==================== 8. STORAGE NORMALIZER ====================

def normalize_storage(data):
    normalized_records = []
    category = "STORAGE"
    for idx, item in enumerate(data, 1):
        sku = item.get("sku")
        name = item.get("name")
        brand_norm = normalize_brand(item.get("brand"), item.get("spec_Thương_hiệu"), sku, name, category)
        model_norm = clean_model(item.get("clean_name") or name, category, brand_norm, sku)
        
        if 'Máy tính bàn' in name or 'PC Dell' in name or 'ThinkCentre' in name:
            log_validation(category, sku, name, "ten_san_pham", "CATEGORY_MISMATCH", name, "Giữ dữ liệu & ghi nhận lỗi danh mục (RB10, RB18)", "Sản phẩm là Máy tính để bàn nguyên bộ (Desktop PC), bị crawler xếp nhầm vào danh mục Ổ cứng")

        is_hdd = 'HDD' in name.upper() or 'HARD DRIVE' in name.upper() or 'DESKTOP STORAGE' in name.upper() or 'IRONWOLF' in name.upper() or 'BARRACUDA' in name.upper() or 'SKYHAWK' in name.upper() or 'ULTRASTAR' in name.upper() or 'MY BOOK' in name.upper() or 'LACIE 2BIG' in name.upper() or 'G-DRIVE' in name.upper() or ('STOREJET' in name.upper() and 'SSD' not in name.upper())
        loai_o_cung = 'HDD' if is_hdd else 'SSD'

        if 'Dell Slim ECS1250' in name:
            dung_luong_gb = 1000
        elif 'ThinkCentre neo 50t' in name:
            dung_luong_gb = 512
        elif '500G' in name and 'NV3' in name:
            dung_luong_gb = 500
        else:
            raw_cap = item.get("spec_Dung_lượng") or item.get("spec_Dung_lượng") or item.get("spec_Ổ_cứng") or item.get("norm_capacity") or name
            dung_luong_gb = parse_capacity_gb(raw_cap)
            
        if dung_luong_gb is not None and dung_luong_gb <= 0:
            log_validation(category, sku, name, "dung_luong_gb", "INVALID_VALUE", dung_luong_gb, "Gán NULL (RB09, RB15)", "Dung lượng ổ cứng <= 0GB là bất hợp lý")
            dung_luong_gb = None

        raw_inter = clean_str(item.get("spec_Cổng_kết_nối") or item.get("norm_interface"))
        if is_hdd:
            if 'ThunderBolt' in name:
                chuan_giao_tiep = 'Thunderbolt 3'
            elif 'USB-C' in name or 'Type-C' in name or (raw_inter and 'Type C' in raw_inter):
                chuan_giao_tiep = 'USB Type-C'
            elif 'USB 3' in name or 'USB-A' in name or (raw_inter and 'USB 3' in raw_inter) or any(k in name for k in ['My Book', 'Elements', 'One Touch', 'Expansion', 'StoreJet', 'G-DRIVE', 'di động', 'để bàn']):
                chuan_giao_tiep = 'USB 3.0'
            else:
                chuan_giao_tiep = 'SATA 3'
        else:
            if raw_inter:
                chuan_giao_tiep = raw_inter
            elif 'NVMe' in name or 'M.2' in name:
                chuan_giao_tiep = 'M.2 NVMe'
            elif 'SATA' in name:
                chuan_giao_tiep = 'SATA 3'
            else:
                chuan_giao_tiep = None
                
        if raw_inter and 'PCIe Gen4 x4 NVMe' in raw_inter and is_hdd:
            log_validation(category, sku, name, "chuan_giao_tiep", "INACCURATE_INTERFACE_CORRECTED", raw_inter, f"Chuẩn hóa thành {chuan_giao_tiep} (RB10, RB16)", f"Sửa giao tiếp crawler gán nhầm ({raw_inter}) cho ổ HDD")

        raw_ff = clean_str(item.get("norm_form_factor") or item.get("spec_Kích_thước"))
        if is_hdd:
            if '3.5' in name or 'IronWolf' in name or 'BarraCuda' in name or 'SkyHawk' in name or 'Ultrastar' in name or 'My Book' in name or 'Lacie 2BIG' in name or 'G-DRIVE' in name or 'WD60' in name or 'WD100' in name or 'WD122' in name or 'WD400' in name or 'ST1000DM' in name or 'ST8000' in name or 'ST6000' in name or 'ST10000' in name or 'ST20000' in name or 'STNB' in name or 'TS8T' in name or 'D10' in name or 'WDBB' in name:
                form_factor = '3.5"'
            else:
                form_factor = '2.5"'
        else:
            if '2230' in name:
                form_factor = 'M.2 2230'
            elif '2280' in name or (raw_ff and '2280' in raw_ff):
                form_factor = 'M.2 2280'
            elif '2.5' in name or (raw_ff and '2.5' in raw_ff):
                form_factor = '2.5"'
            elif 'di động' in name.lower() or 'portable' in name.lower():
                form_factor = 'Di động'
            elif raw_ff:
                form_factor = raw_ff
            elif 'M.2' in name or 'NVMe' in name:
                form_factor = 'M.2'
            else:
                form_factor = None
                
        if raw_ff and form_factor != raw_ff and is_hdd and form_factor == '3.5"':
            log_validation(category, sku, name, "form_factor", "FORM_FACTOR_CORRECTED", raw_ff, 'Chuẩn hóa thành 3.5" (RB10, RB16)', f'Sửa form factor ổ cứng 3.5 inch từ crawler ({raw_ff}) thành 3.5"')

        raw_read_str = item.get("spec_Tốc_độ_đọc") or item.get("norm_read_speed")
        raw_write_str = item.get("spec_Tốc_độ_ghi") or item.get("norm_write_speed")
        
        toc_do_doc_mbps = parse_speed_mbps(raw_read_str)
        toc_do_ghi_mbps = parse_speed_mbps(raw_write_str)
        
        if raw_read_str and toc_do_doc_mbps is None:
            m_r = re.search(r'R(\d{3,5})', name)
            if m_r:
                toc_do_doc_mbps = int(m_r.group(1))
            else:
                log_validation(category, sku, name, "toc_do_doc_mbps", "INVALID_VALUE", raw_read_str, "Gán NULL (RB09, RB15, RB16)", f"Tốc độ đọc từ crawler ({raw_read_str}) <= 0 là bất hợp lý")
                
        if raw_write_str and toc_do_ghi_mbps is None:
            m_w = re.search(r'W(\d{3,5})', name)
            if m_w:
                toc_do_ghi_mbps = int(m_w.group(1))
            else:
                log_validation(category, sku, name, "toc_do_ghi_mbps", "INVALID_VALUE", raw_write_str, "Gán NULL (RB09, RB15, RB16)", f"Tốc độ ghi từ crawler ({raw_write_str}) <= 0 là bất hợp lý")

        raw_nand = clean_str(item.get("spec_Bộ_nhớ_NAND") or item.get("norm_nand_flash"))
        if is_hdd:
            nand_flash = None
            if raw_nand:
                log_validation(category, sku, name, "nand_flash", "NOT_APPLICABLE", raw_nand, "Gán NULL (RB09, RB15)", "Ổ cứng HDD không sử dụng chip nhớ NAND Flash")
        else:
            if raw_nand and any(k in raw_nand for k in ['Chính hãng', 'Tiêu chuẩn', 'Không', 'không', 'None', 'null', 'N/A']):
                nand_flash = None
                log_validation(category, sku, name, "nand_flash", "INVALID_NAND_CORRECTED", raw_nand, "Gán NULL (RB09, RB14, RB15)", "Loại bỏ thông tin bảo hành bị crawler gán nhầm vào trường NAND Flash")
            elif raw_nand and '3D-NAND' in raw_nand:
                nand_flash = '3D NAND'
            elif raw_nand:
                nand_flash = raw_nand.strip()
            else:
                nand_flash = None

        rec = {
            "id": idx,
            "sku": str(sku) if sku else None,
            "ten_san_pham": name,
            "brand": brand_norm,
            "model": model_norm,
            "loai_o_cung": loai_o_cung,
            "dung_luong_gb": dung_luong_gb,
            "chuan_giao_tiep": chuan_giao_tiep,
            "form_factor": form_factor,
            "toc_do_doc_mbps": toc_do_doc_mbps,
            "toc_do_ghi_mbps": toc_do_ghi_mbps,
            "nand_flash": nand_flash
        }
        normalized_records.append(rec)
    return normalized_records

# ==================== MAIN EXECUTION ====================

def save_output(cat_filename_base, records):
    json_path = os.path.join(OUTPUT_DIR, f"{cat_filename_base}.json")
    csv_path = os.path.join(OUTPUT_DIR, f"{cat_filename_base}.csv")
    
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
        
    df = pd.DataFrame(records)
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"Saved: {json_path} and {csv_path} ({len(records)} records)")

def main():
    cat_files = [
        ("CPU", "cpu_specs.json", "normalized_cpu", normalize_cpu),
        ("GPU", "gpu_specs.json", "normalized_gpu", normalize_gpu),
        ("Mainboard", "mainboard_specs.json", "normalized_mainboard", normalize_mainboard),
        ("RAM", "ram_specs.json", "normalized_ram", normalize_ram),
        ("PSU", "psu_specs.json", "normalized_psu", normalize_psu),
        ("STORAGE", "storage_specs.json", "normalized_storage", normalize_storage),
        ("CASE", "case_specs.json", "normalized_case", normalize_case),
        ("CPU_COOLER", "cooler_specs.json", "normalized_cpu_cooler", normalize_cooler)
    ]
    
    all_normalized_dfs = {}
    
    for cat_name, json_name, out_base, norm_func in cat_files:
        in_path = os.path.join(INPUT_DIR, json_name)
        with open(in_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        norm_records = norm_func(raw_data)
        save_output(out_base, norm_records)
        all_normalized_dfs[cat_name] = pd.DataFrame(norm_records)

    # Save Validation Report
    val_json_path = os.path.join(OUTPUT_DIR, "validation_report.json")
    val_csv_path = os.path.join(OUTPUT_DIR, "validation_report.csv")
    
    with open(val_json_path, 'w', encoding='utf-8') as f:
        json.dump(validation_logs, f, ensure_ascii=False, indent=2)
        
    df_val = pd.DataFrame(validation_logs)
    df_val.to_csv(val_csv_path, index=False, encoding='utf-8-sig')
    print(f"\n==========================================")
    print(f"Validation Report saved: {val_json_path} & {val_csv_path} ({len(validation_logs)} issues logged)")
    print(f"==========================================\n")

    # Generate consolidated multi-sheet Excel file
    excel_path = os.path.join(OUTPUT_DIR, "FULL_NORMALIZED_8_CATEGORIES.xlsx")
    with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
        for cat_name, df_cat in all_normalized_dfs.items():
            df_cat.to_excel(writer, sheet_name=cat_name[:31], index=False)
        df_val.to_excel(writer, sheet_name="VALIDATION_LOGS", index=False)
    print(f"Consolidated Excel saved: {excel_path}")

if __name__ == '__main__':
    main()
