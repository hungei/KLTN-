import { useEffect, useState, useMemo } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Heart, ShoppingCart, ArrowRight, Trash2, SlidersHorizontal,
  ArrowUpDown, Scale, Sparkles, AlertCircle, Laptop, Cpu, Check, Monitor, Headphones
} from 'lucide-react'
import { useWishlist } from '../context/WishlistContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { useCart } from '../context/CartContext.jsx'
import { getProducts } from '../services/product.service.js'
import ProductCard from '../components/ProductCard/ProductCard.jsx'
import { staggerContainer, fadeSlideUp, EASE_PREMIUM } from '../utils/motion.js'
import { formatPrice } from '../utils/formatPrice.js'

const QUICK_CATEGORIES = [
  { label: 'Laptop AI & Gaming', path: '/products?category=laptop', icon: Laptop },
  { label: 'Linh Kiện PC', path: '/products?category=linhkien', icon: Cpu },
  { label: 'Màn Hình Đồ Họa', path: '/products?category=monitor', icon: Monitor },
  { label: 'Phụ Kiện & Gear', path: '/products?category=accessory', icon: Headphones },
]

export default function Wishlist() {
  const { wishlistIds, clear } = useWishlist()
  const { add } = useCart()
  const { addToast } = useToast()
  const navigate = useNavigate()

  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)
  const [selectedBrand, setSelectedBrand] = useState('all')
  const [sortBy, setSortBy] = useState('default') // 'default' | 'price-asc' | 'price-desc' | 'name'

  useEffect(() => {
    let active = true
    setLoading(true)
    getProducts()
      .then(all => {
        if (!active) return
        setProducts(all.filter(p => wishlistIds.includes(p.id)))
      })
      .catch(() => {
        if (active) addToast('Không thể tải danh sách sản phẩm yêu thích', 'error')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [wishlistIds])

  // Get unique brands among wishlist items
  const brands = useMemo(() => {
    const set = new Set()
    products.forEach(p => { if (p.brand) set.add(p.brand) })
    return Array.from(set).sort()
  }, [products])

  // Filtered & sorted products
  const displayProducts = useMemo(() => {
    let list = [...products]
    if (selectedBrand !== 'all') {
      list = list.filter(p => (p.brand || '').toLowerCase() === selectedBrand.toLowerCase())
    }
    if (sortBy === 'price-asc') {
      list.sort((a, b) => Number(a.price || 0) - Number(b.price || 0))
    } else if (sortBy === 'price-desc') {
      list.sort((a, b) => Number(b.price || 0) - Number(a.price || 0))
    } else if (sortBy === 'name') {
      list.sort((a, b) => (a.name || '').localeCompare(b.name || ''))
    }
    return list
  }, [products, selectedBrand, sortBy])

  // Total value calculation
  const totalValue = useMemo(() => {
    return products.reduce((sum, p) => sum + Number(p.price || 0), 0)
  }, [products])

  const handleAddAllToCart = () => {
    if (products.length === 0) return
    let countAdded = 0
    products.forEach(p => {
      if ((p.stock || 0) > 0 || p.stock === undefined) {
        add(p, 1)
        countAdded++
      }
    })
    addToast(`Đã thêm ${countAdded} sản phẩm vào giỏ hàng`, 'success')
  }

  const handleClearAll = () => {
    if (!window.confirm('Bạn có chắc muốn xóa tất cả sản phẩm khỏi danh sách yêu thích?')) return
    clear()
    addToast('Đã làm trống danh sách yêu thích', 'info')
  }

  const handleCompareWishlist = () => {
    if (products.length === 0) return
    const ids = products.slice(0, 4).map(p => p.id).join(',')
    navigate(`/compare?ids=${ids}`)
  }

  return (
    <div className="page-container py-8">
      {/* ── Top Header & Stats ── */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: EASE_PREMIUM }}
        className="mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-surface-200 dark:border-slate-800 pb-6"
      >
        <div className="flex items-center gap-3.5">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-tr from-rose-500 to-red-400 text-white shadow-lg shadow-red-500/20">
            <Heart className="h-6 w-6 fill-current" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-black text-ink dark:text-white tracking-tight">Sản phẩm yêu thích</h1>
              <span className="rounded-full bg-rose-100 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 px-2.5 py-0.5 text-xs font-bold">
                {wishlistIds.length} món
              </span>
            </div>
            <p className="text-sm text-ink-muted dark:text-slate-400">
              Quản lý các thiết bị công nghệ bạn đã lưu để theo dõi giá và so sánh
            </p>
          </div>
        </div>

        {/* Global Actions when items exist */}
        {products.length > 0 && (
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={handleCompareWishlist}
              className="flex items-center gap-1.5 rounded-xl border border-surface-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-xs font-bold text-ink dark:text-slate-200 hover:border-brand-300 hover:text-brand dark:hover:text-cyan-400 shadow-sm transition-all"
              title="So sánh trực tiếp các mẫu trong wishlist"
            >
              <Scale className="h-4 w-4 text-brand dark:text-cyan-400" /> So sánh ({Math.min(products.length, 4)})
            </button>
            <button
              type="button"
              onClick={handleAddAllToCart}
              className="flex items-center gap-1.5 rounded-xl bg-brand text-white px-4 py-2 text-xs font-bold shadow-md shadow-brand/20 hover:brightness-110 active:scale-95 transition-all"
            >
              <ShoppingCart className="h-4 w-4" /> Thêm tất cả vào giỏ
            </button>
            <button
              type="button"
              onClick={handleClearAll}
              className="flex items-center gap-1 rounded-xl border border-red-200 dark:border-red-900 bg-red-50/70 dark:bg-red-950/40 text-red-600 dark:text-red-400 px-3 py-2 text-xs font-bold hover:bg-red-100 transition-colors"
              title="Xóa toàn bộ"
            >
              <Trash2 className="h-3.5 w-3.5" /> Xóa hết
            </button>
          </div>
        )}
      </motion.div>

      {/* ── Summary & Filter Toolbar ── */}
      {products.length > 0 && (
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-2xl bg-surface-50 dark:bg-slate-900 border border-surface-200/80 dark:border-slate-800 p-4 shadow-sm transition-colors"
        >
          {/* Estimated Value */}
          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-white dark:bg-slate-800 border border-surface-200 dark:border-slate-700 p-2 shadow-xs">
              <Sparkles className="h-5 w-5 text-amber-500" />
            </div>
            <div>
              <span className="text-xs text-ink-muted dark:text-slate-400">Ước tính giá trị wishlist:</span>
              <p className="text-base font-black text-brand dark:text-cyan-400 tracking-tight">
                {formatPrice(totalValue)}
              </p>
            </div>
          </div>

          {/* Filters & Sorters */}
          <div className="flex flex-wrap items-center gap-3">
            {/* Brand Filter */}
            {brands.length > 1 && (
              <div className="flex items-center gap-1.5 text-xs text-ink-muted dark:text-slate-400">
                <SlidersHorizontal className="h-3.5 w-3.5" />
                <select
                  value={selectedBrand}
                  onChange={e => setSelectedBrand(e.target.value)}
                  className="rounded-xl border border-surface-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1.5 text-xs font-semibold text-ink dark:text-white shadow-sm focus:border-brand focus:outline-none"
                >
                  <option value="all">Tất cả thương hiệu ({brands.length})</option>
                  {brands.map(b => (
                    <option key={b} value={b}>{b}</option>
                  ))}
                </select>
              </div>
            )}

            {/* Sorter */}
            <div className="flex items-center gap-1.5 text-xs text-ink-muted dark:text-slate-400">
              <ArrowUpDown className="h-3.5 w-3.5" />
              <select
                value={sortBy}
                onChange={e => setSortBy(e.target.value)}
                className="rounded-xl border border-surface-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1.5 text-xs font-semibold text-ink dark:text-white shadow-sm focus:border-brand focus:outline-none"
              >
                <option value="default">Mới lưu gần đây</option>
                <option value="price-asc">Giá: Thấp đến Cao</option>
                <option value="price-desc">Giá: Cao đến Thấp</option>
                <option value="name">Tên sản phẩm (A-Z)</option>
              </select>
            </div>
          </div>
        </motion.div>
      )}

      {/* ── Product List or Empty State ── */}
      {loading ? (
        <div className="flex justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-brand border-t-transparent" />
        </div>
      ) : wishlistIds.length === 0 ? (
        <motion.div
          initial={{ opacity: 0, scale: 0.96 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.4, ease: EASE_PREMIUM }}
          className="flex flex-col items-center py-16 text-center max-w-lg mx-auto"
        >
          <div className="relative mb-6 flex h-24 w-24 items-center justify-center rounded-3xl bg-rose-50 dark:bg-rose-950/40 border border-rose-100 dark:border-rose-900 shadow-inner">
            <Heart className="h-12 w-12 text-rose-300 dark:text-rose-500 animate-pulse" />
            <span className="absolute -top-1 -right-1 flex h-6 w-6 items-center justify-center rounded-full bg-rose-500 text-white text-xs font-bold">
              0
            </span>
          </div>

          <h2 className="text-2xl font-black text-ink dark:text-white">Danh sách yêu thích đang trống</h2>
          <p className="mt-2 text-sm text-ink-muted dark:text-slate-400 leading-relaxed">
            Bạn chưa lưu thiết bị nào. Nhấn biểu tượng trái tim ❤️ ở bất kỳ sản phẩm nào để lưu lại và nhận thông báo khi có ưu đãi giảm giá!
          </p>

          <Link
            to="/products"
            className="btn btn-primary mt-6 inline-flex items-center gap-2 shadow-lg shadow-brand/25"
          >
            Khám phá kho laptop <ArrowRight className="h-4 w-4" />
          </Link>

          {/* Quick Categories shortcut */}
          <div className="mt-10 w-full pt-8 border-t border-surface-200/80 dark:border-slate-800">
            <p className="text-xs font-bold uppercase tracking-wider text-ink-muted dark:text-slate-400 mb-4">
              Gợi ý danh mục thịnh hành
            </p>
            <div className="grid grid-cols-2 gap-2.5">
              {QUICK_CATEGORIES.map(cat => {
                const IconComp = cat.icon
                return (
                  <Link
                    key={cat.label}
                    to={cat.path}
                    className="flex items-center gap-2.5 p-3 rounded-xl bg-white dark:bg-slate-800 border border-surface-200 dark:border-slate-700 text-xs font-bold text-ink dark:text-slate-200 hover:border-brand hover:text-brand dark:hover:text-cyan-400 hover:shadow-sm transition-all"
                  >
                    <IconComp className="h-4 w-4 text-brand dark:text-cyan-400 shrink-0" />
                    <span>{cat.label}</span>
                  </Link>
                )
              })}
            </div>
          </div>
        </motion.div>
      ) : displayProducts.length === 0 ? (
        <div className="flex flex-col items-center py-16 text-center">
          <p className="text-sm font-semibold text-ink-muted">Không có sản phẩm nào thuộc thương hiệu "{selectedBrand}"</p>
          <button
            onClick={() => setSelectedBrand('all')}
            className="btn btn-secondary mt-3 text-xs"
          >
            Xem tất cả thương hiệu
          </button>
        </div>
      ) : (
        <motion.div
          variants={staggerContainer(0.05)}
          initial="hidden"
          animate="show"
          className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4"
        >
          {displayProducts.map(p => (
            <ProductCard key={p.id} p={p} />
          ))}
        </motion.div>
      )}
    </div>
  )
}
