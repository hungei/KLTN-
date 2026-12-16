import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Search, SlidersHorizontal, PackageSearch, ArrowUpDown, X, ChevronLeft, ChevronRight,
  SlidersVertical, Laptop, Monitor, Cpu, Tv, Headphones, LayoutGrid, List, CheckCircle2,
  ShoppingCart, Eye, Filter, Check, ChevronDown, ChevronUp, RotateCcw
} from 'lucide-react'
import { getProducts } from '../services/product.service.js'
import ProductCard from '../components/ProductCard/ProductCard.jsx'
import { SkeletonGrid } from '../components/Loading/SkeletonCard.jsx'
import { staggerContainer, fadeSlideUp, EASE_PREMIUM } from '../utils/motion.js'
import { formatPrice } from '../utils/formatPrice.js'
import { useCart } from '../context/CartContext.jsx'
import { useToast } from '../context/ToastContext.jsx'

const PC_BUILD_COMPONENT_SET = new Set([
  'cpu',
  'gpu',
  'motherboard',
  'ram',
  'storage',
  'psu',
  'case',
  'cooler',
  'cpu_cooler',
  'combo',
])

const ACCESSORY_COMPONENT_SET = new Set([
  'accessory',
  'keyboard',
  'mouse',
  'audio',
  'networking',
  'software',
])

const PAGE_SIZES = [12, 24, 36, 48]

const MAIN_CATEGORIES = [
  { value: '', label: 'Tất cả sản phẩm', icon: LayoutGrid },
  { value: 'laptop', label: 'Laptop', icon: Laptop },
  { value: 'pc', label: 'Máy tính PC', icon: Monitor },
  { value: 'linhkien', label: 'Linh kiện PC', icon: Cpu },
  { value: 'monitor', label: 'Màn hình', icon: Tv },
  { value: 'accessory', label: 'Gear & Phụ kiện', icon: Headphones },
]

const PC_COMPONENT_FILTERS = [
  { value: '', label: 'Tất cả linh kiện' },
  { value: 'cpu', label: 'CPU (Vi xử lý)' },
  { value: 'gpu', label: 'VGA (Card đồ họa)' },
  { value: 'motherboard', label: 'Bo mạch chủ' },
  { value: 'ram', label: 'Bộ nhớ RAM' },
  { value: 'storage', label: 'Ổ cứng SSD/HDD' },
  { value: 'psu', label: 'Nguồn máy tính (PSU)' },
  { value: 'case', label: 'Vỏ thùng Case' },
  { value: 'cooler', label: 'Tản nhiệt CPU/Fan' },
  { value: 'combo', label: 'Combo lắp ráp PC' },
]

const ACCESSORY_FILTERS = [
  { value: '', label: 'Tất cả phụ kiện' },
  { value: 'keyboard', label: 'Bàn phím' },
  { value: 'mouse', label: 'Chuột máy tính' },
  { value: 'audio', label: 'Tai nghe & Âm thanh' },
  { value: 'networking', label: 'Thiết bị mạng' },
  { value: 'software', label: 'Phần mềm bản quyền' },
]

const THEME_FILTERS = [
  { key: 'gaming', label: 'Gaming & Đồ họa nặng', keyword: /gaming|rog|tuf|nitro|legion|predator|rtx/i },
  { key: 'ai', label: 'Lập trình & Trí tuệ AI', keyword: /ai|npu|neural|rtx 40|rtx 50|cuda|workstation/i },
  { key: '3d', label: 'Thiết kế 3D & Kiến trúc', keyword: /3d|oled|render|creator|proart|studio/i },
  { key: 'office', label: 'Văn phòng & Doanh nhân', keyword: /slim|swift|modern|aspire|vostro|latitude/i },
  { key: 'student', label: 'Học tập & Sinh viên', keyword: /sinh viên|học tập|core i3|core i5|ryzen 3|ryzen 5/i },
]

const SORT_OPTIONS = [
  { value: '', label: 'Phổ biến nhất' },
  { value: 'asc', label: 'Giá tăng dần' },
  { value: 'desc', label: 'Giá giảm dần' },
  { value: 'name', label: 'Tên A–Z' },
]

const PRICE_PRESETS = [
  { label: 'Tất cả mức giá', min: 0, max: 0 },
  { label: 'Dưới 10 triệu', min: 0, max: 10000000 },
  { label: '10 – 20 triệu', min: 10000000, max: 20000000 },
  { label: '20 – 35 triệu', min: 20000000, max: 35000000 },
  { label: 'Trên 35 triệu', min: 35000000, max: 0 },
]

export default function ProductList() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [allItems, setAllItems] = useState(null)
  const [q, setQ] = useState(searchParams.get('q') || searchParams.get('search') || '')
  const [type, setType] = useState(searchParams.get('category') || '')
  const [subType, setSubType] = useState(searchParams.get('component') || searchParams.get('subCategory') || '')
  const [sort, setSort] = useState('')
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(PAGE_SIZES[0])
  const [priceMin, setPriceMin] = useState(0)
  const [priceMax, setPriceMax] = useState(0)
  const [brand, setBrand] = useState('')
  const [selectedTheme, setSelectedTheme] = useState('')
  const [inStockOnly, setInStockOnly] = useState(false)
  const [viewMode, setViewMode] = useState('grid')
  const [mobileFilterOpen, setMobileFilterOpen] = useState(false)

  const { add, getLiveStock } = useCart()
  const { addToast } = useToast()

  // Sync with URL query parameters
  useEffect(() => {
    const urlQ = searchParams.get('q') || searchParams.get('search') || ''
    const urlCat = searchParams.get('category') || ''
    const urlSub = searchParams.get('component') || searchParams.get('subCategory') || ''
    const urlBrand = searchParams.get('brand') || ''

    setQ(urlQ)
    setBrand(urlBrand)
    if (urlQ) {
      setPriceMin(0)
      setPriceMax(0)
      setSelectedTheme('')
    }

    const isPcComp = PC_COMPONENT_FILTERS.some(c => c.value && c.value === urlCat)
    const isAcc = ACCESSORY_FILTERS.some(a => a.value && a.value === urlCat)

    if (isPcComp) {
      setType('linhkien')
      setSubType(urlCat)
    } else if (isAcc) {
      setType('accessory')
      setSubType(urlCat)
    } else if (urlCat === 'monitor') {
      setType('monitor')
      setSubType('')
    } else {
      setType(urlCat)
      setSubType(urlSub)
    }
  }, [searchParams])

  useEffect(() => {
    let cancelled = false
    const timer = setTimeout(() => {
      setLoading(true)
      const params = {}
      const trimmedQ = q.trim()
      if (trimmedQ) params.q = trimmedQ
      if (type) params.category = type
      if (subType) params.component_type = subType
      getProducts(params)
        .then(res => {
          if (!cancelled) setAllItems(Array.isArray(res) ? res : (res?.items || []))
        })
        .catch(() => {
          if (!cancelled) setAllItems([])
        })
        .finally(() => {
          if (!cancelled) setLoading(false)
        })
    }, q ? 220 : 0)
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [q, type, subType])

  useEffect(() => { setPage(1) }, [q, type, subType, sort, priceMin, priceMax, brand, selectedTheme, inStockOnly])

  // Dynamic Brand Counts (ŽŽUK Image 2 Reference)
  const { brandList, brandCounts } = useMemo(() => {
    if (!allItems) return { brandList: [], brandCounts: {} }
    const counts = {}
    allItems.forEach(p => {
      const b = (p.brand || '').trim().toUpperCase()
      if (b) counts[b] = (counts[b] || 0) + 1
    })
    const list = Object.keys(counts).sort((a, b) => counts[b] - counts[a])
    return { brandList: list, brandCounts: counts }
  }, [allItems])

  // Dynamic Theme Counts (ŽŽUK Image 2 Reference)
  const themeCounts = useMemo(() => {
    if (!allItems) return {}
    const counts = {}
    THEME_FILTERS.forEach(tf => {
      counts[tf.key] = allItems.filter(p => tf.keyword.test(p.name + ' ' + (p.description || ''))).length
    })
    return counts
  }, [allItems])

  // Filtered Items (Đảm bảo mục 'linhkien' CHỈ hiển thị chuẩn các linh kiện Build PC, tuyệt đối không lẫn Phụ kiện/Màn hình)
  const items = useMemo(() => {
    if (!allItems) return []
    let copy = [...allItems]
    if (type === 'linhkien') {
      copy = copy.filter(p => {
        const ct = (p.componentType || p.component_type || '').toLowerCase().trim()
        return PC_BUILD_COMPONENT_SET.has(ct)
      })
    } else if (type === 'accessory') {
      copy = copy.filter(p => {
        const ct = (p.componentType || p.component_type || '').toLowerCase().trim()
        const cat = (p.category || '').toLowerCase().trim()
        return ACCESSORY_COMPONENT_SET.has(ct) || cat === 'accessory'
      })
    } else if (type === 'monitor') {
      copy = copy.filter(p => {
        const ct = (p.componentType || p.component_type || '').toLowerCase().trim()
        const cat = (p.category || '').toLowerCase().trim()
        return ct === 'monitor' || cat === 'monitor'
      })
    }
    if (subType) {
      const targetSub = subType.toLowerCase().trim()
      copy = copy.filter(p => {
        const ct = (p.componentType || p.component_type || '').toLowerCase().trim()
        if (targetSub === 'cooler' || targetSub === 'cpu_cooler') {
          return ct === 'cooler' || ct === 'cpu_cooler'
        }
        return ct === targetSub
      })
    }
    if (priceMin > 0) copy = copy.filter(p => Number(p.price) >= priceMin)
    if (priceMax > 0) copy = copy.filter(p => Number(p.price) <= priceMax)
    if (brand) {
      const bUp = brand.trim().toUpperCase()
      copy = copy.filter(p => {
        const pb = (p.brand || '').trim().toUpperCase()
        if (pb === bUp) return true
        const haystack = `${p.name || ''} ${p.description || ''} ${JSON.stringify(p.technicalAttributes || {})}`
        if (bUp === 'NVIDIA') return /nvidia|geforce|\brtx\b|\bgtx\b/i.test(haystack)
        if (bUp === 'AMD') return /\bamd\b|radeon|ryzen|\brx\s*\d{3,4}/i.test(haystack)
        if (bUp === 'INTEL') return /\bintel\b|core\s*i[3579]|core\s*ultra/i.test(haystack)
        return false
      })
    }
    if (selectedTheme) {
      const tf = THEME_FILTERS.find(t => t.key === selectedTheme)
      if (tf) copy = copy.filter(p => tf.keyword.test(p.name + ' ' + (p.description || '')))
    }
    if (inStockOnly) copy = copy.filter(p => (getLiveStock ? getLiveStock(p) : (p.stock ?? 0)) > 0)

    if (sort === 'asc') copy.sort((a, b) => Number(a.price) - Number(b.price))
    else if (sort === 'desc') copy.sort((a, b) => Number(b.price) - Number(a.price))
    else if (sort === 'name') copy.sort((a, b) => a.name.localeCompare(b.name, 'vi'))
    return copy
  }, [allItems, type, subType, sort, priceMin, priceMax, brand, selectedTheme, inStockOnly])

  const totalPages = Math.max(1, Math.ceil(items.length / pageSize))
  const currentPage = Math.min(page, totalPages)
  const firstVisiblePage = Math.max(1, Math.min(currentPage - 1, totalPages - 3))
  const visiblePages = Array.from({ length: Math.min(4, totalPages) }, (_, index) => firstVisiblePage + index)
  const pageButtons = [
    ...(firstVisiblePage > 1 ? [1] : []),
    ...(firstVisiblePage > 2 ? ['earlier'] : []),
    ...visiblePages,
    ...(visiblePages.at(-1) < totalPages - 1 ? ['later'] : []),
    ...(visiblePages.at(-1) < totalPages ? [totalPages] : []),
  ]
  const firstItem = (currentPage - 1) * pageSize
  const paginated = items.slice(firstItem, firstItem + pageSize)

  function changePage(nextPage) {
    setPage(nextPage)
    window.scrollTo({ top: 0, behavior: 'instant' })
  }

  const clearFilters = () => {
    setQ('')
    setType('')
    setSubType('')
    setSort('')
    setPriceMin(0)
    setPriceMax(0)
    setBrand('')
    setSelectedTheme('')
    setInStockOnly(false)
    if (searchParams.toString()) {
      setSearchParams({})
    }
  }

  const hasActiveFilter = q || type || subType || sort || priceMin > 0 || priceMax > 0 || brand || selectedTheme || inStockOnly

  const categoryName = useMemo(() => {
    if (subType) {
      const found = [...PC_COMPONENT_FILTERS, ...ACCESSORY_FILTERS].find(s => s.value === subType)
      if (found) return found.label
    }
    if (type === 'laptop') return 'Máy tính xách tay / Laptop'
    if (type === 'pc') return 'Máy tính để bàn PC'
    if (type === 'linhkien') return 'Linh kiện phần cứng PC'
    if (type === 'monitor') return 'Màn hình đồ họa'
    if (type === 'accessory') return 'Gaming Gear & Phụ kiện'
    return 'Tất cả sản phẩm'
  }, [type, subType])

  return (
    <div className="catalog-page page-container py-8">
      {/* ── Breadcrumb & Category Title Header (Image 2 ŽŽUK Standard) ── */}
      <div className="mb-6 flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 border-b border-slate-200 dark:border-slate-800 pb-4">
        <div>
          <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400 mb-1 font-medium">
            <Link to="/" className="hover:text-indigo-600">Trang chủ</Link>
            <span>/</span>
            <Link to="/products" className="hover:text-indigo-600">Danh mục</Link>
            <span>/</span>
            <span className="text-slate-800 dark:text-slate-200 font-bold">{categoryName}</span>
          </div>
          <div className="flex items-baseline gap-3">
            <h1 className="text-2xl sm:text-3xl font-black text-slate-900 dark:text-white tracking-tight">
              {categoryName}
            </h1>
          </div>
        </div>

        {/* Mobile Filter Toggle Button */}
        <button
          onClick={() => setMobileFilterOpen(true)}
          className="lg:hidden flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-bold border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-800 dark:text-slate-200 self-start"
        >
          <Filter className="h-4 w-4 text-indigo-500" />
          <span>Bộ lọc ({hasActiveFilter ? 'Đang lọc' : 'Tùy chỉnh'})</span>
        </button>
      </div>

      {/* ── 2-Column ŽŽUK Responsive Grid (Image 2) ── */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">

        {/* ── LEFT SIDEBAR: FILTERS WITH COUNTS (ŽŽUK Model) ── */}
        <aside className={`lg:col-span-3 space-y-5 ${mobileFilterOpen ? 'fixed inset-0 z-50 bg-black/60 backdrop-blur-sm p-4 overflow-y-auto block' : 'hidden lg:block'}`}>
          <div className="rounded-3xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-sm space-y-6">

            {/* Header in mobile modal */}
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <span className="text-base font-black uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
                <Filter className="h-4 w-4 text-indigo-600 dark:text-cyan-400" />
                Bộ lọc sản phẩm
              </span>
              {hasActiveFilter && (
                <button
                  type="button"
                  onClick={clearFilters}
                  className="text-xs text-rose-500 hover:underline font-bold"
                >
                  Xóa lọc
                </button>
              )}
              {mobileFilterOpen && (
                <button
                  type="button"
                  onClick={() => setMobileFilterOpen(false)}
                  className="lg:hidden p-1 text-slate-400 hover:text-slate-600"
                >
                  <X className="h-5 w-5" />
                </button>
              )}
            </div>

            {/* Filter Section 1: Main Category Quick Switch */}
            <div className="space-y-2">
              <span className="text-sm font-bold text-slate-700 dark:text-slate-300 block uppercase tracking-wider">
                Ngành hàng chính
              </span>
              <div className="space-y-1">
                {MAIN_CATEGORIES.map(cat => (
                  <button
                    key={cat.value}
                    onClick={() => {
                      setType(cat.value)
                      setSubType('')
                    }}
                    className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-sm font-semibold transition-all cursor-pointer ${type === cat.value
                        ? 'bg-brand-100 text-ink dark:bg-brand-800 dark:text-white shadow-xs'
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60'
                      }`}
                  >
                    <span className="flex items-center gap-2">
                      <cat.icon className="h-3.5 w-3.5" />
                      {cat.label}
                    </span>
                    {type === cat.value && <Check className="h-3.5 w-3.5" />}
                  </button>
                ))}
              </div>
            </div>

            {/* Filter Section 1B: Sub-category Filter for PC Build Components ('linhkien') */}
            {type === 'linhkien' && (
              <div className="space-y-2 pt-4 border-t border-slate-100 dark:border-slate-800">
                <span className="text-sm font-bold text-indigo-600 dark:text-cyan-400 block uppercase tracking-wider">
                  Nhóm Linh kiện Build PC
                </span>
                <div className="space-y-1">
                  {PC_COMPONENT_FILTERS.map(comp => {
                    const active = subType === comp.value
                    return (
                      <button
                        key={comp.value || 'all-pc-comp'}
                        type="button"
                        onClick={() => setSubType(comp.value)}
                        className={`w-full flex items-center justify-between px-3 py-1.5 rounded-lg text-sm font-semibold transition-all cursor-pointer ${
                          active
                            ? 'bg-brand-100 text-ink dark:bg-brand-800 dark:text-white font-bold'
                            : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                        }`}
                      >
                        <span>{comp.label}</span>
                        {active && <Check className="h-3.5 w-3.5 text-indigo-600 dark:text-cyan-400" />}
                      </button>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Filter Section 1C: Sub-category Filter for Gear & Accessories ('accessory') */}
            {type === 'accessory' && (
              <div className="space-y-2 pt-4 border-t border-slate-100 dark:border-slate-800">
                <span className="text-sm font-bold text-indigo-600 dark:text-cyan-400 block uppercase tracking-wider">
                  Loại Gear & Phụ kiện
                </span>
                <div className="space-y-1">
                  {ACCESSORY_FILTERS.map(acc => {
                    const active = subType === acc.value
                    return (
                      <button
                        key={acc.value || 'all-acc'}
                        type="button"
                        onClick={() => setSubType(acc.value)}
                        className={`w-full flex items-center justify-between px-3 py-1.5 rounded-lg text-sm font-semibold transition-all cursor-pointer ${
                          active
                            ? 'bg-brand-100 text-ink dark:bg-brand-800 dark:text-white font-bold'
                            : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/50'
                        }`}
                      >
                        <span>{acc.label}</span>
                        {active && <Check className="h-3.5 w-3.5 text-indigo-600 dark:text-cyan-400" />}
                      </button>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Filter Section 2: Brand with Item Counts (ŽŽUK Image 2) */}
            {brandList.length > 0 && (
              <div className="space-y-2.5 pt-4 border-t border-slate-100 dark:border-slate-800">
                <span className="text-sm font-bold text-slate-700 dark:text-slate-300 block uppercase tracking-wider">
                  Thương hiệu (Brand)
                </span>
                <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1 no-scrollbar">
                  {brandList.map(b => {
                    const isSelected = brand.toUpperCase() === b.toUpperCase()
                    return (
                      <label
                        key={b}
                        className={`flex items-center justify-between px-2.5 py-1.5 rounded-lg text-sm cursor-pointer select-none transition-colors ${isSelected
                            ? 'bg-brand-100 text-ink dark:bg-brand-800 dark:text-white font-bold'
                            : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/40'
                          }`}
                        onClick={() => setBrand(isSelected ? '' : b)}
                      >
                        <div className="flex items-center gap-2">
                          <input
                            type="checkbox"
                            checked={isSelected}
                            onChange={() => { }}
                            className="rounded border-slate-300 accent-indigo-600"
                          />
                          <span>{b}</span>
                        </div>
                        <span className="text-xs text-slate-400 font-mono">
                          {brandCounts[b] || 0}
                        </span>
                      </label>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Filter Section 3: Use Case / Theme with Item Counts (ŽŽUK Image 2) */}
            <div className="space-y-2.5 pt-4 border-t border-slate-100 dark:border-slate-800">
              <span className="text-sm font-bold text-slate-700 dark:text-slate-300 block uppercase tracking-wider">
                Nhu cầu sử dụng (Theme)
              </span>
              <div className="space-y-1.5">
                {THEME_FILTERS.map(tf => {
                  const isSelected = selectedTheme === tf.key
                  const count = themeCounts[tf.key] || 0
                  return (
                    <label
                      key={tf.key}
                      className={`flex items-center justify-between px-2.5 py-1.5 rounded-lg text-sm cursor-pointer select-none transition-colors ${isSelected
                          ? 'bg-brand-100 text-ink dark:bg-brand-800 dark:text-white font-bold'
                          : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/40'
                        }`}
                      onClick={() => setSelectedTheme(isSelected ? '' : tf.key)}
                    >
                      <div className="flex items-center gap-2">
                        <input
                          type="checkbox"
                          checked={isSelected}
                          onChange={() => { }}
                          className="rounded border-slate-300 accent-indigo-600"
                        />
                        <span className="truncate">{tf.label}</span>
                      </div>
                      <span className="text-xs text-slate-400 font-mono">
                        {count}
                      </span>
                    </label>
                  )
                })}
              </div>
            </div>

            {/* Filter Section 4: Price Range Presets */}
            <div className="space-y-2.5 pt-4 border-t border-slate-100 dark:border-slate-800">
              <span className="text-sm font-bold text-slate-700 dark:text-slate-300 block uppercase tracking-wider">
                Khoảng giá (VNĐ)
              </span>
              <div className="space-y-1.5">
                {PRICE_PRESETS.map(preset => {
                  const isCur = priceMin === preset.min && priceMax === preset.max
                  return (
                    <button
                      key={preset.label}
                      type="button"
                      onClick={() => {
                        setPriceMin(preset.min)
                        setPriceMax(preset.max)
                      }}
                      className={`w-full text-left px-2.5 py-1.5 rounded-lg text-sm transition-colors flex items-center justify-between ${isCur
                          ? 'bg-brand-100 text-ink dark:bg-brand-800 dark:text-white font-bold'
                          : 'text-slate-600 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800/40'
                        }`}
                    >
                      <span>{preset.label}</span>
                      {isCur && <Check className="h-3 w-3 text-indigo-600" />}
                    </button>
                  )
                })}
              </div>
            </div>

            {/* Filter Section 5: In Stock Switch */}
            <div className="pt-4 border-t border-slate-100 dark:border-slate-800">
              <label className="flex items-center justify-between cursor-pointer text-sm select-none">
                <span className="font-semibold text-slate-700 dark:text-slate-300">Chỉ hiện hàng có sẵn</span>
                <input
                  type="checkbox"
                  checked={inStockOnly}
                  onChange={e => setInStockOnly(e.target.checked)}
                  className="rounded border-slate-300 accent-indigo-600 h-4 w-4"
                />
              </label>
            </div>

            {mobileFilterOpen && (
              <button
                type="button"
                onClick={() => setMobileFilterOpen(false)}
                className="w-full btn btn-primary btn-sm text-sm font-bold mt-4"
              >
                Áp dụng bộ lọc
              </button>
            )}

          </div>
        </aside>

        {/* ── RIGHT MAIN PRODUCT CATALOG ── */}
        <main className="lg:col-span-9 space-y-5">
          {/* Quick Horizontal Component Pill Filter when inside 'Linh kiện PC' or 'Gear & Phụ kiện' */}
          {(type === 'linhkien' || type === 'accessory') && (
            <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 shadow-xs flex flex-wrap items-center gap-1.5">
              {(type === 'linhkien' ? PC_COMPONENT_FILTERS : ACCESSORY_FILTERS).map(sub => {
                const active = subType === sub.value
                return (
                  <button
                    key={sub.value || 'all'}
                    type="button"
                    onClick={() => setSubType(sub.value)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                      active
                        ? 'bg-brand-100 text-ink dark:bg-brand-800 dark:text-white shadow-xs'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
                    }`}
                  >
                    {sub.label}
                  </button>
                )
              })}
            </div>
          )}

          {/* Top Controls Bar: Search, Sort, View Mode */}
          <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-3 sm:p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
            {/* Search Input */}
            <div className="flex-1 min-w-[200px] relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
              <input
                className="input input-sm pl-9 text-xs"
                value={q}
                onChange={e => setQ(e.target.value)}
                placeholder="Tìm sản phẩm theo tên, CPU, VGA..."
              />
              {q && (
                <button onClick={() => setQ('')} className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600">
                  <X className="h-3.5 w-3.5" />
                </button>
              )}
            </div>

            {/* Sort & View Mode */}
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-1.5 text-xs text-slate-500">
                <ArrowUpDown className="h-3.5 w-3.5" />
                <select
                  className="input input-sm py-1 text-xs"
                  value={sort}
                  onChange={e => setSort(e.target.value)}
                >
                  {SORT_OPTIONS.map(opt => (
                    <option key={opt.value} value={opt.value}>{opt.label}</option>
                  ))}
                </select>
              </div>

              {/* Grid / List Mode */}
              <div className="flex items-center border border-slate-200 dark:border-slate-700 rounded-lg p-0.5 bg-slate-50 dark:bg-slate-800">
                <button
                  type="button"
                  onClick={() => setViewMode('grid')}
                  className={`p-1.5 rounded-md ${viewMode === 'grid' ? 'bg-white dark:bg-slate-700 text-indigo-600 dark:text-cyan-400 shadow-xs' : 'text-slate-400'}`}
                  title="Xem dạng Lưới"
                >
                  <LayoutGrid className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => setViewMode('list')}
                  className={`p-1.5 rounded-md ${viewMode === 'list' ? 'bg-white dark:bg-slate-700 text-indigo-600 dark:text-cyan-400 shadow-xs' : 'text-slate-400'}`}
                  title="Xem dạng Danh sách"
                >
                  <List className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </div>

          {/* Active Filters Bar */}
          {hasActiveFilter && (
            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="text-slate-400 font-bold uppercase text-[10px]">Đang lọc:</span>
              {brand && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800 font-medium">
                  {brand} <button onClick={() => setBrand('')}><X className="h-3 w-3" /></button>
                </span>
              )}
              {selectedTheme && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800 font-medium">
                  {THEME_FILTERS.find(t => t.key === selectedTheme)?.label} <button onClick={() => setSelectedTheme('')}><X className="h-3 w-3" /></button>
                </span>
              )}
              {(priceMin > 0 || priceMax > 0) && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800 font-medium">
                  {formatPrice(priceMin)} - {priceMax ? formatPrice(priceMax) : 'trở lên'} <button onClick={() => { setPriceMin(0); setPriceMax(0); }}><X className="h-3 w-3" /></button>
                </span>
              )}
              {inStockOnly && (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 font-medium">
                  Còn hàng <button onClick={() => setInStockOnly(false)}><X className="h-3 w-3" /></button>
                </span>
              )}
              <button
                type="button"
                onClick={clearFilters}
                className="text-rose-500 hover:underline font-bold ml-1"
              >
                Xóa tất cả
              </button>
            </div>
          )}

          {/* Product Items Display */}
          {loading ? (
            <SkeletonGrid count={pageSize} cols="sm:grid-cols-2 lg:grid-cols-3" />
          ) : items.length === 0 ? (
            <div className="text-center py-20 card p-8 border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 rounded-3xl">
              <PackageSearch className="h-12 w-12 text-slate-300 dark:text-slate-600 mx-auto mb-3" />
              <h3 className="text-base font-bold text-slate-800 dark:text-slate-200">Không tìm thấy sản phẩm phù hợp</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-sm mx-auto">
                Vui lòng thử bỏ bớt điều kiện lọc hoặc tìm kiếm với từ khóa khác.
              </p>
              <button onClick={clearFilters} className="btn btn-primary btn-sm mt-4 text-xs font-bold">
                Xóa tất cả bộ lọc
              </button>
            </div>
          ) : (
            <>
              {viewMode === 'grid' ? (
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5 sm:gap-6">
                  {paginated.map(p => (
                    <ProductCard key={p.id} p={p} />
                  ))}
                </div>
              ) : (
                <div className="space-y-4">
                  {paginated.map(p => {
                    const imageUrl = p.imageUrls?.[0] || p.image_urls?.[0] || '/vite.svg'
                    const currentStock = getLiveStock ? getLiveStock(p) : Math.max(0, Number(p.stock ?? 0))
                    const inStock = currentStock > 0

                    return (
                      <div
                        key={p.id}
                        className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 shadow-sm flex flex-col sm:flex-row items-center justify-between gap-4"
                      >
                        <div className="flex items-center gap-4">
                          <Link to={`/products/${p.id}`} className="h-20 w-20 shrink-0 overflow-hidden p-2 bg-slate-50 dark:bg-slate-800 rounded-xl flex items-center justify-center">
                            <img src={imageUrl} alt={p.name} className="max-h-full max-w-full object-contain motion-safe:transition-transform motion-safe:duration-300 motion-safe:group-hover:scale-105" />
                          </Link>
                          <div>
                            <span className="text-[10px] font-bold text-indigo-600 dark:text-cyan-400 uppercase tracking-wider block">{p.brand || 'AI BUILD'}</span>
                            <Link to={`/products/${p.id}`} className="text-sm font-bold text-slate-900 dark:text-white hover:text-indigo-600 line-clamp-1">
                              {p.name}
                            </Link>
                            <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-1 mt-0.5">
                              {(p.description || '')
                                .replace(/Linh kiện gắn mô hình 3D thực tế\s*\([^)]*\.glb\)/gi, 'Linh kiện chính hãng, hỗ trợ mô phỏng 3D trực quan trong PC Builder.')
                                .replace(/\s*\(\/models\/[^)]+\.glb\)/gi, '')}
                            </p>
                          </div>
                        </div>

                        <div className="text-right flex sm:flex-col items-center sm:items-end justify-between w-full sm:w-auto gap-3">
                          <div>
                            <span className="text-base font-black font-mono text-slate-900 dark:text-white block">
                              {formatPrice(p.price)}
                            </span>
                            <span className={`text-[10px] font-bold ${inStock ? 'text-emerald-600' : 'text-rose-500'}`}>
                              {inStock ? `Còn hàng (${currentStock})` : 'Hết hàng'}
                            </span>
                          </div>

                          <button
                            type="button"
                            onClick={() => {
                              if (!inStock) return
                              add(p, 1)
                              addToast(`Đã thêm ${p.name} vào giỏ hàng (Kho còn: ${Math.max(0, currentStock - 1)})`, 'success')
                            }}
                            disabled={!inStock}
                            className="btn btn-primary btn-sm text-xs font-bold gap-1.5 disabled:opacity-45"
                          >
                            <ShoppingCart className="h-3.5 w-3.5" />
                            <span>{inStock ? 'Mua ngay' : 'Hết hàng'}</span>
                          </button>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}

              {/* Pagination */}
              <nav aria-label="Phân trang sản phẩm" className="flex flex-wrap items-center justify-between gap-x-5 gap-y-3 rounded-2xl border border-slate-200 bg-white p-3 text-sm dark:border-slate-700 dark:bg-slate-900">
                <p className="text-slate-600 dark:text-slate-300" aria-live="polite">
                  Hiển thị {firstItem + 1}–{firstItem + paginated.length} / {items.length} sản phẩm
                </p>
                <div className="flex flex-wrap items-center gap-1">
                  <button
                    type="button"
                    aria-label="Trang trước"
                    disabled={currentPage <= 1}
                    onClick={() => changePage(currentPage - 1)}
                    className="grid h-10 w-10 place-items-center rounded-lg border border-slate-200 hover:bg-slate-100 disabled:opacity-30 dark:border-slate-600 dark:hover:bg-slate-800"
                  >
                    <ChevronLeft className="h-4 w-4" />
                  </button>
                    {pageButtons.map(number => typeof number === 'number' ? (
                      <button
                        key={number}
                        type="button"
                        aria-label={`Trang ${number}`}
                        aria-current={number === currentPage ? 'page' : undefined}
                        onClick={() => changePage(number)}
                        className={`min-h-10 min-w-9 rounded-lg border px-2 font-semibold ${number === currentPage
                          ? 'border-brand bg-brand text-white'
                          : 'border-slate-200 hover:bg-slate-100 dark:border-slate-600 dark:hover:bg-slate-800'}`}
                      >
                        {number}
                      </button>
                    ) : <span key={number} aria-hidden="true" className="px-1">…</span>)}
                    <button
                      type="button"
                      aria-label="Trang sau"
                      disabled={currentPage >= totalPages}
                      onClick={() => changePage(currentPage + 1)}
                      className="grid h-10 w-10 place-items-center rounded-lg border border-slate-200 hover:bg-slate-100 disabled:opacity-30 dark:border-slate-600 dark:hover:bg-slate-800"
                    >
                      <ChevronRight className="h-4 w-4" />
                    </button>
                  </div>
                </nav>
            </>
          )}
        </main>

      </div>
    </div>
  )
}
