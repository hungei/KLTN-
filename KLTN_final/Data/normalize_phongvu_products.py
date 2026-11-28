import json
import re
import sys
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

def clean_val(v):
    if v is None:
        return ""
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v).strip()
    s = re.sub(r'<[^>]+>', ' ', s).strip()
    return s

def extract_cpu_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or specs.get('Thương hiệu CPU') or ''
    if not brand:
        if re.search(r'\bAMD\b', name, re.I): brand = 'AMD'
        elif re.search(r'\bIntel\b', name, re.I): brand = 'Intel'
    
    series = specs.get('Series') or ''
    if not series:
        m = re.search(r'(Ryzen\s+[3579]|Core\s+i[3579]|Pentium|Celeron|Xeon)', name, re.I)
        if m: series = m.group(1)
        
    model = specs.get('CPU') or ''
    if not model:
        m = re.search(r'(Ryzen\s+[3579]\s+\d+\w*|Core\s+i[3579][- ]\d+\w*|Pentium\s+\w+|Celeron\s+\w+)', name, re.I)
        if m: model = m.group(1)
        else: model = name

    socket = specs.get('Socket') or ''
    if not socket:
        m = re.search(r'\b(AM4|AM5|LGA\s*1851|LGA\s*1700|LGA\s*1200|LGA\s*1151|LGA\s*1150)\b', name + ' ' + desc, re.I)
        if m: socket = m.group(1).upper()

    cores = specs.get('Số nhân xử lý') or specs.get('Số nhân') or ''
    if not cores:
        m = re.search(r'(\d+)\s*(Cores|nhân|C\b)', name + ' ' + desc, re.I)
        if m: cores = m.group(1)

    threads = specs.get('Số luồng của CPU') or specs.get('Số luồng') or ''
    if not threads:
        m = re.search(r'(\d+)\s*(Threads|luồng|T\b)', name + ' ' + desc, re.I)
        if m: threads = m.group(1)

    base_clock = ''
    boost_clock = specs.get('Tốc độ tối đa') or ''
    speed_raw = specs.get('Tốc độ xử lý') or ''
    if speed_raw:
        m_base = re.search(r'nhịp cơ bản:\s*([\d\.]+\s*GHz)', speed_raw, re.I)
        if m_base: base_clock = m_base.group(1)
        m_boost = re.search(r'nhịp tối đa[^:]*:\s*([\d\.]+\s*GHz)', speed_raw, re.I)
        if m_boost and not boost_clock: boost_clock = m_boost.group(1)

    if not boost_clock or not base_clock:
        m_clks = re.findall(r'([\d\.]+\s*GHz)', name + ' ' + desc, re.I)
        if m_clks:
            if len(m_clks) == 1 and not boost_clock: boost_clock = m_clks[0]
            elif len(m_clks) >= 2:
                if not base_clock: base_clock = m_clks[0]
                if not boost_clock: boost_clock = m_clks[1]

    cache = specs.get('Cache') or ''
    if not cache:
        m = re.search(r'(\d+\s*MB)', name + ' ' + desc, re.I)
        if m: cache = m.group(1)

    tdp = specs.get('Tiêu thụ điện năng') or specs.get('TDP') or ''
    if not tdp:
        m = re.search(r'(\d+\s*W)', name + ' ' + desc, re.I)
        if m: tdp = m.group(1)

    igpu = specs.get('Đồ hoạ tích hợp') or specs.get('GPU') or ''
    if not igpu:
        if 'No iGPU' in name or 'No Graphics' in name: igpu = 'None'
        else:
            m = re.search(r'(Radeon\s+Graphics\s*\d*CU*|Intel\s+UHD\s+Graphics\s*\d*|Intel\s+HD\s+Graphics\s*\d*)', name + ' ' + desc, re.I)
            if m: igpu = m.group(1)

    mem_type = specs.get('RAM hỗ trợ') or ''
    if not mem_type:
        m = re.search(r'(DDR4|DDR5)', name + ' ' + desc, re.I)
        if m: mem_type = m.group(1)

    pcie = specs.get('Phiên bản PCI Express') or ''
    if not pcie:
        m = re.search(r'(PCIe\s*\d\.\d|PCI Express\s*\d\.\d)', name + ' ' + desc, re.I)
        if m: pcie = m.group(1)

    cooler_inc = 'No' if ('No Cooler' in name or 'No Cooler' in desc) else ('Yes' if 'Wraith' in name or 'cooler' in name.lower() else 'Unspecified')

    return {
        'brand': clean_val(brand),
        'series': clean_val(series),
        'model': clean_val(model),
        'socket': clean_val(socket),
        'cores': clean_val(cores),
        'threads': clean_val(threads),
        'base_clock': clean_val(base_clock),
        'boost_clock': clean_val(boost_clock),
        'cache': clean_val(cache),
        'tdp': clean_val(tdp),
        'integrated_graphics': clean_val(igpu),
        'memory_type': clean_val(mem_type),
        'pcie_version': clean_val(pcie),
        'cooler_included': clean_val(cooler_inc)
    }

def extract_gpu_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    chipset = specs.get('GPU') or ''
    if not chipset:
        m = re.search(r'(RTX\s*\d{4}\s*\w*|GTX\s*\d{4}\s*\w*|RX\s*\d{4}\s*\w*|Arc\s*A\d{3}\s*\w*)', name, re.I)
        if m: chipset = m.group(1)

    chipset_vendor = 'NVIDIA' if ('RTX' in chipset or 'GTX' in chipset or 'GeForce' in name) else ('AMD' if ('RX' in chipset or 'Radeon' in name) else ('Intel' if 'Arc' in chipset else ''))

    vram = specs.get('VRAM') or ''
    if not vram:
        m = re.search(r'(\d+\s*GB)\s*(GDDR\d\w*)?', name + ' ' + desc, re.I)
        if m: vram = m.group(1)

    mem_type = ''
    m_mem = re.search(r'(GDDR6X|GDDR6|GDDR5)', name + ' ' + desc, re.I)
    if m_mem: mem_type = m_mem.group(1)

    mem_bus = ''
    m_bus = re.search(r'(\d+\s*-?\s*bit)', name + ' ' + desc, re.I)
    if m_bus: mem_bus = m_bus.group(1)

    pcie = ''
    m_pcie = re.search(r'(PCIe\s*\d\.\d\s*x?\d*|PCI Express\s*\d\.\d)', name + ' ' + desc, re.I)
    if m_pcie: pcie = m_pcie.group(1)

    pwr = specs.get('Công suất') or ''
    rec_psu = ''
    m_psu = re.search(r'(\d{3}\s*W)', name + ' ' + desc, re.I)
    if m_psu: rec_psu = m_psu.group(1)

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'chipset_vendor': clean_val(chipset_vendor),
        'chipset': clean_val(chipset),
        'vram': clean_val(vram),
        'memory_type': clean_val(mem_type),
        'memory_bus': clean_val(mem_bus),
        'pcie_version': clean_val(pcie),
        'power_consumption': clean_val(pwr),
        'recommended_psu': clean_val(rec_psu)
    }

def extract_mainboard_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    chipset = specs.get('Chipset') or ''
    if not chipset:
        m = re.search(r'\b(B760|Z790|X670E|X670|B650|H610|B550|Z690|B660|H510|A620|A520)\b', name, re.I)
        if m: chipset = m.group(1).upper()

    socket = specs.get('Socket') or ''
    if not socket:
        m = re.search(r'\b(LGA\s*1700|LGA\s*1851|AM5|AM4|LGA\s*1200|LGA\s*1151)\b', name + ' ' + desc, re.I)
        if m: socket = m.group(1).upper()

    mem_type = ''
    m_ram = re.search(r'\b(DDR4|DDR5)\b', name + ' ' + desc, re.I)
    if m_ram: mem_type = m_ram.group(1).upper()

    form_factor = ''
    m_ff = re.search(r'\b(ATX|Micro-ATX|mATX|Mini-ITX|E-ATX)\b', name + ' ' + desc, re.I)
    if m_ff: form_factor = m_ff.group(1)

    mem_slots = ''
    m_slots = re.search(r'(\d)\s*x\s*khe\s*RAM|(\d)\s*khe\s*RAM', desc, re.I)
    if m_slots: mem_slots = m_slots.group(1) or m_slots.group(2)

    max_mem = ''
    m_max = re.search(r'tối đa\s*(\d+\s*GB)', desc, re.I)
    if m_max: max_mem = m_max.group(1)

    pcie = ''
    m_pcie = re.search(r'(PCIe\s*\d\.\d)', name + ' ' + desc, re.I)
    if m_pcie: pcie = m_pcie.group(1)

    m2_slots = ''
    m_m2 = re.search(r'(\d)\s*x\s*M\.2', desc, re.I)
    if m_m2: m2_slots = m_m2.group(1)

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'socket': clean_val(socket),
        'chipset': clean_val(chipset),
        'memory_type': clean_val(mem_type),
        'memory_slots': clean_val(mem_slots),
        'max_memory': clean_val(max_mem),
        'pcie_version': clean_val(pcie),
        'm2_slots': clean_val(m2_slots),
        'form_factor': clean_val(form_factor)
    }

def extract_ram_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    mem_cap = specs.get('Dung lượng') or specs.get('Dung lượng') or specs.get('RAM') or ''
    if not mem_cap:
        m = re.search(r'(\d+\s*GB|\d+\s*x\s*\d+\s*GB)', name, re.I)
        if m: mem_cap = m.group(1)

    mem_type = specs.get('Loại') or specs.get('Thế hệ') or ''
    if not mem_type:
        m = re.search(r'(DDR4|DDR5|DDR3)', name, re.I)
        if m: mem_type = m.group(1)

    bus = specs.get('Bus') or specs.get('Tốc độ') or ''
    if not bus:
        m = re.search(r'(\d{4}\s*MHz)', name, re.I)
        if m: bus = m.group(1)

    latency = specs.get('Timing') or ''
    if not latency:
        m = re.search(r'\b(CL\s*\d+)\b', name + ' ' + desc, re.I)
        if m: latency = m.group(1)

    voltage = specs.get('Voltage') or ''
    if not voltage:
        m = re.search(r'([\d\.]+\s*V)', name + ' ' + desc, re.I)
        if m: voltage = m.group(1)

    rgb = True if ('RGB' in name or specs.get('Đèn LED') == 'RGB') else False
    color = specs.get('Màu sắc') or ('Trắng' if 'White' in name else ('Đen' if 'Black' in name else ''))
    form_factor = 'SO-DIMM' if ('Laptop' in name or 'SO-DIMM' in desc) else 'DIMM'

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'memory_capacity': clean_val(mem_cap),
        'memory_type': clean_val(mem_type),
        'bus_speed': clean_val(bus),
        'latency_cas': clean_val(latency),
        'voltage': clean_val(voltage),
        'rgb': rgb,
        'color': clean_val(color),
        'form_factor': clean_val(form_factor)
    }

def extract_storage_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    cap = specs.get('Dung lượng') or specs.get('Dung lượng') or ''
    if not cap:
        m = re.search(r'(\d+\s*(?:TB|GB))', name, re.I)
        if m: cap = m.group(1)

    st_type = specs.get('Kiểu ổ cứng') or specs.get('Loại') or ''
    if not st_type:
        if 'SSD' in name: st_type = 'SSD'
        elif 'HDD' in name: st_type = 'HDD'
        elif 'di động' in name.lower(): st_type = 'Ổ cứng di động'

    interface = specs.get('Kết nối') or ''
    if not interface:
        m = re.search(r'(PCIe\s*\d\.\d\s*x?\d*|NVMe|SATA\s*III|SATA|USB\s*3\.\d)', name + ' ' + desc, re.I)
        if m: interface = m.group(1)

    ff = specs.get('Kích thước') or ''
    if not ff:
        m = re.search(r'(M\.2\s*\d*|2\.5"|3\.5")', name + ' ' + desc, re.I)
        if m: ff = m.group(1)

    r_speed = specs.get('Tốc độ đọc') or ''
    w_speed = specs.get('Tốc độ ghi') or ''
    nand = specs.get('Bộ nhớ NAND') or ''

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'storage_type': clean_val(st_type),
        'capacity': clean_val(cap),
        'interface': clean_val(interface),
        'form_factor': clean_val(ff),
        'read_speed': clean_val(r_speed),
        'write_speed': clean_val(w_speed),
        'nand_flash': clean_val(nand)
    }

def extract_psu_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    watt = specs.get('Công suất') or ''
    if not watt:
        m = re.search(r'(\d{3,4}\s*W)', name, re.I)
        if m: watt = m.group(1)

    eff = specs.get('Hiệu suất') or ''
    if not eff:
        m = re.search(r'(80\s*Plus\s*(?:Bronze|Gold|Platinum|Titanium|White)?)', name + ' ' + desc, re.I)
        if m: eff = m.group(1)

    mod = 'Full Modular' if 'Full Modular' in name or 'Full Modular' in desc else ('Semi-Modular' if 'Semi-Modular' in name else 'Non-Modular')
    ff = 'SFX' if 'SFX' in name or 'SFX' in desc else 'ATX'

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'wattage': clean_val(watt),
        'efficiency_rating': clean_val(eff),
        'modularity': clean_val(mod),
        'form_factor': clean_val(ff)
    }

def extract_case_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    ctype = specs.get('Kích thước') or specs.get('Loại case') or ''
    if not ctype:
        m = re.search(r'(Mid\s*Tower|Full\s*Tower|Mini\s*ITX|Dual\s*Chamber)', name + ' ' + desc, re.I)
        if m: ctype = m.group(1)

    side = specs.get('Mặt kính') or specs.get('Chất liệu nắp hông') or ''
    color = specs.get('Màu sắc') or ('Trắng' if 'White' in name else ('Đen' if 'Black' in name else ''))
    fans = specs.get('Số lượng quạt tặng kèm') or ''

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'case_type': clean_val(ctype),
        'side_panel': clean_val(side),
        'color': clean_val(color),
        'included_fans': clean_val(fans)
    }

def extract_cooler_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    ctype = specs.get('Dạng tản nhiệt') or ''
    if not ctype:
        if 'AIO' in name or 'Water' in name or 'Liquid' in name or 'tản nước' in name.lower(): ctype = 'Tản nhiệt nước AIO'
        else: ctype = 'Tản nhiệt khí'

    rad = specs.get('Kích thước Radiator (cm)') or ''
    if not rad:
        m = re.search(r'(120|240|280|360)\s*mm', name + ' ' + desc, re.I)
        if m: rad = m.group(1) + 'mm'

    sockets = specs.get('Socket được hỗ trợ') or specs.get('Socket') or ''
    fan_sz = specs.get('Kích thước quạt (mm)') or ''
    rgb = specs.get('Đèn LED') or ('ARGB' if 'ARGB' in name else ('RGB' if 'RGB' in name else ''))

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'cooler_type': clean_val(ctype),
        'radiator_size': clean_val(rad),
        'socket_support': clean_val(sockets),
        'fan_size': clean_val(fan_sz),
        'rgb': clean_val(rgb)
    }

def extract_monitor_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    sz = specs.get('Màn hình') or specs.get('Kích thước') or ''
    if not sz:
        m = re.search(r'(\d{2}(?:\.\d)?\s*"?\s*(?:inch)?)', name, re.I)
        if m: sz = m.group(1)

    res = specs.get('Độ phân giải') or ''
    if not res:
        m = re.search(r'(\d{4}\s*x\s*\d{3,4})', name, re.I)
        if m: res = m.group(1)

    rr = specs.get('Tần số') or specs.get('Tần số quét') or ''
    if not rr:
        m = re.search(r'(\d{2,3}\s*Hz)', name, re.I)
        if m: rr = m.group(1)

    panel = specs.get('Tấm nền') or ''
    if not panel:
        m = re.search(r'\b(IPS|VA|OLED|TN)\b', name + ' ' + desc, re.I)
        if m: panel = m.group(1).upper()

    resp = specs.get('Thời gian phản hồi') or ''
    sync = specs.get('Công nghệ đồng bộ') or ''
    aspect = specs.get('Tỉ lệ') or ''
    bright = specs.get('Độ sáng') or ''
    ports = specs.get('Kết nối') or ''

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'screen_size': clean_val(sz),
        'resolution': clean_val(res),
        'refresh_rate': clean_val(rr),
        'panel_type': clean_val(panel),
        'response_time': clean_val(resp),
        'sync_technology': clean_val(sync),
        'aspect_ratio': clean_val(aspect),
        'brightness': clean_val(bright),
        'ports': clean_val(ports)
    }

def extract_keyboard_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    conn = specs.get('Kết nối') or ''
    sw = specs.get('Switch') or ''
    if not sw:
        m = re.search(r'(Red|Blue|Brown|Yellow|Pink)\s*(?:Switch)?', name + ' ' + desc, re.I)
        if m: sw = m.group(1) + ' Switch'

    kb_type = 'Bàn phím cơ' if ('cơ' in name.lower() or sw) else 'Bàn phím thường'

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'keyboard_type': clean_val(kb_type),
        'switch_type': clean_val(sw),
        'connectivity': clean_val(conn)
    }

def extract_mouse_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    dpi = specs.get('DPI') or ''
    if not dpi:
        m = re.search(r'(\d+\s*DPI)', name + ' ' + desc, re.I)
        if m: dpi = m.group(1)

    conn = specs.get('Kết nối') or ''
    if not conn:
        m = re.search(r'(Wireless|Bluetooth|2\.4G|Type-C|USB|Có dây|Không dây)', name + ' ' + desc, re.I)
        if m: conn = m.group(1)

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'max_dpi': clean_val(dpi),
        'connectivity': clean_val(conn)
    }

def extract_software_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    pname = specs.get('Tên') or name
    lic = 'Retail / FPP' if 'FPP' in name else ('OEM' if 'OEM' in name else 'Subscription')

    return {
        'brand': clean_val(brand),
        'product_name': clean_val(pname),
        'license_type': clean_val(lic)
    }

def extract_laptop_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    cpu = specs.get('CPU') or ''
    if not cpu:
        m = re.search(r'(Intel\s+Core\s+\w+[-\s]\d+\w*|AMD\s+Ryzen\s+\d\s+\d+\w*|Core\s+Ultra\s+\d[-\s]\d+\w*)', name, re.I)
        if m: cpu = m.group(1)

    ram = specs.get('Ram') or specs.get('RAM') or ''
    if not ram:
        m = re.search(r'(\d+GB\s*(?:DDR\d|LPDDR\d\w*)?)', name, re.I)
        if m: ram = m.group(1)

    storage = specs.get('Lưu trữ') or specs.get('Ổ cứng') or ''
    if not storage:
        m = re.search(r'(\d+(?:TB|GB)\s*(?:SSD|HDD)?)', name, re.I)
        if m: storage = m.group(1)

    gpu = specs.get('Chip đồ họa') or specs.get('GPU') or ''
    display = specs.get('Màn hình') or ''
    os = specs.get('Hệ điều hành') or ''
    weight = specs.get('Khối lượng') or ''
    battery = specs.get('Pin') or ''

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'cpu': clean_val(cpu),
        'ram': clean_val(ram),
        'storage': clean_val(storage),
        'gpu': clean_val(gpu),
        'display': clean_val(display),
        'os': clean_val(os),
        'weight': clean_val(weight),
        'battery': clean_val(battery)
    }

def extract_desktop_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    cpu = specs.get('CPU') or specs.get('Dòng CPU') or ''
    if not cpu:
        m = re.search(r'(Intel\s+Core\s+i\d[-\s]\d+\w*|AMD\s+Ryzen\s+\d\s+\d+\w*)', name, re.I)
        if m: cpu = m.group(1)

    ram = specs.get('RAM') or ''
    if not ram:
        m = re.search(r'(\d+GB)\b(?!\s*SSD|\s*HDD)', name, re.I)
        if m: ram = m.group(1)

    storage = specs.get('Lưu trữ') or specs.get('Ổ cứng') or ''
    if not storage:
        m = re.search(r'(\d+(?:TB|GB)\s*(?:SSD|HDD))', name, re.I)
        if m: storage = m.group(1)

    gpu = specs.get('Chip đồ họa') or ''
    os = specs.get('Hệ điều hành') or specs.get('Hệ điều hành') or ''
    if not os:
        m = re.search(r'(Win\s*11|Windows\s*11|macOS|FreeDOS)', name, re.I)
        if m: os = m.group(1)

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'cpu': clean_val(cpu),
        'ram': clean_val(ram),
        'storage': clean_val(storage),
        'gpu': clean_val(gpu),
        'os': clean_val(os)
    }

def extract_networking_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    conn = specs.get('Kết nối') or ''
    wifi_std = specs.get('Chuẩn Wi-Fi') or ''
    if not wifi_std:
        m = re.search(r'(Wi-Fi\s*6E|Wi-Fi\s*6|Wi-Fi\s*5|802\.11\w*)', name + ' ' + desc, re.I)
        if m: wifi_std = m.group(1)

    speed = specs.get('Tốc độ') or ''
    if not speed:
        m = re.search(r'(AX\d+|AC\d+|\d+\s*Mbps)', name + ' ' + desc, re.I)
        if m: speed = m.group(1)

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'wifi_standard': clean_val(wifi_std),
        'speed': clean_val(speed),
        'connectivity': clean_val(conn)
    }

def extract_accessory_specs(p, specs, name, desc):
    brand = p.get('brand') or specs.get('Thương hiệu') or ''
    conn = specs.get('Kết nối') or specs.get('Cổng kết nối') or ''
    if not conn:
        m = re.search(r'(USB-C|Type-C|Bluetooth\s*[\d\.]*|Jack\s*3\.5mm|USB)', name + ' ' + desc, re.I)
        if m: conn = m.group(1)

    pwr = specs.get('Công suất') or ''
    if not pwr:
        m = re.search(r'(\d+\s*W)', name + ' ' + desc, re.I)
        if m: pwr = m.group(1)

    return {
        'brand': clean_val(brand),
        'model': clean_val(name),
        'connectivity': clean_val(conn),
        'power': clean_val(pwr)
    }

def detect_type(p):
    name = p.get('name', '')
    cat = p.get('category', '')
    
    if re.search(r'\b(laptop|máy tính xách tay)\b', name, re.I):
        return 'Laptop'
    if re.search(r'\b(máy tính để bàn|pc phong vũ|bộ linh kiện lắp ráp máy tính|bộ linh kiện lắp ráp pc)\b', name, re.I):
        return 'Desktop_PC'
    if re.search(r'\b(bộ vi xử lý|cpu amd|cpu intel|intel core i[3579]|amd ryzen|cpu amd ryzen|cpu intel core)\b', name, re.I):
        return 'CPU'
    if re.search(r'\b(màn hình lcd|màn hình máy tính|màn hình)\b', name, re.I) and not re.search(r'card màn hình', name, re.I):
        return 'Monitor'
    if re.search(r'\b(card màn hình|vga|geforce rtx|geforce gtx|radeon rx|arc a\d+)\b', name, re.I):
        return 'GPU'
    if re.search(r'\b(bo mạch chủ|mainboard|motherboard)\b', name, re.I):
        return 'Mainboard'
    if re.search(r'\b(ram desktop|ram laptop|bộ nhớ/ ram|bộ nhớ trong/ ram|ram ddr\d|bộ nhớ/ ram|bộ nhớ ram)\b', name, re.I):
        return 'RAM'
    if re.search(r'\b(ổ cứng|ssd|hdd|thẻ nhớ|usb flash|ổ cứng di động)\b', name, re.I):
        return 'Storage'
    if re.search(r'\b(nguồn máy tính|psu|bộ nguồn)\b', name, re.I):
        return 'PSU'
    if re.search(r'\b(vỏ máy tính|case)\b', name, re.I):
        return 'Case'
    if re.search(r'\b(tản nhiệt|cooler|fan cpu|tản nước)\b', name, re.I):
        return 'Cooler'
    if re.search(r'\b(bàn phím)\b', name, re.I):
        return 'Keyboard'
    if re.search(r'\b(chuột)\b', name, re.I):
        return 'Mouse'
    if re.search(r'\b(tai nghe|loa|headset|speaker|micro\s+thu|microphone)\b', name, re.I):
        return 'Audio'
    if re.search(r'\b(hệ điều hành|phần mềm|windows 11|office|antivirus|trend micro)\b', name, re.I):
        return 'Software'
    if re.search(r'\b(router|switch|bộ phát wi-fi|wifi|usb wi-fi|card mạng|mesh|totelink|totolink|draytek|tp-link|mercusys|cisco)\b', name, re.I):
        return 'Networking'
        
    if '1. Bộ vi xử lý' in cat: return 'CPU'
    if '2. Bo mạch chủ' in cat: return 'Mainboard'
    if '3. RAM' in cat: return 'RAM'
    if '4. Ổ cứng' in cat: return 'Storage'
    if '5. Nguồn' in cat: return 'PSU'
    if '6. Vỏ máy tính' in cat: return 'Case'
    if '7. Tản nhiệt' in cat: return 'Cooler'
    if '8. Card màn hình' in cat: return 'GPU'
    if '9. Màn hình' in cat: return 'Monitor'
    if '10. Bàn phím' in cat: return 'Keyboard'
    if '11. Chuột' in cat: return 'Mouse'
    if '12. Hệ điều hành' in cat: return 'Software'
    if '13. Laptop' in cat: return 'Laptop'
    if '14. Máy tính để bàn' in cat: return 'Desktop_PC'
    if 'Thiết bị mạng' in cat: return 'Networking'
    return 'Accessory'

def process_product(p):
    specs = p.get('specifications', {})
    if not isinstance(specs, dict):
        specs = {}
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')

    norm_type = detect_type(p)

    if norm_type == 'CPU':
        norm = extract_cpu_specs(p, specs, name, desc)
    elif norm_type == 'GPU':
        norm = extract_gpu_specs(p, specs, name, desc)
    elif norm_type == 'Mainboard':
        norm = extract_mainboard_specs(p, specs, name, desc)
    elif norm_type == 'RAM':
        norm = extract_ram_specs(p, specs, name, desc)
    elif norm_type == 'Storage':
        norm = extract_storage_specs(p, specs, name, desc)
    elif norm_type == 'PSU':
        norm = extract_psu_specs(p, specs, name, desc)
    elif norm_type == 'Case':
        norm = extract_case_specs(p, specs, name, desc)
    elif norm_type == 'Cooler':
        norm = extract_cooler_specs(p, specs, name, desc)
    elif norm_type == 'Monitor':
        norm = extract_monitor_specs(p, specs, name, desc)
    elif norm_type == 'Keyboard':
        norm = extract_keyboard_specs(p, specs, name, desc)
    elif norm_type == 'Mouse':
        norm = extract_mouse_specs(p, specs, name, desc)
    elif norm_type == 'Software':
        norm = extract_software_specs(p, specs, name, desc)
    elif norm_type == 'Laptop':
        norm = extract_laptop_specs(p, specs, name, desc)
    elif norm_type == 'Desktop_PC':
        norm = extract_desktop_specs(p, specs, name, desc)
    elif norm_type == 'Networking':
        norm = extract_networking_specs(p, specs, name, desc)
    else:
        norm = extract_accessory_specs(p, specs, name, desc)

    cat_clean_map = {
        'CPU': '1. Bộ vi xử lý (CPU)',
        'Mainboard': '2. Bo mạch chủ (Mainboard)',
        'RAM': '3. RAM & Bộ nhớ trong',
        'Storage': '4. Ổ cứng & Thiết bị lưu trữ',
        'PSU': '5. Nguồn máy tính (PSU)',
        'Case': '6. Vỏ máy tính (Case)',
        'Cooler': '7. Tản nhiệt CPU (Cooler)',
        'GPU': '8. Card màn hình (VGA / GPU)',
        'Monitor': '9. Màn hình máy tính',
        'Keyboard': '10. Bàn phím',
        'Mouse': '11. Chuột máy tính',
        'Software': '12. Hệ điều hành & Phần mềm',
        'Laptop': '13. Laptop & Máy tính xách tay',
        'Desktop_PC': '14. Máy tính để bàn (Desktop PC)',
        'Networking': '15. Thiết bị mạng',
        'Audio': '16. Thiết bị âm thanh (Tai nghe & Loa)',
        'Accessory': '17. Phụ kiện khác'
    }

    normalized_obj = {
        'type': norm_type,
        'details': norm
    }
    
    item = dict(p)
    item['category'] = cat_clean_map.get(norm_type, item.get('category', 'Khác'))
    item['normalized_specifications'] = normalized_obj
    return item

def main():
    print("Reading phongvu_products.json ...")
    with open('d:/data/phongvu_products.json', 'r', encoding='utf-8') as f:
        data_json = json.load(f)

    print(f"Loaded {len(data_json)} products.")
    
    processed_list = []
    for p in data_json:
        processed_list.append(process_product(p))

    # Save output JSON
    output_json_path = 'd:/data/phongvu_products_normalized.json'
    print(f"Writing normalized JSON to {output_json_path} ...")
    with open(output_json_path, 'r+', encoding='utf-8') if False else open(output_json_path, 'w', encoding='utf-8') as f:
        json.dump(processed_list, f, ensure_ascii=False, indent=2)

    # Save output CSV
    output_csv_path = 'd:/data/phongvu_products_normalized.csv'
    print(f"Writing normalized CSV to {output_csv_path} ...")
    
    csv_rows = []
    for item in processed_list:
        row = dict(item)
        # Convert dict fields to string for CSV compatibility
        row['specifications'] = json.dumps(row.get('specifications', {}), ensure_ascii=False)
        row['normalized_specifications'] = json.dumps(row.get('normalized_specifications', {}), ensure_ascii=False)
        if isinstance(row.get('images'), list):
            row['images'] = json.dumps(row.get('images'), ensure_ascii=False)
        if isinstance(row.get('variants'), list):
            row['variants'] = json.dumps(row.get('variants'), ensure_ascii=False)
        if isinstance(row.get('promotions'), list):
            row['promotions'] = json.dumps(row.get('promotions'), ensure_ascii=False)
        if isinstance(row.get('metadata'), dict):
            row['metadata'] = json.dumps(row.get('metadata'), ensure_ascii=False)
        csv_rows.append(row)

    df_csv = pd.DataFrame(csv_rows)
    df_csv.to_csv(output_csv_path, index=False, encoding='utf-8-sig')

    print("Pipeline completed successfully!")

if __name__ == '__main__':
    main()
