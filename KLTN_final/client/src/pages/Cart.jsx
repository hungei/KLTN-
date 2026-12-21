import { useState, useMemo, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ShoppingCart, Plus, Minus, Trash2, ArrowRight, ShoppingBag,
  Package, CheckSquare, Square, ShieldCheck, Truck, RotateCcw,
  Sparkles, Tag, ArrowLeft
} from 'lucide-react'
import { useCart } from '../context/CartContext.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { formatPrice } from '../utils/formatPrice.js'
import { fadeSlideUp, staggerContainer, EASE_PREMIUM } from '../utils/motion.js'

import laptopImg from '../assets/images/laptop_hero.png'
import pcImg from '../assets/images/pc_hero.png'
import accessoriesImg from '../assets/images/accessories_hero.png'

function getProductFallbackImage(product) {
  const cat = (product?.category || '').toLowerCase()
  if (cat === 'laptop') return laptopImg
  if (cat === 'pc') return pcImg
  return accessoriesImg
}

export default function Cart() {
  const { items, updateQty, remove, clear, total, getLiveStock } = useCart()
  const { user } = useAuth()
  const nav = useNavigate()
  const { addToast } = useToast()
  const [selected, setSelected] = useState(new Set())

  // Tự động loại bỏ các ID đã thanh toán/xóa khỏi danh sách đang chọn
  useEffect(() => {
    const validIds = new Set(items.map(x => String(x?.product?.id)))
    setSelected(prev => {
      if (prev.size === 0) return prev
      const next = new Set()
      prev.forEach(id => {
        if (validIds.has(String(id))) next.add(id)
      })
      return next.size === prev.size ? prev : next
    })
  }, [items])

  const toggleSelect = (id) => setSelected(prev => {
    const next = new Set(prev)
    next.has(id) ? next.delete(id) : next.add(id)
    return next
  })

  const allSelected = items.length > 0 && selected.size === items.length
  const toggleAll = () => {
    if (allSelected) setSelected(new Set())
    else setSelected(new Set(items.map(x => x.product.id)))
  }

  const deleteSelected = () => {
    if (selected.size === 0) return
    selected.forEach(id => remove(id))
    addToast(`Đã xóa ${selected.size} sản phẩm khỏi giỏ hàng`, 'info')
    setSelected(new Set())
  }

  const handleClearAll = () => {
    if (!window.confirm('Bạn có chắc muốn làm trống toàn bộ giỏ hàng?')) return
    clear()
    setSelected(new Set())
    addToast('Đã làm trống giỏ hàng', 'info')
  }

  const handleRemove = (id, name) => {
    remove(id)
    setSelected(prev => { const next = new Set(prev); next.delete(id); return next })
    addToast(`Đã xóa "${name.slice(0, 30)}" khỏi giỏ hàng`, 'info')
  }

  // Chỉ tính tiền các sản phẩm khách đã tích chọn (chưa tích -> 0 đ)
  const checkoutItems = useMemo(() => {
    return items.filter(x => selected.has(x.product.id))
  }, [items, selected])

  const checkoutTotal = useMemo(() => {
    return checkoutItems.reduce((sum, x) => sum + x.qty * Number(x.product.price || 0), 0)
  }, [checkoutItems])

  const handleCheckout = () => {
    if (selected.size === 0) {
      addToast('Vui lòng tích chọn ít nhất 1 sản phẩm để thanh toán', 'warning')
      return
    }
    if (!user) {
      addToast('Vui lòng đăng nhập để tiếp tục thanh toán', 'error')
      nav('/login')
      return
    }
    nav('/checkout', { state: { selectedIds: Array.from(selected) } })
  }

  if (items.length === 0) {
    return (
      <div className="page-container py-14 flex flex-col items-center justify-center min-h-[60vh] text-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 0.45, ease: EASE_PREMIUM }}
          className="flex flex-col items-center max-w-md mx-auto"
        >
          <div className="mb-6 flex h-24 w-24 items-center justify-center rounded-3xl bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-100 dark:border-indigo-800/60 shadow-inner">
            <ShoppingCart className="h-12 w-12 text-indigo-600 dark:text-indigo-400 animate-pulse" />
          </div>
          <h2 className="text-2xl font-black text-slate-900 dark:text-white">Giỏ hàng của bạn đang trống</h2>
          <p className="mt-2 text-sm text-slate-600 dark:text-slate-300 leading-relaxed">
            Hãy khám phá các mẫu laptop chính hãng, linh kiện PC và phụ kiện công nghệ tại AI BUILD.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-3">
            <Link to="/products" className="btn btn-primary inline-flex items-center gap-2 shadow-lg shadow-indigo-500/20">
              Khám phá sản phẩm <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/builder" className="btn btn-outline inline-flex items-center gap-2">
              Tự build PC 3D
            </Link>
          </div>
        </motion.div>
      </div>
    )
  }

  return (
    <div className="page-container py-8 sm:py-10">
      {/* ── Page Header ── */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: EASE_PREMIUM }}
        className="mb-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-5"
      >
        <div className="flex items-center gap-3.5">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-100 dark:border-indigo-800/60 text-indigo-600 dark:text-indigo-400 shadow-sm">
            <ShoppingCart className="h-6 w-6" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-black text-slate-900 dark:text-white tracking-tight">Giỏ hàng của bạn</h1>
              <span className="rounded-full bg-indigo-50 dark:bg-indigo-950/60 text-indigo-700 dark:text-indigo-300 px-2.5 py-0.5 text-xs font-bold border border-indigo-200 dark:border-indigo-800/60">
                {items.length} món
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Kiểm tra các sản phẩm đã chọn trước khi hoàn tất thanh toán
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {selected.size > 0 && (
            <button
              onClick={deleteSelected}
              className="flex items-center gap-1.5 rounded-xl border border-rose-200 dark:border-rose-900/60 bg-rose-50 dark:bg-rose-950/50 px-3 py-2 text-xs font-bold text-rose-700 dark:text-rose-300 hover:bg-rose-100 transition-colors shadow-sm"
            >
              <Trash2 className="h-3.5 w-3.5" /> Xóa ({selected.size}) đã chọn
            </button>
          )}
          <button
            onClick={handleClearAll}
            className="flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:text-rose-600 dark:hover:text-rose-400 hover:border-rose-200 transition-colors shadow-sm"
          >
            Làm trống giỏ
          </button>
        </div>
      </motion.div>

      <div className="grid gap-6 lg:grid-cols-[1fr_380px] items-start">
        {/* LEFT — Items List */}
        <div className="space-y-3.5">
          {/* Select all bar */}
          <div className="flex items-center justify-between rounded-2xl bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 px-4 py-3 shadow-sm">
            <button
              onClick={toggleAll}
              className="flex items-center gap-2.5 text-sm font-semibold text-slate-900 dark:text-white hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors"
            >
              {allSelected ? (
                <CheckSquare className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
              ) : (
                <Square className="h-5 w-5 text-slate-400" />
              )}
              <span>Chọn tất cả ({items.length} sản phẩm)</span>
            </button>

            {selected.size > 0 && (
              <span className="text-xs font-bold text-indigo-700 dark:text-indigo-300 bg-indigo-50 dark:bg-indigo-950/60 px-2.5 py-1 rounded-lg border border-indigo-200 dark:border-indigo-800">
                Đã chọn {selected.size} / {items.length}
              </span>
            )}
          </div>

          <AnimatePresence mode="popLayout">
            {items.map(x => {
              const isSelected = selected.has(x.product.id)
              const fallbackImg = getProductFallbackImage(x.product)
              const productImage = x.product.imageUrls?.[0] || x.product.image || (x.product.images && x.product.images[0]) || fallbackImg
              const itemTotal = Number(x.product.price || 0) * x.qty

              return (
                <motion.div
                  key={x.product.id}
                  variants={fadeSlideUp}
                  initial="hidden"
                  animate="show"
                  exit={{ opacity: 0, x: -20 }}
                  layout
                  className={`card p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center gap-4 transition-all bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 ${
                    isSelected ? 'border-indigo-400 dark:border-indigo-600 bg-indigo-50/20 dark:bg-indigo-950/20 shadow-sm' : ''
                  }`}
                >
                  <div className="flex items-center gap-3.5 flex-1 min-w-0">
                    {/* Checkbox */}
                    <button
                      onClick={() => toggleSelect(x.product.id)}
                      className="shrink-0 p-1 hover:scale-105 transition-transform"
                      title={isSelected ? 'Bỏ chọn' : 'Chọn sản phẩm này'}
                    >
                      {isSelected ? (
                        <CheckSquare className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
                      ) : (
                        <Square className="h-5 w-5 text-slate-400" />
                      )}
                    </button>

                    {/* Product Image */}
                    <div className="relative flex h-20 w-20 shrink-0 items-center justify-center rounded-2xl bg-white dark:bg-slate-800 border border-slate-200/80 dark:border-slate-700 overflow-hidden p-1.5 shadow-sm">
                      <img
                        src={productImage}
                        alt={x.product.name}
                        className="h-full w-full object-contain p-0.5"
                        onError={(e) => {
                          if (e.currentTarget.src !== fallbackImg) {
                            e.currentTarget.src = fallbackImg
                          }
                        }}
                      />
                    </div>

                    {/* Product Specs & Info */}
                    <div className="flex-1 min-w-0">
                      <Link
                        to={`/products/${x.product.id}`}
                        className="text-sm font-bold text-slate-900 dark:text-white hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors line-clamp-2 leading-snug"
                      >
                        {x.product.name}
                      </Link>

                      {(() => {
                        const KNOWN_BRANDS = [
                          ['ASUS ROG', /\b(rog|strix)\b/i],
                          ['ASUS', /\basus\b/i],
                          ['MSI', /\bmsi\b/i],
                          ['Gigabyte', /\b(gigabyte|aorus)\b/i],
                          ['ASRock', /\basrock\b/i],
                          ['Deepcool', /\bdeepcool\b/i],
                          ['Cooler Master', /\bcooler\s*master\b/i],
                          ['NZXT', /\bnzxt\b/i],
                          ['Lian Li', /\blian\s*li\b/i],
                          ['Fractal Design', /\bfractal\b/i],
                          ['Corsair', /\bcorsair\b/i],
                          ['Kingston', /\bkingston\b/i],
                          ['G.Skill', /\bg\.?\s*skill\b/i],
                          ['Crucial', /\bcrucial\b/i],
                          ['Samsung', /\bsamsung\b/i],
                          ['Western Digital', /\b(wd|western\s*digital)\b/i],
                          ['Intel', /\bintel\b/i],
                          ['AMD', /\b(amd|ryzen|radeon)\b/i],
                          ['ZOTAC', /\bzotac\b/i],
                          ['Noctua', /\bnoctua\b/i],
                          ['Xigmatek', /\bxigmatek\b/i],
                          ['SilverStone', /\bsilverstone\b/i],
                          ['Seasonic', /\bseasonic\b/i],
                          ['Thermalright', /\bthermalright\b/i],
                          ['Aigo', /\baigo\b/i],
                          ['Apple', /\b(apple|macbook)\b/i],
                          ['Lenovo', /\b(lenovo|legion|thinkpad|ideapad)\b/i],
                          ['Dell', /\bdell\b/i],
                          ['HP', /\b(hp|victus|omen|pavilion)\b/i],
                          ['Acer', /\b(acer|predator|nitro)\b/i],
                          ['Logitech', /\blogitech\b/i],
                          ['Razer', /\brazer\b/i],
                          ['BenQ', /\bbenq\b/i],
                          ['LG', /\blg\b/i],
                        ]
                        const pname = String(x.product.name || '')
                        const detected = KNOWN_BRANDS.find(([, rx]) => rx.test(pname))?.[0]
                        const displayBrand = detected || x.product.brand
                        if (!displayBrand) return null
                        return (
                          <span className="inline-block mt-1 text-[11px] font-semibold text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded-md">
                            {displayBrand}
                          </span>
                        )
                      })()}

                      <div className="mt-1 flex flex-wrap items-center gap-2">
                        <p className="text-sm font-black text-indigo-600 dark:text-indigo-400">
                          {formatPrice(x.product.price)}
                        </p>
                        {(() => {
                          const remStock = getLiveStock ? getLiveStock(x.product) : Math.max(0, Number(x.product.stock ?? 0))
                          return (
                            <span
                              className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${
                                remStock > 0
                                  ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300'
                                  : 'bg-rose-50 dark:bg-rose-950/60 text-rose-600 dark:text-rose-400'
                              }`}
                            >
                              {remStock > 0 ? `Kho còn: ${remStock}` : 'Kho đã hết hàng (0)'}
                            </span>
                          )
                        })()}
                      </div>
                    </div>
                  </div>

                  {/* Quantity & Subtotal */}
                  <div className="flex items-center justify-between sm:justify-end gap-4 border-t sm:border-t-0 pt-3 sm:pt-0 border-slate-100 dark:border-slate-800">
                    {/* Qty controller */}
                    <div className="flex items-center border border-slate-200 dark:border-slate-700 rounded-xl overflow-hidden bg-white dark:bg-slate-800 shadow-sm shrink-0">
                      <button
                        type="button"
                        onClick={() => x.qty > 1 ? updateQty(x.product.id, x.qty - 1) : handleRemove(x.product.id, x.product.name)}
                        className="px-2.5 py-1.5 text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700 hover:text-slate-900 dark:hover:text-white transition-colors"
                        title="Giảm số lượng"
                      >
                        <Minus className="h-3.5 w-3.5" />
                      </button>
                      <span className="px-3 py-1 text-xs font-bold text-slate-900 dark:text-white min-w-[32px] text-center">
                        {x.qty}
                      </span>
                      <button
                        type="button"
                        disabled={(getLiveStock ? getLiveStock(x.product) : Math.max(0, Number(x.product.stock ?? 0))) <= 0}
                        onClick={() => {
                          const remStock = getLiveStock ? getLiveStock(x.product) : Math.max(0, Number(x.product.stock ?? 0))
                          if (remStock <= 0) {
                            addToast('Sản phẩm đã hết tồn kho, không thể tăng thêm số lượng!', 'warning')
                            return
                          }
                          updateQty(x.product.id, x.qty + 1)
                        }}
                        className="px-2.5 py-1.5 text-slate-500 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-700 hover:text-slate-900 dark:hover:text-white transition-colors disabled:opacity-35 disabled:cursor-not-allowed"
                        title="Tăng số lượng"
                      >
                        <Plus className="h-3.5 w-3.5" />
                      </button>
                    </div>

                    {/* Subtotal */}
                    <div className="text-right min-w-[100px]">
                      <p className="text-sm font-black text-slate-900 dark:text-white">{formatPrice(itemTotal)}</p>
                      <p className="text-[10px] text-slate-400 dark:text-slate-500">Tạm tính</p>
                    </div>

                    {/* Remove Icon */}
                    <button
                      type="button"
                      onClick={() => handleRemove(x.product.id, x.product.name)}
                      className="text-slate-400 hover:text-rose-500 hover:bg-rose-50 dark:hover:bg-rose-950/40 p-2 rounded-xl transition-all shrink-0"
                      title="Xóa khỏi giỏ hàng"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </motion.div>
              )
            })}
          </AnimatePresence>

          {/* Continue shopping link */}
          <div className="pt-2">
            <Link
              to="/products"
              className="inline-flex items-center gap-1.5 text-xs font-bold text-indigo-600 dark:text-indigo-400 hover:underline"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Tiếp tục lựa chọn thêm sản phẩm khác
            </Link>
          </div>
        </div>

        {/* RIGHT — Summary Sticky Card */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, ease: EASE_PREMIUM, delay: 0.15 }}
          className="space-y-4 lg:sticky lg:top-24"
        >
          <div className="card p-5 sm:p-6 space-y-4 bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 shadow-sm">
            <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
              <h3 className="text-base font-black text-slate-900 dark:text-white">Tóm tắt thanh toán</h3>
              {selected.size > 0 && (
                <span className="text-xs font-bold text-indigo-700 dark:text-indigo-300 bg-indigo-50 dark:bg-indigo-950/60 px-2 py-0.5 rounded-md">
                  {selected.size} mục chọn
                </span>
              )}
            </div>

            <div className="space-y-2.5 text-xs">
              <div className="flex justify-between text-slate-600 dark:text-slate-400">
                <span>Số lượng áp dụng ({checkoutItems.length} sản phẩm)</span>
                <span className="font-semibold text-slate-900 dark:text-white">
                  {checkoutItems.reduce((s, x) => s + x.qty, 0)} cái
                </span>
              </div>
              <div className="flex justify-between text-slate-600 dark:text-slate-400">
                <span>Tổng tiền hàng tạm tính</span>
                <span className="font-bold text-slate-900 dark:text-white">{formatPrice(checkoutTotal)}</span>
              </div>
              <div className="flex justify-between text-slate-600 dark:text-slate-400">
                <span>Phí vận chuyển toàn quốc</span>
                <span className="font-bold text-emerald-600 dark:text-emerald-400">Miễn phí 100%</span>
              </div>

              <div className="border-t border-slate-100 dark:border-slate-800 pt-3 flex items-baseline justify-between">
                <div>
                  <span className="text-sm font-black text-slate-900 dark:text-white">Tổng thanh toán:</span>
                  <p className="text-[10px] text-slate-400 dark:text-slate-500">(Đã bao gồm VAT & Miễn phí ship)</p>
                </div>
                <span className="text-xl font-black text-indigo-600 dark:text-indigo-400 tracking-tight">
                  {formatPrice(checkoutTotal)}
                </span>
              </div>
            </div>

            <button
              onClick={handleCheckout}
              disabled={selected.size === 0}
              className="btn btn-primary w-full justify-center py-3 text-sm font-bold shadow-lg shadow-indigo-500/20 disabled:opacity-45 disabled:cursor-not-allowed"
            >
              <ShoppingBag className="h-4 w-4" />{' '}
              {selected.size === 0
                ? 'Vui lòng chọn sản phẩm để thanh toán'
                : `Tiến hành thanh toán (${checkoutItems.length})`}
            </button>

            {/* Free perks guarantee */}
            <div className="space-y-2 pt-2 border-t border-slate-100 dark:border-slate-800">
              <div className="flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                <Truck className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400 shrink-0" />
                <span>Giao hàng nhanh toàn quốc có bảo hiểm hàng hóa</span>
              </div>
              <div className="flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                <RotateCcw className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                <span>Bao 1 đổi 1 trong 30 ngày nếu phát sinh lỗi kỹ thuật</span>
              </div>
              <div className="flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                <ShieldCheck className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400 shrink-0" />
                <span>Bảo hành chính hãng 100% kèm hóa đơn điện tử</span>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  )
}
