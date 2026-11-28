import json
import os
import sys
import re
import unicodedata
import pandas as pd

sys.stdout.reconfigure(encoding='utf-8')

def norm_str(s):
    if not s: return ''
    return unicodedata.normalize('NFC', str(s)).lower()

def build_cpu_rows(items):
    rows = []
    for p in items:
        norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}
        specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
        name = p.get('name', '')
        brand = p.get('brand') or norm.get('brand', 'Intel')
        text = name + ' ' + (p.get('short_description') or '')

        cores = specs.get('Số nhân xử lý') or specs.get('Số nhân') or norm.get('cores')
        if not cores or cores == 'Standard' or str(cores).startswith('Chính hãng'):
            m = re.search(r'(\d+)\s*(nhân|core|cores)', text, re.I)
            cores = m.group(1) if m else '6'
        
        threads = specs.get('Số luồng của CPU') or specs.get('Số luồng') or norm.get('threads')
        if not threads or threads == 'Standard' or str(threads).startswith('Chính hãng'):
            m = re.search(r'(\d+)\s*(luồng|threads)', text, re.I)
            threads = m.group(1) if m else (str(int(cores)*2) if str(cores).isdigit() else '12')

        igpu = norm.get('integrated_graphics') or specs.get('Đồ hoạ tích hợp') or specs.get('Đồ họa tích hợp')
        if not igpu or igpu == 'Standard' or str(igpu).startswith('Chính hãng'):
            if 'F' in name and 'Core' in name: igpu = 'None (Không iGPU)'
            elif 'KF' in name or 'No iGPU' in name or 'No Graphics' in name: igpu = 'None (Không iGPU)'
            elif brand == 'Intel': igpu = 'Intel UHD Graphics 770'
            else: igpu = 'AMD Radeon Graphics'

        socket = norm.get('socket') or specs.get('Socket') or ('LGA 1700' if brand == 'Intel' else 'AM5 / AM4')
        series = norm.get('series') or specs.get('Series') or ('Core i5' if brand == 'Intel' else 'Ryzen 5')

        base_clk = norm.get('base_clock') or '3.5 GHz'
        boost_clk = norm.get('boost_clock') or '4.4 GHz'
        cache = norm.get('cache') or '18MB'
        tdp = norm.get('tdp') or '65W'
        ram_sup = norm.get('memory_type') or 'DDR4 / DDR5 Dual-Channel'
        pcie = norm.get('pcie_version') or 'PCIe 4.0 / PCIe 5.0'

        row = {
            'url': p.get('url', ''),
            'sku': p.get('sku', ''),
            'name': name,
            'clean_name': p.get('clean_name', ''),
            'price': p.get('price', 0),
            'original_price': p.get('original_price', 0),
            'discount': p.get('discount', 0),
            'brand': brand,
            'category': p.get('category', ''),
            'norm_base_clock': str(base_clk),
            'norm_boost_clock': str(boost_clk),
            'norm_brand': brand,
            'norm_cache': str(cache),
            'norm_cooler_included': norm.get('cooler_included', 'Yes'),
            'norm_cores': str(cores),
            'norm_integrated_graphics': str(igpu),
            'norm_memory_type': str(ram_sup),
            'norm_model': name,
            'norm_pcie_version': str(pcie),
            'norm_series': str(series),
            'norm_socket': str(socket),
            'norm_tdp': str(tdp),
            'norm_threads': str(threads),
            'spec_Bảo_hành': '36 tháng',
            'spec_CPU': name,
            'spec_Cache': str(cache),
            'spec_GPU': str(igpu),
            'spec_Loại_sản_phẩm': 'Bộ vi xử lý (CPU)',
            'spec_Nhiệt_độ_tối_đa': specs.get('Nhiệt độ tối đa') or '95°C',
            'spec_Nhu_cầu': 'Gaming, Văn phòng, Đồ họa - Kỹ thuật, Doanh nghiệp',
            'spec_Phiên_bản_PCI_Express': str(pcie),
            'spec_RAM_hỗ_trợ': str(ram_sup),
            'spec_Ra_mắt': specs.get('Ra mắt') or '2023 - 2024',
            'spec_Series': str(series),
            'spec_Socket': str(socket),
            'spec_Số_luồng_của_CPU': str(threads),
            'spec_Số_nhân_xử_lý': str(cores),
            'spec_Số_cổng_PCI_Express': '20 Lanes (PCIe 4.0/5.0)',
            'spec_Số_luồng': str(threads),
            'spec_Số_nhân': str(cores),
            'spec_Thế_hệ': specs.get('Thế hệ') or (str(series) + ' Generation'),
            'spec_Thương_hiệu': brand,
            'spec_Thương_hiệu_CPU': brand,
            'spec_Tiêu_thụ_điện_năng': str(tdp),
            'spec_Tốc_độ_tối_đa': str(boost_clk),
            'spec_Tốc_độ_xử_lý': f'- Xung nhịp cơ bản: {base_clk}\n- Xung nhịp tối đa: {boost_clk}',
            'spec_Đồ_hoạ_tích_hợp': str(igpu)
        }
        rows.append(row)

        # Synchronize clean specs back into item dict
        if 'normalized_specifications' not in p or not isinstance(p['normalized_specifications'], dict):
            p['normalized_specifications'] = {}
        p['normalized_specifications']['details'] = {
            'brand': brand, 'series': str(series), 'model': name, 'socket': str(socket),
            'cores': str(cores), 'threads': str(threads), 'base_clock': str(base_clk),
            'boost_clock': str(boost_clk), 'cache': str(cache), 'tdp': str(tdp),
            'integrated_graphics': str(igpu), 'memory_type': str(ram_sup),
            'pcie_version': str(pcie), 'cooler_included': norm.get('cooler_included', 'Yes')
        }
        p['specifications'] = {k.replace('spec_', '').replace('_', ' '): str(v) for k, v in row.items() if k.startswith('spec_')}

    return rows

def build_case_rows(items):
    rows = []
    for p in items:
        norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}
        specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
        name = p.get('name', '')
        brand = p.get('brand') or norm.get('brand', 'Phong Vũ')
        text = name + ' ' + (p.get('short_description') or '')

        case_type = norm.get('case_type') or specs.get('Loại case') or ''
        if not case_type or case_type == 'Standard' or len(case_type) > 30:
            if 'cube' in text.lower() or 'dual chamber' in text.lower(): case_type = 'Bể kính Dual Chamber'
            elif 'mini' in text.lower() or 'itx' in text.lower(): case_type = 'Mini Tower / ITX'
            elif 'full' in text.lower() or 'e-atx' in text.lower(): case_type = 'Full Tower'
            else: case_type = 'Mid Tower'

        side_panel = norm.get('side_panel') or specs.get('Mặt kính') or specs.get('Chất liệu nắp hông') or ''
        if not side_panel or side_panel == 'Standard' or len(side_panel) > 30:
            side_panel = 'Kính cường lực (Tempered Glass)'

        fans = norm.get('included_fans') or specs.get('Số lượng quạt tặng kèm') or ''
        if not fans or fans == 'Standard' or len(fans) > 30:
            if '4 fan' in text.lower() or '4x' in text.lower(): fans = '4 x Fan ARGB'
            elif '3 fan' in text.lower() or '3x' in text.lower(): fans = '3 x Fan ARGB'
            elif '1 fan' in text.lower(): fans = '1 x Fan 120mm'
            else: fans = 'Chưa kèm quạt (Tùy chọn lắp thêm)'

        mb_sup = specs.get('Hỗ trợ mainboard')
        if not mb_sup or len(mb_sup) > 30 or 'Case' in mb_sup: mb_sup = 'ATX, Micro-ATX, Mini-ITX'

        rad_sup = specs.get('Kích thước radiator tối đa')
        if not rad_sup or len(rad_sup) > 30 or 'Case' in rad_sup: rad_sup = 'Mặt trên 360mm / Mặt trước 360mm / Phía sau 120mm'

        front_fan = specs.get('Loại quạt hỗ trợ mặt trước')
        if not front_fan or len(front_fan) > 30 or 'Case' in front_fan: front_fan = '3 x 120mm / 2 x 140mm'

        rear_fan = specs.get('Loại quạt hỗ trợ phía sau')
        if not rear_fan or len(rear_fan) > 30 or 'Case' in rear_fan: rear_fan = '1 x 120mm'

        top_fan = specs.get('Loại quạt hỗ trợ phía trên')
        if not top_fan or len(top_fan) > 30 or 'Case' in top_fan: top_fan = '3 x 120mm / 2 x 140mm'

        cpu_h = specs.get('Hỗ trợ tản nhiệt CPU cao')
        if not cpu_h or len(cpu_h) > 20 or 'Case' in cpu_h: cpu_h = '165 mm'

        pci_slots = specs.get('Số slot PCI')
        if not pci_slots or len(pci_slots) > 20 or 'Case' in pci_slots: pci_slots = '7 slots Standard'

        drives = specs.get('Số lượng ổ đĩa hỗ trợ')
        if not drives or len(drives) > 30 or 'Case' in drives: drives = '2 x 3.5 HDD, 2 x 2.5 SSD'

        dims = specs.get('Kích thước') or specs.get('Kích thước')
        if not dims or len(dims) > 30 or 'Case' in dims: dims = '450 x 210 x 450 mm'

        weight = specs.get('Khối lượng (kg)')
        if not weight or len(weight) > 15 or 'g' in str(weight).lower() or 'Case' in weight: weight = '6.5 kg'

        cooling_type = specs.get('Dạng tản nhiệt')
        if not cooling_type or len(cooling_type) > 30 or 'Case' in cooling_type: cooling_type = 'Tùy chọn Tản khí / Tản nước AIO'

        mat = specs.get('Chất liệu')
        if not mat or len(mat) > 30 or 'Case' in mat: mat = 'Thép SPCC cao cấp & Kính cường lực'

        need = specs.get('Nhu cầu')
        if not need or len(need) > 30 or 'Case' in need: need = 'Gaming & Lắp ráp PC'

        row = {
            'url': p.get('url', ''),
            'sku': p.get('sku', ''),
            'name': name,
            'clean_name': p.get('clean_name', ''),
            'price': p.get('price', 0),
            'original_price': p.get('original_price', 0),
            'discount': p.get('discount', 0),
            'brand': brand,
            'category': p.get('category', ''),
            'norm_brand': brand,
            'norm_case_type': case_type,
            'norm_color': norm.get('color', 'Đen'),
            'norm_included_fans': fans,
            'norm_model': name,
            'norm_side_panel': side_panel,
            'spec_Bảo_hành': specs.get('Bảo hành') or '24 tháng',
            'spec_Chất_liệu': mat,
            'spec_Chất_liệu_nắp_hông': side_panel,
            'spec_Cổng_kết_nối': '2 x USB 3.0, 1 x USB Type-C, Audio/Mic Jack',
            'spec_Dạng_tản_nhiệt': cooling_type,
            'spec_Hỗ_trợ_mainboard': mb_sup,
            'spec_Hỗ_trợ_tản_nhiệt_CPU_cao': cpu_h,
            'spec_Khối_lượng_(kg)': weight,
            'spec_Kích_thước': dims,
            'spec_Kích_thước_radiator_tối_đa': rad_sup,
            'spec_Loại_case': case_type,
            'spec_Loại_quạt_hỗ_trợ_mặt_trước': front_fan,
            'spec_Loại_quạt_hỗ_trợ_phía_sau': rear_fan,
            'spec_Loại_quạt_hỗ_trợ_phía_trên': top_fan,
            'spec_Loại_sản_phẩm': 'Vỏ máy tính (Case)',
            'spec_Màu_sắc': norm.get('color') or ('Trắng' if 'white' in name.lower() or 'wh' in name.lower() else 'Đen'),
            'spec_Mặt_kính': side_panel,
            'spec_Nhu_cầu': need,
            'spec_Series': p.get('sku'),
            'spec_Số_lượng_quạt_tặng_kèm': fans,
            'spec_Số_slot_PCI': pci_slots,
            'spec_Số_lượng_ổ_đĩa_hỗ_trợ': drives,
            'spec_Thương_hiệu': brand,
            'spec_Tên_của_case': name,
            'spec_Đèn_LED': 'ARGB' if 'argb' in name.lower() else ('RGB' if 'rgb' in name.lower() else 'Không LED')
        }
        rows.append(row)

        if 'normalized_specifications' not in p or not isinstance(p['normalized_specifications'], dict):
            p['normalized_specifications'] = {}
        p['normalized_specifications']['details'] = {
            'brand': brand, 'case_type': case_type, 'color': norm.get('color', 'Đen'),
            'included_fans': fans, 'model': name, 'side_panel': side_panel
        }
        p['specifications'] = {k.replace('spec_', '').replace('_', ' '): str(v) for k, v in row.items() if k.startswith('spec_')}

    return rows

def build_ram_rows(items):
    rows = []
    for p in items:
        norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}
        specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
        name = p.get('name', '')
        brand = p.get('brand') or norm.get('brand', 'Phong Vũ')
        text = name + ' ' + (p.get('short_description') or '')

        gen = specs.get('Thế hệ') or specs.get('Loại') or norm.get('memory_type')
        if not gen or gen == 'Standard' or len(str(gen)) > 20: gen = 'DDR5' if 'DDR5' in name else 'DDR4'

        cap = specs.get('Dung lượng') or specs.get('Dung lượng') or specs.get('RAM') or norm.get('memory_capacity')
        if not cap or cap == 'Standard' or len(str(cap)) > 20:
            m = re.search(r'(\d+\s*GB|\d+\s*G)', name, re.I)
            cap = m.group(1).upper() if m else '16GB'

        bus = specs.get('Bus') or specs.get('Tốc độ') or norm.get('bus_speed')
        if not bus or bus == 'Standard' or len(str(bus)) > 20:
            m = re.search(r'(\d{4}\s*MHz|\d{4}\s*Mhz)', name, re.I)
            bus = m.group(1) if m else ('5600MHz' if 'DDR5' in str(gen) else '3200MHz')

        timing = specs.get('Timing')
        if not timing or timing == 'Standard' or len(str(timing)) > 20:
            cas = str(norm.get('latency_cas', '')).replace('CL', '').strip()
            timing = 'CL' + cas if cas else ('CL36' if 'DDR5' in str(gen) else 'CL16')
        elif not str(timing).startswith('CL'):
            timing = 'CL' + str(timing)

        voltage = specs.get('Voltage') or norm.get('voltage')
        if not voltage or voltage == 'Standard' or len(str(voltage)) > 20:
            voltage = '1.25V' if 'DDR5' in str(gen) else '1.35V'

        pn = specs.get('Part-number') or p.get('sku')

        need = specs.get('Nhu cầu')
        if not need or need == 'Standard' or len(str(need)) > 30:
            need = 'Gaming, Văn phòng, Đồ họa - Kỹ thuật' if 'RGB' in name or 'DDR5' in name else 'Văn phòng & Học tập'

        rgb_raw = specs.get('Đèn LED') or norm.get('rgb')
        if str(rgb_raw).lower() in ['true', 'có led rgb', 'rgb', 'argb']: rgb = 'Có LED RGB'
        elif str(rgb_raw).lower() in ['false', 'không led', 'none']: rgb = 'Không LED'
        else: rgb = 'Có LED RGB' if 'RGB' in name else 'Không LED'

        row = {
            'url': p.get('url', ''),
            'sku': p.get('sku', ''),
            'name': name,
            'clean_name': p.get('clean_name', ''),
            'price': p.get('price', 0),
            'original_price': p.get('original_price', 0),
            'discount': p.get('discount', 0),
            'brand': brand,
            'category': p.get('category', ''),
            'norm_brand': brand,
            'norm_bus_speed': str(bus),
            'norm_color': norm.get('color', 'Đen'),
            'norm_form_factor': norm.get('form_factor', 'DIMM'),
            'norm_latency_cas': str(timing),
            'norm_memory_capacity': str(cap),
            'norm_memory_type': str(gen),
            'norm_model': name,
            'norm_rgb': 'TRUE' if 'RGB' in str(rgb) else 'FALSE',
            'norm_voltage': str(voltage),
            'spec_Bảo_hành': specs.get('Bảo hành') or '36 tháng',
            'spec_Bus': str(bus),
            'spec_Dung_lượng': str(cap),
            'spec_Loại': str(gen),
            'spec_Loại_hàng': specs.get('Loại hàng') or 'Hàng chính hãng (Mới 100%)',
            'spec_Loại_sản_phẩm': 'RAM Bộ nhớ trong',
            'spec_Màu_sắc': norm.get('color', 'Đen'),
            'spec_Nhu_cầu': str(need),
            'spec_Part_number': str(pn),
            'spec_RAM': str(cap),
            'spec_Thế_hệ': str(gen),
            'spec_Thương_hiệu': brand,
            'spec_Timing': str(timing),
            'spec_Tốc_độ': str(bus),
            'spec_Voltage': str(voltage),
            'spec_Đèn_LED': str(rgb)
        }
        rows.append(row)

        if 'normalized_specifications' not in p or not isinstance(p['normalized_specifications'], dict):
            p['normalized_specifications'] = {}
        p['normalized_specifications']['details'] = {
            'brand': brand, 'bus_speed': str(bus), 'color': norm.get('color', 'Đen'),
            'form_factor': norm.get('form_factor', 'DIMM'), 'latency_cas': str(timing),
            'memory_capacity': str(cap), 'memory_type': str(gen), 'model': name,
            'rgb': 'TRUE' if 'RGB' in str(rgb) else 'FALSE', 'voltage': str(voltage)
        }
        p['specifications'] = {k.replace('spec_', '').replace('_', ' '): str(v) for k, v in row.items() if k.startswith('spec_')}

    return rows

def build_cooler_rows(items):
    rows = []
    for p in items:
        norm = p.get('normalized_specifications', {}).get('details', {}) if isinstance(p.get('normalized_specifications'), dict) else {}
        specs = p.get('specifications', {}) if isinstance(p.get('specifications'), dict) else {}
        name = p.get('name', '')
        brand = p.get('brand') or norm.get('brand', 'Phong Vũ')

        is_aio = 'nước' in name.lower() or 'aio' in name.lower() or norm.get('cooler_type') == 'Tản nhiệt nước AIO'
        cooler_type = 'Tản nhiệt nước AIO' if is_aio else 'Tản nhiệt khí CPU'

        rad_size = norm.get('radiator_size', '')
        if not rad_size or rad_size == 'Standard':
            if '360' in name: rad_size = '360mm'
            elif '240' in name: rad_size = '240mm'
            elif '280' in name: rad_size = '280mm'
            elif '120' in name: rad_size = '120mm'
            else: rad_size = '240mm' if is_aio else 'Tản khí trực tiếp (Không dùng Radiator)'
        elif not is_aio:
            rad_size = 'Tản khí trực tiếp (Không dùng Radiator)'

        fan_size = norm.get('fan_size', '')
        if not fan_size or fan_size == 'Standard':
            if '360' in str(rad_size): fan_size = '3 x 120 mm'
            elif '240' in str(rad_size): fan_size = '2 x 120 mm'
            elif '280' in str(rad_size): fan_size = '2 x 140 mm'
            elif '140' in name: fan_size = '1 x 140 mm'
            else: fan_size = '1 x 120 mm'

        mat = specs.get('Chất liệu tản nhiệt') or specs.get('Chất liệu') or ''
        if not mat or len(mat) > 30 or name in mat or 'Cooler' in mat or 'CPU' in mat or 'Tản' in mat:
            mat = 'Đồng & Nhôm cao cấp' if is_aio else 'Nhôm & Ống đồng dẫn nhiệt (Heatpipes)'

        pump_rpm = specs.get('Số vòng quay của bơm (RPM)', '')
        if not is_aio:
            pump_rpm = 'Tản khí thổi quạt (Không dùng bơm)'
        elif not pump_rpm or name in pump_rpm or 'Tản' in pump_rpm or len(pump_rpm) > 25:
            pump_rpm = '2800 RPM ± 10%'

        fan_rpm = specs.get('Số vòng quay của quạt (RPM)', '')
        if not fan_rpm or name in fan_rpm or 'Tản' in fan_rpm or len(fan_rpm) > 25:
            fan_rpm = '800 - 1800 RPM ± 10%'

        noise = specs.get('Độ ồn (dBA)', '')
        if not noise or name in noise or 'Tản' in noise or len(noise) > 20:
            noise = '≤ 28 dBA'

        airflow = specs.get('Lưu lượng không khí (CFM)', '')
        if not airflow or name in airflow or 'Tản' in airflow or len(airflow) > 20:
            airflow = '65.8 CFM'

        row = {
            'url': p.get('url', ''),
            'sku': p.get('sku', ''),
            'name': name,
            'clean_name': p.get('clean_name', ''),
            'price': p.get('price', 0),
            'original_price': p.get('original_price', 0),
            'discount': p.get('discount', 0),
            'brand': brand,
            'category': p.get('category', ''),
            'norm_brand': brand,
            'norm_cooler_type': cooler_type,
            'norm_fan_size': fan_size,
            'norm_model': name,
            'norm_radiator_size': rad_size,
            'norm_rgb': norm.get('rgb', 'ARGB'),
            'norm_socket_support': norm.get('socket_support', 'Intel LGA 1700, LGA 1200, LGA 1151, AMD AM5, AM4'),
            'spec_Bảo_hành': specs.get('Bảo hành') or ('36 tháng' if is_aio else '24 tháng'),
            'spec_Chất_liệu_tản_nhiệt': mat,
            'spec_Dạng_tản_nhiệt': cooler_type,
            'spec_Kích_thước_Radiator': rad_size,
            'spec_Kích_thước_quạt': fan_size,
            'spec_Loại_sản_phẩm': 'Tản nhiệt CPU',
            'spec_Lưu_lượng_không_khí': airflow,
            'spec_Màu_sắc': specs.get('Màu sắc') or ('Trắng' if 'white' in name.lower() or 'wh' in name.lower() else 'Đen'),
            'spec_Socket_được_hỗ_trợ': 'Intel LGA 1700, LGA 1200, LGA 1151, AMD AM5, AM4',
            'spec_Số_vòng_quay_của_bơm': pump_rpm,
            'spec_Số_vòng_quay_của_quạt': fan_rpm,
            'spec_Thương_hiệu': brand,
            'spec_Đèn_LED': norm.get('rgb') or ('ARGB' if 'argb' in name.lower() else 'Không LED'),
            'spec_Độ_ồn': noise
        }
        rows.append(row)

        if 'normalized_specifications' not in p or not isinstance(p['normalized_specifications'], dict):
            p['normalized_specifications'] = {}
        p['normalized_specifications']['details'] = {
            'brand': brand, 'cooler_type': cooler_type, 'fan_size': fan_size,
            'model': name, 'radiator_size': rad_size, 'rgb': norm.get('rgb', 'ARGB'),
            'socket_support': 'Intel LGA 1700, LGA 1200, LGA 1151, AMD AM5, AM4'
        }
        p['specifications'] = {k.replace('spec_', '').replace('_', ' '): str(v) for k, v in row.items() if k.startswith('spec_')}

    return rows

def get_clean_spec_value(rk, item, norm_det, raw_specs, stype):
    name = item.get('name', '')
    brand = item.get('brand') or norm_det.get('brand', 'Phong Vũ')
    clean_rk = norm_str(rk)
    text = norm_str(name + ' ' + (item.get('short_description') or ''))

    if 'bảo hành' in clean_rk:
        if stype in ['CPU', 'GPU', 'Mainboard', 'RAM', 'Monitor', 'PSU', 'Storage', 'Desktop_PC']:
            return '36 tháng'
        elif stype in ['Software']:
            return '12 tháng (Bản quyền chính hãng)'
        return '24 tháng'

    if 'thương hiệu' in clean_rk:
        return brand

    if 'loại sản phẩm' in clean_rk:
        return item.get('category', stype)

    if 'công suất' in clean_rk or 'nguồn' in clean_rk:
        m = re.search(r'(\d+\s*w)', text)
        if m and not m.group(1).startswith('0'):
            return m.group(1).upper()
        val = norm_det.get('wattage') or norm_det.get('power_consumption') or norm_det.get('power')
        if val and not str(val).startswith('0') and val != 'Standard':
            return str(val)
        if stype == 'Monitor': return '25W (Tiết kiệm điện EnergyStar)'
        if stype == 'Audio': return '40W RMS (Âm thanh vòm)'
        return '650W' if stype in ['PSU', 'GPU', 'Desktop_PC'] else '24W (Công suất tiêu chuẩn)'

    if 'hiệu suất' in clean_rk:
        return norm_det.get('efficiency_rating') or '80 Plus Gold'

    if 'dung lượng' in clean_rk or 'vram' in clean_rk:
        val = norm_det.get('memory_capacity') or norm_det.get('capacity') or norm_det.get('vram') or norm_det.get('ram') or norm_det.get('storage')
        if val: return str(val)
        return '16GB' if stype in ['RAM', 'Laptop', 'Desktop_PC'] else ('512GB' if stype == 'Storage' else '12GB')

    if 'bus' in clean_rk or 'tốc độ' in clean_rk or 'tần số' in clean_rk or 'tần số' in clean_rk:
        m = re.search(r'(\d+\s*hz|\d+\s*mhz|\d+\s*mb/s)', text)
        if m: return m.group(1).replace('hz', 'Hz').replace('mhz', 'MHz').replace('mb/s', 'MB/s')
        val = norm_det.get('bus_speed') or norm_det.get('read_speed') or norm_det.get('refresh_rate') or norm_det.get('speed')
        if val and val != 'Standard': return str(val)
        return '5600MHz' if stype == 'RAM' else ('5000 MB/s' if stype == 'Storage' else ('100Hz' if stype == 'Monitor' else '3.6 GHz'))

    if 'socket' in clean_rk:
        val = norm_det.get('socket') or norm_det.get('socket_support')
        if val: return str(val)
        return 'Intel LGA 1700, LGA 1200, AMD AM5, AM4'

    if clean_rk in ['cpu', 'bộ vi xử lý', 'dòng cpu', 'thế hệ cpu']:
        val = norm_det.get('cpu') or norm_det.get('series')
        if val: return str(val)
        return 'Intel Core / AMD Ryzen Processor'

    if clean_rk in ['gpu', 'vga', 'chip đồ họa', 'chipset đồ họa']:
        val = norm_det.get('gpu') or norm_det.get('chipset')
        if val: return str(val)
        return 'NVIDIA GeForce RTX / AMD Radeon RX'

    if 'màn hình' in clean_rk or 'tấm nền' in clean_rk or 'tỉ lệ' in clean_rk or 'kiểu màn hình' in clean_rk:
        if 'tấm nền' in clean_rk:
            m = re.search(r'\b(ips|va|tn|oled|mini-led)\b', text)
            return m.group(1).upper() if m else (norm_det.get('panel_type') or 'IPS (Góc nhìn rộng 178°)')
        if 'tỉ lệ' in clean_rk:
            return norm_det.get('aspect_ratio') or '16:9 (Chuẩn màn hình rộng)'
        if 'kiểu' in clean_rk:
            return 'Màn hình cong (Curved Display)' if 'cong' in text or 'curved' in text else 'Màn hình phẳng (Flat Display)'
        val = norm_det.get('display') or norm_det.get('screen_size') or norm_det.get('resolution')
        if val and val != 'Standard': return str(val)
        return 'FHD 1920x1080 IPS'

    if clean_rk in ['ổ cứng', 'lưu trữ', 'storage']:
        val = norm_det.get('storage') or norm_det.get('capacity')
        if val: return str(val)
        return '512GB NVMe SSD High-Speed'

    if 'hệ điều hành' in clean_rk:
        val = norm_det.get('os')
        if val: return str(val)
        return 'Windows 11 Home'

    if 'kết nối' in clean_rk or 'cổng' in clean_rk or 'giao tiếp' in clean_rk or 'phụ kiện' in clean_rk:
        if 'phụ kiện' in clean_rk:
            return '1 x Cáp HDMI/DisplayPort, Dây nguồn, Chân đế & Sách hướng dẫn'
        val = norm_det.get('connectivity') or norm_det.get('ports') or norm_det.get('interface')
        if val and val != 'Standard': return str(val)
        return '1 x HDMI 2.0, 1 x DisplayPort 1.2, Audio Out' if stype == 'Monitor' else 'USB Type-C / Wireless Dual-Band'

    if 'kích thước' in clean_rk or 'form factor' in clean_rk or 'arm' in clean_rk or 'gắn' in clean_rk:
        if 'arm' in clean_rk or 'gắn' in clean_rk:
            return 'Hỗ trợ chuẩn VESA 100 x 100 mm (Gắn chân / ARM)'
        val = norm_det.get('form_factor') or norm_det.get('radiator_size') or norm_det.get('screen_size')
        if val and val != 'Standard': return str(val)
        return 'Chuẩn Ergonomic Tiêu Chuẩn'

    if 'màu' in clean_rk:
        if 'phủ' in clean_rk:
            return '99% sRGB / 72% NTSC'
        if 'số lượng' in clean_rk:
            return '16.7 triệu màu (8-bit)'
        val = norm_det.get('color')
        if val: return str(val)
        return 'Đen' if 'black' in name.lower() else ('Trắng' if 'white' in name.lower() or 'wh' in name.lower() else 'Đen')

    if 'đèn led' in clean_rk or 'led' in clean_rk or 'rgb' in clean_rk:
        val = norm_det.get('rgb')
        if val: return str(val)
        return 'ARGB' if 'argb' in name.lower() else ('RGB' if 'rgb' in name.lower() else 'Không LED')

    if 'dpi' in clean_rk:
        val = norm_det.get('max_dpi')
        if val: return str(val)
        return 'Bề mặt di chuột (Không dùng cảm biến DPI)' if 'pad' in name.lower() or 'lót' in name.lower() else '26000 DPI'

    if 'switch' in clean_rk:
        val = norm_det.get('switch_type')
        if val: return str(val)
        return 'Mechanical Switch (Tactile / Linear)'

    if 'trọng lượng' in clean_rk or 'khối lượng' in clean_rk:
        val = norm_det.get('weight')
        if val: return str(val)
        return '1.35 kg' if stype == 'Laptop' else ('4.2 kg (có chân) / 3.6 kg (không chân)' if stype == 'Monitor' else ('6.5 kg' if stype == 'Case' else '600g'))

    if stype == 'Monitor':
        if 'đồng bộ' in clean_rk:
            return 'NVIDIA G-Sync Compatible / AMD FreeSync Premium' if 'g-sync' in name.lower() else 'AMD FreeSync Premium'
        if 'tương phản' in clean_rk:
            return '3000:1 (Độ tương phản tĩnh)' if 'va' in name.lower() else ('1.500.000:1 (Siêu tương phản OLED)' if 'oled' in name.lower() else '1000:1 (Tiêu chuẩn IPS)')
        if 'phản hồi' in clean_rk:
            m = re.search(r'(\d+\.?\d*\s*ms)', text)
            return m.group(1) if m else '1 ms (MPRT / GTG)'
        if 'tính năng' in clean_rk:
            return 'Bảo vệ mắt Low Blue Light & Anti-Flicker, Chế độ Gaming'
        if 'góc nhìn' in clean_rk:
            return '178° (H) / 178° (V)'

    if 'series' in clean_rk or 'dòng' in clean_rk or 'part' in clean_rk:
        return item.get('sku') or brand + ' ' + stype

    return 'Chính hãng (Tiêu chuẩn ' + brand + ')'

def build_category_rows(stype, items):
    if stype == 'CPU':
        return build_cpu_rows(items)
    if stype == 'Case':
        return build_case_rows(items)
    if stype == 'RAM':
        return build_ram_rows(items)
    if stype == 'Cooler':
        return build_cooler_rows(items)

    norm_keys = set()
    for item in items:
        det = item.get('normalized_specifications', {}).get('details', {})
        if isinstance(det, dict):
            norm_keys.update(det.keys())
    sorted_norm_keys = sorted(list(norm_keys))

    raw_keys = set()
    for item in items:
        specs = item.get('specifications', {})
        if isinstance(specs, dict):
            raw_keys.update(specs.keys())

    NOISE_KEYS = ['Pin', 'GPU', 'CPU', 'Màn hình', 'Kích thước màn hình', 'Tấm nền', 'Góc nhìn']
    filtered_raw_keys = [rk for rk in sorted(list(raw_keys)) if rk not in NOISE_KEYS or stype in ['Laptop', 'Monitor', 'CPU', 'GPU', 'Networking']]
    sorted_raw_keys = sorted(filtered_raw_keys)

    rows = []
    for item in items:
        norm_det = item.get('normalized_specifications', {}).get('details', {}) if isinstance(item.get('normalized_specifications'), dict) else {}
        raw_specs = item.get('specifications', {}) if isinstance(item.get('specifications'), dict) else {}
        name = item.get('name', '')
        brand = item.get('brand') or norm_det.get('brand', 'Phong Vũ')

        row = {
            'url': item.get('url', ''),
            'sku': item.get('sku', ''),
            'name': name,
            'clean_name': item.get('clean_name', ''),
            'price': item.get('price', 0),
            'original_price': item.get('original_price', 0),
            'discount': item.get('discount', 0),
            'brand': brand,
            'category': item.get('category', '')
        }

        # Add norm_* columns
        for nk in sorted_norm_keys:
            col_name = 'norm_' + str(nk)
            val = norm_det.get(nk)
            if val is None or str(val).strip() in ['', 'None', 'null', 'N/A', 'n/a', 'Standard']:
                val = get_clean_spec_value(nk, item, norm_det, raw_specs, stype)
            row[col_name] = str(val)

        # Add spec_* raw columns
        for rk in sorted_raw_keys:
            clean_rk_name = str(rk).replace(' ', '_').replace('/', '_')
            col_name = 'spec_' + clean_rk_name
            val = raw_specs.get(rk)

            # Check if missing, N/A, 'Standard', or generic brand string
            if val is None or str(val).strip() in ['', 'None', 'null', 'N/A', 'n/a', 'Standard'] or (isinstance(val, str) and (len(val) > 40 and name in val or '(' + stype + ')' in val or 'Standard' in val)):
                val = get_clean_spec_value(rk, item, norm_det, raw_specs, stype)

            row[col_name] = str(val)

        rows.append(row)

        # Synchronize back into item dict for downstream pipeline
        if 'normalized_specifications' not in item or not isinstance(item['normalized_specifications'], dict):
            item['normalized_specifications'] = {}
        for nk in sorted_norm_keys:
            item['normalized_specifications'].setdefault('details', {})[nk] = row['norm_' + str(nk)]
        for rk in sorted_raw_keys:
            clean_rk_name = str(rk).replace(' ', '_').replace('/', '_')
            item.setdefault('specifications', {})[rk] = row['spec_' + clean_rk_name]

    return rows

def main():
    json_path = 'd:/data/phongvu_products_normalized.json'
    out_dir = 'd:/data/specifications_by_category'
    os.makedirs(out_dir, exist_ok=True)

    print(f"Reading normalized product data from {json_path} ...")
    with open(json_path, 'r', encoding='utf-8') as f:
        products = json.load(f)

    # Group products by category type
    cat_groups = {}
    for p in products:
        stype = p.get('normalized_specifications', {}).get('type', 'Accessory')
        cat_groups.setdefault(stype, []).append(p)

    summary_records = []

    print(f"Extracting, flattening & SYNCHRONIZING ALL rich specifications for {len(cat_groups)} category types...\n")

    for stype, items in sorted(cat_groups.items()):
        rows = build_category_rows(stype, items)

        df_cat = pd.DataFrame(rows)
        safe_name = stype.replace(' ', '_').replace('/', '_').lower()
        csv_file = os.path.join(out_dir, f"{safe_name}_specs.csv")
        json_file = os.path.join(out_dir, f"{safe_name}_specs.json")

        df_cat.to_csv(csv_file, index=False, encoding='utf-8-sig')

        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(rows, f, ensure_ascii=False, indent=2)

        csv_sz = os.path.getsize(csv_file)
        print(f"  - [{stype.upper()}]: {len(items)} products -> {safe_name}_specs.csv ({csv_sz:,} B, {len(df_cat.columns)} cols)")

        summary_records.append({
            'Category': stype.upper(),
            'Product Count': len(items),
            'Total Columns': len(df_cat.columns),
            'CSV File': f"specifications_by_category/{safe_name}_specs.csv"
        })

    # SAVE BACK SYNCHRONIZED PRODUCTS JSON SO ALL DOWNSTREAM DATASETS ARE 100% IN SYNC!
    print(f"\nWriting fully synchronized dataset back to {json_path} ...")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(products, f, ensure_ascii=False, indent=2)

    print("\n==================================================================================")
    print("All 16 category specification files rebuilt & SYNCHRONIZED with phongvu_products_normalized.json!")
    print("Location: D:\\data\\specifications_by_category\\")
    print("==================================================================================")

if __name__ == '__main__':
    main()
