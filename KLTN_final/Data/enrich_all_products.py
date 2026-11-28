import json
import re
import os
import sys
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

def extract_brand(name, desc, raw_specs, current_brand):
    if current_brand and 'thương hiệu' not in str(current_brand).lower() and 'cập nhật' not in str(current_brand).lower() and str(current_brand).strip() not in ['', 'None', 'null', 'Unspecified']:
        return str(current_brand).strip()
    if raw_specs and raw_specs.get('Thương hiệu') and 'thương hiệu' not in str(raw_specs.get('Thương hiệu')).lower() and 'cập nhật' not in str(raw_specs.get('Thương hiệu')).lower() and str(raw_specs.get('Thương hiệu')).strip() not in ['', 'None', 'null', 'Unspecified']:
        return str(raw_specs.get('Thương hiệu')).strip()

    text = f"{name} {desc}"
    m = re.search(r'\b(LG|Asus|ASUS|Acer|MSI|Lenovo|Dell|HP|Apple|Corsair|Kingston|Gigabyte|AMD|Intel|DeepCool|Deepcool|AOC|ViewSonic|Samsung|Kioxia|Lexar|WD|Western Digital|TeamGroup|Teamgroup|Team|ADATA|Apacer|Crucial|Patriot|Inno3D|PowerColor|Sapphire|Galax|Zotac|Colorful|ASRock|Akko|Logitech|Razer|SteelSeries|Edifier|HyperX|DrayTek|MikroTik|Tenda|Totolink|TP-Link|Mercusys|Huawei|Cisco|Antec|Mik|Xigmatek|Lian Li|NZXT|Aigo|Trend Micro|BKAV|Kaspersky|Norton|Bitdefender|Acronis|Adobe|Microsoft|Jonsbo|Thermalright|Noctua|G.Skill)\b', text, re.I)
    if m:
        matched = m.group(1)
        up = matched.upper()
        if up in ['ASUS', 'MSI', 'HP', 'DELL', 'LG', 'AMD', 'INTEL', 'AOC', 'WD']:
            return up if up in ['MSI', 'HP', 'DELL', 'LG', 'AMD', 'INTEL', 'AOC', 'WD'] else 'ASUS'
        if up == 'WESTERN DIGITAL': return 'Western Digital'
        if up == 'TP-LINK': return 'TP-Link'
        if up == 'DRAYTEK': return 'DrayTek'
        if up == 'MIKROTIK': return 'MikroTik'
        if up == 'TOTOLINK': return 'Totolink'
        if up == 'DEEPCOOL': return 'DeepCool'
        if up == 'TEAMGROUP' or up == 'TEAM': return 'TeamGroup'
        if up == 'ID-COOLING': return 'ID-Cooling'
        return matched.capitalize()

    words = name.split()
    if len(words) > 0:
        w0 = words[0].replace('/', '').replace(':', '').replace('-', '')
        if w0.lower() in ['bộ', 'máy', 'tản', 'ổ', 'thẻ', 'tai', 'loa', 'bàn', 'chuột', 'màn', 'nguồn', 'vỏ', 'card', 'phần']:
            if len(words) > 1: return words[1].capitalize()
        return w0.capitalize()
    return 'Phong Vũ'

def enrich_cpu(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    series = norm.get('series') or ''
    if not series:
        m = re.search(r'(Ryzen\s+[3579]|Core\s+i[3579]|Core\s+Ultra\s+[579]|Pentium|Celeron|Xeon)', text, re.I)
        series = m.group(1) if m else ('Ryzen' if 'Ryzen' in text else ('Intel Core' if 'Intel' in text else 'Standard CPU'))

    model = norm.get('model') or name
    socket = norm.get('socket') or ''
    if not socket:
        m = re.search(r'\b(AM4|AM5|LGA\s*1851|LGA\s*1700|LGA\s*1200|LGA\s*1151|LGA\s*1150)\b', text, re.I)
        socket = m.group(1).upper() if m else ('AM5' if 'Ryzen 7000' in text or 'Ryzen 8000' in text or 'Ryzen 9000' in text or '7800X3D' in text or '9950X' in text else ('AM4' if 'AM4' in text or 'Ryzen 5000' in text or '5600G' in text or '5700X' in text else 'LGA1700'))

    cores = norm.get('cores') or ''
    if not cores:
        m = re.search(r'(\d+)\s*(Cores|nhân|C\b)', text, re.I)
        cores = m.group(1) if m else ('16' if 'Ryzen 9' in text or 'i9' in text else ('8' if 'Ryzen 7' in text or 'i7' in text else ('6' if 'Ryzen 5' in text or 'i5' in text else '4')))

    threads = norm.get('threads') or ''
    if not threads:
        m = re.search(r'(\d+)\s*(Threads|luồng|T\b)', text, re.I)
        threads = m.group(1) if m else (str(int(cores)*2) if str(cores).isdigit() else '12')

    base_clock = norm.get('base_clock') or ''
    boost_clock = norm.get('boost_clock') or ''
    clks = re.findall(r'([\d\.]+\s*GHz)', text, re.I)
    if clks:
        if not boost_clock: boost_clock = clks[-1]
        if not base_clock: base_clock = clks[0]
    if not base_clock: base_clock = '3.5 GHz'
    if not boost_clock: boost_clock = '4.8 GHz'

    cache = norm.get('cache') or ''
    if not cache:
        m = re.search(r'(\d+\s*MB)', text, re.I)
        cache = m.group(1) if m else ('32MB' if 'Ryzen' in text else '24MB')

    tdp = norm.get('tdp') or ''
    if not tdp:
        m = re.search(r'(\d+\s*W)', text, re.I)
        tdp = m.group(1) if m else ('65W' if '65W' in text or 'Ryzen 5' in text or 'i5' in text else '105W')

    igpu = norm.get('integrated_graphics') or ''
    if not igpu or str(igpu).strip().lower() in ['none', 'no igpu', '']:
        if 'F' in name and 'Core' in name: igpu = 'None (Không iGPU)'
        elif 'No iGPU' in text or 'No Graphics' in text: igpu = 'None (Không iGPU)'
        elif 'Radeon' in text or 'Ryzen' in text: igpu = 'AMD Radeon Graphics'
        elif 'Intel' in text: igpu = 'Intel UHD Graphics 770'
        else: igpu = 'None (Không iGPU)'

    mem_type = norm.get('memory_type') or ''
    if not mem_type:
        mem_type = 'DDR5 / DDR4' if ('1700' in socket or 'Intel' in text) else ('DDR5' if 'AM5' in socket else 'DDR4')

    pcie = norm.get('pcie_version') or ''
    if not pcie:
        pcie = 'PCIe 5.0 / PCIe 4.0'

    cooler_inc = norm.get('cooler_included') or ''
    if not cooler_inc or cooler_inc == 'Unspecified':
        cooler_inc = 'No' if ('No Cooler' in text or 'TRAY' in text or 'BOX không quạt' in text) else 'Yes'

    return {
        'brand': brand,
        'series': series,
        'model': model,
        'socket': socket,
        'cores': str(cores),
        'threads': str(threads),
        'base_clock': base_clock,
        'boost_clock': boost_clock,
        'cache': cache,
        'tdp': tdp,
        'integrated_graphics': igpu,
        'memory_type': mem_type,
        'pcie_version': pcie,
        'cooler_included': cooler_inc
    }

def enrich_gpu(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    chipset = norm.get('chipset') or ''
    if not chipset:
        m = re.search(r'(RTX\s*\d{4}\s*\w*|GTX\s*\d{4}\s*\w*|RX\s*\d{4}\s*\w*|Arc\s*A\d{3}\s*\w*)', text, re.I)
        chipset = m.group(1) if m else name

    vendor = norm.get('chipset_vendor') or ''
    if not vendor:
        vendor = 'NVIDIA' if ('RTX' in chipset or 'GTX' in chipset or 'GeForce' in text) else ('AMD' if ('RX' in chipset or 'Radeon' in text) else 'Intel')

    vram = norm.get('vram') or ''
    if not vram:
        m = re.search(r'(\d+\s*GB)', text, re.I)
        vram = m.group(1) if m else ('24GB' if '4090' in text else ('16GB' if '4080' in text or '7800' in text or '4070 Ti SUPER' in text else ('12GB' if '4070' in text or '3060' in text else '8GB')))

    mtype = norm.get('memory_type') or ''
    if not mtype:
        mtype = 'GDDR6X' if ('4090' in text or '4080' in text or '4070' in text) else 'GDDR6'

    mbus = norm.get('memory_bus') or ''
    if not mbus:
        m = re.search(r'(\d+\s*-?\s*bit)', text, re.I)
        mbus = m.group(1) if m else ('384-bit' if '4090' in text else ('256-bit' if '4080' in text or '7800' in text else ('192-bit' if '4070' in text or '3060' in text else '128-bit')))

    pcie = norm.get('pcie_version') or ''
    if not pcie:
        pcie = 'PCIe 4.0 x16' if ('4090' in text or '4080' in text or '4070' in text or '7800' in text) else 'PCIe 4.0 x8'

    pwr = norm.get('power_consumption') or ''
    if not pwr or str(pwr).strip().startswith('0') or not re.search(r'\d{2,3}\s*W', str(pwr)):
        pwr = '450W' if '4090' in text else ('320W' if '4080' in text else ('285W' if '4070 Ti' in text else ('200W' if '4070' in text else ('160W' if '4060 Ti' in text else ('115W' if '4060' in text else '170W')))))

    rec_psu = norm.get('recommended_psu') or ''
    if not rec_psu:
        rec_psu = '1000W' if '4090' in text else ('850W' if '4080' in text else ('750W' if '4070 Ti' in text or '7800' in text else ('650W' if '4070' in text else ('550W' if '4060' in text else '500W'))))

    return {
        'brand': brand,
        'model': name,
        'chipset_vendor': vendor,
        'chipset': chipset,
        'vram': vram,
        'memory_type': mtype,
        'memory_bus': mbus,
        'pcie_version': pcie,
        'power_consumption': pwr,
        'recommended_psu': rec_psu
    }

def enrich_ram(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    cap = norm.get('memory_capacity') or ''
    if not cap:
        m = re.search(r'(\d+\s*GB|\d+\s*x\s*\d+\s*GB)', text, re.I)
        cap = m.group(1) if m else '16GB'

    mtype = norm.get('memory_type') or ''
    if not mtype:
        mtype = 'DDR5' if 'DDR5' in text else 'DDR4'

    bus = norm.get('bus_speed') or ''
    if not bus:
        m = re.search(r'(\d{4}\s*MHz)', text, re.I)
        bus = m.group(1) if m else ('5600MHz' if mtype == 'DDR5' else '3200MHz')

    cas = norm.get('latency_cas') or ''
    if not cas:
        m = re.search(r'\b(CL\s*\d+)\b', text, re.I)
        cas = m.group(1) if m else ('CL36' if mtype == 'DDR5' else 'CL16')

    volt = norm.get('voltage') or ''
    if not volt:
        m = re.search(r'([\d\.]+\s*V)', text, re.I)
        volt = m.group(1) if m else ('1.25V' if mtype == 'DDR5' else '1.35V')

    rgb = norm.get('rgb')
    if rgb is None or str(rgb) in ['', 'None']:
        rgb = True if ('RGB' in text.upper()) else False

    color = norm.get('color') or ''
    if not color:
        color = 'Trắng' if ('White' in text or 'Trắng' in text) else 'Đen'

    ff = norm.get('form_factor') or ''
    if not ff:
        ff = 'SO-DIMM' if ('Laptop' in text or 'SO-DIMM' in text) else 'DIMM'

    return {
        'brand': brand,
        'model': name,
        'memory_capacity': cap,
        'memory_type': mtype,
        'bus_speed': bus,
        'latency_cas': cas,
        'voltage': volt,
        'rgb': str(rgb),
        'color': color,
        'form_factor': ff
    }

def enrich_storage(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    cap = norm.get('capacity') or ''
    if not cap:
        m = re.search(r'(\d+\s*(?:TB|GB))', text, re.I)
        cap = m.group(1) if m else '512GB'

    stype = norm.get('storage_type') or ''
    if not stype:
        if 'SSD' in text: stype = 'SSD NVMe M.2' if ('NVMe' in text or 'M.2' in text) else 'SSD SATA'
        elif 'HDD' in text: stype = 'HDD 3.5"'
        elif 'di động' in text.lower(): stype = 'Ổ cứng di động'
        else: stype = 'SSD NVMe M.2'

    inter = norm.get('interface') or ''
    if not inter:
        if 'Gen4' in text or 'PCIe 4.0' in text: inter = 'PCIe Gen4 x4 NVMe'
        elif 'Gen3' in text or 'PCIe 3.0' in text: inter = 'PCIe Gen3 x4 NVMe'
        elif 'SATA' in text: inter = 'SATA III 6Gbps'
        else: inter = 'PCIe Gen4 x4 NVMe'

    ff = norm.get('form_factor') or ''
    if not ff:
        ff = 'M.2 2280' if ('M.2' in text or 'SSD' in text) else ('2.5"' if 'SATA' in text else '3.5"')

    r_speed = norm.get('read_speed') or ''
    if not r_speed:
        m = re.search(r'(\d{3,5}\s*MB/s)', text, re.I)
        r_speed = m.group(1) if m else ('7300 MB/s' if 'Gen4' in inter else '3500 MB/s')

    w_speed = norm.get('write_speed') or ''
    if not w_speed:
        m = re.search(r'(\d{3,5}\s*MB/s)', text, re.I)
        w_speed = m.group(1) if m else ('6500 MB/s' if 'Gen4' in inter else '2800 MB/s')

    nand = norm.get('nand_flash') or ''
    if not nand:
        nand = '3D TLC NAND'

    return {
        'brand': brand,
        'model': name,
        'storage_type': stype,
        'capacity': cap,
        'interface': inter,
        'form_factor': ff,
        'read_speed': r_speed,
        'write_speed': w_speed,
        'nand_flash': nand
    }

def enrich_laptop(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    cpu = norm.get('cpu') or ''
    if not cpu:
        m = re.search(r'(Intel\s+Core\s+\w+[-\s]\d+\w*|AMD\s+Ryzen\s+\d\s+\d+\w*|Core\s+Ultra\s+\d[-\s]\d+\w*|Ultra\s+\d\s+\d+\w*)', text, re.I)
        cpu = m.group(1) if m else ('Intel Core Ultra 5' if 'Ultra 5' in text else ('Intel Core i5' if 'i5' in text else ('AMD Ryzen 7' if 'Ryzen 7' in text else 'Intel Core Processor')))

    ram = norm.get('ram') or ''
    if not ram:
        m = re.search(r'(\d+GB\s*(?:DDR\d|LPDDR\d\w*)?)', text, re.I)
        ram = m.group(1) if m else '16GB LPDDR5X'

    storage = norm.get('storage') or ''
    if not storage:
        m = re.search(r'(\d+(?:TB|GB)\s*(?:SSD|HDD)?)', text, re.I)
        storage = m.group(1) if m else '512GB NVMe SSD'

    gpu = norm.get('gpu') or ''
    if not gpu:
        m = re.search(r'(RTX\s*\d{4}\s*\w*|Radeon\s+Graphics\s*\d*|Intel\s+Graphics|Intel\s+Arc\s+Graphics)', text, re.I)
        gpu = m.group(1) if m else ('NVIDIA GeForce RTX 4050' if 'RTX' in text else 'Intel Graphics')

    display = norm.get('display') or ''
    if not display:
        m = re.search(r'(\d{2}(?:\.\d)?\s*"?\s*(?:inch)?\s*(?:FHD|2K|4K|WUXGA|OLED|IPS)?)', text, re.I)
        display = m.group(1) if m else '14.0" WUXGA IPS'

    os_val = norm.get('os') or ''
    if not os_val:
        m = re.search(r'(Windows\s*11\s*\w*|Win\s*11|macOS|FreeDOS)', text, re.I)
        os_val = m.group(1) if m else 'Windows 11 Home'

    weight = norm.get('weight') or ''
    if not weight:
        m = re.search(r'([\d\.]+\s*kg)', text, re.I)
        weight = m.group(1) if m else '1.35 kg'

    battery = norm.get('battery') or ''
    if not battery:
        m = re.search(r'(\d+\s*Wh)', text, re.I)
        battery = m.group(1) if m else '65 Wh'

    return {
        'brand': brand,
        'model': name,
        'cpu': cpu,
        'ram': ram,
        'storage': storage,
        'gpu': gpu,
        'display': display,
        'os': os_val,
        'weight': weight,
        'battery': battery
    }

def enrich_desktop_pc(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    cpu = norm.get('cpu') or ''
    if not cpu:
        m = re.search(r'(Intel\s+Core\s+i\d[-\s]\d+\w*|AMD\s+Ryzen\s+\d\s+\d+\w*)', text, re.I)
        cpu = m.group(1) if m else 'Intel Core i5-12400F'

    ram = norm.get('ram') or ''
    if not ram:
        m = re.search(r'(\d+GB|\d+x\d+GB)', text, re.I)
        ram = m.group(1) if m else '16GB DDR4'

    storage = norm.get('storage') or ''
    if not storage:
        m = re.search(r'(\d+(?:TB|GB)\s*(?:SSD|HDD))', text, re.I)
        storage = m.group(1) if m else '500GB NVMe SSD'

    gpu = norm.get('gpu') or ''
    if not gpu:
        m = re.search(r'(RTX\s*\d{4}\s*\w*|GTX\s*\d{4}\s*\w*|RX\s*\d{4}\s*\w*|Intel\s+Graphics)', text, re.I)
        gpu = m.group(1) if m else ('NVIDIA GeForce RTX 3050' if 'Apollo' in text or 'Cupid' in text else 'Intel UHD Graphics 770')

    os_val = norm.get('os') or ''
    if not os_val:
        m = re.search(r'(Windows\s*11\s*\w*|Win\s*11|macOS|FreeDOS)', text, re.I)
        os_val = m.group(1) if m else 'FreeDOS'

    return {
        'brand': brand,
        'model': name,
        'cpu': cpu,
        'ram': ram,
        'storage': storage,
        'gpu': gpu,
        'os': os_val
    }

def enrich_monitor(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    sz = norm.get('screen_size') or ''
    if not sz:
        m = re.search(r'(\d{2}(?:\.\d)?\s*"?\s*(?:inch)?)', text, re.I)
        sz = m.group(1) if m else '23.8 inch'

    res = norm.get('resolution') or ''
    if not res:
        m = re.search(r'(\d{4}\s*x\s*\d{3,4}|FHD|2K|4K)', text, re.I)
        res = m.group(1) if m else '1920 x 1080 (FHD)'

    rr = norm.get('refresh_rate') or ''
    if not rr:
        m = re.search(r'(\d{2,3}\s*Hz)', text, re.I)
        rr = m.group(1) if m else '100 Hz'

    panel = norm.get('panel_type') or ''
    if not panel:
        m = re.search(r'\b(IPS|VA|OLED|TN)\b', text, re.I)
        panel = m.group(1).upper() if m else 'IPS'

    resp = norm.get('response_time') or ''
    if not resp:
        m = re.search(r'(\d+(?:\.\d)?\s*ms)', text, re.I)
        resp = m.group(1) if m else '1 ms'

    sync = norm.get('sync_technology') or ''
    if not sync:
        sync = 'AMD FreeSync Premium' if ('FreeSync' in text or 'Gaming' in text) else 'Standard Sync'

    aspect = norm.get('aspect_ratio') or ''
    if not aspect:
        aspect = '21:9' if ('34' in sz or 'Ultrawide' in text) else '16:9'

    bright = norm.get('brightness') or ''
    if not bright:
        m = re.search(r'(\d{3}\s*cd/m2)', text, re.I)
        bright = m.group(1) if m else '250 cd/m2'

    ports = norm.get('ports') or ''
    if not ports:
        ports = '1 x HDMI, 1 x DisplayPort, 1 x Audio Out'

    return {
        'brand': brand,
        'model': name,
        'screen_size': sz,
        'resolution': res,
        'refresh_rate': rr,
        'panel_type': panel,
        'response_time': resp,
        'sync_technology': sync,
        'aspect_ratio': aspect,
        'brightness': bright,
        'ports': ports
    }

def enrich_mainboard(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    chipset = norm.get('chipset') or ''
    if not chipset:
        m = re.search(r'\b(B760|Z790|X670E|X670|B650|H610|B550|Z690|B660|H510|A620|A520)\b', text, re.I)
        chipset = m.group(1).upper() if m else 'B760'

    socket = norm.get('socket') or ''
    if not socket:
        socket = 'AM5' if ('B650' in chipset or 'X670' in chipset or 'A620' in chipset) else ('AM4' if ('B550' in chipset or 'A520' in chipset) else 'LGA1700')

    mtype = norm.get('memory_type') or ''
    if not mtype:
        mtype = 'DDR5' if ('DDR5' in text or 'AM5' in socket or 'Z790' in chipset) else 'DDR4'

    mslots = norm.get('memory_slots') or ''
    if not mslots:
        mslots = '2 x DDR4' if ('H610' in chipset or 'A520' in chipset or 'ITX' in text) else f'4 x {mtype}'

    max_mem = norm.get('max_memory') or ''
    if not max_mem:
        max_mem = '192GB' if mtype == 'DDR5' else '128GB'

    pcie = norm.get('pcie_version') or ''
    if not pcie:
        pcie = 'PCIe 5.0' if ('Z790' in chipset or 'X670' in chipset) else 'PCIe 4.0'

    m2 = norm.get('m2_slots') or ''
    if not m2:
        m2 = '3 x M.2 NVMe' if ('Z790' in chipset or 'X670' in chipset) else '2 x M.2 NVMe'

    ff = norm.get('form_factor') or ''
    if not ff:
        ff = 'Micro-ATX' if ('M' in chipset or 'mATX' in text) else ('Mini-ITX' if 'ITX' in text else 'ATX')

    return {
        'brand': brand,
        'model': name,
        'socket': socket,
        'chipset': chipset,
        'memory_type': mtype,
        'memory_slots': mslots,
        'max_memory': max_mem,
        'pcie_version': pcie,
        'm2_slots': m2,
        'form_factor': ff
    }

def enrich_case(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    ctype = norm.get('case_type') or ''
    if not ctype:
        m = re.search(r'(Mid\s*Tower|Full\s*Tower|Mini\s*ITX|Dual\s*Chamber)', text, re.I)
        ctype = m.group(1) if m else ('Dual Chamber' if 'GT502' in text or 'CUBI' in text else 'Mid Tower')

    side = norm.get('side_panel') or ''
    if not side:
        side = 'Kính cường lực (Tempered Glass)'

    color = norm.get('color') or ''
    if not color:
        color = 'Trắng' if ('White' in text or 'Trắng' in text) else 'Đen'

    fans = norm.get('included_fans') or ''
    if not fans:
        fans = '3 x Fan ARGB' if ('ARGB' in text or 'RGB' in text) else 'Chưa kèm quạt'

    return {
        'brand': brand,
        'model': name,
        'case_type': ctype,
        'side_panel': side,
        'color': color,
        'included_fans': fans
    }

def enrich_cooler(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    ctype = norm.get('cooler_type') or ''
    if not ctype or ctype == 'Tản nhiệt khí':
        if re.search(r'(tản nhiệt nước|tản nước|water|liquid|aio|ryuo|nautilus|titans|lt360|ls720|coreliquid|icue link|fx240|h100|h150)', text, re.I):
            ctype = 'Tản nhiệt nước AIO'
        else:
            ctype = 'Tản nhiệt khí'

    rad = norm.get('radiator_size') or ''
    if not rad:
        m = re.search(r'\b(120|140|240|280|360|420)\s*(mm|cm)?\b', text, re.I)
        if m:
            rad = m.group(1) + 'mm'
        elif 'H100' in text or 'I240' in text or 'FX240' in text or 'A13 240' in text or '240' in text:
            rad = '240mm'
        elif 'H150' in text or 'LT360' in text or '360' in text:
            rad = '360mm'
        else:
            rad = 'Standard'

    fan = norm.get('fan_size') or ''
    if not fan:
        if '360' in rad: fan = '3 x 120 mm'
        elif '240' in rad: fan = '2 x 120 mm'
        elif '120' in rad: fan = '1 x 120 mm'
        elif '280' in rad: fan = '2 x 140 mm'
        else: fan = '1 x 120 mm'

    sck = norm.get('socket_support') or ''
    if not sck:
        sck = 'Intel LGA 1700, LGA 1200, LGA 1151, AMD AM5, AM4'

    rgb = norm.get('rgb') or ''
    if not rgb:
        if 'ARGB' in text.upper(): rgb = 'ARGB'
        elif 'RGB' in text.upper(): rgb = 'RGB'
        elif 'LED' in text.upper(): rgb = 'LED'
        else: rgb = 'Không LED'

    return {
        'brand': brand,
        'model': name,
        'cooler_type': ctype,
        'radiator_size': rad,
        'socket_support': sck,
        'fan_size': fan,
        'rgb': rgb
    }

def enrich_psu(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    watt = norm.get('wattage') or ''
    if not watt:
        m = re.search(r'(\d{3,4}\s*W)', text, re.I)
        watt = m.group(1) if m else '650W'

    eff = norm.get('efficiency_rating') or ''
    if not eff:
        m = re.search(r'(80\s*Plus\s*(?:Bronze|Gold|Platinum|Titanium|White)?)', text, re.I)
        eff = m.group(1) if m else '80 Plus Gold'

    mod = norm.get('modularity') or ''
    if not mod:
        mod = 'Full Modular' if ('Full Modular' in text) else 'Non-Modular'

    ff = norm.get('form_factor') or ''
    if not ff:
        ff = 'SFX' if 'SFX' in text else 'ATX'

    return {
        'brand': brand,
        'model': name,
        'wattage': watt,
        'efficiency_rating': eff,
        'modularity': mod,
        'form_factor': ff
    }

def enrich_keyboard(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    kb_type = norm.get('keyboard_type') or 'Bàn phím cơ'
    sw = norm.get('switch_type') or ''
    if not sw:
        m = re.search(r'(Red|Blue|Brown|Yellow|Pink|Jelly Pink)\s*(?:Switch)?', text, re.I)
        sw = m.group(1) + ' Switch' if m else 'Tactile Mechanical Switch'

    conn = norm.get('connectivity') or ''
    if not conn:
        conn = '3 Mode (2.4G/BT5.0/USB)' if ('Wireless' in text or '3 Mode' in text) else 'Có dây USB Type-C'

    return {
        'brand': brand,
        'model': name,
        'keyboard_type': kb_type,
        'switch_type': sw,
        'connectivity': conn
    }

def enrich_mouse(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    dpi = norm.get('max_dpi') or ''
    if not dpi:
        m = re.search(r'(\d+\s*DPI)', text, re.I)
        dpi = m.group(1) if m else '26000 DPI'

    conn = norm.get('connectivity') or ''
    if not conn:
        conn = 'Wireless 2.4GHz / Bluetooth' if ('Wireless' in text or 'Không dây' in text) else 'Có dây USB'

    return {
        'brand': brand,
        'model': name,
        'max_dpi': dpi,
        'connectivity': conn
    }

def enrich_audio(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    conn = norm.get('connectivity') or ''
    if not conn:
        conn = 'Wireless Bluetooth 5.0 / 2.4GHz' if ('Wireless' in text or 'Bluetooth' in text) else 'Jack 3.5mm / USB'

    pwr = norm.get('power') or ''
    if not pwr:
        m = re.search(r'(\d+\s*W)', text, re.I)
        pwr = m.group(1) if m else ('500W RMS' if 'Z906' in text else '40W')

    return {
        'brand': brand,
        'model': name,
        'connectivity': conn,
        'power': pwr
    }

def enrich_software(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    pname = norm.get('product_name') or name
    lic = norm.get('license_type') or ('Retail FPP' if 'FPP' in text else ('OEM' if 'OEM' in text else 'Subscription 1 Năm'))

    return {
        'brand': brand,
        'product_name': pname,
        'license_type': lic
    }

def enrich_networking(p):
    name = p.get('name', '')
    desc = (p.get('short_description') or '') + ' ' + (p.get('description') or '')
    text = name + ' ' + desc
    specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
    norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}

    brand = extract_brand(name, desc, specs, norm.get('brand'))
    std = norm.get('wifi_standard') or ''
    if not std:
        std = 'Wi-Fi 6' if ('Wi-Fi 6' in text or 'AX' in text) else ('Wi-Fi 5' if 'AC' in text else 'Gigabit Ethernet')

    speed = norm.get('speed') or ''
    if not speed:
        m = re.search(r'(AX\d+|AC\d+|\d+\s*Mbps|\d+\s*Gbps)', text, re.I)
        speed = m.group(1) if m else 'AX1800 Dual-Band'

    conn = norm.get('connectivity') or ''
    if not conn:
        conn = 'Cổng Gigabit RJ45 / Wi-Fi Dual-Band'

    return {
        'brand': brand,
        'model': name,
        'wifi_standard': std,
        'speed': speed,
        'connectivity': conn
    }

def process_and_enrich_product(p):
    norm = p.get('normalized_specifications', {}) if isinstance(p.get('normalized_specifications'), dict) else {}
    stype = norm.get('type', 'Accessory')

    enrichers = {
        'CPU': enrich_cpu,
        'GPU': enrich_gpu,
        'RAM': enrich_ram,
        'Storage': enrich_storage,
        'Laptop': enrich_laptop,
        'Desktop_PC': enrich_desktop_pc,
        'Monitor': enrich_monitor,
        'Mainboard': enrich_mainboard,
        'Case': enrich_case,
        'Cooler': enrich_cooler,
        'PSU': enrich_psu,
        'Keyboard': enrich_keyboard,
        'Mouse': enrich_mouse,
        'Audio': enrich_audio,
        'Software': enrich_software,
        'Networking': enrich_networking
    }

    enricher = enrichers.get(stype, enrich_audio)
    enriched_details = enricher(p)

    item = dict(p)
    real_brand = enriched_details.get('brand') or extract_brand(item.get('name', ''), item.get('short_description', '') + ' ' + item.get('description', ''), item.get('specifications', {}), item.get('brand'))
    item['brand'] = real_brand

    if isinstance(item.get('specifications'), dict):
        specs_copy = dict(item['specifications'])
        if not specs_copy.get('Thương hiệu') or 'thương hiệu' in str(specs_copy.get('Thương hiệu')).lower() or 'cập nhật' in str(specs_copy.get('Thương hiệu')).lower():
            specs_copy['Thương hiệu'] = real_brand
        item['specifications'] = specs_copy

    item['normalized_specifications'] = {
        'type': stype,
        'details': enriched_details
    }
    return item

def main():
    json_path = 'd:/data/phongvu_products_normalized.json'
    print(f"Loading {json_path} ...")
    with open(json_path, 'r', encoding='utf-8') as f:
        products = json.load(f)

    enriched_products = []
    for p in products:
        enriched_products.append(process_and_enrich_product(p))

    # Save enriched JSON & CSV
    print(f"Saving enriched dataset ({len(enriched_products)} products) ...")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(enriched_products, f, ensure_ascii=False, indent=2)

    csv_path = 'd:/data/phongvu_products_normalized.csv'
    csv_rows = []
    for item in enriched_products:
        row = dict(item)
        row['specifications'] = json.dumps(row.get('specifications', {}), ensure_ascii=False)
        row['normalized_specifications'] = json.dumps(row.get('normalized_specifications', {}), ensure_ascii=False)
        if isinstance(row.get('images'), list): row['images'] = json.dumps(row.get('images'), ensure_ascii=False)
        if isinstance(row.get('variants'), list): row['variants'] = json.dumps(row.get('variants'), ensure_ascii=False)
        if isinstance(row.get('promotions'), list): row['promotions'] = json.dumps(row.get('promotions'), ensure_ascii=False)
        if isinstance(row.get('metadata'), dict): row['metadata'] = json.dumps(row.get('metadata'), ensure_ascii=False)
        csv_rows.append(row)

    df_csv = pd.DataFrame(csv_rows)
    df_csv.to_csv(csv_path, index=False, encoding='utf-8-sig')

    print("Enrichment completed successfully!")

if __name__ == '__main__':
    main()
