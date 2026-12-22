import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Cpu, HardDriveDownload, MemoryStick, Power, Router,
  ShieldAlert, Sparkles, Layers3, CircleCheckBig,
  Check, X, AlertTriangle, RotateCcw, ShoppingCart,
  Box, Fan, Zap, Eye, Search, RefreshCw, Plus,
  Activity, HelpCircle, Share2, Copy, Settings, Monitor,
  Headphones, Keyboard, Mouse, Gauge
} from 'lucide-react'
import { getProducts, checkCompatibility } from '../services/product.service.js'
import { getBuilderSpecs, checkBuilderCompatibility } from '../services/builder.service.js'
import { useCart } from '../context/CartContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import PC3DViewer from '../components/PC3DBuilder/PC3DViewer.jsx'
import { streamPreloadModelsSequentially } from '../utils/modelStreamLoader.js'
import { products3dCatalog } from '../data/realModels.js'
import PerformanceTelemetry from '../components/PC3DBuilder/PerformanceTelemetry.jsx'
import './PCBuilder.css'
import { fadeSlideUp, slideFromRight } from '../utils/motion.js'
import accessoriesImg from '../assets/images/accessories_hero.png'
import pcImg from '../assets/images/pc_hero.png'
import aiBuildLogo from '../assets/images/ai_build_logo.jpg'
import ramWebp from '../assets/images/home-hardware/ram.webp'
import cpuWebp from '../assets/images/home-hardware/cpu.webp'
import gpuWebp from '../assets/images/home-hardware/gpu.webp'
import mbWebp from '../assets/images/home-hardware/motherboard.webp'
import coolerWebp from '../assets/images/home-hardware/cooler.webp'
import psuWebp from '../assets/images/home-hardware/psu.webp'
import storageWebp from '../assets/images/home-hardware/storage.webp'
import caseWebp from '../assets/images/home-hardware/case.webp'

const COMPONENT_DEFAULT_IMAGES = {
  cpu: cpuWebp,
  motherboard: mbWebp,
  ram: ramWebp,
  gpu: gpuWebp,
  storage: storageWebp,
  case: caseWebp,
  psu: psuWebp,
  cpu_cooler: coolerWebp,
  cooler: coolerWebp,
}

function getDefaultPartImage(compType) {
  return COMPONENT_DEFAULT_IMAGES[compType] || accessoriesImg
}

const STEP_CONFIG = [
  { key: 'case',        label: 'Case (Vỏ thùng máy)',   componentType: 'case',        icon: ShieldAlert },
  { key: 'cpu',         label: 'CPU (Bộ vi xử lý)',     componentType: 'cpu',         icon: Cpu },
  { key: 'motherboard', label: 'Motherboard (Bo mạch)', componentType: 'motherboard', icon: Layers3 },
  { key: 'gpu',         label: 'GPU (Card đồ họa)',     componentType: 'gpu',         icon: Router },
  { key: 'ram',         label: 'RAM (Bộ nhớ trong)',    componentType: 'ram',         icon: MemoryStick },
  { key: 'cpu_cooler',  label: 'CPU Cooler (Tản nhiệt)',componentType: 'cpu_cooler',  icon: Fan },
  { key: 'storage',     label: 'Storage (Ổ cứng SSD)',  componentType: 'storage',     icon: HardDriveDownload },
  { key: 'psu',         label: 'Power Supply (Nguồn)',  componentType: 'psu',         icon: Power },
]

/* Additional Peripherals & Accessories shortcuts at bottom of BuildCores Parts List (Image 7 Bottom-Right) */
const PERIPHERAL_SHORTCUTS = [
  { label: 'Màn hình',       href: '/products?category=monitor',   icon: Monitor },
  { label: 'Bàn phím cơ',    href: '/products?category=accessory', icon: Keyboard },
  { label: 'Chuột Gaming',   href: '/products?category=accessory', icon: Mouse },
  { label: 'Tai nghe',       href: '/products?category=accessory', icon: Headphones },
]

const ADDITIONAL_TAGS = [
  '+ Keo tản nhiệt Pro',
  '+ Hệ điều hành Windows 11 Bản quyền',
  '+ Dây cáp nối dài Sleeved ARGB',
  '+ Giá đỡ chống xệ VGA',
]

function parsePriceNumber(val) {
  if (typeof val === 'number') return Number.isFinite(val) ? val : 0
  if (!val) return 0
  const clean = String(val).replace(/[^\d]/g, '')
  return clean ? parseInt(clean, 10) || 0 : 0
}

function formatPrice(v) {
  const num = parsePriceNumber(v)
  return num.toLocaleString('vi-VN', { maximumFractionDigits: 0 }) + ' ₫'
}

function getProductHighlight(product) {
  const s = product.specs || {}
  const ta = product.technicalAttributes || {}

  if (s.socket || ta.socket) return `Socket ${s.socket || ta.socket}`
  if (s.vramGb || s.dung_luong_vram_gb) return `VRAM ${s.vramGb || s.dung_luong_vram_gb}GB ${s.vramType || s.loai_vram || 'GDDR6'}`
  if (s.ramType || s.memory_type) return `${s.ramType || s.memory_type} ${s.capacityGb || s.dung_luong_gb ? (s.capacityGb || s.dung_luong_gb) + 'GB' : ''} ${s.busMhz || s.bus_ram_mhz ? (s.busMhz || s.bus_ram_mhz) + 'MHz' : ''}`
  if (s.radiatorMm) return `Radiator ${s.radiatorMm}mm (${s.coolerType || 'AIO Liquid'})`
  if (s.wattage || s.cong_suat_w) return `Công suất thực ${s.wattage || s.cong_suat_w}W ${s.efficiency || s.efficiency_rating ? '(' + (s.efficiency || s.efficiency_rating) + ')' : ''}`
  if (s.caseType || s.loai_case) return `${s.caseType || s.loai_case} • Kính cường lực`
  if (s.capacityGb || s.dung_luong_gb) return `${(s.capacityGb || s.dung_luong_gb) >= 1000 ? (s.capacityGb || s.dung_luong_gb) / 1000 + 'TB' : (s.capacityGb || s.dung_luong_gb) + 'GB'} ${s.interface || s.chuan_giao_tiep || 'PCIe NVMe'}`
  if (ta.speed) return `${ta.speed}`
  return 'Tương thích chuẩn ATX / PCIe'
}

/* Calculate an estimated 3DMark Time Spy Benchmark score & per-game FPS like BuildCores (Image 7) */
function calculateEstimatedBenchmark(cpu, gpu) {
  if (!gpu && !cpu) return { score: 0, games: [] }
  let score = 4500
  const gpuName = (gpu?.name || '').toUpperCase()
  if (gpuName.includes('4090')) score += 29500
  else if (gpuName.includes('4080') || gpuName.includes('7900')) score += 22400
  else if (gpuName.includes('4070') || gpuName.includes('7800')) score += 16200
  else if (gpuName.includes('4060') || gpuName.includes('7600')) score += 10400
  else score += 6200

  const cpuName = (cpu?.name || '').toUpperCase()
  if (cpuName.includes('9') || cpuName.includes('I9') || cpuName.includes('7800X3D')) score += 5900
  else if (cpuName.includes('7') || cpuName.includes('I7')) score += 4600
  else if (cpuName.includes('5') || cpuName.includes('I5')) score += 3200

  const mult = Math.max(0.5, score / 35000)
  const games = [
    { title: 'Cyberpunk 2077 (4K Ray Tracing DLSS)', fps1080: Math.round(165 * mult), fps1440: Math.round(132 * mult), fps4k: Math.round(96 * mult) },
    { title: 'Black Myth: Wukong (Cinematic)',       fps1080: Math.round(150 * mult), fps1440: Math.round(118 * mult), fps4k: Math.round(88 * mult) },
    { title: 'Counter-Strike 2 (Competitive)',       fps1080: Math.round(480 * mult), fps1440: Math.round(390 * mult), fps4k: Math.round(265 * mult) },
    { title: 'Valorant (Max Settings)',              fps1080: Math.round(560 * mult), fps1440: Math.round(450 * mult), fps4k: Math.round(320 * mult) },
  ]
  return { score, games }
}

export default function PCBuilder() {
  const location = useLocation()
  const [groupedProducts, setGroupedProducts] = useState({})
  const [loadingProducts, setLoadingProducts] = useState(true)
  const [selected, setSelected]               = useState({})
  const [report, setReport]                   = useState(null)
  const [activeDrawerStep, setActiveDrawerStep] = useState(null)
  const [searchQuery, setSearchQuery]         = useState('')
  const [viewSelected, setViewSelected]       = useState(null)
  const [viewInspected, setViewInspected]     = useState(null)
  const [sidebarTab, setSidebarTab]           = useState('parts') // 'parts' | 'telemetry'
  const [selectedColor, setSelectedColor]     = useState('white')
  const [activePreset, setActivePreset]       = useState('flagship')
  const [aiSavedBuild, setAiSavedBuild]       = useState(null)
  const [showGuideModal, setShowGuideModal]   = useState(false)
  const [showFpsModal, setShowFpsModal]       = useState(false)
  const { add } = useCart()
  const { addToast } = useToast()

  const COLOR_PALETTE = [
    { id: 'white',    name: 'Trắng Tuyết (Arctic White)', hex: '#f8fafc' },
    { id: 'black',    name: 'Đen Nhám (Matte Black)',     hex: '#0f172a' },
    { id: 'titanium', name: 'Xám Titan (Gunmetal)',       hex: '#475569' },
    { id: 'blue',     name: 'Xanh Cyber (Cyber Blue)',    hex: '#0284c7' },
    { id: 'red',      name: 'Đỏ Gaming (Crimson Red)',    hex: '#dc2626' },
  ]

  const applyPreset = (presetKey, grp = groupedProducts) => {
    setActivePreset(presetKey)
    const rec = {}

    const cpuPool = grp.cpu || []
    let pickedCpu = null
    if (presetKey === 'flagship' || presetKey === 'dream_pc') {
      pickedCpu = cpuPool.find(p => /13900|14900/i.test(p.name)) || cpuPool[0]
    } else if (presetKey === 'esport') {
      pickedCpu = cpuPool.find(p => /7700|7600|7800x3d/i.test(p.name)) || cpuPool[0]
    } else if (presetKey === 'creator') {
      pickedCpu = cpuPool.find(p => /14900|13900/i.test(p.name)) || cpuPool[0]
    }
    const cpuSocket = (pickedCpu?.specs?.socket || '').toUpperCase()

    for (const step of STEP_CONFIG) {
      const pool = grp[step.componentType] || []
      if (pool.length === 0) continue
      let picked = null

      if (step.componentType === 'cpu') {
        picked = pickedCpu
      } else if (step.componentType === 'motherboard') {
        if (presetKey === 'flagship' || presetKey === 'dream_pc') {
          picked = pool.find(p => (p.specs?.socket || '').toUpperCase() === cpuSocket && /z790.*hero|z790.*steel|z790/i.test(p.name))
                || pool.find(p => (p.specs?.socket || '').toUpperCase() === cpuSocket)
        } else if (presetKey === 'esport') {
          picked = pool.find(p => (p.specs?.socket || '').toUpperCase() === cpuSocket && /b650/i.test(p.name))
                || pool.find(p => (p.specs?.socket || '').toUpperCase() === cpuSocket)
        } else if (presetKey === 'creator') {
          picked = pool.find(p => (p.specs?.socket || '').toUpperCase() === cpuSocket && /z790|x670/i.test(p.name))
                || pool.find(p => (p.specs?.socket || '').toUpperCase() === cpuSocket)
        }
      } else if (step.componentType === 'gpu') {
        if (presetKey === 'flagship' || presetKey === 'dream_pc') picked = pool.find(p => /4090/i.test(p.name)) || pool.find(p => /4080/i.test(p.name))
        else if (presetKey === 'esport') picked = pool.find(p => /4070|7800\s*xt/i.test(p.name))
        else if (presetKey === 'creator') picked = pool.find(p => /4090|4080/i.test(p.name))
      } else if (step.componentType === 'cpu_cooler') {
        if (presetKey === 'flagship' || presetKey === 'dream_pc') picked = pool.find(p => /360|ryujin|kraken|h150/i.test(p.name))
        else if (presetKey === 'esport') picked = pool.find(p => /240|hyper|spectrum/i.test(p.name))
        else if (presetKey === 'creator') picked = pool.find(p => /360|ryujin/i.test(p.name))
      } else if (step.componentType === 'ram') {
        const pickedMb = (grp.motherboard || []).find(p => p.id === rec.motherboard)
        const mbRamType = (pickedMb?.specs?.ramType || '').toUpperCase()
        const ramMatchesMb = (p) => {
          if (!mbRamType) return true
          const rt = (p.specs?.ramType || '').toUpperCase()
          return !rt || rt === mbRamType || p.name.toUpperCase().includes(mbRamType)
        }
        const compatRams = pool.filter(ramMatchesMb)
        const searchPool = compatRams.length > 0 ? compatRams : pool
        if (presetKey === 'flagship' || presetKey === 'dream_pc') picked = searchPool.find(p => /dominator|ddr5.*32gb/i.test(p.name)) || searchPool.find(p => /32gb/i.test(p.name)) || searchPool[0]
        else if (presetKey === 'esport') picked = searchPool.find(p => /32gb|16gb/i.test(p.name)) || searchPool[0]
        else if (presetKey === 'creator') picked = searchPool.find(p => /64gb|32gb/i.test(p.name)) || searchPool[0]
      } else if (step.componentType === 'psu') {
        const getPsuWatt = (p) => {
          const w = Number(p?.specs?.wattage || p?.technicalAttributes?.wattage || 0)
          if (w > 0) return w
          const m = String(p?.name || '').match(/(\d{3,4})\s*w/i)
          return m ? Number(m[1]) : 0
        }
        const sortedByWatt = [...pool].sort((a, b) => getPsuWatt(b) - getPsuWatt(a))
        if (presetKey === 'flagship' || presetKey === 'dream_pc' || presetKey === 'creator') {
          picked = sortedByWatt.find(p => getPsuWatt(p) >= 1000)
                || sortedByWatt.find(p => getPsuWatt(p) >= 850)
                || sortedByWatt[0]
        } else if (presetKey === 'esport') {
          picked = sortedByWatt.find(p => getPsuWatt(p) >= 750 && getPsuWatt(p) <= 900)
                || sortedByWatt.find(p => getPsuWatt(p) >= 750)
                || sortedByWatt[0]
        }
      } else if (step.componentType === 'storage') {
        if (presetKey === 'flagship' || presetKey === 'dream_pc') picked = pool.find(p => /2tb|1tb|990|980/i.test(p.name))
        else if (presetKey === 'esport') picked = pool.find(p => /1tb|500gb/i.test(p.name))
        else if (presetKey === 'creator') picked = pool.find(p => /2tb|4tb/i.test(p.name))
      } else if (step.componentType === 'case') {
        if (presetKey === 'dream_pc') {
          picked = pool.find(p => /dream/i.test(p.name) || /dream/i.test(p.id)) || pool.find(p => /o11|bể cá/i.test(p.name)) || pool[0]
        } else {
          picked = pool.find(p => /gt502|nzxt|h5|h7|o11/i.test(p.name))
        }
      }

      rec[step.key] = (picked || pool[0]).id
    }
    setSelected(rec)
  }

  // Tự động nạp cấu hình từ Chatbot AI và chèn trực tiếp sản phẩm thật vào Specs
  const applyAiBuildIfAvailable = (grp = groupedProducts) => {
    try {
      const rawAi = localStorage.getItem('techshop_ai_build_3d')
      if (!rawAi) return false
      const aiData = JSON.parse(rawAi)
      const aiProducts = aiData?.products || []
      if (!Array.isArray(aiProducts) || aiProducts.length === 0) return false

      const updatedGrp = { ...grp }
      const rec = {}
      const usedIndices = new Set()

      const matchByType = (ct, pType) => {
        if (!pType || pType === 'linh kiện' || pType === 'linhkien' || pType === 'product') return false
        if (ct === 'cpu_cooler') return /cooler|tản|aio|liquid/i.test(pType)
        if (ct === 'motherboard') return /main|bo mạch|motherboard/i.test(pType)
        if (ct === 'storage') return /ssd|hdd|storage|ổ cứng/i.test(pType)
        if (ct === 'psu') return /psu|nguồn|power/i.test(pType)
        if (ct === 'gpu') return /gpu|vga|card/i.test(pType)
        if (ct === 'cpu') return /^(cpu|vi xử lý|bộ vi xử lý)$/i.test(pType.trim()) || (/\bcpu\b|vi xử lý/i.test(pType) && !/cooler|tản/i.test(pType))
        if (ct === 'case') return /\bcase\b|thùng máy|vỏ/i.test(pType)
        if (ct === 'ram') return /\bram\b|bộ nhớ/i.test(pType)
        return pType.includes(ct)
      }

      const matchByName = (ct, pName) => {
        if (ct === 'cpu_cooler') return /tản nhiệt|tản khí|tản nước|cpu cooler|aio|kraken|h150|hyper 212|se-2|ak400|ak620|ag400/i.test(pName)
        if (ct === 'motherboard') return /mainboard|bo mạch chủ|bo mạch/i.test(pName)
        if (ct === 'storage') return /ổ cứng|\bssd\b|\bnvme\b|\bhdd\b/i.test(pName)
        if (ct === 'psu') return /nguồn|\bpsu\b|80 plus/i.test(pName)
        if (ct === 'gpu') return /\bvga\b|\bgpu\b|geforce|\brtx\b|\bgtx\b|radeon|\brx\s*\d{3,4}/i.test(pName)
        if (ct === 'cpu') return (/bộ vi xử lý|ryzen|core i[3579]|core ultra|intel core/i.test(pName)) && !/tản nhiệt|cooler|mainboard/i.test(pName)
        if (ct === 'case') return /\bcase\b|vỏ case|vỏ máy|thùng máy/i.test(pName)
        if (ct === 'ram') return (/\bram\b|bộ nhớ/i.test(pName)) && !/mainboard|bo mạch|\bvga\b|\bgpu\b/i.test(pName)
        return false
      }

      for (const step of STEP_CONFIG) {
        const ct = step.componentType
        const pool = [...(updatedGrp[ct] || [])]

        // 1. Pass 1: Khớp chính xác theo loại linh kiện (tránh Mainboard DDR4 cướp slot RAM hay Tản CPU cướp slot CPU)
        let targetIdx = aiProducts.findIndex((p, idx) => {
          if (usedIndices.has(idx)) return false
          const pType = (p.aiType || p.type || p.componentType || '').toLowerCase().trim()
          return matchByType(ct, pType)
        })
        // Pass 2: Fallback khớp theo tên sản phẩm (chỉ trong các món chưa gán slot)
        if (targetIdx === -1) {
          targetIdx = aiProducts.findIndex((p, idx) => {
            if (usedIndices.has(idx)) return false
            const pName = (p.name || p.rawName || '').toLowerCase()
            return matchByName(ct, pName)
          })
        }
        const target = targetIdx >= 0 ? aiProducts[targetIdx] : null
        if (targetIdx >= 0) usedIndices.add(targetIdx)

        if (target) {
          // 2. Tìm mô hình 3D template tương đồng nhất để mượn 3D mesh (.glb)
          const targetName = (target.name || '').toLowerCase()
          const cleanT = targetName.replace(/[\/().,-]/g, ' ')
          const tokens = cleanT.split(/\s+/).filter(t => t.length >= 2)
          let keyModels = tokens.filter(t => /\d/.test(t) && !/^(?:\d+gb|\d+tb|gddr\d|ddr\d)$/i.test(t))
          if (keyModels.length === 0) {
            keyModels = tokens.filter(t => /\d/.test(t))
          }

          let modelTemplate = null
          let maxScore = -999999

          for (const p of pool) {
            const pN = (p.name || '').toLowerCase()
            let score = 0
            for (const km of keyModels) {
              if (pN.includes(km)) score += 5000
              else score -= 1000
            }
            for (const t of tokens) {
              if (pN.includes(t)) score += 200
            }
            if (score > maxScore) {
              maxScore = score
              modelTemplate = p
            }
          }

          if (!modelTemplate && pool.length > 0) {
            modelTemplate = pool[0]
          }

          // 3. Tạo sản phẩm ĐỒNG BỘ 100% THÔNG TIN CỦA AI (Tên, Giá, Ảnh thật từ kho hàng) + Gắn model 3D
          const syncId = target.id ? String(target.id) : `ai_${ct}_${Date.now()}`
          const targetImages = (Array.isArray(target.imageUrls) && target.imageUrls.length > 0)
            ? target.imageUrls
            : (target.image ? [target.image] : (target.imageUrl ? [target.imageUrl] : null))

          const rawTargetSpecs = target.specs || target.technical_attributes || target.technicalAttributes || {}
          const syncedSpecs = {
            ...(modelTemplate?.specs || {}),
            ...rawTargetSpecs,
            socket: rawTargetSpecs.socket || rawTargetSpecs.socket_support || rawTargetSpecs.socket_ho_tro || modelTemplate?.specs?.socket,
            ramType: rawTargetSpecs.ramType || rawTargetSpecs.memory_type || rawTargetSpecs.loai_ram || rawTargetSpecs.loai_ram_ho_tro || modelTemplate?.specs?.ramType,
            formFactor: rawTargetSpecs.formFactor || rawTargetSpecs.form_factor || modelTemplate?.specs?.formFactor,
            wattage: Number(rawTargetSpecs.wattage || rawTargetSpecs.cong_suat_w || (ct === 'psu' ? 750 : 0)) || modelTemplate?.specs?.wattage,
            tdp: Number(rawTargetSpecs.tdp || rawTargetSpecs.tdp_w || rawTargetSpecs.power_consumption || rawTargetSpecs.cong_suat_tieu_thu_w || (ct === 'gpu' ? 160 : (ct === 'cpu' ? 65 : 0))) || modelTemplate?.specs?.tdp,
            ramSupport: rawTargetSpecs.ramSupport || rawTargetSpecs.loai_ram_ho_tro || rawTargetSpecs.memory_type || modelTemplate?.specs?.ramSupport,
          }

          const finalPrice = parsePriceNumber(target.price) > 0
            ? parsePriceNumber(target.price)
            : (parsePriceNumber(modelTemplate?.price) || 0)

          const synchronizedProduct = {
            id: syncId,
            name: target.name || modelTemplate?.name,
            rawName: target.rawName || target.name,
            price: finalPrice,
            sku: target.sku || modelTemplate?.sku || 'Chính hãng',
            brand: target.brand || '',
            description: target.description || '',
            imageUrls: targetImages || modelTemplate?.imageUrls || [getDefaultPartImage(ct)],
            componentType: ct,
            component_type: ct,
            specs: syncedSpecs,
            technicalAttributes: syncedSpecs,
            quantity: target.quantity || target.requestedQty || 1,
            aiRecommended: true,
          }

          // Đưa sản phẩm đồng bộ này vào đầu danh sách pool
          const filteredPool = pool.filter(p => String(p.id) !== syncId)
          filteredPool.unshift(synchronizedProduct)
          updatedGrp[ct] = filteredPool
          rec[step.key] = syncId
        } else if (pool.length > 0) {
          rec[step.key] = pool[0].id
        }
      }

      if (Object.keys(rec).length > 0) {
        setGroupedProducts(updatedGrp)
        setSelected(rec)
        setAiSavedBuild(rec)
        setActivePreset('custom_ai')
        return true
      }
    } catch (e) {
      console.warn('Cannot apply AI build:', e)
    }
    return false
  }

  const loadAllSpecs = () => {
    setLoadingProducts(true)
    getBuilderSpecs()
      .then(data => {
        const totalCount = Object.values(data || {}).reduce((acc, arr) => acc + (Array.isArray(arr) ? arr.length : 0), 0)
        if (data && totalCount > 0) {
          const loadedAi = applyAiBuildIfAvailable(data)
          if (!loadedAi) {
            setGroupedProducts(data)
            applyPreset('flagship', data)
          }
        } else {
          fallbackLoad()
        }
      })
      .catch(() => fallbackLoad())
      .finally(() => setLoadingProducts(false))

    function fallbackLoad() {
      if (products3dCatalog?.productsByCategory) {
        const loadedAi = applyAiBuildIfAvailable(products3dCatalog.productsByCategory)
        if (!loadedAi) {
          setGroupedProducts(products3dCatalog.productsByCategory)
          applyPreset('flagship', products3dCatalog.productsByCategory)
        }
        return
      }
      getProducts().then(items => {
        const list = Array.isArray(items) ? items : (items?.items || items?.data || [])
        const grp = STEP_CONFIG.reduce((acc, step) => {
          const ct = step.componentType.toLowerCase()
          acc[step.componentType] = list.filter(p => {
            const pct = (p.componentType || p.component_type || p.category || '').toLowerCase()
            if (pct === ct) return true
            const name = (p.name || '').toLowerCase()
            if (ct === 'cpu_cooler') return pct === 'cooler' || /tản|cooler|fan|aio|liquid/i.test(name)
            if (ct === 'case') return pct === 'cases' || /case|thùng máy|vỏ/i.test(name)
            if (ct === 'motherboard') return pct === 'mainboard' || /main|bo mạch|b650|z790|b760|x670|x570|b550/i.test(name)
            if (ct === 'psu') return pct === 'power' || pct === 'power_supply' || /nguồn|psu|watt|corsair rm|hx1000/i.test(name)
            if (ct === 'storage') return pct === 'ssd' || pct === 'hdd' || /ssd|nvme|m\.2|ổ cứng|hdd/i.test(name)
            if (ct === 'ram') return /ram|ddr4|ddr5|memory/i.test(name)
            if (ct === 'gpu') return /vga|rtx|radeon|gtx|card đồ họa/i.test(name)
            if (ct === 'cpu') return /ryzen|intel core|i[3579]-|bộ vi xử lý/i.test(name)
            return false
          })
          return acc
        }, {})
        const loadedAi = applyAiBuildIfAvailable(grp)
        if (!loadedAi) {
          setGroupedProducts(grp)
          applyPreset('flagship', grp)
        }
      }).catch(() => {})
    }
  }

  useEffect(() => {
    loadAllSpecs()
    // Nạp tuần tự từng bộ phận 3D (1 model / lát cắt thời gian 65ms) thay vì nạp ồ ạt
    // để tối ưu hóa lưu lượng và chống giật lag trên mọi thiết bị
    streamPreloadModelsSequentially([
      '/models/real/nzxt_type_pc_case_fully_functional_and__free.glb',
      '/models/real/x570_prime_motherboard_hq_pbr.glb',
      '/models/real/intel_core_i9_12900k.glb',
      '/models/real/corsair_dominator_rgb_ram.glb',
      '/models/real/asus_rog_geforce_rtx_4090_v2.0.glb',
      '/models/real/ssd_kit_-_samsung.glb',
      '/models/real/m1000_inspired_by_corsair_hx1000_free.glb',
      '/models/real/corsair_h150i_elitie_cpu_liquid_cooler.glb',
    ])
  }, [location.search])

  const selectedMap = useMemo(() => {
    const result = {}
    for (const step of STEP_CONFIG) {
      const selectedId = selected[step.key]
      if (selectedId !== undefined && selectedId !== null) {
        const pool = groupedProducts[step.componentType] || []
        const found = pool.find(p => String(p.id) === String(selectedId))
        if (found) result[step.componentType] = found
      }
    }
    return result
  }, [selected, groupedProducts])

  const selectedProducts = useMemo(() => Object.values(selectedMap), [selectedMap])

  const lastCompatAlertRef = useRef('')

  useEffect(() => {
    const hasAny = Object.keys(selectedMap).length > 0
    if (!hasAny) { setReport(null); lastCompatAlertRef.current = ''; return }

    let active = true
    setReport(prev => (prev ? { ...prev, errors: [], compatible: true } : null))
    const applyReport = (data) => {
      if (!active) return
      setReport(data)
      const errs = data?.errors || []
      const alertKey = errs.join('|')
      if (errs.length > 0 && alertKey !== lastCompatAlertRef.current) {
        lastCompatAlertRef.current = alertKey
        addToast(`Xung đột tương thích: ${errs[0]}`, 'error')
      } else if (errs.length === 0) {
        lastCompatAlertRef.current = ''
      }
    }

    checkBuilderCompatibility(selectedMap)
      .then(applyReport)
      .catch(() => {
        const numIds = selectedProducts.map(p => Number(p.id)).filter(n => !isNaN(n) && n > 0)
        if (numIds.length > 0) {
          checkCompatibility(numIds).then(applyReport)
        }
      })

    return () => { active = false }
  }, [selectedMap, selectedProducts, addToast])

  const totalPrice = useMemo(() => {
    if (selectedProducts.length === 0) return 0
    const rawAi = typeof window !== 'undefined' ? localStorage.getItem('techshop_ai_build_3d') : null
    let aiTotal = 0
    if (rawAi) {
      try {
        const parsed = JSON.parse(rawAi)
        if (parsed?.totalPrice) aiTotal = parsePriceNumber(parsed.totalPrice)
      } catch {}
    }
    const calculatedTotal = selectedProducts.reduce((s, p) => s + parsePriceNumber(p.price), 0)
    if (activePreset === 'custom_ai' && aiTotal > 0) {
      return aiTotal
    }
    return calculatedTotal
  }, [selectedProducts, activePreset])

  const { score: benchmarkScore, games: gameFpsList } = useMemo(
    () => calculateEstimatedBenchmark(selectedMap.cpu, selectedMap.gpu),
    [selectedMap]
  )

  const estimatedTdp = report?.estimatedTdp || (selectedMap.cpu ? 125 : 65) + (selectedMap.gpu ? 320 : 75) + 75
  const psuWattage = Number(selectedMap.psu?.specs?.wattage || selectedMap.psu?.technicalAttributes?.wattage || 0) || 850
  const isCompatible = !report || report.compatible !== false

  const handleSelectPart = (stepKey, productId) => {
    setSelected(prev => ({ ...prev, [stepKey]: productId }))
    setActivePreset('custom')
    setActiveDrawerStep(null)
    setSearchQuery('')
  }

  const handleRemovePart = (stepKey) => {
    setSelected(prev => {
      const next = { ...prev }
      delete next[stepKey]
      return next
    })
    setActivePreset('custom')
  }

  const handleReset = () => {
    setSelected({})
    setActivePreset('custom')
    setReport(null)
    try {
      localStorage.removeItem('techshop_ai_build_3d')
    } catch {}
  }

  const addEntireBuild = () => {
    if (selectedProducts.length === 0) {
      addToast('Chưa chọn linh kiện nào để thêm vào giỏ', 'warning')
      return
    }
    selectedProducts.forEach(p => {
      const qty = Math.max(1, Number(p.quantity || 1))
      const rawPrice = parsePriceNumber(p.price)
      const unitPrice = qty > 1
        ? (parsePriceNumber(p.unitPrice) || Math.round(rawPrice / qty))
        : rawPrice
      add({ ...p, price: unitPrice }, qty)
    })
    addToast(`Đã thêm toàn bộ ${selectedProducts.length} linh kiện vào giỏ hàng!`, 'success')
  }

  const copyBuildSummary = (mode = 'link') => {
    if (mode === 'link') {
      navigator.clipboard.writeText(window.location.href)
      addToast('Đã sao chép đường dẫn cấu hình 3D!', 'success')
      return
    }
    const lines = [
      `**Cấu hình PC 3D LAPTOPAI (${formatPrice(totalPrice)})**`,
      ...STEP_CONFIG.map(s => {
        const p = selectedMap[s.componentType]
        return `- **${s.label}**: ${p ? `${p.name} (${formatPrice(p.price)})` : 'Chưa chọn'}`
      }),
      `- **Công suất ước tính**: ${estimatedTdp}W | **3DMark**: ${benchmarkScore.toLocaleString()}`,
    ]
    navigator.clipboard.writeText(lines.join('\n'))
    addToast('Đã sao chép bảng cấu hình Markdown vào bộ nhớ tạm!', 'success')
  }

  const activeStepObj = activeDrawerStep ? STEP_CONFIG.find(s => s.key === activeDrawerStep) : null

  const currentCategoryPool = useMemo(() => {
    if (!activeStepObj) return []
    const ct = activeStepObj.componentType
    let pool = groupedProducts[ct]
    if (!pool || pool.length === 0) {
      if (ct === 'case') pool = groupedProducts.cases || groupedProducts.case
      else if (ct === 'cpu_cooler') pool = groupedProducts.cooler || groupedProducts.cpu_cooler
      else if (ct === 'motherboard') pool = groupedProducts.mainboard || groupedProducts.motherboard
      else if (ct === 'psu') pool = groupedProducts.power || groupedProducts.power_supply || groupedProducts.psu
      else if (ct === 'storage') pool = groupedProducts.ssd || groupedProducts.hdd || groupedProducts.storage
    }
    return pool || []
  }, [activeStepObj, groupedProducts])

  const currentOptions = useMemo(() => {
    return currentCategoryPool.filter(p => {
      if (!searchQuery.trim()) return true
      const q = searchQuery.toLowerCase()
      return (p.name || '').toLowerCase().includes(q) ||
             (p.brand || '').toLowerCase().includes(q) ||
             (p.sku || '').toLowerCase().includes(q)
    })
  }, [currentCategoryPool, searchQuery])

  const buildTitle = useMemo(() => {
    if (activePreset === 'custom_ai') {
      const gpuName = selectedMap.gpu?.name || 'RTX'
      return `Build: Cấu hình Khuyên dùng bởi AI Advisor (${gpuName})`
    }
    const gpuName = selectedMap.gpu?.name || ''
    if (/4090/i.test(gpuName)) return 'Build: ROG Astral RTX 4090 Workstation'
    if (/4080/i.test(gpuName)) return 'Build: GeForce RTX 4080 Super Pro'
    if (/4070/i.test(gpuName)) return 'Build: GeForce RTX 4070 Gaming'
    return 'Cấu Hình PC 3D Tùy Chỉnh (Custom Build)'
  }, [selectedMap, activePreset])

  return (
    <div className="page-container py-5 space-y-4">

      {/* ══════════════════════════════════════════════════════════
          1. BUILDCORES TECHNICAL TELEMETRY HEADER BAR (Image 7 Top Bar)
      ══════════════════════════════════════════════════════════ */}
      <div className="rounded-2xl bg-white dark:bg-[#0c101a] border border-slate-200 dark:border-slate-800/90 p-4 shadow-sm space-y-3">
        {/* Top Row: Build Title, FPS Estimator Button & Quick Preset Switcher */}
        <div className="flex flex-wrap items-center justify-between gap-3 pb-3 border-b border-slate-100 dark:border-slate-800/80">
          <div className="flex flex-wrap items-center gap-3">
            <img
              src={aiBuildLogo}
              alt="AI BUILD — Smart PC Store & AI Advisor"
              className="h-9 w-9 rounded-xl object-cover border border-cyan-500/40 shadow-sm shrink-0"
            />
            <span className="text-sm sm:text-base font-black text-slate-900 dark:text-white tracking-tight">
              {buildTitle}
            </span>
            <span className="text-xs text-slate-400 font-mono hidden sm:inline">
              • Cập nhật hôm nay
            </span>
            <button
              type="button"
              onClick={() => setShowFpsModal(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-indigo-50 dark:hover:bg-slate-700 border border-slate-200 dark:border-slate-700 px-3 py-1 text-xs font-bold text-slate-800 dark:text-slate-200 transition-colors cursor-pointer"
            >
              <Gauge className="h-3.5 w-3.5 text-cyan-500" />
              <span>Xem ước tính FPS theo từng tựa game</span>
            </button>
          </div>

          {/* Preset Selector Pills */}
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[11px] font-semibold text-slate-400 mr-1 hidden xl:inline">Cấu hình mẫu:</span>
            {aiSavedBuild && (
              <button
                type="button"
                onClick={() => {
                  setSelected(aiSavedBuild)
                  setActivePreset('custom_ai')
                }}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all cursor-pointer border ${
                  activePreset === 'custom_ai'
                    ? 'bg-gradient-to-r from-cyan-500 to-blue-600 text-white shadow-xs border-cyan-400'
                    : 'bg-cyan-50 dark:bg-cyan-950/40 text-cyan-700 dark:text-cyan-300 border-cyan-300 dark:border-cyan-700 hover:bg-cyan-100 dark:hover:bg-cyan-900/50'
                }`}
              >
                🤖 Gợi ý từ AI
              </button>
            )}
            {[
              { key: 'flagship', label: 'Flagship RTX 4090' },
              { key: 'esport',   label: 'Esport 240Hz' },
              { key: 'creator',  label: '3D & AI Creator' },
            ].map((p) => {
              const isCur = activePreset === p.key
              return (
                <button
                  key={p.key}
                  type="button"
                  onClick={() => applyPreset(p.key)}
                  className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-all cursor-pointer border ${
                    isCur
                      ? 'bg-slate-900 dark:bg-white text-white dark:text-slate-950 border-slate-900 dark:border-white'
                      : 'bg-slate-50 dark:bg-slate-900 text-slate-600 dark:text-slate-300 border-slate-200 dark:border-slate-800 hover:border-slate-400'
                  }`}
                >
                  {p.label}
                </button>
              )
            })}
          </div>
        </div>

        {/* Bottom Row: BuildCores 4 Telemetry Badges + Share & Add to Cart Actions (Image 7 Top-Left Badges) */}
        <div className="flex flex-wrap items-center justify-between gap-3">
          {/* 4 Live Telemetry Badges: [Price] [Compatible] [Wattage] [3DMark] */}
          <div className="flex flex-wrap items-center gap-2">
            {/* 1. Price Badge (Green) */}
            <div className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-500/10 border border-emerald-500/30 px-3 py-1.5 text-xs font-mono font-black text-emerald-600 dark:text-emerald-400">
              <span>{formatPrice(totalPrice)}</span>
            </div>

            {/* 2. Compatibility Badge (Blue / Rose) */}
            <div
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold border ${
                isCompatible
                  ? 'bg-sky-500/10 border-sky-500/30 text-sky-600 dark:text-sky-400'
                  : 'bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-400'
              }`}
              title={
                report?.engine === 'neo4j_knowledge_graph'
                  ? 'Đã kiểm định tương thích trực tiếp bằng Đồ thị Tri thức Neo4j Knowledge Graph'
                  : 'Kiểm tra tương thích phần cứng tự động'
              }
            >
              {isCompatible ? <CircleCheckBig className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />}
              <span>{isCompatible ? 'Tương thích 100%' : 'Có xung đột chân cắm'}</span>
              {report?.engine === 'neo4j_knowledge_graph' && (
                <span className="ml-1 rounded bg-emerald-500/15 border border-emerald-500/30 px-1.5 py-0.5 text-[10px] font-extrabold text-emerald-600 dark:text-emerald-400">
                  Neo4j KG
                </span>
              )}
            </div>

            {/* 3. Wattage Badge (Orange) */}
            <div className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500/10 border border-amber-500/30 px-3 py-1.5 text-xs font-mono font-bold text-amber-600 dark:text-amber-400">
              <Zap className="h-3.5 w-3.5" />
              <span>{estimatedTdp}W</span>
            </div>

            {/* 4. 3DMark Benchmark Badge (Indigo/Cyan) */}
            <div
              onClick={() => setShowFpsModal(true)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-500/10 border border-indigo-500/30 px-3 py-1.5 text-xs font-mono font-bold text-indigo-600 dark:text-indigo-300 cursor-pointer hover:bg-indigo-500/20 transition-colors"
              title="Nhấn để xem chi tiết điểm 3DMark & FPS"
            >
              <span className="text-[10px] font-sans font-extrabold uppercase text-amber-500">3DMARK</span>
              <span>{benchmarkScore.toLocaleString('vi-VN')}</span>
            </div>
          </div>

          {/* Share Bar & Primary Add to Cart CTA */}
          <div className="flex flex-wrap items-center gap-2">
            <div className="hidden sm:flex items-center gap-1 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 px-2 py-1 text-[11px] font-semibold text-slate-600 dark:text-slate-300">
              <span className="text-slate-400 mr-1">Chia sẻ:</span>
              <button
                type="button"
                onClick={() => copyBuildSummary('link')}
                className="px-2 py-0.5 rounded hover:bg-white dark:hover:bg-slate-800 transition-colors cursor-pointer inline-flex items-center gap-1"
              >
                <Share2 className="h-3 w-3" /> Link
              </button>
              <button
                type="button"
                onClick={() => copyBuildSummary('markdown')}
                className="px-2 py-0.5 rounded hover:bg-white dark:hover:bg-slate-800 transition-colors cursor-pointer inline-flex items-center gap-1"
              >
                <Copy className="h-3 w-3" /> Bảng cấu hình
              </button>
            </div>

            <button
              type="button"
              onClick={() => setShowGuideModal(true)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-3 py-1.5 text-xs font-bold text-slate-700 dark:text-slate-300 hover:bg-slate-50 cursor-pointer"
            >
              <HelpCircle className="h-3.5 w-3.5 text-cyan-500" />
              <span className="hidden md:inline">Phím tắt 3D</span>
            </button>

            <button
              type="button"
              onClick={addEntireBuild}
              disabled={selectedProducts.length === 0}
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white px-4 py-2 text-xs font-extrabold shadow-sm transition-all cursor-pointer disabled:opacity-40"
            >
              <ShoppingCart className="h-4 w-4" />
              <span>Đặt mua dàn PC ({selectedProducts.length} món)</span>
            </button>
          </div>
        </div>
      </div>

      {/* ══════════════════════════════════════════════════════════
          2. MAIN BUILDCORES 2-COLUMN WORKSPACE (3D Viewport + Parts List Sidebar - Image 7)
      ══════════════════════════════════════════════════════════ */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">

        {/* ── LEFT 8 COLS: 3D STUDIO VIEWPORT & TELEMETRY DECK ── */}
        <div className="lg:col-span-8 flex flex-col gap-4">
          {/* Compatibility Errors — chỉ hiện lỗi xung đột nghiêm trọng phía trên khung 3D, ẩn cảnh báo phụ gây rối */}
          {report && report.errors && report.errors.length > 0 && (
            <div className="space-y-2">
              {report.errors.map((err, i) => (
                <div key={`err-${i}`} className="flex items-center gap-2.5 text-xs sm:text-sm font-bold text-rose-700 dark:text-rose-200 bg-rose-50 dark:bg-rose-950/80 border-2 border-rose-300 dark:border-rose-700 px-3.5 py-2.5 rounded-xl shadow-sm">
                  <AlertTriangle className="h-4 w-4 text-rose-600 dark:text-rose-400 shrink-0" />
                  <span>{err}</span>
                </div>
              ))}
            </div>
          )}

          <PC3DViewer
            selections={selectedMap}
            caseColor={selectedColor}
            onCaseColorChange={setSelectedColor}
            selectedType={viewSelected}
            onSelectedTypeChange={setViewSelected}
            inspectedType={viewInspected}
            onInspectedTypeChange={setViewInspected}
            onApplyPreset={applyPreset}
            activePreset={activePreset}
            isModalOpen={Boolean(activeDrawerStep || showGuideModal || showFpsModal)}
            onPartClick={(compType) => {
              const step = STEP_CONFIG.find(s => s.componentType === compType)
              if (step) setActiveDrawerStep(step.key)
            }}
            onRemovePart={(compType) => {
              const step = STEP_CONFIG.find(s => s.componentType === compType)
              if (step) handleRemovePart(step.key)
            }}
          />

          {/* 3 Telemetry Gauges Below 3D Stage (Đã bỏ Bảng màu Vỏ Case theo yêu cầu) */}
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800/90 bg-white dark:bg-[#0c101a] p-4 shadow-xs">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="rounded-xl bg-slate-50 dark:bg-slate-900/80 border border-slate-200/70 dark:border-slate-800 p-3 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold uppercase text-slate-400 block">Tải Nguồn PSU</span>
                  <span className="text-sm font-mono font-black text-slate-900 dark:text-white">{estimatedTdp}W / {psuWattage}W</span>
                  <span className={`text-[11px] font-semibold block mt-0.5 ${estimatedTdp > psuWattage * 0.85 ? 'text-rose-500' : 'text-emerald-500'}`}>
                    {estimatedTdp > psuWattage * 0.85 ? 'Cảnh báo công suất sát ngưỡng' : 'Chuẩn ATX 3.0 PCIe 5.0'}
                  </span>
                </div>
                <Zap className="h-6 w-6 text-amber-500" />
              </div>

              <div className="rounded-xl bg-slate-50 dark:bg-slate-900/80 border border-slate-200/70 dark:border-slate-800 p-3 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold uppercase text-slate-400 block">Hiệu Năng 4K Ultra</span>
                  <span className="text-sm font-mono font-black text-slate-900 dark:text-white">120+ FPS</span>
                  <span className="text-[11px] text-cyan-500 font-semibold block mt-0.5">3DMark: {benchmarkScore.toLocaleString()}</span>
                </div>
                <Activity className="h-6 w-6 text-cyan-500" />
              </div>

              <div className="rounded-xl bg-slate-50 dark:bg-slate-900/80 border border-slate-200/70 dark:border-slate-800 p-3 flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold uppercase text-slate-400 block">Nhiệt Độ Dự Kiến</span>
                  <span className="text-sm font-mono font-black text-slate-900 dark:text-white">CPU 45°C • GPU 58°C</span>
                  <span className="text-[11px] text-indigo-500 font-semibold block mt-0.5">Luồng gió Dương tối ưu</span>
                </div>
                <Fan className="h-6 w-6 text-indigo-500" />
              </div>
            </div>
          </div>
        </div>

        {/* ── RIGHT 4 COLS: BUILDCORES VERTICAL PARTS LIST SIDEBAR (Image 7 Right Panel) ── */}
        <div className="lg:col-span-4 rounded-2xl border border-slate-200 dark:border-slate-800/90 bg-white dark:bg-[#0c101a] shadow-sm overflow-hidden flex flex-col">

          {/* Top Tabs: [Parts List (8/8)] | [Telemetry & Điện năng] */}
          <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 bg-slate-50/80 dark:bg-[#111624] px-3 pt-2.5">
            <div className="flex items-center gap-4">
              <button
                type="button"
                onClick={() => setSidebarTab('parts')}
                className={`pb-2.5 text-xs font-extrabold border-b-2 transition-colors cursor-pointer flex items-center gap-1.5 ${
                  sidebarTab === 'parts'
                    ? 'border-slate-900 dark:border-white text-slate-900 dark:text-white'
                    : 'border-transparent text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
                }`}
              >
                <Layers3 className="h-3.5 w-3.5" />
                <span>Danh sách linh kiện ({selectedProducts.length}/{STEP_CONFIG.length})</span>
              </button>

              <button
                type="button"
                onClick={() => setSidebarTab('telemetry')}
                className={`pb-2.5 text-xs font-extrabold border-b-2 transition-colors cursor-pointer flex items-center gap-1.5 ${
                  sidebarTab === 'telemetry'
                    ? 'border-slate-900 dark:border-white text-slate-900 dark:text-white'
                    : 'border-transparent text-slate-400 hover:text-slate-700 dark:hover:text-slate-200'
                }`}
              >
                <Activity className="h-3.5 w-3.5" />
                <span>Biểu đồ Điện & Nhiệt</span>
              </button>
            </div>

            <button
              type="button"
              onClick={handleReset}
              disabled={selectedProducts.length === 0}
              className="pb-2 text-[11px] font-semibold text-slate-400 hover:text-rose-500 disabled:opacity-30 cursor-pointer"
            >
              Đặt lại
            </button>
          </div>

          {sidebarTab === 'telemetry' ? (
            <div className="p-4">
              <PerformanceTelemetry
                report={report}
                totalPrice={totalPrice}
                cpu={selectedMap.cpu}
                gpu={selectedMap.gpu}
                psu={selectedMap.psu}
                cooler={selectedMap.cpu_cooler}
              />
            </div>
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800/80 max-h-[720px] overflow-y-auto">
              {STEP_CONFIG.map((step) => {
                const Icon = step.icon
                const prod = selectedMap[step.componentType]
                const thumbImg = prod?.imageUrls?.[0] || prod?.image_urls?.[0] || prod?.imageUrl || prod?.image || getDefaultPartImage(step.componentType)
                const isSelectedIn3D = viewSelected === step.componentType
                const isInspectedIn3D = viewInspected === step.componentType

                return (
                  <div
                    key={step.key}
                    className={`p-3.5 transition-colors ${
                      isInspectedIn3D
                        ? 'bg-purple-500/10'
                        : isSelectedIn3D
                        ? 'bg-cyan-500/10'
                        : 'hover:bg-slate-50/80 dark:hover:bg-slate-900/50'
                    }`}
                  >
                    {/* Category Header Label (Image 7: [Icon] Case / CPU / Motherboard) */}
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-1.5 text-[11px] font-bold text-slate-500 dark:text-slate-400">
                        <Icon className="h-3.5 w-3.5 text-slate-400" />
                        <span>{step.label}</span>
                      </div>
                      {prod && (
                        <button
                          type="button"
                          onClick={() => setActiveDrawerStep(step.key)}
                          className="text-[11px] font-semibold text-blue-600 dark:text-cyan-400 hover:underline cursor-pointer"
                        >
                          Đổi linh kiện
                        </button>
                      )}
                    </div>

                    {prod ? (
                      <div
                        onClick={() => {
                          setViewInspected(null)
                          setViewSelected(step.componentType)
                        }}
                        className="flex items-center gap-3 cursor-pointer group"
                      >
                        {/* Product Thumbnail with purple/cyan 3D badge corner (Image 7 style) */}
                        <div className="relative h-12 w-12 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 p-1.5 flex items-center justify-center shrink-0">
                          <img
                            src={thumbImg}
                            alt={prod.name}
                            className="max-h-full max-w-full object-contain"
                            onError={(e) => {
                              e.currentTarget.onerror = null
                              e.currentTarget.src = getDefaultPartImage(step.componentType)
                            }}
                          />
                          <span
                            className="absolute -bottom-1 -right-1 h-4 w-4 rounded-full bg-indigo-600 text-white text-[8px] font-black flex items-center justify-center shadow-xs"
                            title="Đã dựng mô hình 3D"
                          >
                            3D
                          </span>
                        </div>

                        {/* Product Name & Green Price + Settings Gear (Image 7 Layout) */}
                        <div className="flex-1 min-w-0">
                          <p className="text-xs font-bold text-slate-900 dark:text-white leading-snug line-clamp-2 group-hover:text-blue-600 dark:group-hover:text-cyan-400 transition-colors">
                            {prod.name}
                          </p>
                          <div className="flex items-center gap-2 mt-1">
                            <span className="text-xs font-mono font-extrabold text-emerald-600 dark:text-emerald-400">
                              {formatPrice(prod.price)}
                              {prod.quantity > 1 ? ` (x${prod.quantity})` : ''}
                            </span>
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation()
                                setActiveDrawerStep(step.key)
                              }}
                              className="text-slate-400 hover:text-slate-700 dark:hover:text-white transition-colors cursor-pointer"
                              title="Tùy chỉnh / Đổi linh kiện"
                            >
                              <Settings className="h-3.5 w-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={(e) => {
                                e.stopPropagation()
                                setViewInspected(isInspectedIn3D ? null : step.componentType)
                              }}
                              className={`transition-colors cursor-pointer ${
                                isInspectedIn3D ? 'text-purple-500 font-bold' : 'text-slate-400 hover:text-purple-400'
                              }`}
                              title="Soi 360° linh kiện trên bàn xoay"
                            >
                              <Eye className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </div>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setActiveDrawerStep(step.key)}
                        className="w-full py-2 px-3 rounded-xl border border-dashed border-slate-300 dark:border-slate-700 hover:border-cyan-500 text-xs font-bold text-slate-600 dark:text-slate-300 hover:text-cyan-500 flex items-center justify-between transition-colors cursor-pointer"
                      >
                        <span>+ Chọn {step.label}</span>
                        <Plus className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                )
              })}

              {/* Peripherals & Additional Products Section (Image 7 Bottom-Right) */}
              <div className="p-4 bg-slate-50/60 dark:bg-[#090d16] space-y-3">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400 block">
                  Màn hình & Thiết bị ngoại vi
                </span>
                <div className="grid grid-cols-2 gap-2">
                  {PERIPHERAL_SHORTCUTS.map((item) => {
                    const PIcon = item.icon
                    return (
                      <Link
                        key={item.label}
                        to={item.href}
                        className="flex items-center gap-2 px-2.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 hover:border-cyan-500 text-xs font-semibold text-slate-700 dark:text-slate-300 transition-colors"
                      >
                        <PIcon className="h-3.5 w-3.5 text-slate-400" />
                        <span>{item.label}</span>
                      </Link>
                    )
                  })}
                </div>

                <div className="pt-2">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400 block mb-2">
                    Phụ kiện lắp đặt đi kèm (Additional Products)
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {ADDITIONAL_TAGS.map((tag) => (
                      <Link
                        key={tag}
                        to="/products?category=accessory"
                        className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-slate-400 text-[11px] font-medium text-slate-600 dark:text-slate-400 transition-colors"
                      >
                        {tag}
                      </Link>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Sticky Bottom Checkout Summary inside Right Panel */}
          <div className="p-4 border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-[#111624] flex items-center justify-between gap-3">
            <div>
              <span className="text-[10px] font-bold uppercase text-slate-400 block">Tổng cộng ({selectedProducts.length} linh kiện)</span>
              <span className="text-base font-mono font-black text-emerald-600 dark:text-emerald-400">
                {formatPrice(totalPrice)}
              </span>
            </div>
            <button
              type="button"
              onClick={addEntireBuild}
              disabled={selectedProducts.length === 0}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white px-4 py-2.5 text-xs font-extrabold shadow-sm transition-all cursor-pointer disabled:opacity-40"
            >
              <ShoppingCart className="h-3.5 w-3.5" />
              <span>Thêm vào giỏ</span>
            </button>
          </div>
        </div>

      </div>

      {/* ── BuildCores Game FPS Estimates Modal ("Click to view FPS estimates per game" - Image 7) ── */}
      <AnimatePresence>
        {showFpsModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-sm p-4">
            <motion.div
              variants={fadeSlideUp}
              initial="hidden"
              animate="show"
              exit="exit"
              className="relative w-full max-w-xl rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6 space-y-4"
            >
              <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <div>
                  <span className="text-[10px] font-extrabold uppercase tracking-wider text-cyan-500">
                    BuildCores Benchmark Telemetry
                  </span>
                  <h3 className="text-base sm:text-lg font-black text-slate-900 dark:text-white">
                    Dự Báo FPS Thực Tế Theo Tựa Game
                  </h3>
                </div>
                <button
                  type="button"
                  onClick={() => setShowFpsModal(false)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200/70 dark:border-slate-700">
                  <span className="text-slate-400 block text-[10px] uppercase font-bold">Vi xử lý (CPU)</span>
                  <span className="font-bold text-slate-900 dark:text-white line-clamp-1">{selectedMap.cpu?.name || 'Chưa chọn CPU'}</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200/70 dark:border-slate-700">
                  <span className="text-slate-400 block text-[10px] uppercase font-bold">Card đồ họa (GPU)</span>
                  <span className="font-bold text-slate-900 dark:text-white line-clamp-1">{selectedMap.gpu?.name || 'Chưa chọn GPU'}</span>
                </div>
              </div>

              <div className="space-y-3">
                {gameFpsList.map((g) => (
                  <div key={g.title} className="p-3.5 rounded-xl border border-slate-200 dark:border-slate-800 space-y-2">
                    <div className="flex items-center justify-between text-xs font-bold text-slate-900 dark:text-white">
                      <span>{g.title}</span>
                      <span className="font-mono text-emerald-500">4K: ~{g.fps4k} FPS</span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 text-[11px] font-mono">
                      <div className="rounded bg-slate-100 dark:bg-slate-800 px-2.5 py-1 flex justify-between">
                        <span className="text-slate-400">1080p:</span>
                        <b className="text-slate-900 dark:text-white">{g.fps1080} FPS</b>
                      </div>
                      <div className="rounded bg-slate-100 dark:bg-slate-800 px-2.5 py-1 flex justify-between">
                        <span className="text-slate-400">1440p:</span>
                        <b className="text-slate-900 dark:text-white">{g.fps1440} FPS</b>
                      </div>
                      <div className="rounded bg-emerald-500/10 border border-emerald-500/30 px-2.5 py-1 flex justify-between">
                        <span className="text-emerald-500">4K UHD:</span>
                        <b className="text-emerald-600 dark:text-emerald-400">{g.fps4k} FPS</b>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              <button
                type="button"
                onClick={() => setShowFpsModal(false)}
                className="w-full py-2.5 rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 text-xs font-bold cursor-pointer"
              >
                Đóng bảng thông số FPS
              </button>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* ── Interactive 3D Guide Modal ── */}
      <AnimatePresence>
        {showGuideModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
            <motion.div
              variants={fadeSlideUp}
              initial="hidden"
              animate="show"
              exit="exit"
              className="relative w-full max-w-lg rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6"
            >
              <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-cyan-50 dark:bg-cyan-500/10 text-cyan-600 dark:text-cyan-400">
                    <HelpCircle className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-white">
                      Hướng Dẫn Thao Tác Phòng Lab 3D
                    </h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      Xoay 360°, bóc tách linh kiện và kiểm tra kích thước
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setShowGuideModal(false)}
                  className="rounded-xl p-1.5 text-slate-400 hover:text-slate-900 dark:hover:text-white"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="mt-4 space-y-2.5 text-xs">
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200/60 dark:border-slate-800">
                  <b className="text-slate-900 dark:text-white block">1. Xoay 360° & Thu phóng</b>
                  <span className="text-slate-500 dark:text-slate-400">Giữ chuột trái và kéo để xoay góc nhìn; cuộn con lăn chuột để phóng to cận cảnh từng khe cắm.</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200/60 dark:border-slate-800">
                  <b className="text-slate-900 dark:text-white block">2. Điểm chạm 3D & Bàn xoay 360°</b>
                  <span className="text-slate-500 dark:text-slate-400">Nhấn vào các điểm tròn trên linh kiện hoặc biểu tượng con mắt ở danh sách bên phải để tách riêng linh kiện ra bàn xoay độc lập.</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-950/60 border border-slate-200/60 dark:border-slate-800">
                  <b className="text-slate-900 dark:text-white block">3. Tháo kính cường lực & Bóc tách (Explode)</b>
                  <span className="text-slate-500 dark:text-slate-400">Dùng thanh trượt Bóc tách hoặc phím tắt G (tháo kính), E (bóc tách), Space (tự xoay).</span>
                </div>
              </div>

              <button
                type="button"
                onClick={() => setShowGuideModal(false)}
                className="mt-5 w-full rounded-xl bg-slate-900 dark:bg-white text-white dark:text-slate-900 py-2.5 text-xs font-bold cursor-pointer"
              >
                Bắt đầu trải nghiệm
              </button>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* ── BuildCores Slide-In Part Selection Modal ── */}
      <AnimatePresence>
        {activeDrawerStep && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-sm p-4">
            <motion.div
              variants={slideFromRight}
              initial="hidden"
              animate="show"
              exit="exit"
              className="relative w-full max-w-2xl rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-6 flex flex-col max-h-[85vh]"
            >
              <div className="flex items-center justify-between mb-4 border-b border-slate-100 dark:border-slate-800 pb-3">
                <div className="flex items-center gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 dark:bg-cyan-500/10 text-indigo-600 dark:text-cyan-400 border border-indigo-200 dark:border-cyan-500/20">
                    {activeStepObj && <activeStepObj.icon className="h-5 w-5" />}
                  </div>
                  <div>
                    <h2 className="text-base font-bold text-slate-900 dark:text-white">
                      Chọn {activeStepObj?.label}
                    </h2>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      {loadingProducts
                        ? 'Đang tải kho linh kiện...'
                        : `${currentOptions.length} linh kiện sẵn sàng lắp ráp`}
                    </p>
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() => { setActiveDrawerStep(null); setSearchQuery('') }}
                  className="flex h-8 w-8 items-center justify-center rounded-xl bg-slate-100 dark:bg-slate-800 text-slate-500 hover:text-slate-900 dark:hover:text-white cursor-pointer"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="relative mb-4">
                <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder={`Tìm kiếm tên, hãng, thông số ${activeStepObj?.label}...`}
                  className="w-full rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 pl-10 pr-4 py-2.5 text-xs text-slate-900 dark:text-white placeholder:text-slate-400 focus:border-cyan-500 focus:outline-none"
                />
              </div>

              <div className="grid gap-2.5 sm:grid-cols-2 overflow-y-auto pr-1 flex-1 min-h-[220px]">
                {loadingProducts ? (
                  <div className="col-span-2 flex flex-col items-center justify-center py-16 gap-3 text-slate-400">
                    <div className="w-8 h-8 border-2 border-cyan-500/30 border-t-cyan-500 rounded-full animate-spin" />
                    <span className="text-xs font-medium">Đang tải danh sách linh kiện...</span>
                  </div>
                ) : currentOptions.length === 0 ? (
                  <div className="col-span-2 flex flex-col items-center justify-center py-16 text-center text-slate-400">
                    <Box className="h-10 w-10 text-slate-300 dark:text-slate-700 mb-2" />
                    <p className="text-xs font-bold text-slate-700 dark:text-slate-300">Không tìm thấy linh kiện phù hợp</p>
                    {!searchQuery && (
                      <button
                        type="button"
                        onClick={loadAllSpecs}
                        className="mt-3 flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-500 text-xs font-bold cursor-pointer"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                        <span>Tải lại kho linh kiện</span>
                      </button>
                    )}
                  </div>
                ) : (
                  currentOptions.map((prod) => {
                    const isCur = selected[activeDrawerStep] === prod.id
                    return (
                      <button
                        key={prod.id}
                        type="button"
                        onClick={() => handleSelectPart(activeDrawerStep, prod.id)}
                        className={`relative flex flex-col justify-between p-3.5 rounded-xl border text-left transition-all cursor-pointer ${
                          isCur
                            ? 'border-emerald-500 bg-emerald-500/10 ring-1 ring-emerald-500/30'
                            : 'border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-950/60 hover:border-slate-400'
                        }`}
                      >
                        {isCur && (
                          <span className="absolute right-3 top-3 flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500 text-white">
                            <Check className="h-3 w-3" />
                          </span>
                        )}
                        <div className="flex items-start gap-3">
                          <div className="h-12 w-12 rounded-xl bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 p-1 flex items-center justify-center shrink-0">
                            <img
                              src={prod?.imageUrls?.[0] || prod?.image_urls?.[0] || prod?.imageUrl || prod?.image || getDefaultPartImage(activeDrawerStep)}
                              alt={prod.name}
                              className="max-h-full max-w-full object-contain"
                              onError={(e) => {
                                e.currentTarget.onerror = null
                                e.currentTarget.src = getDefaultPartImage(activeDrawerStep)
                              }}
                            />
                          </div>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-1.5 mb-1">
                              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-indigo-500/15 text-indigo-600 dark:text-cyan-300 border border-indigo-500/30 text-[9.5px] font-extrabold font-mono">
                                cube 3D .GLB
                              </span>
                              {prod.model3d?.fileSizeKb ? (
                                <span className="text-[9.5px] font-mono text-slate-400">
                                  ({prod.model3d.fileSizeKb} KB)
                                </span>
                              ) : null}
                            </div>
                            <p className="text-xs font-bold text-slate-900 dark:text-white line-clamp-2 pr-6">
                              {prod.name}
                            </p>
                            <p className="text-[11px] font-medium text-slate-500 dark:text-slate-400 mt-1">
                              {getProductHighlight(prod)}
                            </p>
                          </div>
                        </div>

                        <div className="mt-3 flex items-center justify-between border-t border-slate-100 dark:border-slate-800/80 pt-2">
                          <span className="text-[10px] font-mono text-slate-400">{prod.sku}</span>
                          <span className="text-xs font-extrabold text-emerald-600 dark:text-emerald-400 font-mono">
                            {formatPrice(prod.price)}
                          </span>
                        </div>
                      </button>
                    )
                  })
                )}
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>
    </div>
  )
}
