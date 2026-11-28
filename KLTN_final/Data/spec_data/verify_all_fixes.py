import pandas as pd
import json
import os
import sys

# Reconfigure stdout for utf-8 encoding
sys.stdout.reconfigure(encoding='utf-8')

OUTPUT_DIR = r'D:\spec_data\normalized_output'

passed_tests = 0
failed_tests = 0

def check_assert(condition, test_name):
    global passed_tests, failed_tests
    if condition:
        print(f"[PASS] {test_name}")
        passed_tests += 1
    else:
        print(f"[FAIL] {test_name}")
        failed_tests += 1

print("\n========== 1. VERIFYING GPU DATA (20 SKUs) ==========")
df_gpu = pd.read_csv(os.path.join(OUTPUT_DIR, 'normalized_gpu.csv'))

# 1. RTX 3060 (260801007)
row_3060 = df_gpu[df_gpu['sku'] == 260801007].iloc[0]
check_assert(row_3060['cong_suat_nguon_khuyen_nghi_w'] == 550, f"GPU SKU 260801007 | RTX 3060 Recommended PSU = 550W (got {row_3060['cong_suat_nguon_khuyen_nghi_w']})")
check_assert(row_3060['cong_suat_tieu_thu_w'] == 170, f"GPU SKU 260801007 | RTX 3060 TDP = 170W (got {row_3060['cong_suat_tieu_thu_w']})")
check_assert(row_3060['phien_ban_pcie'] == 'PCIe 4.0 x16', f"GPU SKU 260801007 | RTX 3060 PCIe = PCIe 4.0 x16 (got {row_3060['phien_ban_pcie']})")

# 2. RX 7900 XTX (260801016)
row_7900 = df_gpu[df_gpu['sku'] == 260801016].iloc[0]
check_assert(row_7900['bang_thong_bus_bit'] == 384, f"GPU SKU 260801016 | RX 7900 XTX Memory Bus = 384-bit (got {row_7900['bang_thong_bus_bit']})")
check_assert(row_7900['phien_ban_pcie'] == 'PCIe 4.0 x16', f"GPU SKU 260801016 | RX 7900 XTX PCIe = PCIe 4.0 x16 (got {row_7900['phien_ban_pcie']})")
check_assert(row_7900['cong_suat_tieu_thu_w'] == 355, f"GPU SKU 260801016 | RX 7900 XTX TBP = 355W (got {row_7900['cong_suat_tieu_thu_w']})")
check_assert(row_7900['cong_suat_nguon_khuyen_nghi_w'] == 850, f"GPU SKU 260801016 | RX 7900 XTX Rec PSU = 850W (got {row_7900['cong_suat_nguon_khuyen_nghi_w']})")

# 3. RX 7700 XT (260801009)
row_7700 = df_gpu[df_gpu['sku'] == 260801009].iloc[0]
check_assert(row_7700['bang_thong_bus_bit'] == 192, f"GPU SKU 260801009 | RX 7700 XT Memory Bus = 192-bit (got {row_7700['bang_thong_bus_bit']})")
check_assert(row_7700['phien_ban_pcie'] == 'PCIe 4.0 x16', f"GPU SKU 260801009 | RX 7700 XT PCIe = PCIe 4.0 x16 (got {row_7700['phien_ban_pcie']})")
check_assert(row_7700['cong_suat_tieu_thu_w'] == 245, f"GPU SKU 260801009 | RX 7700 XT TBP = 245W (got {row_7700['cong_suat_tieu_thu_w']})")
check_assert(row_7700['cong_suat_nguon_khuyen_nghi_w'] == 700, f"GPU SKU 260801009 | RX 7700 XT Rec PSU = 700W (got {row_7700['cong_suat_nguon_khuyen_nghi_w']})")

# 4. GTX 1650 (260801011)
row_1650 = df_gpu[df_gpu['sku'] == 260801011].iloc[0]
check_assert(row_1650['phien_ban_pcie'] == 'PCIe 3.0 x16', f"GPU SKU 260801011 | GTX 1650 PCIe = PCIe 3.0 x16 (got {row_1650['phien_ban_pcie']})")
check_assert(row_1650['cong_suat_tieu_thu_w'] == 75, f"GPU SKU 260801011 | GTX 1650 TDP = 75W (got {row_1650['cong_suat_tieu_thu_w']})")
check_assert(row_1650['cong_suat_nguon_khuyen_nghi_w'] == 300, f"GPU SKU 260801011 | GTX 1650 Rec PSU = 300W (got {row_1650['cong_suat_nguon_khuyen_nghi_w']})")

# 5. RTX 4070 Ti Super (260801017, 260801003) -> 256-bit bus!
for sku in [260801017, 260801003]:
    row_4070tis = df_gpu[df_gpu['sku'] == sku].iloc[0]
    check_assert(row_4070tis['bang_thong_bus_bit'] == 256, f"GPU SKU {sku} | RTX 4070 Ti Super Memory Bus = 256-bit (got {row_4070tis['bang_thong_bus_bit']})")
    check_assert(row_4070tis['dung_luong_vram_gb'] == 16, f"GPU SKU {sku} | RTX 4070 Ti Super VRAM = 16GB (got {row_4070tis['dung_luong_vram_gb']})")
    check_assert(row_4070tis['cong_suat_tieu_thu_w'] == 285, f"GPU SKU {sku} | RTX 4070 Ti Super TGP = 285W (got {row_4070tis['cong_suat_tieu_thu_w']})")

# 6. Intel Arc A750 (260801020) -> 256-bit bus, PCIe 4.0 x16, 225W
row_a750 = df_gpu[df_gpu['sku'] == 260801020].iloc[0]
check_assert(row_a750['bang_thong_bus_bit'] == 256, f"GPU SKU 260801020 | Arc A750 Memory Bus = 256-bit (got {row_a750['bang_thong_bus_bit']})")
check_assert(row_a750['phien_ban_pcie'] == 'PCIe 4.0 x16', f"GPU SKU 260801020 | Arc A750 PCIe = PCIe 4.0 x16 (got {row_a750['phien_ban_pcie']})")
check_assert(row_a750['cong_suat_tieu_thu_w'] == 225, f"GPU SKU 260801020 | Arc A750 TDP = 225W (got {row_a750['cong_suat_tieu_thu_w']})")

# 7. RTX 4070 Super (260801004, 260801014) -> 220W TGP
for sku in [260801004, 260801014]:
    row_4070s = df_gpu[df_gpu['sku'] == sku].iloc[0]
    check_assert(row_4070s['cong_suat_tieu_thu_w'] == 220, f"GPU SKU {sku} | RTX 4070 Super TGP = 220W (got {row_4070s['cong_suat_tieu_thu_w']})")

# 8. RX 7800 XT (260801008) -> 263W TBP
row_7800 = df_gpu[df_gpu['sku'] == 260801008].iloc[0]
check_assert(row_7800['cong_suat_tieu_thu_w'] == 263, f"GPU SKU 260801008 | RX 7800 XT TBP = 263W (got {row_7800['cong_suat_tieu_thu_w']})")
check_assert(row_7800['bang_thong_bus_bit'] == 256, f"GPU SKU 260801008 | RX 7800 XT Bus = 256-bit (got {row_7800['bang_thong_bus_bit']})")

# 9. RX 6600 (260801010) -> 132W TBP
row_6600 = df_gpu[df_gpu['sku'] == 260801010].iloc[0]
check_assert(row_6600['cong_suat_tieu_thu_w'] == 132, f"GPU SKU 260801010 | RX 6600 TBP = 132W (got {row_6600['cong_suat_tieu_thu_w']})")


print("\n========== 2. VERIFYING MAINBOARD DATA (20 SKUs) ==========")
df_mb = pd.read_csv(os.path.join(OUTPUT_DIR, 'normalized_mainboard.csv'))

# Form factor & M.2 checks
mb_checks = [
    (260802009, 'ASRock B760M Pro RS', 'Micro-ATX', 2),
    (260802005, 'PRIME B760M-K D4', 'Micro-ATX', 2),
    (260802014, 'PRIME H610M-K D4', 'Micro-ATX', 1),
    (260802016, 'Gigabyte H610M K', 'Micro-ATX', 1),
    (260802015, 'MSI PRO H610M-E', 'Micro-ATX', 1),
    (260802020, 'Gigabyte A520M K V2', 'Micro-ATX', 1),
    (260802018, 'ROG STRIX X670E-F', 'ATX', 4),
    (260802017, 'ASRock Z790 Steel Legend', 'ATX', 5),
    (260802008, 'ROG MAXIMUS Z790 HERO', 'ATX', 5),
    (260802010, 'MSI B650 TOMAHAWK WIFI', 'ATX', 3),
    (260802019, 'MSI MPG B650I EDGE WIFI', 'Mini-ITX', 2)
]
for sku, name, exp_ff, exp_m2 in mb_checks:
    row = df_mb[df_mb['sku'] == sku].iloc[0]
    check_assert(row['form_factor'] == exp_ff, f"MB SKU {sku} | {name} form_factor = {exp_ff} (got {row['form_factor']})")
    check_assert(row['so_khe_m2'] == exp_m2, f"MB SKU {sku} | {name} so_khe_m2 = {exp_m2} (got {row['so_khe_m2']})")


print("\n========== 3. VERIFYING RAM DATA (35 SKUs) ==========")
df_ram = pd.read_csv(os.path.join(OUTPUT_DIR, 'normalized_ram.csv'))

ram_checks = [
    (220706827, 'CL28', 3200, 'Apacer NOX C28'),
    (240703548, 'CL18', 3600, 'Corsair Vengeance RGB RS 3600C18'),
    (231004201, 'CL30', 6000, 'Corsair DOMINATOR 6000C30'),
    (250418648, 'CL32', 6600, 'Corsair DOMINATOR 6600C32'),
    (260302064, 'CL36', 6000, 'Kingston FURY Beast KF560C36'),
    (250415369, 'CL40', 5600, 'Kingston FURY Beast KF556C40'),
    (220500575, 'CL40', 5600, 'Kingston FURY Beast KF556C40'),
    (220700867, 'CL40', 4800, 'Crucial 16GB CT16G48C40U5'),
    (220700866, 'CL40', 4800, 'Crucial 8GB CT8G48C40U5'),
    (250808940, 'CL42', 6400, 'Corsair Vengeance 6400C42'),
    (230201380, 'CL40', 5600, 'Corsair Dominator 5600C40'),
    (240902582, 'CL38', 8000, 'Teamgroup Xtreem DDR5-8000')
]
for sku, exp_cl, exp_bus, name in ram_checks:
    row = df_ram[df_ram['sku'] == sku].iloc[0]
    check_assert(row['do_trac_cas_latency'] == exp_cl, f"RAM SKU {sku} | {name} CL = {exp_cl} (got {row['do_trac_cas_latency']})")
    check_assert(row['bus_ram_mhz'] == exp_bus, f"RAM SKU {sku} | {name} Bus = {exp_bus}MHz (got {row['bus_ram_mhz']})")


print("\n========== 4. VERIFYING PSU DATA (21 SKUs) ==========")
df_psu = pd.read_csv(os.path.join(OUTPUT_DIR, 'normalized_psu.csv'))

psu_checks = [
    (260803002, 'FULLY_MODULAR', '80_PLUS_GOLD', 750, 'Corsair RM750e'),
    (260803001, 'FULLY_MODULAR', '80_PLUS_GOLD', 850, 'Corsair RM850e'),
    (260803020, 'FULLY_MODULAR', '80_PLUS_PLATINUM', 750, 'Corsair SF750'),
    (260803006, 'FULLY_MODULAR', '80_PLUS_PLATINUM', 1000, 'ROG Thor 1000W Platinum II'),
    (260803011, 'NON_MODULAR', 'NON_80_PLUS', 600, 'Xigmatek X-Power III 650'),
    (260808001, 'NON_MODULAR', 'NON_80_PLUS', 600, 'Cooler Master Elite V3 600W'),
    (260803016, 'NON_MODULAR', '80_PLUS_WHITE', 500, 'SilverStone ST50F-ES230')
]
for sku, exp_mod, exp_eff, exp_w, name in psu_checks:
    row = df_psu[df_psu['sku'] == sku].iloc[0]
    check_assert(row['modularity_psu'] == exp_mod, f"PSU SKU {sku} | {name} modularity = {exp_mod} (got {row['modularity_psu']})")
    check_assert(row['hieu_suat_psu'] == exp_eff, f"PSU SKU {sku} | {name} efficiency = {exp_eff} (got {row['hieu_suat_psu']})")
    check_assert(row['cong_suat_w'] == exp_w, f"PSU SKU {sku} | {name} wattage = {exp_w}W (got {row['cong_suat_w']})")


print("\n========== 5. VERIFYING COOLER DATA (54 SKUs) ==========")
df_cooler = pd.read_csv(os.path.join(OUTPUT_DIR, 'normalized_cpu_cooler.csv'))

cooler_checks = [
    (250204698, 'LIQUID_COOLING', 360, 120, 'ARGB', 'Có', 'ROG Ryujin III 360'),
    (241003381, 'LIQUID_COOLING', 280, 140, 'ARGB', 'Có', 'TH280 V2 Ultra snow'),
    (241201709, 'LIQUID_COOLING', 240, 120, 'ARGB', 'Không', 'Corsair NAUTILUS 240'),
    (240101328, 'AIR_COOLING', 156, 120, 'Không LED', 'Có', 'Deepcool AK400 DIGITAL'),
    (250800201, 'AIR_COOLING', 110, 92, 'Không LED', 'Không', 'Noctua NH-D9L'),
    (230400168, 'AIR_COOLING', 155, 120, 'ARGB', 'Không', 'SEGOTEP Lumos G4')
]
for sku, exp_type, exp_rad, exp_fan, exp_led, exp_lcd, name in cooler_checks:
    row = df_cooler[df_cooler['sku'] == sku].iloc[0]
    check_assert(row['loai_tan_nhiet'] == exp_type, f"Cooler SKU {sku} | {name} type = {exp_type} (got {row['loai_tan_nhiet']})")
    check_assert(row['kich_thuoc_radiator_mm'] == exp_rad, f"Cooler SKU {sku} | {name} rad/height = {exp_rad}mm (got {row['kich_thuoc_radiator_mm']})")
    check_assert(row['kich_thuoc_quat_mm'] == exp_fan, f"Cooler SKU {sku} | {name} fan size = {exp_fan}mm (got {row['kich_thuoc_quat_mm']})")
    check_assert(row['led_rgb'] == exp_led, f"Cooler SKU {sku} | {name} led = {exp_led} (got {row['led_rgb']})")
    check_assert(row['co_man_hinh_lcd'] == exp_lcd, f"Cooler SKU {sku} | {name} lcd = {exp_lcd} (got {row['co_man_hinh_lcd']})")


print("\n========== 6. VERIFYING CPU DATA (87 SKUs) ==========")
df_cpu = pd.read_csv(os.path.join(OUTPUT_DIR, 'normalized_cpu.csv'))

cpu_checks = [
    (231101852, 14, 20, 3500, 5300, 125, 'Intel UHD Graphics 770', 'Intel Core i5-14600K'),
    (240603291, 14, 20, 3500, 5300, 125, 'Không có', 'Intel Core i5-14600KF'),
    (231002130, 20, 28, 3400, 5600, 125, 'Intel UHD Graphics 770', 'Intel Core i7-14700K'),
    (231002128, 24, 32, 3200, 6000, 125, 'Intel UHD Graphics 770', 'Intel Core i9-14900K'),
    (231002129, 24, 32, 3200, 6000, 125, 'Không có', 'Intel Core i9-14900KF'),
    (220919570, 6, 12, 4700, 5300, 105, 'Radeon Graphics 2CU', 'AMD Ryzen 5 7600X'),
    (241100295, 8, 16, 4700, 5200, 120, 'Radeon Graphics 2CU', 'AMD Ryzen 7 9800X3D'),
    (230400542, 8, 16, 4200, 5000, 120, 'Radeon Graphics 2CU', 'AMD Ryzen 7 7800X3D'),
    (231103713, 32, 64, 4000, 5300, 350, 'Không có', 'AMD Ryzen Threadripper 7975WX'),
    (220800021, 6, 12, 3600, 4100, 65, 'Không có', 'AMD Ryzen 5 4500'),
    (19070059, 4, 4, 3600, 4000, 65, 'Radeon Vega 8', 'AMD Ryzen 3 3200G'),
    (211208128, 4, 8, 3300, 4300, 60, 'Intel UHD Graphics 730', 'Intel Core i3-12100'),
    (241003867, 14, 14, 4200, 5200, 125, 'Intel Graphics', 'Intel Core Ultra 5 245K'),
    (241003865, 20, 20, 3900, 5500, 125, 'Intel Graphics', 'Intel Core Ultra 7 265K'),
    (241003863, 24, 24, 3700, 5700, 125, 'Intel Graphics', 'Intel Core Ultra 9 285K')
]
for sku, exp_c, exp_t, exp_base, exp_boost, exp_tdp, exp_igpu, name in cpu_checks:
    row = df_cpu[df_cpu['sku'] == sku].iloc[0]
    check_assert(row['so_nhan'] == exp_c, f"CPU SKU {sku} | {name} Cores = {exp_c} (got {row['so_nhan']})")
    check_assert(row['so_luong'] == exp_t, f"CPU SKU {sku} | {name} Threads = {exp_t} (got {row['so_luong']})")
    check_assert(row['xung_nhip_co_ban_mhz'] == exp_base, f"CPU SKU {sku} | {name} Base Clock = {exp_base}MHz (got {row['xung_nhip_co_ban_mhz']})")
    check_assert(row['xung_nhip_boost_mhz'] == exp_boost, f"CPU SKU {sku} | {name} Boost Clock = {exp_boost}MHz (got {row['xung_nhip_boost_mhz']})")
    check_assert(row['tdp_w'] == exp_tdp, f"CPU SKU {sku} | {name} TDP = {exp_tdp}W (got {row['tdp_w']})")
    check_assert(row['do_hoa_tich_hop'] == exp_igpu, f"CPU SKU {sku} | {name} iGPU = {exp_igpu} (got {row['do_hoa_tich_hop']})")

print(f"\n=======================================================")
print(f"VERIFICATION SUMMARY: {passed_tests} PASSED, {failed_tests} FAILED")
print(f"=======================================================")

if failed_tests > 0:
    sys.exit(1)
