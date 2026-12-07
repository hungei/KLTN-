import { useState, useMemo } from 'react'
import { motion } from 'framer-motion'
import { Link } from 'react-router-dom'
import { ShoppingCart, Eye, CheckCircle2, Package, Heart, Star, ShieldCheck } from 'lucide-react'
import { formatPrice } from '../../utils/formatPrice.js'
import { fadeSlideUp } from '../../utils/motion.js'
import { useCart } from '../../context/CartContext.jsx'
import { useWishlist } from '../../context/WishlistContext.jsx'
import { useToast } from '../../context/ToastContext.jsx'
import { useCompare } from '../../context/CompareContext.jsx'
import QuickViewModal from '../QuickViewModal/QuickViewModal.jsx'

import laptopImg from '../../assets/images/laptop_hero.png'
import pcImg from '../../assets/images/pc_hero.png'
import accessoriesImg from '../../assets/images/accessories_hero.png'

const CATEGORY_META = {
  laptop:   { label: 'Laptop',    img: laptopImg      },
  pc:       { label: 'PC',        img: pcImg          },
  linhkien: { label: 'Linh kiện', img: accessoriesImg },
}

const COMPONENT_LABELS = {
  cpu: 'CPU',
  gpu: 'VGA / GPU',
  motherboard: 'Mainboard',
  ram: 'RAM',
  storage: 'Ổ cứng SSD',
  psu: 'Nguồn PSU',
  case: 'Vỏ Case',
  cooler: 'Tản nhiệt',
  cpu_cooler: 'Tản nhiệt',
  monitor: 'Màn hình',
  combo: 'Combo PC',
  keyboard: 'Bàn phím',
  mouse: 'Chuột',
  audio: 'Âm thanh',
  networking: 'Thiết bị mạng',
  software: 'Phần mềm',
}

export default function ProductCard({ p }) {
  const meta = CATEGORY_META[p.category] || { label: 'Thiết bị', img: laptopImg }
  const badgeLabel = p.category === 'laptop'
    ? 'Laptop'
    : p.category === 'pc'
    ? 'PC Bộ'
    : (COMPONENT_LABELS[p.componentType || p.component_type] || meta.label)

  const { add, getLiveStock } = useCart()
  const currentStock = getLiveStock ? getLiveStock(p) : Math.max(0, Number(p.stock ?? 0))
  const inStock = currentStock > 0
  const imageUrl = p.imageUrls?.[0] || p.image_urls?.[0] || p.image || meta.img
  const { toggle, has } = useWishlist()
  const { toggleCompare, compareItems } = useCompare()
  const { addToast } = useToast()
  const [added, setAdded] = useState(false)
  const [showQuickView, setShowQuickView] = useState(false)
  const isFav = has(p.id)
  const isCompared = Boolean(compareItems?.find(i => i.id === p.id))

  // Đồng bộ 100% số sao & số lượt đánh giá THẬT từ Backend (khớp hoàn toàn với trang Chi tiết sản phẩm)
  const { ratingValue, reviewCount, originalPrice, discountPct } = useMemo(() => {
    const rCount = Number(p.reviewCount ?? p.review_count ?? 0) || 0
    const rValNum = Number(p.rating ?? p.avgRating ?? 0) || 0
    const rVal = rCount > 0 ? rValNum.toFixed(1) : '0.0'
    const priceNum = Number(p.price || 0)
    const orig = p.original_price && Number(p.original_price) > priceNum
      ? Number(p.original_price)
      : 0
    const disc = p.discount > 0
      ? p.discount
      : orig > priceNum
      ? Math.round(((orig - priceNum) / orig) * 100)
      : 0
    return { ratingValue: rVal, reviewCount: rCount, originalPrice: orig, discountPct: disc }
  }, [p.id, p.rating, p.avgRating, p.reviewCount, p.review_count, p.price, p.original_price, p.discount])

  const handleAddToCart = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (!inStock) {
      addToast('Sản phẩm đã hết hàng!', 'warning')
      return
    }
    const ok = add(p, 1)
    if (!ok) {
      addToast('Sản phẩm đã hết hàng trong kho!', 'warning')
      return
    }
    setAdded(true)
    const remaining = Math.max(0, currentStock - 1)
    addToast(
      remaining > 0
        ? `Đã thêm "${p.name.slice(0, 28)}…" vào giỏ (Kho còn: ${remaining})`
        : `Đã thêm sản phẩm cuối cùng "${p.name.slice(0, 24)}…" vào giỏ (Đã hết hàng)`,
      'success'
    )
    setTimeout(() => setAdded(false), 1800)
  }

  const handleWishlist = (e) => {
    e.preventDefault()
    e.stopPropagation()
    toggle(p.id)
    addToast(isFav ? 'Đã xóa khỏi danh sách yêu thích' : 'Đã lưu vào danh sách yêu thích', isFav ? 'info' : 'success')
  }

  const techAttrs = p.technicalAttributes || p.technical_attributes || p.specs || {}
  const specHighlights = []
  if (techAttrs.cpu || techAttrs.series) specHighlights.push(techAttrs.cpu || techAttrs.series)
  if (techAttrs.gpu || techAttrs.gpuSeries) specHighlights.push(techAttrs.gpu || techAttrs.gpuSeries)
  if (techAttrs.ram || techAttrs.memory_type || techAttrs.ramType) specHighlights.push(techAttrs.ram || techAttrs.memory_type || techAttrs.ramType)
  if (techAttrs.storage || techAttrs.capacityGb) {
    specHighlights.push(techAttrs.storage || `${techAttrs.capacityGb}GB`)
  }

  return (
    <motion.div
      variants={fadeSlideUp}
      className="product-card group relative"
    >
      {/* ── Top Image Container (Clean Light/Dark Contrast - Image 2 & 6 Reference) ── */}
      <Link
        to={`/products/${p.id}`}
        className="product-card-img relative overflow-hidden bg-slate-50/90 dark:bg-[#182234] border-b border-slate-100 dark:border-slate-800/80 transition-colors duration-200"
      >
        <img
          src={imageUrl}
          alt={p.name || meta.label}
          onError={(e) => {
            if (e.currentTarget.src !== meta.img) e.currentTarget.src = meta.img
          }}
          className="h-full w-full object-contain p-5 motion-safe:transition-transform motion-safe:duration-300 motion-safe:group-hover:scale-105"
          loading="lazy"
          draggable={false}
        />

        {/* Top-left brand tag */}
        <div className="absolute top-2.5 left-2.5 flex flex-col gap-1 z-10">
          {p.brand && (
            <span className="inline-flex items-center rounded-md bg-white/95 dark:bg-slate-900/90 border border-slate-200/80 dark:border-slate-700 px-2 py-0.5 text-[10px] font-extrabold uppercase tracking-wider text-slate-700 dark:text-slate-200 shadow-xs">
              {p.brand}
            </span>
          )}
        </div>

        {!inStock && (
          <div className="absolute inset-0 bg-white/75 dark:bg-slate-950/75 backdrop-blur-[2px] flex items-center justify-center z-10">
            <span className="rounded-lg bg-rose-600 text-white px-3 py-1.5 text-xs font-bold uppercase tracking-wider shadow-md">
              Hết hàng
            </span>
          </div>
        )}

        {/* Quick View Pill on Hover */}
        <button
          type="button"
          onClick={(e) => { e.preventDefault(); e.stopPropagation(); setShowQuickView(true) }}
          className="absolute bottom-2.5 left-1/2 -translate-x-1/2 z-20 inline-flex items-center gap-1.5 rounded-full bg-slate-900/90 dark:bg-white/95 text-white dark:text-slate-900 px-3.5 py-1.5 text-[11px] font-bold opacity-0 translate-y-2 group-hover:opacity-100 group-hover:translate-y-0 transition-all duration-200 shadow-md hover:scale-105"
        >
          <Eye className="h-3.5 w-3.5" />
          <span>Xem nhanh</span>
        </button>

        {/* Top-right Compare & Wishlist Action Buttons */}
        <div className="absolute top-2.5 right-2.5 flex flex-col gap-1.5 z-20">
          <button
            type="button"
            onClick={(e) => {
              e.preventDefault()
              e.stopPropagation()
              toggleCompare(p)
              addToast(isCompared ? 'Đã gỡ khỏi bảng so sánh' : 'Đã thêm vào bảng so sánh', 'info')
            }}
            className={`flex h-8 w-8 items-center justify-center rounded-lg border shadow-xs transition-all duration-200 ${
              isCompared
                ? 'bg-brand border-brand text-white'
                : 'bg-white/95 dark:bg-slate-900/90 border-slate-200/80 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:text-brand-700 dark:hover:text-brand-300'
            }`}
            title="Đối chiếu so sánh cấu hình"
            aria-label={`So sánh ${p.name}`}
          >
            <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M18 3v18"/><path d="M6 3v18"/><path d="m15 6 3-3 3 3"/><path d="m3 18 3 3 3-3"/></svg>
          </button>

          <button
            type="button"
            onClick={handleWishlist}
            className={`flex h-8 w-8 items-center justify-center rounded-lg border shadow-xs transition-all duration-200 ${
              isFav
                ? 'bg-rose-500 border-rose-500 text-white'
                : 'bg-white/95 dark:bg-slate-900/90 border-slate-200/80 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:text-rose-500 dark:hover:text-rose-400'
            }`}
            title={isFav ? 'Bỏ yêu thích' : 'Lưu yêu thích'}
            aria-label={`Yêu thích ${p.name}`}
          >
            <Heart className={`h-3.5 w-3.5 ${isFav ? 'fill-white' : ''}`} />
          </button>
        </div>
      </Link>

      {/* ── Card Body (Image 2 Light/Dark Mode E-Commerce Card Architecture) ── */}
      <div className="flex flex-col flex-1 p-4 gap-2 bg-white dark:bg-[#111827] transition-colors duration-200">
        {/* Category & Star Rating Row */}
        <div className="flex items-center justify-between gap-2">
          <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 px-2 py-0.5 rounded">
            {badgeLabel}
          </span>
          <div
            className="flex items-center gap-1"
            title={reviewCount > 0 ? `${ratingValue}/5 (${reviewCount} đánh giá)` : 'Chưa có đánh giá'}
          >
            <div className="flex items-center">
              {[...Array(5)].map((_, idx) => {
                const filled = reviewCount > 0 && idx < Math.round(Number(ratingValue))
                return (
                  <Star
                    key={idx}
                    className={`h-3 w-3 ${filled ? 'fill-amber-400 text-amber-400' : 'text-slate-300 dark:text-slate-600'}`}
                  />
                )
              })}
            </div>
            <span className="text-[11px] font-mono font-semibold text-slate-500 dark:text-slate-400">
              {reviewCount > 0 ? `${ratingValue} (${reviewCount})` : '(0)'}
            </span>
          </div>
        </div>

        {/* Product Title */}
        <Link
          to={`/products/${p.id}`}
          className="text-sm font-bold text-slate-900 dark:text-white leading-snug line-clamp-2 group-hover:text-indigo-600 dark:group-hover:text-cyan-400 transition-colors min-h-[2.5rem]"
          title={p.name}
        >
          {p.name}
        </Link>

        {/* Technical specs strip */}
        <div className="min-h-7">
          {specHighlights.length > 0 && (
            <div className="truncate rounded-lg border border-slate-200/70 bg-slate-50 px-2.5 py-1 font-mono text-[11px] leading-4 text-slate-600 dark:border-slate-700/70 dark:bg-slate-800/80 dark:text-slate-300">
              {specHighlights.slice(0, 3).join(' • ')}
            </div>
          )}
        </div>

        <div className="grid min-w-0 gap-0.5 pt-1 [container-type:inline-size] [overflow-wrap:anywhere]">
          <div className="font-mono text-[clamp(0.75rem,8.33cqw,1.125rem)] font-black leading-tight tracking-tight text-slate-900 dark:text-white">
            {formatPrice(p.price).replace(' ', '\u00a0')}
          </div>
          <div className="flex min-h-5 min-w-0 flex-wrap items-center gap-x-2 gap-y-0.5 font-mono text-xs text-slate-500 dark:text-slate-400">
            {originalPrice > Number(p.price || 0) && (
              <del className="min-w-0">{formatPrice(originalPrice).replace(' ', '\u00a0')}</del>
            )}
            {discountPct > 0 && (
              <span className="shrink-0 rounded-md bg-rose-600 px-2 py-0.5 text-xs font-extrabold text-white">
                -{discountPct}%
              </span>
            )}
          </div>

          <div className={`text-[11px] font-semibold flex items-center gap-1 ${inStock ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-500 font-bold'}`}>
            {inStock ? (
              <>
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-500 shrink-0" />
                <span>Còn hàng ({currentStock})</span>
              </>
            ) : (
              <>
                <Package className="h-3.5 w-3.5 shrink-0 text-rose-500" />
                <span>Hết hàng</span>
              </>
            )}
          </div>
        </div>

        {/* Action Buttons Row */}
        <div className="mt-auto pt-2.5 border-t border-slate-100 dark:border-slate-800/80 flex items-center gap-2">
          <Link
            to={`/products/${p.id}`}
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-bold text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
          >
            Chi tiết
          </Link>
          <button
            type="button"
            onClick={handleAddToCart}
            disabled={!inStock}
            className={`flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl px-3 py-2 text-xs font-extrabold uppercase tracking-wide transition-all cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed ${
              !inStock
                ? 'bg-slate-300 dark:bg-slate-800 text-slate-600 dark:text-slate-400'
                : added
                ? 'bg-emerald-600 text-white'
                : 'bg-brand hover:bg-brand-700 text-white shadow-xs'
            }`}
          >
            <ShoppingCart className="h-3.5 w-3.5" />
            <span>{!inStock ? 'Hết hàng' : added ? 'Đã thêm ✓' : 'Thêm vào giỏ'}</span>
          </button>
        </div>
      </div>

      {showQuickView && (
        <QuickViewModal product={p} onClose={() => setShowQuickView(false)} />
      )}
    </motion.div>
  )
}
