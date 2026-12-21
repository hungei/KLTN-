import { useEffect, useState } from 'react'
import { Link, useParams, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ChevronRight, ShoppingCart, Zap, CheckCircle2,
  ShieldAlert, Minus, Plus, Package, Star, Trash2, Send, Users,
  Share2, Facebook, Link as LinkIcon
} from 'lucide-react'
import { getProduct, getProducts } from '../services/product.service.js'
import { getReviews, createReview, deleteReview } from '../services/review.service.js'
import { useCart } from '../context/CartContext.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { useCompare } from '../context/CompareContext.jsx'
import { formatPrice } from '../utils/formatPrice.js'
import { SkeletonDetailPage } from '../components/Loading/SkeletonCard.jsx'
import ProductCard from '../components/ProductCard/ProductCard.jsx'
import InstallmentCalculator from '../components/InstallmentCalculator/InstallmentCalculator.jsx'
import PreOrderModal from '../components/PreOrderModal/PreOrderModal.jsx'
import { fadeSlideUp, staggerContainer, EASE_PREMIUM } from '../utils/motion.js'

import laptopImg      from '../assets/images/laptop_hero.png'
import pcImg          from '../assets/images/pc_hero.png'
import accessoriesImg from '../assets/images/accessories_hero.png'

const CATEGORY_META = {
  laptop:   { label: 'Laptop',    img: laptopImg,      bg: 'bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-slate-800/90 dark:to-indigo-950/40'   },
  pc:       { label: 'PC',        img: pcImg,          bg: 'bg-gradient-to-br from-violet-50 to-purple-100 dark:from-slate-800/90 dark:to-purple-950/40' },
  linhkien: { label: 'Linh kiện', img: accessoriesImg, bg: 'bg-gradient-to-br from-emerald-50 to-teal-100 dark:from-slate-800/90 dark:to-teal-950/40'  },
}

const SPEC_LABEL_MAP = {
  cpu: 'Bộ vi xử lý (CPU)',
  gpu: 'Card đồ họa (GPU)',
  ram: 'Bộ nhớ RAM',
  storage: 'Ổ cứng',
  display: 'Màn hình',
  screen: 'Màn hình',
  battery: 'Dung lượng pin',
  weight: 'Trọng lượng',
  color: 'Màu sắc',
  socket: 'Socket CPU',
  form_factor: 'Kích thước (Form factor)',
  chipset: 'Chipset',
  bus_speed: 'Tốc độ Bus',
  capacity: 'Dung lượng',
  capacity_gb: 'Dung lượng',
  tdp: 'Công suất tiêu thụ (TDP)',
  tdp_w: 'Công suất tiêu thụ (TDP)',
  brand: 'Thương hiệu',
  warranty: 'Bảo hành',
  aspect_ratio: 'Tỷ lệ màn hình',
  brightness: 'Độ sáng',
  refresh_rate: 'Tần số quét',
  resolution: 'Độ phân giải',
  ports: 'Cổng kết nối',
  os: 'Hệ điều hành',
  gpu_brand: 'Hãng sản xuất GPU',
  gpu_series: 'Dòng GPU',
  vram_gb: 'Dung lượng VRAM',
  vram_type: 'Chuẩn bộ nhớ VRAM',
  bus_bit: 'Giao diện bộ nhớ (Bus)',
  pcie_version: 'Chuẩn khe cắm PCIe',
  recommended_psu: 'Nguồn khuyến nghị',
  recommended_psu_w: 'Nguồn khuyến nghị',
  gpu_length_mm: 'Chiều dài card',
  core_count: 'Số nhân CPU',
  cores: 'Số nhân CPU',
  thread_count: 'Số luồng CPU',
  threads: 'Số luồng CPU',
  base_clock: 'Xung nhịp cơ bản',
  boost_clock: 'Xung nhịp tối đa (Boost)',
  memory_type: 'Chuẩn bộ nhớ RAM',
  ram_type: 'Chuẩn bộ nhớ RAM',
  memory_speed: 'Tốc độ Bus RAM',
  ram_speed: 'Tốc độ Bus RAM',
  ram_slots: 'Số khe cắm RAM',
  max_ram_gb: 'Dung lượng RAM tối đa',
  m2_slots: 'Số khe M.2 NVMe',
  sata_ports: 'Số cổng SATA',
  wattage: 'Công suất danh định',
  psu_wattage: 'Công suất danh định',
  efficiency: 'Chứng nhận hiệu suất',
  modular: 'Chuẩn dây nguồn',
  interface: 'Chuẩn giao tiếp',
  read_speed: 'Tốc độ đọc',
  write_speed: 'Tốc độ ghi',
  cooler_type: 'Loại tản nhiệt',
  radiator_size: 'Kích thước két nước (Rad)',
  fan_size: 'Kích thước quạt',
  max_gpu_length: 'Chiều dài GPU tối đa',
  max_cooler_height: 'Chiều cao tản CPU tối đa',
  hang_gpu: 'Hãng sản xuất GPU',
  dong_gpu: 'Dòng GPU',
  dung_luong_vram_gb: 'Dung lượng VRAM',
  cong_suat_tieu_thu_w: 'Công suất tiêu thụ',
  cong_suat_nguon_khuyen_nghi_w: 'Nguồn khuyến nghị',
  chieu_dai_gpu_mm: 'Chiều dài card',
  so_luong_khe_ram: 'Số khe cắm RAM',
  chuan_ram: 'Chuẩn RAM',
  dung_luong_ram_toi_da_gb: 'RAM tối đa',
  so_luong_khe_m2: 'Số khe M.2',
  so_luong_cong_sata: 'Số cổng SATA',
  kich_thuoc_mainboard: 'Chuẩn kích thước',
  chuan_nguon: 'Chuẩn nguồn',
  cong_suat_w: 'Công suất danh định',
  chung_nhan_hieu_suat: 'Chứng nhận 80 Plus',
  chieu_dai_psu_mm: 'Chiều dài nguồn',
  kich_thuoc_ho_tro: 'Kích cỡ Mainboard hỗ trợ',
  chieu_cao_tan_cpu_toi_da_mm: 'Chiều cao tản CPU tối đa',
  chieu_dai_gpu_toi_da_mm: 'Chiều dài GPU tối đa',
  chieu_dai_nguon_toi_da_mm: 'Chiều dài nguồn tối đa',
  loai_tan_nhiet: 'Loại tản nhiệt',
  kich_thuoc_radiator_mm: 'Kích thước két nước (Rad)',
  kich_thuoc_fan_mm: 'Kích thước quạt',
  chieu_cao_tan_mm: 'Chiều cao tản',
  socket_ho_tro: 'Socket hỗ trợ',
}

const HIDDEN_SPEC_KEYS = new Set(['model3d', 'model_3d', '3d_model', 'mesh_url', 'glb_url', 'internal_id'])

function normalizeSpecKey(rawKey) {
  return String(rawKey || '')
    .replace(/([a-z0-9])([A-Z])/g, '$1_$2')
    .replace(/[\s-]+/g, '_')
    .toLowerCase()
}

function formatSpecLabel(rawKey) {
  const norm = normalizeSpecKey(rawKey)
  return SPEC_LABEL_MAP[rawKey] || SPEC_LABEL_MAP[norm] || norm.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
}

function formatSpecValue(rawKey, value) {
  if (value === null || value === undefined || value === '') return null
  if (Array.isArray(value)) {
    const cleanArr = value.filter((v) => v !== null && v !== undefined && typeof v !== 'object')
    return cleanArr.length ? cleanArr.join(', ') : null
  }
  if (typeof value === 'object') return null
  if (typeof value === 'boolean') return value ? 'Có' : 'Không'
  const strVal = String(value).trim()
  if (!strVal || strVal === '[object Object]') return null

  const norm = normalizeSpecKey(rawKey)
  const isPureNumber = /^\d+(?:\.\d+)?$/.test(strVal)
  if (isPureNumber) {
    if (/(vram_gb|ram_gb|capacity_gb|toi_da_gb)$/.test(norm)) return `${strVal} GB`
    if (/bus_bit$/.test(norm)) return `${strVal}-bit`
    if (/(tdp|tdp_w|recommended_psu|recommended_psu_w|wattage|psu_wattage|cong_suat.*_w)$/.test(norm)) return `${strVal} W`
    if (/(_mm|max_gpu_length|max_cooler_height|radiator_size|fan_size)$/.test(norm)) return `${strVal} mm`
    if (/(bus_speed|memory_speed|ram_speed)$/.test(norm)) return `${strVal} MHz`
  }
  return strVal
}

function StarRating({ value, onChange, size = 'md' }) {
  const [hover, setHover] = useState(0)
  const sz = size === 'sm' ? 'h-3.5 w-3.5' : 'h-6 w-6'
  return (
    <div className="flex gap-0.5">
      {[1,2,3,4,5].map(s => (
        <button key={s} type="button"
          onClick={() => onChange?.(s)}
          onMouseEnter={() => onChange && setHover(s)}
          onMouseLeave={() => onChange && setHover(0)}
          className={`${onChange ? 'cursor-pointer' : 'cursor-default'}`}
        >
          <Star className={`${sz} transition-colors ${
            (hover || value) >= s ? 'fill-amber-400 text-amber-400' : 'text-surface-300'
          }`} />
        </button>
      ))}
    </div>
  )
}

export default function ProductDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const { add, getLiveStock } = useCart()
  const { user } = useAuth()
  const { addToast } = useToast()
  const { toggleCompare, compareItems } = useCompare()

  const [p,       setP]      = useState(null)
  const [loading, setLoading] = useState(true)
  const [qty,     setQty]    = useState(1)
  const [added,   setAdded]  = useState(false)
  const [reviews, setReviews] = useState([])
  const [related, setRelated] = useState([])
  const [recentlyViewed, setRecentlyViewed] = useState([])
  const [reviewForm, setReviewForm] = useState({ rating: 5, comment: '' })
  const [reviewLoading, setReviewLoading] = useState(false)
  const [mainImage, setMainImage] = useState(null)
  const [preOrderOpen, setPreOrderOpen] = useState(false)

  useEffect(() => {
    setLoading(true)
    setReviews([])
    setRelated([])
    setQty(1)
    getProduct(id)
      .then(prod => {
        setP(prod)
        const firstImg = prod.imageUrls?.[0] || prod.image_urls?.[0] || null
        setMainImage(firstImg)
        
        // Save to recently viewed
        try {
          const storedRecent = JSON.parse(localStorage.getItem('recentlyViewed') || '[]')
          const currentRecent = Array.isArray(storedRecent) ? storedRecent : []
          const previousProducts = currentRecent.filter(item =>
            item?.id != null && typeof item.name === 'string' && item.name.trim() &&
            String(item.id) !== String(prod.id)
          ).slice(0, 4)
          setRecentlyViewed(previousProducts)
          localStorage.setItem('recentlyViewed', JSON.stringify([prod, ...previousProducts]))
        } catch {
          setRecentlyViewed([])
        }

        // Load reviews and related products in parallel
        const relatedParams = prod.category ? { category: prod.category } : {}
        if (prod.componentType) relatedParams.component_type = prod.componentType
        Promise.all([
          getReviews(id),
          getProducts(relatedParams)
        ]).then(([revs, all]) => {
          setReviews(revs)
          const list = Array.isArray(all) ? all : (all?.items || [])
          const prodPrice = Number(prod.price || 0)
          const prodComp = (prod.componentType || '').toLowerCase()
          const candidates = list.filter(x => {
            if (String(x.id) === String(prod.id)) return false
            const price = Number(x.price || 0)
            const stock = Number(x.stock ?? 0)
            const nameTrim = String(x.name || '').trim()
            if (price < 50000 || stock <= 0) return false
            if (nameTrim.length < 4 || /^\d+$/.test(nameTrim)) return false
            return true
          })
          // Ưu tiên cùng loại linh kiện (nếu có) và sắp xếp theo mức giá gần nhất cùng phân khúc
          const sameComp = prodComp
            ? candidates.filter(x => (x.componentType || '').toLowerCase() === prodComp)
            : candidates
          const pool = sameComp.length >= 4 ? sameComp : candidates
          pool.sort((a, b) => Math.abs(Number(a.price || 0) - prodPrice) - Math.abs(Number(b.price || 0) - prodPrice))
          setRelated(pool.slice(0, 4))
        }).catch(() => {})
      })
      .catch(() => setP(null))
      .finally(() => setLoading(false))
  }, [id])

  if (loading) return <div className="page-container py-10"><SkeletonDetailPage /></div>
  if (!p) return (
    <div className="page-container py-10 text-center">
      <p className="text-ink-muted">Không tìm thấy sản phẩm.</p>
      <Link to="/products" className="btn btn-primary mt-4">Quay lại</Link>
    </div>
  )

  const meta      = CATEGORY_META[p.category] || CATEGORY_META.laptop
  const HIDDEN_SPEC_KEYS = new Set([
    'referenceurl', 'vendor', 'sourceprice', 'source_url', 'source', 'url', 'rating', 'reviewcount'
  ])
  const specs = Object.fromEntries(
    Object.entries(p.technicalAttributes || {}).filter(([key, val]) => {
      if (HIDDEN_SPEC_KEYS.has(key.toLowerCase())) return false
      if (typeof val === 'string' && (val.toLowerCase().includes('phongvu') || val.startsWith('http://') || val.startsWith('https://'))) return false
      return true
    })
  )
  const currentStock = getLiveStock ? getLiveStock(p) : Math.max(0, Number(p.stock ?? 0))
  const isLowStock = currentStock <= 5 && currentStock > 0
  const inStock    = currentStock > 0
  const imageUrls  = p.imageUrls || p.image_urls || []
  const heroImage  = mainImage || imageUrls[0] || meta.img
  const avgRating  = reviews.length ? (reviews.reduce((s, r) => s + r.rating, 0) / reviews.length).toFixed(1) : null
  const hasReviewed = user ? reviews.some(r => r.userId === user.id) : false
  const effectiveQty = inStock ? Math.min(qty, currentStock) : 1

  const handleAdd = () => {
    if (!inStock) {
      addToast('Sản phẩm hiện đã hết hàng!', 'warning')
      return
    }
    const addAmount = Math.min(effectiveQty, currentStock)
    const ok = add(p, addAmount)
    if (!ok) {
      addToast('Sản phẩm đã hết hàng!', 'warning')
      return
    }
    setAdded(true)
    setQty(1)
    const remaining = Math.max(0, currentStock - addAmount)
    addToast(
      remaining > 0
        ? `Đã thêm ${addAmount} × "${p.name.slice(0, 26)}" vào giỏ (Kho còn: ${remaining})`
        : `Đã thêm sản phẩm cuối cùng vào giỏ (Đã hết hàng)`,
      'success'
    )
    setTimeout(() => setAdded(false), 2000)
  }

  const handleBuyNow = () => {
    if (!inStock) return
    const addAmount = Math.min(effectiveQty, currentStock)
    add(p, addAmount)
    nav('/cart')
  }

  const handleSubmitReview = async (e) => {
    e.preventDefault()
    if (!user) { addToast('Vui lòng đăng nhập để đánh giá', 'error'); return }
    if (!reviewForm.comment.trim()) { addToast('Vui lòng nhập nội dung đánh giá', 'error'); return }
    setReviewLoading(true)
    try {
      const newReview = await createReview(id, { rating: reviewForm.rating, comment: reviewForm.comment })
      setReviews(prev => [newReview, ...prev])
      setReviewForm({ rating: 5, comment: '' })
      addToast('Đánh giá của bạn đã được gửi!', 'success')
    } catch(e) {
      addToast(e?.response?.data?.detail || 'Gửi đánh giá thất bại', 'error')
    } finally {
      setReviewLoading(false)
    }
  }

  const handleDeleteReview = async (reviewId) => {
    if (!window.confirm('Xóa đánh giá này?')) return
    try {
      await deleteReview(reviewId)
      setReviews(prev => prev.filter(r => r.id !== reviewId))
      addToast('Đã xóa đánh giá', 'info')
    } catch {
      addToast('Xóa thất bại', 'error')
    }
  }

  const handleShare = () => {
    navigator.clipboard.writeText(window.location.href)
    addToast('Đã copy link sản phẩm', 'success')
  }

  return (
    <div className="page-container py-8 sm:py-10">
      {/* Breadcrumb */}
      <nav className="flex items-center gap-1.5 text-xs text-slate-400 dark:text-slate-500 mb-8">
        <Link to="/" className="hover:text-slate-900 dark:hover:text-white transition-colors">Trang chủ</Link>
        <ChevronRight className="h-3 w-3" />
        <Link to="/products" className="hover:text-slate-900 dark:hover:text-white transition-colors">Sản phẩm</Link>
        <ChevronRight className="h-3 w-3" />
        <span className="text-slate-700 dark:text-slate-300 font-medium truncate max-w-[200px]">{p.name}</span>
      </nav>

      {/* Main Grid */}
      <div className="grid gap-10 lg:grid-cols-[0.9fr_1.1fr]">
        {/* Left — Image */}
        <div className={`${meta.bg} rounded-3xl flex items-center justify-center p-8 min-h-[360px] relative overflow-hidden border border-slate-200/80 dark:border-slate-800`}>
          {!inStock && (
            <div className="absolute inset-0 bg-white/70 dark:bg-slate-900/70 backdrop-blur-sm flex items-center justify-center z-10">
              <span className="badge badge-neutral text-sm px-4 py-2 font-semibold">Hết hàng</span>
            </div>
          )}
          {isLowStock && inStock && (
            <div className="absolute top-4 left-4 badge badge-warning gap-1.5 font-bold shadow-sm">
              <ShieldAlert className="h-3.5 w-3.5" /> Sắp hết hàng
            </div>
          )}
          <motion.img src={heroImage} alt={p.name}
            onError={(e) => {
              if (e.currentTarget.src !== meta.img) e.currentTarget.src = meta.img
            }}
            whileHover={{ scale: 1.05 }} transition={{ duration: 0.5, ease: EASE_PREMIUM }}
            className="max-h-[300px] w-auto object-contain drop-shadow-lg" draggable={false} />
          {imageUrls.length > 1 && (
            <div className="absolute bottom-4 left-4 right-4 grid grid-cols-4 gap-2">
              {imageUrls.slice(0, 4).map(url => (
                <div key={url} onClick={() => setMainImage(url)} className={`overflow-hidden rounded-xl border cursor-pointer transition-all ${mainImage === url ? 'border-indigo-600 shadow-sm' : 'border-slate-200/80 dark:border-slate-700 bg-white/80 dark:bg-slate-800/80 hover:bg-white dark:hover:bg-slate-800'}`}>
                  <img src={url} alt={p.name} className="h-14 w-full object-cover" />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right — Info */}
        <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="space-y-5">
          <div className="flex flex-wrap items-center gap-2">
            <span className="badge badge-brand">{meta.label}</span>
            {p.sku && <span className="text-xs text-slate-400 dark:text-slate-500 font-mono">Mã SP: {p.sku}</span>}
            {inStock ? (
              <span className="flex items-center gap-1 text-xs font-semibold text-emerald-600 dark:text-emerald-400">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> Còn {currentStock} sản phẩm
              </span>
            ) : (
              <span className="flex items-center gap-1 text-xs font-bold text-rose-500">
                <Package className="h-3.5 w-3.5" /> Hết hàng
              </span>
            )}
          </div>
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 dark:text-white leading-tight">{p.name}</h1>
          {/* Rating summary */}
          {avgRating && (
            <div className="flex items-center gap-2">
              <StarRating value={Math.round(avgRating)} size="sm" />
              <span className="text-sm font-bold text-slate-900 dark:text-white">{avgRating}</span>
              <span className="text-xs text-slate-500 dark:text-slate-400">({reviews.length} đánh giá thực tế)</span>
            </div>
          )}
          <div className="flex items-baseline gap-3">
            <span className="text-3xl sm:text-4xl font-black text-indigo-600 dark:text-indigo-400">{formatPrice(p.price)}</span>
            {p.original_price && Number(p.original_price) > Number(p.price) && (
              <span className="text-base text-slate-400 dark:text-slate-500 line-through">{formatPrice(p.original_price)}</span>
            )}
          </div>
          <div className="flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
            <Zap className="h-4 w-4 text-amber-500" />
            Giao nhanh toàn quốc · Miễn phí đổi trả 30 ngày nếu phát sinh lỗi
          </div>
          {p.description && (
            <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed border-t border-slate-100 dark:border-slate-800 pt-4">{p.description}</p>
          )}
          <div className="border-t border-slate-100 dark:border-slate-800 pt-5 space-y-4">
            <div className="flex items-center gap-3">
              <span className="text-sm font-semibold text-slate-700 dark:text-slate-300">Số lượng:</span>
              <div className="flex items-center border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 rounded-xl overflow-hidden">
                <button disabled={!inStock || effectiveQty <= 1} onClick={() => setQty(q => Math.max(1, q - 1))} className="px-3 py-2 text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors disabled:opacity-40">
                  <Minus className="h-4 w-4" />
                </button>
                <span className="px-4 py-2 text-sm font-bold text-slate-900 dark:text-white min-w-[40px] text-center">{inStock ? effectiveQty : 0}</span>
                <button disabled={!inStock || effectiveQty >= currentStock} onClick={() => setQty(q => Math.min(currentStock, q + 1))} className="px-3 py-2 text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors disabled:opacity-40">
                  <Plus className="h-4 w-4" />
                </button>
              </div>
            </div>
            <div className="flex gap-3">
              {inStock ? (
                <>
                  <motion.button whileHover={{ scale: 1.01 }} whileTap={{ scale: 0.98 }}
                    onClick={handleAdd} disabled={!inStock}
                    className={`btn flex-1 py-3 ${added ? 'btn-secondary' : 'btn-primary'} disabled:opacity-50`}>
                    <ShoppingCart className="h-4 w-4" />
                    {added ? 'Đã thêm vào giỏ ✓' : 'Thêm vào giỏ hàng'}
                  </motion.button>
                  <motion.button whileHover={{ scale: 1.01 }} whileTap={{ scale: 0.98 }}
                    onClick={handleBuyNow} disabled={!inStock} className="btn btn-outline flex-1 py-3 disabled:opacity-50">
                    Mua ngay
                  </motion.button>
                </>
              ) : (
                <motion.button whileHover={{ scale: 1.01 }} whileTap={{ scale: 0.98 }}
                  onClick={() => setPreOrderOpen(true)} className="btn btn-primary flex-1 py-3 shadow-md">
                  <Package className="h-4 w-4" /> Nhận thông báo khi có hàng
                </motion.button>
              )}
            </div>
            <div className="flex gap-3">
              <button onClick={() => { toggleCompare(p); addToast('Đã cập nhật so sánh', 'info'); }} className="btn btn-primary flex-1 text-xs py-2">
                <svg xmlns="http://www.w3.org/2000/svg" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mr-1.5"><path d="M18 3v18"/><path d="M6 3v18"/><path d="m15 6 3-3 3 3"/><path d="m3 18 3 3 3-3"/></svg>
                {compareItems?.find(i => i.id === p.id) ? 'Bỏ so sánh' : 'So sánh'}
              </button>
              <button onClick={handleShare} className="btn btn-outline flex-1 text-xs py-2">
                <Share2 className="mr-1.5 h-4 w-4" /> Chia sẻ
              </button>
            </div>
          </div>
          <div className="flex flex-wrap gap-3 pt-2">
            {[
              { label: 'Hàng chính hãng 100%', to: '/about' },
              { label: '1 Đổi 1 trong 30 ngày', to: '/policy/doi-tra' },
              { label: 'Bảo hành 12–36 tháng', to: '/warranty' },
            ].map(t => (
              <Link key={t.label} to={t.to} className="flex items-center gap-1 text-xs text-slate-500 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors">
                <Star className="h-3 w-3 text-amber-400 fill-amber-400" /> {t.label}
              </Link>
            ))}
          </div>
          
          <InstallmentCalculator price={p.price} />
        </motion.div>
      </div>

      {/* Specs */}
      {(() => {
        const displaySpecs = Object.entries(specs)
          .filter(([key]) => !HIDDEN_SPEC_KEYS.has(normalizeSpecKey(key)))
          .map(([key, value]) => [key, formatSpecLabel(key), formatSpecValue(key, value)])
          .filter(([, , formatted]) => formatted !== null)
        if (displaySpecs.length === 0) return null
        return (
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3, duration: 0.5, ease: EASE_PREMIUM }}
            className="card mt-10 overflow-hidden border border-slate-200/90 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-sm">
            <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40">
              <h2 className="text-base font-bold text-slate-900 dark:text-white">Thông số kỹ thuật chi tiết</h2>
            </div>
            <table className="w-full text-sm">
              <tbody>
                {displaySpecs.map(([key, label, formatted], i) => (
                  <tr key={key} className={i % 2 === 0 ? 'bg-white dark:bg-slate-900' : 'bg-slate-50/60 dark:bg-slate-800/30'}>
                    <td className="px-6 py-3.5 text-slate-500 dark:text-slate-400 font-medium w-1/3 border-b border-slate-100 dark:border-slate-800/60">
                      {label}
                    </td>
                    <td className="px-6 py-3.5 text-slate-900 dark:text-slate-100 font-semibold border-b border-slate-100 dark:border-slate-800/60">{formatted}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </motion.div>
        )
      })()}

      {/* Reviews */}
      <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.4, duration: 0.5, ease: EASE_PREMIUM }}
        className="mt-10">
        <div className="flex items-center gap-3 mb-5">
          <div className="icon-badge bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-800/80">
            <Star className="h-5 w-5 text-amber-500" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">Đánh giá sản phẩm</h2>
            <p className="text-sm text-slate-500 dark:text-slate-400">{reviews.length} nhận xét thực tế{avgRating ? ` · Trung bình: ${avgRating}/5` : ''}</p>
          </div>
        </div>

        {/* Review form */}
        {user && !hasReviewed && (
          <form onSubmit={handleSubmitReview} className="card p-5 sm:p-6 mb-5 border border-slate-200/90 dark:border-slate-800 bg-white dark:bg-slate-900">
            <h3 className="font-bold text-slate-900 dark:text-white mb-3">Viết đánh giá của bạn</h3>
            <div className="mb-3">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate-400 dark:text-slate-500 mb-1.5">Điểm đánh giá</p>
              <StarRating value={reviewForm.rating} onChange={v => setReviewForm(f => ({ ...f, rating: v }))} />
            </div>
            <textarea
              className="input mb-3"
              rows="3"
              value={reviewForm.comment}
              onChange={e => setReviewForm(f => ({ ...f, comment: e.target.value }))}
              placeholder="Chia sẻ trải nghiệm sử dụng thực tế của bạn với sản phẩm này..."
            />
            <button type="submit" className="btn btn-primary" disabled={reviewLoading}>
              <Send className="h-4 w-4" />
              {reviewLoading ? 'Đang gửi...' : 'Gửi đánh giá'}
            </button>
          </form>
        )}
        {!user && (
          <div className="card p-4 sm:p-5 mb-5 text-sm text-slate-600 dark:text-slate-300 border border-slate-200/90 dark:border-slate-800 bg-white dark:bg-slate-900 flex items-center gap-3">
            <Users className="h-5 w-5 text-indigo-600 dark:text-indigo-400 shrink-0" />
            <span>Vui lòng <Link to="/login" className="text-indigo-600 dark:text-indigo-400 font-semibold hover:underline">đăng nhập</Link> để để lại đánh giá của bạn.</span>
          </div>
        )}

        {/* Reviews list */}
        {reviews.length === 0 ? (
          <div className="card p-8 text-center text-slate-500 dark:text-slate-400 border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900">
            <Star className="h-10 w-10 mx-auto text-slate-300 dark:text-slate-600 mb-3" />
            <p className="text-sm">Chưa có đánh giá nào cho sản phẩm này. Hãy là người đầu tiên trải nghiệm và chia sẻ!</p>
          </div>
        ) : (
          <div className="space-y-3">
            {reviews.map(r => (
              <div key={r.id} className="card p-4 sm:p-5 border border-slate-200/80 dark:border-slate-800 bg-white dark:bg-slate-900">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-100 dark:border-indigo-800/60 text-sm font-bold text-indigo-600 dark:text-indigo-400">
                      {(r.userName || '?')[0].toUpperCase()}
                    </div>
                    <div>
                      <p className="text-sm font-bold text-slate-900 dark:text-white">{r.userName}</p>
                      <div className="flex flex-wrap items-center gap-2 mt-0.5">
                        <p className="text-xs text-slate-400 dark:text-slate-500">{new Date(r.createdAt).toLocaleDateString('vi-VN')}</p>
                        <span className="text-[10px] font-bold text-emerald-700 dark:text-emerald-300 bg-emerald-50 dark:bg-emerald-950/60 px-2 py-0.5 rounded-full flex items-center gap-1 border border-emerald-200 dark:border-emerald-800/60">
                          <CheckCircle2 className="h-3 w-3 text-emerald-500"/> Đã mua hàng tại AI BUILD
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <StarRating value={r.rating} size="sm" />
                    {user && (user.id === r.userId || user.role === 'admin') && (
                      <button onClick={() => handleDeleteReview(r.id)}
                        className="text-slate-400 hover:text-rose-500 dark:hover:text-rose-400 transition-colors ml-2" title="Xóa">
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                </div>
                <p className="mt-3 text-sm text-slate-700 dark:text-slate-300 leading-relaxed">{r.comment}</p>
              </div>
            ))}
          </div>
        )}
      </motion.div>

      {/* Related products */}
      {related.length > 0 && (
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5, duration: 0.5, ease: EASE_PREMIUM }}
          className="mt-12">
          <div className="flex items-center justify-between mb-5">
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">Sản phẩm cùng phân khúc</h2>
            <Link to={`/products?category=${p.category}`} className="text-sm font-semibold text-indigo-600 dark:text-indigo-400 hover:underline">Xem tất cả</Link>
          </div>
          <motion.div variants={staggerContainer(0.06)} initial="hidden" animate="show"
            className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {related.map(rel => <ProductCard key={rel.id} p={rel} />)}
          </motion.div>
        </motion.div>
      )}

      {/* Recently Viewed */}
      {recentlyViewed.length > 0 && (
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6, duration: 0.5, ease: EASE_PREMIUM }}
          className="mt-12">
          <div className="flex items-center mb-5">
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">Sản phẩm vừa xem</h2>
          </div>
          <motion.div variants={staggerContainer(0.06)} initial="hidden" animate="show"
            className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {recentlyViewed.map(rel => <ProductCard key={rel.id} p={rel} />)}
          </motion.div>
        </motion.div>
      )}

      <PreOrderModal isOpen={preOrderOpen} onClose={() => setPreOrderOpen(false)} product={p} />
    </div>
  )
}
