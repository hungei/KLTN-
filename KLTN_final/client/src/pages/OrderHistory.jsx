import { useEffect, useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ShoppingBag, Package, MapPin, Phone, Clock,
  ChevronDown, ChevronUp, CheckCircle2, Truck,
  XCircle, RefreshCw, Printer, ShieldCheck, ShoppingCart, Check,
  Smartphone, CreditCard, ClipboardCheck,
  ChevronLeft, QrCode, AlertTriangle
} from 'lucide-react'
import { getMyOrders, cancelOrder } from '../services/order.service.js'
import { formatPrice } from '../utils/formatPrice.js'
import Loading from '../components/Loading/Loading.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { useCart } from '../context/CartContext.jsx'
import { fadeSlideUp } from '../utils/motion.js'
import InvoiceModal from '../components/InvoiceModal/InvoiceModal.jsx'
import VietQRModal from '../components/VietQRModal/VietQRModal.jsx'
import laptopImg from '../assets/images/laptop_hero.png'

const PAYMENT_STATUS_BADGES = {
  paid:            { label: 'Đã thanh toán (SePay)', cls: 'bg-emerald-100 dark:bg-emerald-950/70 text-emerald-700 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800' },
  partially_paid:  { label: 'Thanh toán một phần',   cls: 'bg-amber-100 dark:bg-amber-950/70 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-800' },
  review_required: { label: 'Chờ đối soát KT',       cls: 'bg-indigo-100 dark:bg-indigo-950/70 text-indigo-700 dark:text-indigo-300 border border-indigo-300 dark:border-indigo-800' },
  unpaid:          { label: 'Chờ thanh toán',        cls: 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700' },
}

const STATUS_MAP = {
  pending:    { label: 'Đã tiếp nhận',    cls: 'bg-amber-500 text-white',   pillCls: 'bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300 border-amber-200 dark:border-amber-800' },
  processing: { label: 'Đã xác nhận',     cls: 'bg-sky-500 text-white',     pillCls: 'bg-sky-100 dark:bg-sky-950/60 text-sky-800 dark:text-sky-300 border-sky-200 dark:border-sky-800' },
  shipped:    { label: 'Đang giao hàng',  cls: 'bg-blue-600 text-white',    pillCls: 'bg-blue-100 dark:bg-blue-950/60 text-blue-800 dark:text-blue-300 border-blue-200 dark:border-blue-800' },
  delivered:  { label: 'Đã giao hàng',    cls: 'bg-emerald-500 text-white', pillCls: 'bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800' },
  cancelled:  { label: 'Đã hủy đơn',      cls: 'bg-rose-500 text-white',    pillCls: 'bg-rose-100 dark:bg-rose-950/60 text-rose-800 dark:text-rose-300 border-rose-200 dark:border-rose-800' },
}

const PAYMENT_LABELS = {
  cod:   'Thanh toán khi nhận hàng (COD)',
  bank:  'Chuyển khoản Ngân hàng (VietQR Napas 247)',
  momo:  'Ví Điện tử MoMo',
  vnpay: 'Cổng thanh toán VNPAY-QR',
}

/**
 * 4-Step Visual Order Progress Tracker (Reference Image 4)
 * Dashed emerald border container, 4 milestone icons above cyan/blue check circles connected by horizontal line.
 */
function OrderProgressStepper({ status }) {
  const steps = [
    { key: 'pending',    label: 'Đã tiếp nhận',   icon: Smartphone },
    { key: 'processing', label: 'Đã xác nhận',    icon: CreditCard },
    { key: 'shipped',    label: 'Đang vận chuyển', icon: Truck },
    { key: 'delivered',  label: 'Đã giao hàng',   icon: ClipboardCheck },
  ]

  if (status === 'cancelled') {
    return (
      <div className="flex items-center gap-3 p-3.5 sm:p-4 rounded-xl bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-xs font-semibold text-rose-700 dark:text-rose-300">
        <XCircle className="h-5 w-5 shrink-0" />
        <div>
          <span className="font-bold block">Đơn hàng đã hủy</span>
          <span>Đơn hàng này đã được hủy theo yêu cầu. Bạn có thể đặt mua lại sản phẩm bất cứ lúc nào.</span>
        </div>
      </div>
    )
  }

  const orderIndex = {
    pending: 0,
    processing: 1,
    shipped: 2,
    delivered: 3,
  }[status] ?? 0

  return (
    <div className="rounded-xl border-2 border-dashed border-emerald-400/90 dark:border-emerald-500/70 bg-white dark:bg-slate-900 p-3.5 sm:p-6 transition-all">
      <div className="flex items-center justify-between mb-4 sm:mb-6">
        <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white">
          Theo dõi tiến trình đơn hàng
        </h4>
        <span className="text-[11px] font-bold text-emerald-600 dark:text-emerald-400 sm:hidden">
          {STATUS_MAP[status]?.label || 'Đang xử lý'}
        </span>
      </div>

      <div className="relative pt-1 sm:pt-2 pb-1">
        {/* Horizontal Connecting Line */}
        <div className="absolute left-[12.5%] right-[12.5%] top-[40px] sm:top-[48px] h-[2px] bg-slate-200 dark:bg-slate-700" />
        <div
          className="absolute left-[12.5%] top-[40px] sm:top-[48px] h-[2px] bg-sky-500 transition-all duration-500"
          style={{ width: `${(orderIndex / (steps.length - 1)) * 75}%` }}
        />

        <div className="grid grid-cols-4 relative z-10">
          {steps.map((st, idx) => {
            const isDone = idx <= orderIndex
            const Icon = st.icon
            return (
              <div key={st.key} className="flex flex-col items-center text-center px-0.5 sm:px-1">
                {/* Top Device/Action Icon */}
                <div className="mb-2 sm:mb-3 h-6 sm:h-7 flex items-center justify-center">
                  <Icon className={`h-4 w-4 sm:h-6 sm:w-6 transition-colors ${isDone ? 'text-slate-800 dark:text-slate-100' : 'text-slate-400 dark:text-slate-600'}`} />
                </div>

                {/* Cyan/Blue Circle with Checkmark */}
                <div
                  className={`flex h-6 w-6 sm:h-7 sm:w-7 items-center justify-center rounded-full text-[10px] sm:text-xs font-bold transition-all shadow-xs ${
                    isDone
                      ? 'bg-[#1da1f2] text-white ring-2 sm:ring-4 ring-sky-50 dark:ring-sky-950'
                      : 'bg-white dark:bg-slate-800 border-2 border-slate-300 dark:border-slate-700 text-slate-400'
                  }`}
                >
                  {isDone ? <Check className="h-3.5 w-3.5 stroke-[3]" /> : idx + 1}
                </div>

                {/* Step Label */}
                <span className={`mt-1.5 sm:mt-2.5 text-[10px] sm:text-xs font-semibold leading-tight line-clamp-2 ${isDone ? 'text-slate-800 dark:text-slate-100' : 'text-slate-400 dark:text-slate-500'}`}>
                  {st.label}
                </span>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}

function OrderItemCard({ order, onStatusChange, onRefreshOrders }) {
  const { user } = useAuth()
  const { addToast } = useToast()
  const { add } = useCart()
  const [showPurchaseDetail, setShowPurchaseDetail] = useState(false)
  const [showPaymentSummary, setShowPaymentSummary] = useState(false)
  const [showAllItems, setShowAllItems] = useState(false)
  const [cancelling, setCancelling] = useState(false)
  const [localStatus, setLocalStatus] = useState(order.status || 'pending')
  const [showInvoice, setShowInvoice] = useState(false)
  const [showQrModal, setShowQrModal] = useState(false)

  useEffect(() => {
    setLocalStatus(order.status || 'pending')
  }, [order.status])

  const meta = STATUS_MAP[localStatus] || STATUS_MAP.pending
  const payBadge = PAYMENT_STATUS_BADGES[order.paymentStatus || 'unpaid'] || PAYMENT_STATUS_BADGES.unpaid
  const isPaidOrPartial = order.paymentStatus === 'paid' || order.paymentStatus === 'partially_paid'
  const canCancel = (localStatus === 'pending' || localStatus === 'processing') && !isPaidOrPartial
  const canPayQr = order.paymentMethod !== 'cod' && localStatus !== 'cancelled' && order.paymentStatus !== 'paid'

  const handleCancel = async () => {
    if (!window.confirm(`Bạn có chắc chắn muốn hủy đơn hàng #${order.id}?`)) return
    setCancelling(true)
    try {
      const updated = await cancelOrder(order.id)
      setLocalStatus(updated.status)
      onStatusChange?.(order.id, updated.status)
      addToast('Đã hủy đơn hàng thành công', 'info')
    } catch (e) {
      addToast(e?.response?.data?.detail || 'Hủy đơn thất bại', 'error')
    } finally {
      setCancelling(false)
    }
  }

  const handleReorder = () => {
    if (!order.items || order.items.length === 0) return
    order.items.forEach(item => {
      add({
        id: item.productId,
        name: item.productName || `Sản phẩm #${item.productId}`,
        price: item.unitPrice,
      }, item.qty || 1)
    })
    addToast(`Đã thêm lại sản phẩm vào giỏ hàng`, 'success')
  }

  const createdDate = order.createdAt
    ? new Date(order.createdAt).toLocaleDateString('vi-VN', {
        day: '2-digit', month: 'short', year: 'numeric',
      })
    : 'Hôm nay'

  const totalItemsCount = (order.items || []).reduce((s, it) => s + (it.qty || 1), 0) || 1

  return (
    <>
      <motion.div
        variants={fadeSlideUp}
        className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-4 sm:p-5 shadow-xs flex flex-col h-full gap-3"
      >
        {/* Top Metadata Strip */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 sm:gap-3 pb-3 border-b border-slate-100 dark:border-slate-800 text-xs">
          <div className="flex flex-wrap items-center gap-2 sm:gap-4 text-slate-700 dark:text-slate-300">
            <span className="font-extrabold text-slate-900 dark:text-white">
              Mã đơn hàng #{order.id}
            </span>
            <span className="text-slate-300 dark:text-slate-700">|</span>
            <span className="text-slate-600 dark:text-slate-400">
              Ngày đặt: <b className="text-slate-900 dark:text-white font-semibold">{createdDate}</b>
            </span>
            <span className="text-slate-300 dark:text-slate-700">|</span>
            <span className="font-semibold text-slate-900 dark:text-white">
              {totalItemsCount} sản phẩm
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
            {order.paymentCode && (
              <span className="font-mono text-[10px] sm:text-[11px] font-bold px-2 py-0.5 sm:px-2.5 sm:py-1 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200">
                {order.paymentCode}
              </span>
            )}
            <span className={`inline-flex items-center px-2.5 py-0.5 sm:py-1 rounded-full text-[10px] sm:text-[11px] font-bold ${payBadge.cls}`}>
              {payBadge.label}
            </span>
            <span className={`inline-flex items-center px-2.5 sm:px-3.5 py-0.5 sm:py-1 rounded-full text-[10px] sm:text-xs font-bold shadow-2xs ${meta.cls}`}>
              {meta.label}
            </span>
            {canPayQr && (
              <button
                type="button"
                onClick={() => setShowQrModal(true)}
                className="inline-flex items-center gap-1 px-2.5 sm:px-3 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white text-[11px] sm:text-xs font-bold shadow-2xs cursor-pointer transition-colors"
              >
                <QrCode className="h-3.5 w-3.5" />
                <span>Thanh toán QR</span>
              </button>
            )}
            <button
              type="button"
              onClick={() => setShowInvoice(true)}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 text-[11px] sm:text-xs font-semibold text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 cursor-pointer transition-colors"
              title="Xem & In hóa đơn VAT"
            >
              <Printer className="h-3.5 w-3.5" />
              <span>Hóa đơn</span>
            </button>
          </div>
        </div>

        {/* Product Item Box (Thu gọn mặc định 1 sản phẩm để lưới 2 cột cân đối, bấm mở rộng xem đủ) */}
        {(() => {
          const allOrderItems = order.items || []
          const visibleItems = showAllItems ? allOrderItems : allOrderItems.slice(0, 1)
          const hiddenCount = Math.max(0, allOrderItems.length - 1)
          return (
            <div className="rounded-xl border border-slate-200/90 dark:border-slate-800 bg-slate-50/40 dark:bg-slate-800/30 p-3 sm:p-4 space-y-3 min-h-[126px] flex flex-col justify-between">
              {visibleItems.map((item, idx) => (
                <div
                  key={idx}
                  className="flex items-start sm:items-center justify-between gap-3 sm:gap-4 pb-3 border-b border-slate-100 dark:border-slate-800 last:border-b-0 last:pb-0"
                >
                  <div className="flex items-start sm:items-center gap-3 sm:gap-4 min-w-0 flex-1">
                    <div className="h-14 w-14 sm:h-16 sm:w-16 rounded-xl bg-white dark:bg-slate-800 p-1.5 sm:p-2 shrink-0 flex items-center justify-center border border-slate-200/70 dark:border-slate-700 overflow-hidden">
                      <img
                        src={item.imageUrl || laptopImg}
                        alt={item.productName}
                        onError={(e) => {
                          e.currentTarget.onerror = null
                          e.currentTarget.src = laptopImg
                        }}
                        className="max-h-full max-w-full object-contain"
                      />
                    </div>
                    <div className="space-y-0.5 sm:space-y-1 min-w-0 flex-1">
                      <h4 className="text-xs sm:text-sm font-bold text-slate-900 dark:text-white line-clamp-2">
                        {item.productName || `Thiết bị công nghệ #${item.productId}`}
                      </h4>
                      <div className="text-[11px] sm:text-xs text-slate-500 dark:text-slate-400 flex flex-wrap items-center gap-x-3 gap-y-0.5">
                        <div>Số lượng: <b className="text-slate-800 dark:text-slate-200">{item.qty || 1}</b></div>
                        <span className="hidden sm:inline text-slate-300 dark:text-slate-700">•</span>
                        <div>Cung cấp bởi: <b className="text-slate-800 dark:text-slate-200">AI Build Chính Hãng</b></div>
                      </div>
                    </div>
                  </div>

                  <div className="text-right shrink-0 pt-0.5 sm:pt-0">
                    <span className="text-xs sm:text-base font-black font-mono text-slate-900 dark:text-white block">
                      {formatPrice(item.unitPrice * (item.qty || 1))}
                    </span>
                    {item.qty > 1 && (
                      <span className="text-[10px] text-slate-400 block font-mono">
                        {formatPrice(item.unitPrice)}/cái
                      </span>
                    )}
                  </div>
                </div>
              ))}

              {hiddenCount > 0 && (
                <button
                  type="button"
                  onClick={() => setShowAllItems(v => !v)}
                  className="w-full pt-2 border-t border-slate-200/80 dark:border-slate-700/80 flex items-center justify-center gap-1.5 text-xs font-bold text-sky-600 dark:text-sky-400 hover:text-sky-700 dark:hover:text-sky-300 transition-colors cursor-pointer"
                >
                  {showAllItems ? (
                    <>
                      <span>Thu gọn danh sách sản phẩm</span>
                      <ChevronUp className="h-3.5 w-3.5" />
                    </>
                  ) : (
                    <>
                      <span>Xem thêm {hiddenCount} sản phẩm khác trong đơn ({allOrderItems.length} món)</span>
                      <ChevronDown className="h-3.5 w-3.5" />
                    </>
                  )}
                </button>
              )}
            </div>
          )
        })()}

        {/* Collapsible Row 1: Chi tiết nhận hàng (Detalle de la compra - Image 4) */}
        <div className="rounded-xl border border-slate-200/90 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
          <button
            type="button"
            onClick={() => setShowPurchaseDetail(v => !v)}
            className="w-full flex items-center justify-between px-4 py-3 text-xs sm:text-sm font-bold text-slate-900 dark:text-white hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors cursor-pointer"
          >
            <span>Chi tiết giao nhận hàng</span>
            {showPurchaseDetail ? <ChevronUp className="h-4 w-4 text-sky-500" /> : <ChevronDown className="h-4 w-4 text-sky-500" />}
          </button>
          <AnimatePresence>
            {showPurchaseDetail && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                className="px-4 pb-3.5 pt-1 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-300 space-y-1.5"
              >
                <div className="flex items-center gap-2">
                  <Phone className="h-3.5 w-3.5 text-sky-500" />
                  <span>Số điện thoại nhận hàng: <b>{order.phone || user?.phone || 'Đã xác thực'}</b></span>
                </div>
                <div className="flex items-start gap-2">
                  <MapPin className="h-3.5 w-3.5 text-sky-500 mt-0.5" />
                  <span>Địa chỉ giao hàng: <b>{order.shippingAddress || 'Nhận trực tiếp tại Showroom AI Build'}</b></span>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Collapsible Row 2: Tóm tắt thanh toán (Resumen de pago - Image 4) */}
        <div className="rounded-xl border border-slate-200/90 dark:border-slate-800 bg-white dark:bg-slate-900 overflow-hidden">
          <button
            type="button"
            onClick={() => setShowPaymentSummary(v => !v)}
            className="w-full flex items-center justify-between px-4 py-3 text-xs sm:text-sm font-bold text-slate-900 dark:text-white hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors cursor-pointer"
          >
            <span>Tóm tắt thanh toán</span>
            {showPaymentSummary ? <ChevronUp className="h-4 w-4 text-sky-500" /> : <ChevronDown className="h-4 w-4 text-sky-500" />}
          </button>
          <AnimatePresence>
            {showPaymentSummary && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: 'auto', opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                className="px-4 pb-3.5 pt-1 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-300 space-y-1.5"
              >
                <div className="flex justify-between">
                  <span>Phương thức thanh toán:</span>
                  <b className="text-slate-900 dark:text-white">{PAYMENT_LABELS[order.paymentMethod] || order.paymentMethod}</b>
                </div>
                <div className="flex justify-between">
                  <span>Phí vận chuyển:</span>
                  <b className="text-emerald-600">Miễn phí 100%</b>
                </div>
                <div className="flex justify-between pt-1 border-t border-slate-100 dark:border-slate-800 text-sm">
                  <span className="font-bold text-slate-900 dark:text-white">Tổng thanh toán:</span>
                  <span className="font-mono font-black text-blue-600 dark:text-cyan-400">{formatPrice(order.totalPrice || 0)}</span>
                </div>
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* 4-Step Visual Order Tracker + Quick Actions Footer (neo thẳng đáy cho mọi thẻ) */}
        <div className="mt-auto space-y-3">
          <OrderProgressStepper status={localStatus} />

          {/* Quick Actions Footer */}
          <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 pt-2">
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={handleReorder}
                className="flex-1 sm:flex-none inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-900 hover:bg-slate-800 text-white dark:bg-white dark:text-slate-900 transition-colors cursor-pointer"
              >
                <ShoppingCart className="h-3.5 w-3.5" />
                <span>Mua lại đơn này</span>
              </button>
              <Link
                to="/warranty"
                className="flex-1 sm:flex-none inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-semibold border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
              >
                <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" />
                <span>Tra cứu bảo hành</span>
              </Link>
            </div>

            {canCancel && (
              <button
                type="button"
                onClick={handleCancel}
                disabled={cancelling}
                className="text-xs font-semibold text-rose-600 hover:underline disabled:opacity-50 cursor-pointer text-center sm:text-right py-1"
              >
                {cancelling ? 'Đang xử lý...' : 'Yêu cầu hủy đơn hàng'}
              </button>
            )}
          </div>
        </div>
      </motion.div>

      <InvoiceModal
        isOpen={showInvoice}
        onClose={() => setShowInvoice(false)}
        order={order}
        currentUser={user}
      />
      {showQrModal && (
        <VietQRModal
          isOpen={showQrModal}
          order={order}
          onClose={() => {
            setShowQrModal(false)
            onRefreshOrders?.()
          }}
          onCancelled={(oid) => {
            setShowQrModal(false)
            setLocalStatus('cancelled')
            onStatusChange?.(oid, 'cancelled')
            onRefreshOrders?.()
          }}
          onSuccess={() => {
            setShowQrModal(false)
            onRefreshOrders?.()
          }}
        />
      )}
    </>
  )
}

export default function OrderHistory() {
  const { user } = useAuth()
  const [orders, setOrders] = useState(null)
  const [error, setError] = useState(null)
  const [statusFilter, setStatusFilter] = useState('all')
  const [currentPage, setCurrentPage] = useState(1)
  const ORDERS_PER_PAGE = 4

  const fetchOrders = () => {
    getMyOrders()
      .then(data => {
        setOrders(data || [])
        setError(null)
      })
      .catch(() => setError('Không thể tải danh sách đơn hàng. Vui lòng thử lại sau.'))
  }

  useEffect(() => {
    fetchOrders()
    const handleVisibility = () => {
      if (document.visibilityState === 'visible') {
        fetchOrders()
      }
    }
    const handleFocus = () => fetchOrders()
    window.addEventListener('focus', handleFocus)
    document.addEventListener('visibilitychange', handleVisibility)
    return () => {
      window.removeEventListener('focus', handleFocus)
      document.removeEventListener('visibilitychange', handleVisibility)
    }
  }, [])

  const handleStatusChange = (orderId, newStatus) => {
    setOrders(prev => (prev || []).map(o => o.id === orderId ? { ...o, status: newStatus } : o))
  }

  const filteredOrders = useMemo(() => {
    const list = orders ? [...orders].sort((a, b) => Number(b.id || 0) - Number(a.id || 0)) : []
    if (statusFilter === 'all') return list
    return list.filter(o => o.status === statusFilter)
  }, [orders, statusFilter])

  const totalPages = Math.max(1, Math.ceil(filteredOrders.length / ORDERS_PER_PAGE))
  const safePage = Math.min(currentPage, totalPages)
  const paginatedOrders = useMemo(() => {
    const start = (safePage - 1) * ORDERS_PER_PAGE
    return filteredOrders.slice(start, start + ORDERS_PER_PAGE)
  }, [filteredOrders, safePage])

  useEffect(() => {
    setCurrentPage(1)
  }, [statusFilter])

  if (!orders && !error) return <Loading />

  return (
    <div className="page-container max-w-7xl mx-auto py-6 sm:py-10 space-y-5 sm:space-y-6">
      {/* Header & Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold text-slate-500 dark:text-slate-400 mb-1">
            <Link to="/products" className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-slate-100 dark:bg-slate-800 text-sky-600 hover:bg-slate-200">
              <ChevronLeft className="h-3.5 w-3.5" />
            </Link>
            <span className="text-sky-600 dark:text-sky-400">Đơn hàng của tôi</span>
            <span>&gt;</span>
            <span className="text-slate-700 dark:text-slate-300">Lịch sử đặt hàng</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-black text-slate-900 dark:text-white tracking-tight">
            Đơn hàng của tôi
          </h1>
          <p className="text-xs sm:text-sm text-slate-500 dark:text-slate-400 mt-0.5">
            Quản lý và theo dõi tiến trình {orders?.length || 0} đơn hàng của bạn
          </p>
        </div>

        <button
          type="button"
          onClick={fetchOrders}
          className="inline-flex items-center justify-center gap-1.5 self-start sm:self-auto rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3.5 py-2 text-xs font-bold text-slate-700 dark:text-slate-200 hover:text-sky-600 hover:border-sky-300 dark:hover:border-sky-700 transition-colors cursor-pointer shadow-xs"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Làm mới trạng thái
        </button>
      </div>

      {/* Status Filter Tabs (Scrollable on Mobile) */}
      <div className="flex items-center gap-1.5 sm:gap-2 overflow-x-auto no-scrollbar pb-1">
        {[
          { id: 'all',        label: 'Tất cả đơn' },
          { id: 'pending',    label: 'Đã tiếp nhận' },
          { id: 'processing', label: 'Đã xác nhận' },
          { id: 'shipped',    label: 'Đang vận chuyển' },
          { id: 'delivered',  label: 'Đã giao hàng' },
          { id: 'cancelled',  label: 'Đã hủy' },
        ].map(tab => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setStatusFilter(tab.id)}
            className={`px-3 sm:px-4 py-1.5 sm:py-2 rounded-xl text-xs font-bold whitespace-nowrap transition-all cursor-pointer ${
              statusFilter === tab.id
                ? 'bg-sky-500 text-white shadow-2xs'
                : 'bg-white dark:bg-slate-800/80 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {filteredOrders.length === 0 ? (
        <div className="text-center py-12 sm:py-16 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 sm:p-8">
          <ShoppingBag className="h-12 w-12 text-slate-300 dark:text-slate-600 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-800 dark:text-slate-200">Chưa có đơn hàng nào</h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-sm mx-auto">
            Bạn chưa có đơn hàng nào trong mục này. Hãy khám phá các mẫu laptop và linh kiện PC chính hãng tại cửa hàng.
          </p>
          <Link to="/products" className="btn btn-primary btn-sm mt-5 text-xs font-bold px-5">
            Tiếp tục mua sắm
          </Link>
        </div>
      ) : (
        <div className="space-y-5">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 sm:gap-5 items-start">
            {paginatedOrders.map(order => (
              <OrderItemCard
                key={order.id}
                order={order}
                onStatusChange={handleStatusChange}
                onRefreshOrders={fetchOrders}
              />
            ))}
          </div>

          {totalPages > 1 && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-4 py-3 text-xs text-slate-600 dark:text-slate-400 shadow-2xs">
              <span>
                Hiển thị <b>{(safePage - 1) * ORDERS_PER_PAGE + 1}</b>–<b>{Math.min(safePage * ORDERS_PER_PAGE, filteredOrders.length)}</b> trên tổng <b>{filteredOrders.length}</b> đơn hàng
              </span>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  disabled={safePage <= 1}
                  onClick={() => { setCurrentPage(p => Math.max(1, p - 1)); window.scrollTo({ top: 0, behavior: 'smooth' }) }}
                  className="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-40 cursor-pointer"
                >
                  ← Trước
                </button>
                {Array.from({ length: totalPages }, (_, i) => i + 1)
                  .filter(p => p === 1 || p === totalPages || Math.abs(p - safePage) <= 1)
                  .map((p, idx, arr) => (
                    <React.Fragment key={p}>
                      {idx > 0 && p - arr[idx - 1] > 1 && <span className="px-1 text-slate-400">…</span>}
                      <button
                        type="button"
                        onClick={() => { setCurrentPage(p); window.scrollTo({ top: 0, behavior: 'smooth' }) }}
                        className={`h-8 min-w-[32px] px-2 rounded-lg font-bold transition-colors cursor-pointer ${
                          p === safePage
                            ? 'bg-sky-500 text-white shadow-2xs'
                            : 'border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300'
                        }`}
                      >
                        {p}
                      </button>
                    </React.Fragment>
                  ))}
                <button
                  type="button"
                  disabled={safePage >= totalPages}
                  onClick={() => { setCurrentPage(p => Math.min(totalPages, p + 1)); window.scrollTo({ top: 0, behavior: 'smooth' }) }}
                  className="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-40 cursor-pointer"
                >
                  Sau →
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
