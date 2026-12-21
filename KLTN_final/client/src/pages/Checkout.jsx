import { useState, useEffect } from 'react'
import { useCart } from '../context/CartContext.jsx'
import { createOrder, getMyOrders } from '../services/order.service.js'
import { validateCoupon, getActiveCoupons } from '../services/coupon.service.js'
import { useNavigate, Link, useLocation } from 'react-router-dom'
import { formatPrice } from '../utils/formatPrice.js'
import { motion, AnimatePresence } from 'framer-motion'
import { useToast } from '../context/ToastContext.jsx'
import {
  ShoppingBag, MapPin, Phone, Package, Tag, X,
  CheckCircle2, AlertCircle, ArrowRight, ShoppingCart,
  CreditCard, Banknote, Smartphone, PenTool, ShieldCheck,
  Truck, QrCode, Sparkles, User, ChevronRight, Check, Save
} from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { fadeSlideUp, EASE_PREMIUM } from '../utils/motion.js'
import VietQRModal from '../components/VietQRModal/VietQRModal.jsx'
import { updateProfile } from '../services/auth.service.js'
import { invalidateProductsCache } from '../services/product.service.js'

import laptopImg from '../assets/images/laptop_hero.png'
import pcImg from '../assets/images/pc_hero.png'
import accessoriesImg from '../assets/images/accessories_hero.png'

function getProductFallbackImage(product) {
  const cat = (product?.category || '').toLowerCase()
  if (cat === 'laptop') return laptopImg
  if (cat === 'pc') return pcImg
  return accessoriesImg
}

const PAYMENT_METHODS = [
  {
    value: 'bank',
    label: 'Chuyển khoản Ngân hàng (VietQR)',
    badge: 'Khuyên dùng',
    badgeCls: 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/80 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800',
    desc: 'Quét mã VietQR tự động qua mọi ứng dụng ngân hàng và Ví điện tử 24/7',
    icon: QrCode,
  },
  {
    value: 'cod',
    label: 'Thanh toán khi nhận hàng (COD)',
    badge: 'Phổ biến',
    badgeCls: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/80 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800',
    desc: 'Kiểm tra hàng tận nơi trước khi thanh toán tiền mặt cho nhân viên giao vận',
    icon: Banknote,
  },
]

const POPULAR_COUPONS = [
  { code: 'NEWUSER', desc: 'Giảm 5% mọi đơn (0đ)' },
  { code: 'GEAR15', desc: 'Giảm 15% đơn từ 1Tr' },
  { code: 'VIP500K', desc: 'Giảm 8% đơn từ 3Tr' },
  { code: 'LAPTOP10', desc: 'Giảm 10% đơn từ 5Tr' },
  { code: 'PCBUILD12', desc: 'Giảm 12% đơn từ 15Tr' },
  { code: 'SUMMER20', desc: 'Giảm 20% đơn từ 10Tr' },
]

function validate(phone, address) {
  const errs = {}
  const cleanPhone = phone.trim().replace(/\s/g, '')
  const normalizedPhone = cleanPhone.startsWith('+84') ? ('0' + cleanPhone.slice(3)) : cleanPhone

  if (!cleanPhone) {
    errs.phone = 'Vui lòng nhập số điện thoại nhận hàng (không được để trống)'
  } else if (!/^0\d{9}$/.test(normalizedPhone)) {
    errs.phone = 'Số điện thoại phải đủ 10 chữ số (VD: 0912345678)'
  }

  if (!address.trim()) {
    errs.address = 'Vui lòng nhập địa chỉ nhận hàng (không được để trống)'
  }
  return errs
}

export default function Checkout() {
  const { items: allCartItems, total: allCartTotal, clear, remove, removeCheckedOut } = useCart()
  const location = useLocation()
  const selectedIds = Array.isArray(location.state?.selectedIds) && location.state.selectedIds.length > 0
    ? new Set(location.state.selectedIds.map(String))
    : null
  const items = selectedIds
    ? allCartItems.filter((x) => selectedIds.has(String(x.product.id)))
    : allCartItems
  const total = selectedIds
    ? items.reduce((sum, x) => sum + x.qty * Number(x.product.price || 0), 0)
    : allCartTotal
  const nav = useNavigate()
  const { addToast } = useToast()
  const { user, setUser } = useAuth()

  const [fullName, setFullName] = useState(user?.fullName || '')
  const [address, setAddress] = useState(user?.addresses?.[0] || user?.lastOrderAddress || '')
  const [phone, setPhone] = useState(user?.phone || user?.lastOrderPhone || '')
  const [paymentMethod, setPaymentMethod] = useState(user?.lastPaymentMethod || 'bank')
  const [couponCode, setCouponCode] = useState('')
  const [couponData, setCouponData] = useState(null)
  const [couponLoading, setCouponLoading] = useState(false)
  const [couponError, setCouponError] = useState('')
  const [errors, setErrors] = useState({})
  const [loading, setLoading] = useState(false)
  const [notes, setNotes] = useState('')
  const [usePoints, setUsePoints] = useState(false)
  const [placedOrder, setPlacedOrder] = useState(null)
  const [qrModalOpen, setQrModalOpen] = useState(false)
  const [savingProfile, setSavingProfile] = useState(false)
  const [rememberProfile, setRememberProfile] = useState(true)
  const [availableCoupons, setAvailableCoupons] = useState(POPULAR_COUPONS)
  const [attachedGift, setAttachedGift] = useState(() => {
    try {
      const raw = localStorage.getItem('laptopai_selected_gift')
      return raw ? JSON.parse(raw) : null
    } catch {
      return null
    }
  })

  useEffect(() => {
    getActiveCoupons()
      .then((list) => {
        if (Array.isArray(list) && list.length > 0) {
          setAvailableCoupons(
            list.map((c) => ({
              code: c.code,
              desc: c.description || `Giảm ${c.discountPercent}%`,
              minOrder: c.minOrder || 0,
              discountPercent: c.discountPercent,
            }))
          )
        }
      })
      .catch(() => {})

    // Tự động điền mã Voucher mà khách vừa chọn từ Vòng Quay May Mắn / Kho Voucher
    const savedCoupon = localStorage.getItem('laptopai_selected_coupon')
    if (savedCoupon && !couponCode) {
      setCouponCode(savedCoupon)
      localStorage.removeItem('laptopai_selected_coupon')
      validateCoupon(savedCoupon, total)
        .then((data) => {
          setCouponData(data)
          setCouponCode(data.code)
        })
        .catch(() => {})
    }
  }, [total])

  // Tự động điền thông tin khách hàng từ hồ sơ & đơn hàng đã đặt/thanh toán gần nhất của đúng tài khoản đang đăng nhập
  useEffect(() => {
    if (!user) return
    if (user.fullName) {
      setFullName((prev) => prev || user.fullName)
    }
    const savedPhone = user.phone || user.lastOrderPhone || ''
    if (savedPhone) {
      setPhone((prev) => prev || savedPhone)
    }
    const savedAddr = user.addresses?.[0] || user.lastOrderAddress || ''
    if (savedAddr) {
      setAddress((prev) => prev || savedAddr)
    }
    if (user.lastPaymentMethod) {
      setPaymentMethod((prev) => prev || user.lastPaymentMethod)
    }

    let active = true
    getMyOrders()
      .then((orders) => {
        if (!active || !Array.isArray(orders) || orders.length === 0) return
        // Ưu tiên lấy thông tin từ đơn hàng đã thanh toán hoặc đơn gần nhất của khách hàng
        const paidOrLatest =
          orders.find((o) => o.paymentStatus === 'paid' || o.status === 'delivered') ||
          orders[0]
        if (!paidOrLatest) return
        if (paidOrLatest.customerName) {
          setFullName((prev) => prev || paidOrLatest.customerName)
        }
        if (paidOrLatest.phone) {
          setPhone((prev) => prev || paidOrLatest.phone)
        }
        if (paidOrLatest.shippingAddress) {
          setAddress((prev) => prev || paidOrLatest.shippingAddress)
        }
        if (paidOrLatest.paymentMethod) {
          setPaymentMethod(paidOrLatest.paymentMethod)
        }
      })
      .catch(() => {})

    return () => {
      active = false
    }
  }, [user])

  const handleSaveCustomerInfo = async () => {
    if (!fullName.trim() && !phone.trim() && !address.trim()) {
      addToast('Vui lòng nhập ít nhất họ tên, số điện thoại hoặc địa chỉ để lưu', 'warning')
      return
    }
    setSavingProfile(true)
    try {
      const updated = await updateProfile({
        fullName: fullName.trim() || user?.fullName,
        phone: phone.trim() || user?.phone,
        address: address.trim() || user?.addresses?.[0]
      })
      if (setUser) {
        setUser(prev => ({
          ...prev,
          fullName: updated.fullName,
          phone: updated.phone,
          addresses: updated.addresses
        }))
      }
      addToast('Đã lưu thông tin khách hàng vào hồ sơ thành công!', 'success')
    } catch (err) {
      addToast('Không thể cập nhật hồ sơ khách hàng. Vui lòng thử lại.', 'error')
    } finally {
      setSavingProfile(false)
    }
  }

  if (placedOrder && !qrModalOpen) {
    return (
      <div className="page-container py-16 flex flex-col items-center justify-center text-center min-h-[55vh]">
        <div className="flex h-20 w-20 items-center justify-center rounded-3xl bg-amber-50 dark:bg-amber-950/60 border border-amber-200 dark:border-amber-800/60 mb-5 text-amber-600 dark:text-amber-400">
          <QrCode className="h-10 w-10" />
        </div>
        <h2 className="text-2xl font-black text-slate-900 dark:text-white">
          Đơn hàng #{placedOrder.id} đang chờ thanh toán
        </h2>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400 max-w-md">
          Bạn đã đóng khung quét mã QR trước khi hoàn tất chuyển khoản. Đơn hàng vẫn được lưu ở trạng thái chờ thanh toán.
        </p>
        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          <button
            type="button"
            onClick={() => setQrModalOpen(true)}
            className="btn btn-primary inline-flex items-center gap-2 shadow-md shadow-indigo-500/20"
          >
            <QrCode className="h-4 w-4" /> Mở lại mã QR thanh toán
          </button>
          <Link to="/cart" className="btn btn-outline inline-flex items-center gap-2">
            Quay lại giỏ hàng
          </Link>
          <Link to="/orders" className="btn btn-ghost inline-flex items-center gap-2 text-slate-600 dark:text-slate-300">
            Xem đơn hàng của tôi <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </div>
    )
  }

  if (items.length === 0 && !placedOrder) {
    return (
      <div className="page-container py-16 flex flex-col items-center justify-center text-center min-h-[55vh]">
        <div className="flex h-20 w-20 items-center justify-center rounded-3xl bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-100 dark:border-indigo-800/60 mb-5 text-indigo-600 dark:text-indigo-400">
          <ShoppingCart className="h-10 w-10" />
        </div>
        <h2 className="text-2xl font-black text-slate-900 dark:text-white">Giỏ hàng của bạn đang trống</h2>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400 max-w-sm">
          Bạn cần chọn ít nhất một sản phẩm hoặc hoàn thành bộ PC 3D trước khi tiến hành thanh toán.
        </p>
        <Link to="/products" className="btn btn-primary mt-6 inline-flex items-center gap-2 shadow-md shadow-indigo-500/20">
          Khám phá sản phẩm ngay <ArrowRight className="h-4 w-4" />
        </Link>
      </div>
    )
  }

  const totalQty = items.reduce((s, x) => s + x.qty, 0)
  const discountAmount = couponData?.discountAmount || 0
  // Quy tắc chuẩn: 1 điểm = 1,000 VND khi áp dụng trừ tiền thanh toán (50 điểm = 50,000 VND)
  const pointsDiscount = usePoints && user?.points ? Math.min(user.points * 1000, total - discountAmount) : 0
  const finalTotal = Math.max(0, total - discountAmount - pointsDiscount)
  // Quy tắc tích điểm: 10.000 VND = 1 điểm (cộng khi đơn hàng hoàn thành: đã thanh toán & đã giao hàng)
  const expectedPointsEarned = Math.floor(finalTotal / 10000)

  const handleApplyCoupon = async (codeOverride) => {
    const code = (codeOverride || couponCode).trim()
    if (!code) return
    setCouponLoading(true)
    setCouponError('')
    setCouponData(null)
    try {
      const data = await validateCoupon(code, total)
      setCouponData(data)
      setCouponCode(data.code)
      addToast(`Áp dụng mã ${data.code} thành công — giảm ${data.discountPercent}%!`, 'success')
    } catch (e) {
      const detail = e?.response?.data?.detail
      let errStr = 'Mã không hợp lệ hoặc chưa đạt điều kiện tối thiểu'
      if (typeof detail === 'string') errStr = detail
      else if (Array.isArray(detail)) errStr = detail.map(d => d.msg || d.message || '').join(', ')
      else if (typeof detail === 'object' && detail !== null) errStr = detail.msg || detail.message || errStr
      setCouponError(errStr)
    } finally {
      setCouponLoading(false)
    }
  }

  const removeCoupon = () => {
    setCouponData(null)
    setCouponCode('')
    setCouponError('')
  }

  const onSubmit = async (e) => {
    e.preventDefault()
    const validationErrors = validate(phone, address)
    if (Object.keys(validationErrors).length > 0) {
      setErrors(validationErrors)
      addToast('Vui lòng kiểm tra lại số điện thoại và địa chỉ nhận hàng', 'warning')
      return
    }
    setErrors({})
    setLoading(true)

    try {
      const cleanPhone = phone.trim().replace(/\s/g, '')
      const giftNote = attachedGift ? `[Quà tặng kèm: ${attachedGift.title}]` : ''
      const combinedNote = [notes.trim(), giftNote].filter(Boolean).join(' • ')
      const payload = {
        fullName: fullName.trim() || user?.fullName || '',
        shippingAddress: address.trim(),
        phone: cleanPhone,
        paymentMethod,
        note: combinedNote,
        usePoints: usePoints ? (user?.points || 0) : 0,
        couponCode: couponData?.code || null,
        giftCode: attachedGift?.code || null,
        items: items.map(x => ({
          productId: typeof x.product.id === 'string' && /^\d+$/.test(x.product.id)
            ? parseInt(x.product.id, 10)
            : x.product.id,
          qty: x.qty,
          reservedQty: Number(x.reservedQty ?? x.qty ?? 0),
        }))
      }

      const order = await createOrder(payload)
      const checkedOutIds = items.map(x => String(x.product.id))
      if (selectedIds && allCartItems.length > items.length) {
        removeCheckedOut(checkedOutIds)
      } else {
        clear({ skipRestore: true })
      }
      invalidateProductsCache()
      window.dispatchEvent(new Event('productStockUpdated'))
      window.dispatchEvent(new Event('notificationsUpdated'))
      localStorage.removeItem('laptopai_selected_gift')

      if (setUser && order?.pointsUsed > 0) {
        setUser(prev => prev ? ({
          ...prev,
          points: Math.max(0, Number(prev.points || 0) - Number(order.pointsUsed || 0)),
        }) : prev)
      }

      // Auto update profile in DB if user opted in
      if (rememberProfile) {
        updateProfile({
          fullName: fullName.trim() || user?.fullName,
          phone: cleanPhone,
          address: address.trim()
        }).then(updated => {
          if (setUser) {
            setUser(prev => ({
              ...prev,
              fullName: updated.fullName,
              phone: updated.phone,
              addresses: updated.addresses
            }))
          }
        }).catch(() => {})
      }

      if (paymentMethod === 'cod') {
        addToast('Đặt hàng thành công! Đơn hàng COD của bạn đang được tiếp nhận.', 'success')
        nav('/orders', { state: { newOrderId: order.id, justOrdered: true } })
      } else {
        // Online payment: Show QR Code immediately
        setPlacedOrder(order)
        setQrModalOpen(true)
      }
    } catch (e) {
      let msg = 'Đặt hàng không thành công. Vui lòng kiểm tra lại thông tin.'
      const detail = e?.response?.data?.detail
      if (typeof detail === 'string') {
        msg = detail
      } else if (Array.isArray(detail)) {
        msg = detail.map(d => d.msg || d.message || JSON.stringify(d)).join(', ')
      } else if (typeof detail === 'object' && detail !== null) {
        msg = detail.msg || detail.message || JSON.stringify(detail)
      }
      addToast(msg, 'error')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page-container py-8 sm:py-10 max-w-6xl mx-auto">
      {/* ── Breadcrumb / Progress Steps ── */}
      <motion.div
        variants={fadeSlideUp}
        initial="hidden"
        animate="show"
        className="mb-8 flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-5"
      >
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-400 mb-1.5">
            <Link to="/cart" className="hover:text-indigo-600 dark:hover:text-indigo-400 transition-colors">Giỏ hàng</Link>
            <ChevronRight className="h-3.5 w-3.5" />
            <span className="text-indigo-600 dark:text-indigo-400 font-bold">Thanh toán & Giao hàng</span>
            <ChevronRight className="h-3.5 w-3.5" />
            <span>Hoàn tất đơn hàng</span>
          </div>
          <div className="flex items-center gap-2.5">
            <h1 className="text-2xl font-black text-slate-900 dark:text-white tracking-tight">Thanh toán</h1>
          </div>
        </div>

        <div className="flex items-center gap-2 text-xs font-medium text-slate-500 dark:text-slate-400">
          <Truck className="h-4 w-4 text-emerald-500" /> Miễn phí vận chuyển toàn quốc cho mọi đơn hàng
        </div>
      </motion.div>

      <div className="grid gap-8 lg:grid-cols-[1fr_420px] items-start">
        {/* ── LEFT COLUMN: Shipping & Payment ── */}
        <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="space-y-6">
          {/* Card 1: Thông tin người nhận */}
          <div className="card p-6 bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 shadow-sm rounded-3xl">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-5 pb-3 border-b border-slate-100 dark:border-slate-800">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 dark:bg-indigo-950/80 text-indigo-600 dark:text-indigo-400 font-bold text-sm">
                  1
                </div>
                <div>
                  <h2 className="text-base font-bold text-slate-900 dark:text-white">Thông tin giao nhận</h2>
                  <p className="text-xs text-slate-400">Địa chỉ và người nhận hàng trực tiếp</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleSaveCustomerInfo}
                  disabled={savingProfile}
                  className="flex items-center gap-1.5 text-xs font-bold text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/70 hover:bg-indigo-100 dark:hover:bg-indigo-900/60 px-3 py-1.5 rounded-xl border border-indigo-200 dark:border-indigo-800 transition-all shadow-xs"
                  title="Lưu thông tin hiện tại vào hồ sơ tài khoản"
                >
                  <Save className="h-3.5 w-3.5" />
                  <span>{savingProfile ? 'Đang lưu...' : 'Lưu vào hồ sơ KH'}</span>
                </button>
                {user && (
                  <span className="text-xs font-semibold text-slate-500 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 px-2.5 py-1 rounded-lg">
                    {user.email}
                  </span>
                )}
              </div>
            </div>

            <div className="space-y-4">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1.5">
                    <User className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" /> Họ tên người nhận
                  </label>
                  <input
                    className="input w-full"
                    value={fullName}
                    onChange={e => setFullName(e.target.value)}
                    placeholder="Nguyễn Văn A"
                  />
                </div>

                <div>
                  <label className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1.5">
                    <Phone className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" /> Số điện thoại <span className="text-rose-500">*</span>
                  </label>
                  <input
                    className={`input w-full ${errors.phone ? 'border-rose-400 bg-rose-50/50 dark:bg-rose-950/30' : ''}`}
                    value={phone}
                    onChange={e => { setPhone(e.target.value); setErrors(p => ({ ...p, phone: '' })) }}
                    placeholder="VD: 0912 345 678"
                    type="tel"
                  />
                  {errors.phone && <p className="mt-1.5 text-xs text-rose-500 font-medium">{errors.phone}</p>}
                </div>
              </div>

              <div>
                <label className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1.5">
                  <MapPin className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" /> Địa chỉ nhận hàng chi tiết <span className="text-rose-500">*</span>
                </label>
                <textarea
                  className={`input w-full resize-none ${errors.address ? 'border-rose-400 bg-rose-50/50 dark:bg-rose-950/30' : ''}`}
                  rows="2"
                  value={address}
                  onChange={e => { setAddress(e.target.value); setErrors(p => ({ ...p, address: '' })) }}
                  placeholder="Số nhà, ngõ/tên đường, phường/xã, quận/huyện, tỉnh/thành phố..."
                />
                {errors.address && <p className="mt-1.5 text-xs text-rose-500 font-medium">{errors.address}</p>}
              </div>

              <div>
                <label className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1.5">
                  <PenTool className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" /> Ghi chú giao hàng (Tùy chọn)
                </label>
                <input
                  className="input w-full"
                  value={notes}
                  onChange={e => setNotes(e.target.value)}
                  placeholder="Ví dụ: Giao giờ hành chính, gọi trước 15 phút..."
                />
              </div>

              {/* Save Customer Info Toolbar */}
              <div className="flex flex-wrap items-center justify-between gap-3 pt-3 border-t border-slate-100 dark:border-slate-800">
                <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-600 dark:text-slate-300">
                  <input
                    type="checkbox"
                    checked={rememberProfile}
                    onChange={e => setRememberProfile(e.target.checked)}
                    className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500 h-4 w-4"
                  />
                  <span>Ghi nhớ & lưu thông tin khách hàng vào hồ sơ</span>
                </label>
                
                <button
                  type="button"
                  onClick={handleSaveCustomerInfo}
                  disabled={savingProfile}
                  className="btn btn-outline btn-sm text-xs font-bold gap-1.5 border-indigo-200 dark:border-indigo-800 text-indigo-600 dark:text-indigo-400 hover:bg-indigo-50 dark:hover:bg-indigo-950/60"
                >
                  <Save className="h-3.5 w-3.5" />
                  {savingProfile ? 'Đang lưu...' : 'Lưu thông tin khách hàng'}
                </button>
              </div>
            </div>
          </div>

          {/* Card 2: Phương thức thanh toán */}
          <div className="card p-6 bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 shadow-sm rounded-3xl">
            <div className="flex items-center gap-2.5 mb-5 pb-3 border-b border-slate-100 dark:border-slate-800">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-50 dark:bg-indigo-950/80 text-indigo-600 dark:text-indigo-400 font-bold text-sm">
                2
              </div>
              <div>
                <h2 className="text-base font-bold text-slate-900 dark:text-white">Phương thức thanh toán</h2>
                <p className="text-xs text-slate-400">Chọn giải pháp thanh toán thuận tiện nhất cho bạn</p>
              </div>
            </div>

            <div className="space-y-3">
              {PAYMENT_METHODS.map(m => {
                const Icon = m.icon
                const isSelected = paymentMethod === m.value

                return (
                  <label
                    key={m.value}
                    onClick={() => setPaymentMethod(m.value)}
                    className={`flex items-start gap-3.5 p-4 rounded-2xl border-2 cursor-pointer transition-all ${
                      isSelected
                        ? 'border-indigo-600 bg-indigo-50/40 dark:bg-indigo-950/40 ring-2 ring-indigo-500/20 shadow-sm'
                        : 'border-slate-200 dark:border-slate-700/80 bg-white dark:bg-slate-800/60 hover:border-slate-300 dark:hover:border-slate-600'
                    }`}
                  >
                    <input
                      type="radio"
                      name="payment"
                      value={m.value}
                      checked={isSelected}
                      onChange={() => setPaymentMethod(m.value)}
                      className="mt-1 accent-indigo-600"
                    />

                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 shadow-sm">
                      <Icon className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
                    </div>

                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-bold text-slate-900 dark:text-white">{m.label}</span>
                        {m.badge && (
                          <span className={`rounded-md border px-1.5 py-0.5 text-[10px] font-extrabold ${m.badgeCls}`}>
                            {m.badge}
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
                        {m.desc}
                      </p>
                    </div>

                    {isSelected && (
                      <div className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-indigo-600 text-white shadow-sm">
                        <Check className="h-3.5 w-3.5" />
                      </div>
                    )}
                  </label>
                )
              })}
            </div>

            {paymentMethod === 'bank' && (
              <div className="mt-3 flex items-start gap-2.5 rounded-xl border border-amber-200 dark:border-amber-800/70 bg-amber-50/90 dark:bg-amber-950/40 px-3.5 py-2.5 text-xs text-amber-800 dark:text-amber-300 leading-relaxed">
                <ShieldCheck className="h-4 w-4 text-amber-600 dark:text-amber-400 shrink-0 mt-0.5" />
                <span>
                  <b>Lưu ý hệ thống Demo KLTN:</b> Website phục vụ trình diễn Khóa luận Tốt nghiệp — vui lòng không chuyển khoản giá trị lớn; mọi giao dịch kiểm thử sẽ được hoàn lại.
                </span>
              </div>
            )}
          </div>
        </motion.div>

        {/* ── RIGHT COLUMN: Order Summary & Action ── */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, ease: EASE_PREMIUM, delay: 0.15 }}
          className="space-y-5 lg:sticky lg:top-24"
        >
          {/* Summary Box */}
          <div className="card p-6 bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 shadow-sm rounded-3xl">
            {/* Header: Items Count */}
            <div className="flex items-center justify-between pb-4 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                Đơn hàng ({totalQty} sản phẩm)
              </h3>
              <Link to="/cart" className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline">
                Sửa giỏ hàng
              </Link>
            </div>

            {/* Items List */}
            <div className="divide-y divide-slate-100 dark:divide-slate-800/80 max-h-64 overflow-y-auto my-3 pr-1">
              {items.map(x => {
                const fallbackImg = getProductFallbackImage(x.product)
                const imgUrl = x.product.imageUrls?.[0] || x.product.image || (x.product.images && x.product.images[0]) || fallbackImg

                return (
                  <div key={x.product.id} className="py-3 flex items-center gap-3">
                    <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200/80 dark:border-slate-700 overflow-hidden p-1">
                      <img
                        src={imgUrl}
                        alt={x.product.name}
                        className="h-full w-full object-contain"
                        onError={(e) => {
                          if (e.currentTarget.src !== fallbackImg) e.currentTarget.src = fallbackImg
                        }}
                      />
                    </div>

                    <div className="flex-1 min-w-0">
                      <p className="truncate text-xs font-bold text-slate-900 dark:text-white" title={x.product.name}>
                        {x.product.name}
                      </p>
                      <p className="text-[11px] text-slate-400 mt-0.5">
                        {formatPrice(x.product.price)} × <span className="font-bold text-slate-600 dark:text-slate-300">{x.qty}</span>
                      </p>
                    </div>

                    <span className="text-xs font-black text-slate-900 dark:text-white shrink-0">
                      {formatPrice(Number(x.product.price || 0) * x.qty)}
                    </span>
                  </div>
                )
              })}
            </div>

            {/* Voucher Section */}
            <div className="border-t border-slate-100 dark:border-slate-800 pt-4 mb-4">
              <label className="flex items-center gap-1.5 text-xs font-bold text-slate-700 dark:text-slate-300 mb-2">
                <Tag className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" /> Mã ưu đãi / Voucher giảm giá
              </label>

              {!couponData ? (
                <div className="space-y-2">
                  <div className="flex gap-2">
                    <input
                      className="input flex-1 text-xs uppercase font-bold"
                      value={couponCode}
                      onChange={e => { setCouponCode(e.target.value.toUpperCase()); setCouponError('') }}
                      placeholder="Nhập mã ưu đãi..."
                      onKeyDown={e => e.key === 'Enter' && handleApplyCoupon()}
                    />
                    <button
                      type="button"
                      onClick={() => handleApplyCoupon()}
                      disabled={couponLoading || !couponCode.trim()}
                      className="btn btn-outline btn-sm px-4 shrink-0 text-xs font-bold"
                    >
                      {couponLoading ? 'Đang kiểm tra...' : 'Áp dụng'}
                    </button>
                  </div>

                  {/* Suggestion Pills from DB Coupons */}
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {availableCoupons.map(c => (
                      <button
                        key={c.code}
                        type="button"
                        onClick={() => handleApplyCoupon(c.code)}
                        className="rounded-lg border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 px-2 py-1 text-[10px] font-bold text-slate-600 dark:text-slate-300 hover:border-indigo-400 hover:text-indigo-600 transition-colors cursor-pointer"
                        title={c.desc}
                      >
                        +{c.code}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="flex items-center justify-between rounded-xl border border-emerald-200 dark:border-emerald-800/80 bg-emerald-50/80 dark:bg-emerald-950/60 p-3">
                  <div className="flex items-center gap-2">
                    <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-emerald-600 text-white font-bold text-xs">
                      %
                    </div>
                    <div>
                      <p className="text-xs font-black text-emerald-800 dark:text-emerald-200">{couponData.code}</p>
                      <p className="text-[11px] text-emerald-600 dark:text-emerald-400">{couponData.description}</p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={removeCoupon}
                    className="p-1 text-emerald-600 hover:text-rose-600 transition-colors"
                    title="Gỡ bỏ mã"
                  >
                    <X className="h-4 w-4" />
                  </button>
                </div>
              )}

              {couponError && <p className="mt-2 text-xs text-rose-500 font-medium">{couponError}</p>}

              {/* Quà tặng hiện vật kèm đơn từ Vòng Quay May Mắn */}
              {attachedGift && (
                <div className="mt-3 flex items-center justify-between rounded-xl border border-indigo-200 dark:border-indigo-800 bg-indigo-50/70 dark:bg-indigo-950/40 p-2.5">
                  <div className="text-xs min-w-0 pr-2">
                    <span className="font-extrabold text-indigo-700 dark:text-indigo-300 block">
                      🎁 {attachedGift.title}
                    </span>
                    <span className="text-[11px] text-slate-500 dark:text-slate-400">
                      Quà tặng miễn phí đính kèm phiếu xuất kho đơn hàng
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setAttachedGift(null)
                      localStorage.removeItem('laptopai_selected_gift')
                    }}
                    className="p-1 text-slate-400 hover:text-rose-500 cursor-pointer"
                    title="Gỡ quà tặng"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              )}
            </div>

            {/* Calculations Breakdown */}
            <div className="border-t border-slate-100 dark:border-slate-800 pt-4 space-y-2.5 text-xs">
              <div className="flex justify-between text-slate-500 dark:text-slate-400">
                <span>Tạm tính hàng hóa:</span>
                <span className="font-semibold text-slate-900 dark:text-white">{formatPrice(total)}</span>
              </div>

              {discountAmount > 0 && (
                <div className="flex justify-between text-emerald-600 dark:text-emerald-400 font-semibold">
                  <span>Khuyến mãi ({couponData.discountPercent}%):</span>
                  <span>-{formatPrice(discountAmount)}</span>
                </div>
              )}

              {user && (user.points || 0) > 0 && (
                <div className="flex justify-between items-center text-indigo-600 dark:text-indigo-400 pt-1">
                  <label className="flex items-center gap-1.5 cursor-pointer font-semibold">
                    <input
                      type="checkbox"
                      className="accent-indigo-600 rounded"
                      checked={usePoints}
                      onChange={e => setUsePoints(e.target.checked)}
                    />
                    Dùng {user.points} điểm tích lũy (1đ = 1,000đ)
                  </label>
                  {usePoints && <span className="font-bold">-{formatPrice(pointsDiscount)}</span>}
                </div>
              )}

              {expectedPointsEarned > 0 && (
                <div className="flex justify-between items-center text-amber-600 dark:text-amber-400 pt-0.5">
                  <span className="flex items-center gap-1 font-medium">
                    <Sparkles className="h-3.5 w-3.5" /> Điểm thưởng tích lũy khi hoàn tất đơn (10.000đ = 1đ):
                  </span>
                  <span className="font-bold">+{expectedPointsEarned.toLocaleString('vi-VN')} điểm</span>
                </div>
              )}

              <div className="flex justify-between text-slate-500 dark:text-slate-400">
                <span>Phí vận chuyển:</span>
                <span className="font-bold text-emerald-600 dark:text-emerald-400">Miễn phí 100%</span>
              </div>

              <div className="flex justify-between items-baseline border-t border-slate-200 dark:border-slate-700/80 pt-3 text-slate-900 dark:text-white">
                <span className="text-sm font-bold">Tổng thanh toán:</span>
                <span className="text-2xl font-black text-indigo-600 dark:text-indigo-400">
                  {formatPrice(finalTotal)}
                </span>
              </div>
            </div>

            {/* Order Submit Button */}
            <button
              onClick={onSubmit}
              disabled={loading}
              className="btn btn-primary w-full justify-center py-3.5 text-base font-bold shadow-xl shadow-indigo-500/25 mt-5 active:scale-[0.99] transition-all disabled:opacity-60"
            >
              {loading ? (
                <span className="flex items-center gap-2">
                  <svg className="h-5 w-5 animate-spin" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                  Đang xử lý đơn hàng...
                </span>
              ) : (
                <span className="flex items-center gap-2">
                  Xác nhận & Đặt hàng ngay <ArrowRight className="h-4 w-4" />
                </span>
              )}
            </button>

            {/* Commitments */}
            <div className="mt-4 grid grid-cols-3 gap-2 border-t border-slate-100 dark:border-slate-800 pt-4 text-center text-[10px] text-slate-400">
              <div className="flex flex-col items-center gap-1">
                <ShieldCheck className="h-4 w-4 text-indigo-500" />
                <span>100% Chính hãng</span>
              </div>
              <div className="flex flex-col items-center gap-1">
                <Truck className="h-4 w-4 text-emerald-500" />
                <span>Giao hàng 2-3 ngày</span>
              </div>
              <div className="flex flex-col items-center gap-1">
                <Sparkles className="h-4 w-4 text-amber-500" />
                <span>Đổi mới 30 ngày</span>
              </div>
            </div>
          </div>
        </motion.div>
      </div>
      {/* VietQR Modal popup immediately on online checkout */}
      {qrModalOpen && placedOrder && (
        <VietQRModal
          isOpen={qrModalOpen}
          order={placedOrder}
          onClose={() => {
            setQrModalOpen(false)
            addToast(`Đơn hàng #${placedOrder.id} đang chờ thanh toán. Bạn có thể mở lại mã QR bất cứ lúc nào.`, 'info')
          }}
          onCancelled={() => {
            setQrModalOpen(false)
            setPlacedOrder(null)
            nav('/orders', { replace: true })
          }}
          onSuccess={(ord) => {
            setQrModalOpen(false)
            addToast('Xác nhận thanh toán thành công! Đang chuyển đến đơn hàng của bạn...', 'success')
            nav('/orders', { state: { newOrderId: ord?.id || placedOrder.id, justOrdered: true } })
          }}
        />
      )}
    </div>
  )
}
