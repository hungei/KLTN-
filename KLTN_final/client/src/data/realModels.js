/**
 * realModels.js — Registry of REAL photogrammetry & CAD GLB models from mohinhAI (/public/models/real)
 *
 * Coordinate convention inside the case (same as pc3dConfig.js):
 *   +X = front of case, -X = rear (I/O side)
 *   +Y = up
 *   +Z = towards the tempered-glass side panel (viewer), motherboard face looks at +Z
 *   1 world unit ≈ 203 mm (an ATX board 305 mm tall = 1.48 units)
 */
import { MB_DIMS } from './pc3dConfig.js'
import products3dCatalog from './products3dCatalog.json'

export { products3dCatalog }

const BASE = '/models/real/'
const BC_BASE = '/models/real/buildcores/'

/* ──────────────────────────  MOTHERBOARDS  ────────────────────────── */
const MOTHERBOARDS = {
  x570_prime: {
    id: 'x570_prime',
    label: 'Mainboard ATX (ASUS Prime X570-Pro PBR)',
    url: BASE + 'x570_prime_motherboard_hq_pbr.glb',
    orient: [],
    fitAxis: 'y',
    fitSize: 1.48,
    anchor: 'backCenter',
    native: { size: [2.601, 3.2314, 0.4992] },
    slots: {
      cpu: [0.574, 0.311],
      ram: [[0.788, 0.285], [0.824, 0.285], [0.860, 0.285], [0.895, 0.285]],
      pcie: [0.413, 0.597],
      m2: [0.50, 0.525],
    },
  },
  msi_b550: {
    id: 'msi_b550',
    label: 'Mainboard MSI MPG B550 GAMING PLUS',
    url: BASE + 'msi_b550_gaming_plus.glb',
    orient: [['x', 57.27], ['y', 15.87], ['z', 26.3]],
    fitAxis: 'y',
    fitSize: 1.48,
    anchor: 'backCenter',
    native: { size: [2.9226, 3.6382, 0.45] },
    slots: {
      cpu: [0.526, 0.305],
      ram: [[0.755, 0.306], [0.792, 0.306], [0.830, 0.306], [0.867, 0.306]],
      pcie: [0.40, 0.625],
      m2: [0.50, 0.535],
    },
  },
  msi_b450: {
    id: 'msi_b450',
    label: 'Mainboard MSI B450 TOMAHAWK MAX',
    url: BASE + 'msi_b450_tomahawk_max.glb',
    orient: [['x', 19.56], ['y', -15.04], ['z', -0.21]],
    fitAxis: 'y',
    fitSize: 1.48,
    anchor: 'backCenter',
    native: { size: [0.2441, 0.305, 0.0337] },
    slots: {
      cpu: [0.54, 0.305],
      ram: [[0.785, 0.285], [0.822, 0.285], [0.858, 0.285], [0.895, 0.285]],
      pcie: [0.40, 0.625],
      m2: [0.50, 0.535],
    },
  },
  buildcores_atx: {
    id: 'buildcores_atx',
    label: 'Mainboard ATX BuildCores Official CAD PBR',
    url: BC_BASE + 'atx_ghost_mobo.glb',
    orient: [['y', 90]],
    fitAxis: 'y',
    fitSize: 1.48,
    anchor: 'backCenter',
    native: { size: [0.2424, 0.3048, 0.048] },
    slots: {
      cpu: [0.557, 0.296],
      ram: [[0.783, 0.289], [0.818, 0.289], [0.854, 0.289], [0.889, 0.289]],
      pcie: [0.376, 0.605],
      m2: [0.50, 0.52],
    },
  },
  pro_components: {
    id: 'mb_pro_components',
    label: 'Mainboard Gaming Pro Ultra Components PBR',
    url: BASE + 'motherboard__components.glb',
    orient: [],
    fitAxis: 'y',
    fitSize: 1.48,
    anchor: 'backCenter',
    native: { size: [7.719, 9.376, 1.193] },
    slots: {
      cpu: [0.548, 0.297],
      ram: [[0.764, 0.291], [0.802, 0.291], [0.840, 0.291], [0.877, 0.291]],
      pcie: [0.40, 0.625],
      m2: [0.486, 0.538],
    },
  },
}

/* ──────────────────────────────  CPUS  ────────────────────────────── */
const CPUS = {
  amd7800: {
    id: 'amd_7800x3d', label: 'AMD Ryzen 7 7800X3D (AM5)',
    url: BASE + 'amd_ryzen_7_7800x3d.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.215, anchor: 'backCenter',
  },
  amd5700: {
    id: 'amd_5700x3d', label: 'AMD Ryzen 7 5700X3D (AM4)',
    url: BASE + 'amd_ryzen_7_5700x3d.glb', orient: [['x', 29.29], ['y', -27.11], ['z', 13.44]],
    fitAxis: 'x', fitSize: 0.215, anchor: 'backCenter',
  },
  amd9600: {
    id: 'amd_9600x', label: 'AMD Ryzen 5 9600X (AM5)',
    url: BASE + 'amd_9600x_cpu_-_low_poly.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.215, anchor: 'backCenter',
  },
  intel: {
    id: 'intel_12900k', label: 'Intel Core i9-12900K (LGA1700)',
    url: BASE + 'intel_core_i9_12900k.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.225, anchor: 'backCenter',
  },
  intelI5: {
    id: 'intel_core_i5', label: 'Intel Core i5 Processor PBR',
    url: BASE + 'intel_processor_core_i5-661.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.22, anchor: 'backCenter',
  },
  intelI7: {
    id: 'intel_core_i7', label: 'Intel Core i7 LGA2011 Extreme Edition',
    url: BASE + 'old_intel_core_i7-4820k_lga2011.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.225, anchor: 'backCenter',
  },
  intelXeon: {
    id: 'intel_xeon', label: 'Intel Xeon Scalable Processor',
    url: BASE + 'old_intel_xeon_silver_4114_lga3647.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.23, anchor: 'backCenter',
  },
  intelXeon4870: {
    id: 'intel_xeon_4870', label: 'Intel Xeon E7-4870 LGA1567 Server Processor',
    url: BASE + 'old_intel_xeon_e7-4870_lga1567.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.23, anchor: 'backCenter',
  },
  intelI7_860: {
    id: 'intel_i7_860', label: 'Intel Core i7-860 LGA1156 Processor',
    url: BASE + 'old_intel_core_i7-860_lga1156.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.22, anchor: 'backCenter',
  },
  intelPentium4: {
    id: 'intel_pentium_4', label: 'Intel Pentium 4 PGA478 Extreme Edition',
    url: BASE + 'old_intel_pentium_4_pga478.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.215, anchor: 'backCenter',
  },
  genericCpu: {
    id: 'generic_cpu', label: 'CPU Multi-Core Processor Standard',
    url: BASE + 'cpu.glb', orient: [],
    fitAxis: 'x', fitSize: 0.215, anchor: 'backCenter',
  },
  am4: {
    id: 'am4_cpu', label: 'AMD Ryzen AM4 Processor (PGA Socket)',
    url: BASE + 'am4_cpu__free.glb', orient: [],
    fitAxis: 'x', fitSize: 0.215, anchor: 'backCenter',
  },
}

/* ───────────────────────────  CPU COOLERS  ────────────────────────── */
const COOLERS = {
  hyper212: {
    id: 'hyper_212', label: 'Tản nhiệt khí Cooler Master Hyper 212 Spectrum ARGB',
    url: BASE + 'hyper_212_spectrum.glb', orient: [['x', 90]],
    fitAxis: 'z', fitSize: 0.54, anchor: 'baseSlab', offset: [0.042, 0, -0.045],
  },
  cmTower: {
    id: 'cooler_master_tower', label: 'Tản nhiệt tháp Cooler Master MasterAir 6 ống đồng',
    url: BASE + 'cooler_master_cpu_cooler.glb', orient: [['x', 90], ['z', -90]],
    fitAxis: 'z', fitSize: 0.54, anchor: 'baseSlab', offset: [0.045, 0, -0.035],
  },
  coolerRgb: {
    id: 'cooler_rgb_tower', label: 'Tản nhiệt tháp ARGB Dual Fan Tower Edition',
    url: BASE + 'cooler_rbg.glb', orient: [],
    fitAxis: 'x', fitSize: 0.48, anchor: 'baseSlab', offset: [0, 0, 0.005],
  },
  pcCooler2: {
    id: 'pc_cooler_twin', label: 'Tản nhiệt tháp đôi Twin-Tower 6 Heatpipe',
    url: BASE + 'pc_cooler_2.glb', orient: [],
    fitAxis: 'y', fitSize: 0.48, anchor: 'baseSlab', offset: [0, 0, 0.005],
  },
  liquidCooler: {
    id: 'liquid_cooler_compact', label: 'Tản nhiệt nước AIO 120 Compact Liquid Cooler',
    url: BASE + 'liquid-cooler.glb', orient: [['y', 90]],
    fitAxis: 'y', fitSize: 0.50, anchor: 'baseSlab', offset: [0, 0, 0.005],
  },
  pcCoolerMini: {
    id: 'pc_cooler_mini', label: 'Tản nhiệt khí PC Cooler Standard 4 Heatpipe',
    url: BASE + 'pc_cooler.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.46, anchor: 'baseSlab', offset: [0, 0, 0.005],
  },
  corsairH150i: {
    id: 'corsair_h150i', label: 'Tản nhiệt nước AIO Corsair iCUE H150i Elite 360mm',
    url: BASE + 'corsair_h150i_elitie_cpu_liquid_cooler.glb', orient: [['x', 90]],
    fitAxis: 'x', fitSize: 1.42, anchor: 'center',
  },
}

/* ──────────────────────────────  RAMS  ────────────────────────────── */
const RAMS = {
  dominator: {
    id: 'corsair_dominator', label: 'Corsair Dominator Platinum RGB DDR5',
    url: BASE + 'corsair_dominator_rgb_ram.glb', orient: [['x', 90]],
    fitAxis: 'y', fitSize: 0.56, anchor: 'backCenter',
  },
  gradient: {
    id: 'gradient_rgb', label: 'G.Skill TridentZ RGB DDR5',
    url: BASE + 'ram_g-radient_totally_not_tridentz.glb', orient: [['x', -90]],
    fitAxis: 'y', fitSize: 0.56, anchor: 'backCenter',
  },
  xpg: {
    id: 'xpg_d41', label: 'ADATA XPG SPECTRIX D41 RGB',
    url: BASE + 'xpg_d41_dual_kit_ram.glb', orient: [['x', 77.34], ['y', 45.58], ['z', -119.78]],
    fitAxis: 'y', fitSize: 0.56, anchor: 'backCenter',
    isDualKit: false,
  },
  crucial: {
    id: 'crucial_ddr4', label: 'Crucial DDR4 16GB (PCB trần)',
    url: BASE + 'ram_crucial_ddr4_16gb.glb', orient: [['z', 90]],
    fitAxis: 'y', fitSize: 0.56, anchor: 'backCenter',
  },
  buildcores_ddr5: {
    id: 'buildcores_ddr5', label: 'RAM DDR5 BuildCores Heatspreader Edition',
    url: BC_BASE + 'ghost_ddr5.glb', orient: [['y', 90]],
    fitAxis: 'y', fitSize: 0.56, anchor: 'backCenter',
  },
}

/* ──────────────────────────────  GPUS  ────────────────────────────── */
const GPUS = {
  asus4090: {
    id: 'asus_rog_4090', label: 'ASUS ROG Strix GeForce RTX 4090 24GB OC',
    url: BASE + 'asus_rog_geforce_rtx_4090_v2.0.glb',
    orient: [], orientV: [['x', 90]],
    fitAxis: 'x', fitSize: 1.56, anchor: 'backCenter', offset: [0, 0, -0.105],
  },
  buildcores_2slot: {
    id: 'buildcores_2slot', label: 'MSI GeForce RTX VENTUS OC (PBR Solid)',
    url: BASE + 'msi_geforce_rtx_5070_ventus_3x_oc.glb',
    orient: [['y', -90], ['x', 90]], orientV: [['y', -90]],
    fitAxis: 'x', fitSize: 1.42, anchor: 'backCenter',
  },
  rx480: {
    id: 'sapphire_nitro', label: 'Sapphire Nitro+ Radeon RX 480 8GB',
    url: BASE + 'rx_480_gpu.glb',
    orient: [['z', 180], ['y', -90]],
    orientV: [['z', 180], ['y', -90], ['x', 90]],
    fitAxis: 'x', fitSize: 1.45, anchor: 'backCenter',
  },
  radeon_vii: {
    id: 'radeon_vii', label: 'AMD Radeon VII / RX 7900 Triple-Fan Gaming OC',
    url: BASE + 'radeon_xvii_-_non_existing_fanmade_gpu_model.glb',
    orient: [['x', 90]], orientV: [],
    fitAxis: 'x', fitSize: 1.52, anchor: 'backCenter',
  },
  rtx5070: {
    id: 'asus_rog_rtx5070', label: 'ASUS ROG Strix GeForce RTX 5070 12GB OC GDDR7',
    url: BASE + 'asus_rog_rtx_5070_oc__pbr.glb',
    orient: [['y', -90], ['x', 90]], orientV: [['y', -90]],
    fitAxis: 'x', fitSize: 1.52, anchor: 'backCenter',
  },
  msi5070: {
    id: 'msi_rtx5070_ventus', label: 'MSI GeForce RTX 5070 VENTUS 3X OC 12GB GDDR7',
    url: BASE + 'msi_geforce_rtx_5070_ventus_3x_oc.glb',
    orient: [['y', -90], ['x', 90]], orientV: [['y', -90]],
    fitAxis: 'x', fitSize: 1.52, anchor: 'backCenter',
  },
  gold_gpu: {
    id: 'gold_gpu_flagship', label: 'NVIDIA GeForce Gold Edition Extreme GPU',
    url: BASE + 'gold_graphics_card.glb',
    orient: [['x', 90]], orientV: [],
    fitAxis: 'x', fitSize: 1.54, anchor: 'backCenter',
  },
}

/* ──────────────────────────────  PSU  ────────────────────────────── */
const PSUS = {
  hx1000: {
    id: 'corsair_hx1000', label: 'Corsair HX1000 Platinum 1000W Modular',
    url: BASE + 'm1000_inspired_by_corsair_hx1000_free.glb',
    orient: [['y', -90]],
    fitAxis: 'y', fitSize: 0.42, anchor: 'center',
  },
  buildcores_psu: {
    id: 'buildcores_psu', label: 'Nguồn ATX BuildCores Official 850W/1000W Modular',
    url: BC_BASE + 'atx_ghost_psu.glb',
    orient: [['y', -90]],
    fitAxis: 'y', fitSize: 0.42, anchor: 'center',
  },
}

/* ───────────────────────────  STORAGE (HDD / SSD)  ───────────────── */
const HDDS = {
  wd_green: {
    id: 'wd_green_hdd', label: 'Ổ cứng HDD Western Digital Green 1TB (Khoang đáy 3.5")',
    url: BASE + 'wd_green_1tb_hard_disk_hdd.glb', orient: [['y', 90]],
    fitAxis: 'x', fitSize: 0.45, anchor: 'center',
  },
}

const SSDS = {
  samsung_evo: {
    id: 'samsung_evo_860',
    label: 'Ổ cứng SSD Samsung 860 EVO & M.2 SuperSpeed',
    url: BASE + 'storage_ssd_hdd_m.2.glb',
    orient: [],
    fitAxis: 'x',
    fitSize: 0.42,
    anchor: 'bottomCenter',
  },
  samsung_kit: {
    id: 'samsung_ssd_kit',
    label: 'SSD Samsung 990 PRO M.2 NVMe PCIe 4.0 Heatsink',
    url: BASE + 'ssd_kit_-_samsung.glb',
    orient: [['x', 90], ['z', 90]],
    fitAxis: 'x',
    fitSize: 0.36,
    anchor: 'backCenter',
  },
}

/* ──────────────────────────────  CASES  ──────────────────────────── */
const CASES = {
  nzxt: {
    id: 'nzxt_h5', label: 'Vỏ Case Gaming NZXT Flow Mid-Tower',
    url: BASE + 'nzxt_type_pc_case_fully_functional_and__free.glb',
    orient: [['y', 180]],
    fitAxis: 'y', fitSize: 2.45, anchor: 'center',
  },
  lian_li: {
    id: 'lian_li_o11', label: 'Vỏ Case Bể Cá Lian Li O11 Dynamic EVO (Dual Chamber)',
    url: BASE + 'lain_li_pc_case.glb',
    orient: [],
    fitAxis: 'y', fitSize: 2.45, anchor: 'center',
  },
  fractal: {
    id: 'fractal_meshify', label: 'Vỏ Case Gaming Fractal Design Meshify C Dark',
    url: BASE + 'fractal_design._meshify_c__-__pc_case.glb',
    orient: [],
    fitAxis: 'y', fitSize: 2.45, anchor: 'center',
  },
  dream_setup: {
    id: 'dream_setup_pc', label: 'Siêu Case Gaming Dream Setup Custom Watercooling',
    url: BASE + 'dream_computer_setup.glb',
    orient: [],
    fitAxis: 'y', fitSize: 2.45, anchor: 'center',
  },
  custom_gaming: {
    id: 'custom_gaming_showcase', label: 'Vỏ Case Gaming Custom FBX High-End Showcase',
    url: BASE + 'custom_gaming_pc_fbx_file.glb',
    orient: [],
    fitAxis: 'x', fitSize: 2.35, anchor: 'center',
  },
  gaming_desktop: {
    id: 'gaming_desktop_master', label: 'Thùng máy Gaming Desktop PC Master Edition',
    url: BASE + 'gaming_desktop_pc.glb',
    orient: [['y', 90]],
    fitAxis: 'y', fitSize: 2.45, anchor: 'center',
  },
}

/* ───────────────────────────  REAL CASE FANS  ────────────────────── */
export const REAL_FANS = {
  fanDc12: {
    id: 'fan_dc_12cm', label: 'Quạt Tản Nhiệt DC 12x12cm Chuẩn Công Nghiệp',
    url: BASE + 'dc_fan_12x12cm_-_quat_tan_nhiet_12x12cm.glb',
    orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.44, anchor: 'center',
  },
  fanPbr: {
    id: 'fan_cooler_pc', label: 'Quạt Tản Nhiệt Case 120mm PWM PBR',
    url: BASE + 'computer_cooler_pc_fan.glb',
    orient: [['x', 90]],
    fitAxis: 'x', fitSize: 0.44, anchor: 'center',
  },
}

/* ────────────────────────  BUILDCORES STANDARDS  ────────────────── */
export const BUILDCORES_MODELS = {
  rad360: {
    id: 'buildcores_rad360',
    label: 'Radiator 360mm BuildCores Official Fin Array',
    url: BC_BASE + 'ghost_radiator_360.glb',
    orient: [['x', 90]],
    fitAxis: 'x',
    fitSize: 1.45,
    anchor: 'center',
  },
  rad240: {
    id: 'buildcores_rad240',
    label: 'Radiator 240mm BuildCores Official Fin Array',
    url: BC_BASE + 'ghost_radiator_240.glb',
    orient: [['x', 90]],
    fitAxis: 'x',
    fitSize: 1.05,
    anchor: 'center',
  },
  cpuBlock: {
    id: 'buildcores_cpu_block',
    label: 'Đầu tản nhiệt nước CPU AIO BuildCores Water Block',
    url: BC_BASE + 'ghost_cpu_block.glb',
    orient: [['y', 90]],
    fitAxis: 'x',
    fitSize: 0.32,
    anchor: 'baseSlab',
  },
  fan120: {
    id: 'buildcores_fan120',
    label: 'Quạt 120mm BuildCores Official',
    url: BC_BASE + 'ghost_120_fan.glb',
    orient: [],
    fitAxis: 'x',
    fitSize: 0.42,
    anchor: 'center',
  },
}

const lower = (s) => String(s || '').toLowerCase()
const haystack = (p) =>
  lower([p?.name, p?.brand, p?.model, p?.sku, p?.specs?.coolerType, p?.specs?.type, p?.specs?.radiatorMm].join(' '))

export const REAL_PART_LABELS = {
  motherboard: 'Mainboard', cpu: 'CPU', cpu_cooler: 'Tản nhiệt', ram: 'RAM',
  gpu: 'Card VGA', psu: 'Nguồn PSU', storage: 'Ổ cứng', case: 'Vỏ Case',
}

/** Resolve a custom model attached to the product (admin can upload a .glb) */
function customSpec(type, product) {
  const url = product?.model3dUrl || product?.specs?.model3dUrl
  if (!url) return null
  const fitMap = {
    cpu: ['x', 0.215], cpu_cooler: ['z', 0.62], ram: ['y', 0.64],
    gpu: ['x', 1.56], psu: ['y', 0.42], storage: ['x', 0.42], motherboard: ['y', 1.48],
    case: ['y', 2.45],
  }
  const [fitAxis, fitSize] = fitMap[type] || ['y', 1]
  return { id: 'custom', label: product?.name, url, orient: [], fitAxis, fitSize, anchor: 'center' }
}

export function pickRealSpec(type, product, opts = {}) {
  if (!product) return null
  const custom = customSpec(type, product)
  if (custom) return custom

  const h = haystack(product)

  // 1. Nếu là sản phẩm được AI đề xuất (aiRecommended), ưu tiên nhận diện mô hình 3D thực tế theo tên/thông số của linh kiện
  if (!product?.aiRecommended) {
    const mapped3d =
      product?.model3d ||
      products3dCatalog?.productIdTo3dModelMap?.[String(product?.id)] ||
      products3dCatalog?.skuTo3dModelMap?.[String(product?.sku)]
    const mk = mapped3d?.modelKey

    if (mk) {
      if (type === 'case' && CASES[mk]) return CASES[mk]
      if (type === 'motherboard' && MOTHERBOARDS[mk]) {
        const mb = MOTHERBOARDS[mk]
        return { ...mb, label: product?.name || mb.label }
      }
      if (type === 'cpu' && CPUS[mk]) return CPUS[mk]
      if (type === 'cpu_cooler') {
        if (mk === 'corsairH150i') return null // Để CoolerModel.jsx dựng cụm Bơm + Két 360mm tách rời từ corsair_h150i_elitie_cpu_liquid_cooler.glb
        if (COOLERS[mk]) return COOLERS[mk]
      }
      if (type === 'ram' && RAMS[mk]) return RAMS[mk]
      if (type === 'gpu' && GPUS[mk]) return GPUS[mk]
      if (type === 'psu' && PSUS[mk]) return PSUS[mk]
      if (type === 'storage') {
        if (SSDS[mk]) return SSDS[mk]
        if (HDDS[mk]) return HDDS[mk]
      }
    }
  }

  switch (type) {
    case 'case': {
      if (/dream|watercooling|tản nước custom|setup/i.test(h)) return CASES.dream_setup
      if (/custom|fbx|showcase/i.test(h)) return CASES.custom_gaming
      if (/desktop|master|gaming desktop/i.test(h)) return CASES.gaming_desktop
      if (/lian\s*li|o11|dual\s*chamber|bể cá|be ca|aquarium|kinh cong|kính cong/i.test(h)) return CASES.lian_li
      if (/fractal|meshify/i.test(h)) return CASES.fractal
      return CASES.nzxt
    }

    case 'motherboard': {
      if (/b550|gaming plus/.test(h)) {
        const mb = MOTHERBOARDS.msi_b550
        return { ...mb, label: product?.name || mb.label }
      }
      if (/b450|tomahawk/.test(h)) {
        const mb = MOTHERBOARDS.msi_b450
        return { ...mb, label: product?.name || mb.label }
      }
      if (/maximus|pro ultra|components/.test(h)) {
        const mb = MOTHERBOARDS.pro_components
        return { ...mb, label: product?.name || mb.label }
      }
      if (/buildcores|cad|ghost/.test(h)) {
        const mb = MOTHERBOARDS.buildcores_atx
        return { ...mb, label: product?.name || mb.label }
      }
      const base = MOTHERBOARDS.x570_prime
      const ff = product?.specs?.formFactor || 'ATX'
      const dims = MB_DIMS[ff] || MB_DIMS.default
      return { ...base, label: product?.name || base.label, fitSize: dims.h }
    }

    case 'cpu':
      if (/4870|e7-/.test(h)) return CPUS.intelXeon4870
      if (/xeon|silver|gold|4114/.test(h)) return CPUS.intelXeon
      if (/4820k|lga2011/.test(h)) return CPUS.intelI7
      if (/860|lga1156/.test(h)) return CPUS.intelI7_860
      if (/pentium|pga478|p4/.test(h)) return CPUS.intelPentium4
      if (/i5|core i5|661/.test(h)) return CPUS.intelI5
      if (/intel|core|i[3579]-|ultra|12900|13900|14900|12400|13400|14400/.test(h)) return CPUS.intel
      if (/5700|5800/.test(h)) return CPUS.amd5700
      if (/5600|5500|3600|am4/.test(h)) return CPUS.am4
      if (/9600|9700|9900|9950|ryzen 5 9/.test(h)) return CPUS.amd9600
      if (/amd|ryzen/.test(h)) return CPUS.amd7800
      return CPUS.genericCpu

    case 'cpu_cooler': {
      const isAio = /aio|liquid|nước|nuoc|ryuo|kraken|ryujin|panorama|360|280|240|h150|h100|elite/.test(h)
      // When AIO, CoolerModel.jsx renders the real corsair_h150i_elitie_cpu_liquid_cooler.glb split assembly (pump on CPU + 360mm radiator & 3 Corsair fans under roof)
      if (isAio) return null
      if (/hyper|212|spectrum|gammaxx|ag400|ak400|cr1000|cr-1000|cr 1000|t400i/i.test(h)) return COOLERS.hyper212
      if (/rbg|rgb|dual/i.test(h)) return COOLERS.coolerRgb
      if (/twin|nh-d15|assassin|peerless|ak620|ag620|cooler.*2/i.test(h)) return COOLERS.pcCooler2
      if (/compact|mini|120|liquid-cooler/i.test(h)) return COOLERS.liquidCooler
      if (/pc.*cooler$|cooler.*mini/i.test(h)) return COOLERS.pcCoolerMini
      return COOLERS.cmTower
    }

    case 'ram': {
      if (/crucial/.test(h)) return RAMS.crucial
      if (/xpg|d41/.test(h)) return RAMS.xpg
      if (/dominator|corsair|white|trắng|trang/.test(h)) return RAMS.dominator
      if (/buildcores|ghost|ddr5/.test(h)) return RAMS.buildcores_ddr5
      return RAMS.gradient
    }

    case 'gpu': {
      if (/5070|5080|5090/i.test(h)) {
        if (/msi|ventus/i.test(h)) return GPUS.msi5070
        return GPUS.rtx5070
      }
      if (/gold|mạ vàng|hoàng kim/i.test(h)) {
        return GPUS.gold_gpu
      }
      if (/4060|7600|dual|2x|twin|ventus 2x|compact|1650|1660|3050|3060/i.test(h)) {
        if (/7600|radeon|\brx\b|amd/i.test(h)) return GPUS.rx480
        if (/asus|rog|tuf/i.test(h)) return GPUS.rtx5070
        return GPUS.msi5070
      }
      if (/7800|7900|6800|6900|radeon\s*vii|nitro\+|xtx/i.test(h)) {
        return GPUS.radeon_vii
      }
      if (/radeon|\brx\b|sapphire|xfx|powercolor|amd|6700|6600|580|570/.test(h)) {
        return GPUS.rx480
      }
      return GPUS.asus4090
    }

    case 'psu':
      if (/buildcores|850w|750w/i.test(h)) return PSUS.buildcores_psu
      return PSUS.hx1000

    case 'storage': {
      if (/samsung|990|980|evo|pro|heatsink/i.test(h)) {
        return SSDS.samsung_kit
      }
      if (/sata|860|2\.5|ssd\s*kit/i.test(h)) {
        return SSDS.samsung_evo
      }
      if (/hdd|barracuda|ironwolf|wd blue|wd green|skyhawk|toshiba|7200|5400|3\.5/.test(h)) {
        return HDDS.wd_green
      }
      return SSDS.samsung_kit
    }

    default:
      return null
  }
}

/** Orientation list → quaternion-ready axis/angle list (degrees → radians) */
export function orientList(spec, vertical = false) {
  if (vertical && spec?.orientV !== undefined) return spec.orientV || spec.orient
  return spec?.orient || []
}

/** Local coordinates of the motherboard slots, based on the real board model */
export function getRealBoardSlots(mbProduct) {
  const spec = pickRealSpec('motherboard', mbProduct) || MOTHERBOARDS.x570_prime
  const [nx, ny] = spec.native.size
  const H = spec.fitSize || 1.48
  const W = (nx / ny) * H
  const toLocal = ([fx, fy]) => [(fx - 0.5) * W, (0.5 - fy) * H]
  const [cx, cy] = toLocal(spec.slots.cpu)
  const ram = spec.slots.ram.map(toLocal)
  const [px, py] = toLocal(spec.slots.pcie)
  const [mx, my] = toLocal(spec.slots.m2)
  return { W, H, cpu: [cx, cy], ram, pcie: [px, py], m2: [mx, my] }
}
