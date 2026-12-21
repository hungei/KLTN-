import { useEffect, useMemo, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import AdminModal from '../../components/Admin/AdminModal.jsx'
import {
  ShoppingBag, ChevronDown, ChevronUp, MapPin, Phone,
  CheckCircle2, AlertCircle, Package, Search, Download, Printer, CreditCard,
  RefreshCw, ShieldCheck, AlertTriangle, Code, Check, X, FileCheck2, History
} from 'lucide-react'
import { getAdminOrders, updateOrderStatus } from '../../services/admin.service.js'
import {
  getAdminSepayTransactions,
  getAdminPaymentAuditLogs,
  resolveSepayTransaction,
  runSepayReconciliation,
  getSepayConnectionStatus,
  simulateSepayWebhookForOrder
} from '../../services/payment.service.js'
import { formatPrice } from '../../utils/formatPrice.js'
import { AdminLayout } from './Dashboard.jsx'
import { fadeSlideUp, slideFromRight } from '../../utils/motion.js'
import { useToast } from '../../context/ToastContext.jsx'
import api from '../../services/api.js'
import InvoiceModal from '../../components/InvoiceModal/InvoiceModal.jsx'

const PAYMENT_BADGES = {
  cod:   { cls: 'bg-emerald-100 text-emerald-800 border border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800', label: 'COD' },
  bank:  { cls: 'bg-indigo-100 text-indigo-800 border border-indigo-200 dark:bg-indigo-950/60 dark:text-indigo-300 dark:border-indigo-800',   label: 'SePay / VietQR' },
  momo:  { cls: 'bg-pink-100 text-pink-800 border border-pink-200 dark:bg-pink-950/60 dark:text-pink-300 dark:border-pink-800',       label: 'MoMo' },
  vnpay: { cls: 'bg-blue-100 text-blue-800 border border-blue-200 dark:bg-blue-950/60 dark:text-blue-300 dark:border-blue-800',       label: 'VNPay' },
}

const PAYMENT_STATUS_META = {
  paid:            { cls: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300 border border-emerald-300 dark:border-emerald-800', label: 'PAID (Đã TT)' },
  partially_paid:  { cls: 'bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300 border border-amber-300 dark:border-amber-800',         label: 'Thiếu tiền' },
  review_required: { cls: 'bg-rose-100 text-rose-800 dark:bg-rose-950/70 dark:text-rose-300 border border-rose-300 dark:border-rose-800',               label: 'Cần kiểm tra' },
  unpaid:          { cls: 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400 border border-slate-200 dark:border-slate-700',           label: 'Chưa TT' },
}

const VERIFICATION_STATUS_META = {
  matched_paid:           { cls: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300', label: 'Khớp 100% (PAID)' },
  partially_paid:         { cls: 'bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300',         label: 'Thanh toán thiếu' },
  overpaid_review:        { cls: 'bg-purple-100 text-purple-800 dark:bg-purple-950/70 dark:text-purple-300',     label: 'Thanh toán thừa' },
  unmatched_order:        { cls: 'bg-rose-100 text-rose-800 dark:bg-rose-950/70 dark:text-rose-300',             label: 'Sai / Không rõ mã đơn' },
  cancelled_order_review: { cls: 'bg-red-100 text-red-800 dark:bg-red-950/70 dark:text-red-300',                 label: 'Đơn đã hủy (Cần KT)' },
  account_mismatch:       { cls: 'bg-orange-100 text-orange-800 dark:bg-orange-950/70 dark:text-orange-300',     label: 'Sai TK nhận' },
  ignored_transfer_out:   { cls: 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400',            label: 'Tiền ra (Bỏ qua)' },
  resolved_manual:        { cls: 'bg-sky-100 text-sky-800 dark:bg-sky-950/70 dark:text-sky-300',                 label: 'Đã xử lý thủ công' },
}

const STATUS_TABS = [
  { value: '',           label: 'Tất cả' },
  { value: 'pending',    label: 'Chờ xử lý' },
  { value: 'processing', label: 'Đang xử lý' },
  { value: 'shipped',    label: 'Đang giao' },
  { value: 'delivered',  label: 'Đã giao' },
  { value: 'cancelled',  label: 'Đã hủy' },
]

const STATUS_OPTIONS = [
  { value: 'pending',    label: 'Chờ xử lý' },
  { value: 'processing', label: 'Đang xử lý' },
  { value: 'shipped',    label: 'Đang giao' },
  { value: 'delivered',  label: 'Đã giao' },
  { value: 'cancelled',  label: 'Đã hủy' },
]

function truncate(str, len = 36) {
  if (!str) return '—'
  return str.length > len ? str.slice(0, len) + '…' : str
}

function OrderRow({ order, onStatusChange }) {
  const [expanded, setExpanded] = useState(false)
  const [updating, setUpdating] = useState(false)
  const [localStatus, setLocalStatus] = useState(order.status || 'pending')
  const [showInvoice, setShowInvoice] = useState(false)

  const handleStatusChange = async (newStatus) => {
    setUpdating(true)
    try {
      const res = await updateOrderStatus(order.id, newStatus)
      setLocalStatus(newStatus)
      onStatusChange(order.id, newStatus, res)
      window.dispatchEvent(new Event('notificationsUpdated'))
    } catch {
      // ignore
    } finally {
      setUpdating(false)
    }
  }

  const createdDate = order.createdAt
    ? new Date(order.createdAt).toLocaleDateString('vi-VN')
    : '—'

  const payMeta = PAYMENT_STATUS_META[order.paymentStatus || 'unpaid'] || PAYMENT_STATUS_META.unpaid
  const paymentCode = order.paymentCode || `DH${String(order.id).padStart(6, '0')}`

  return (
    <>
      <tr
        className="cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors"
        onClick={() => setExpanded(e => !e)}
      >
        <td className="font-mono text-xs font-bold text-slate-700 dark:text-slate-300">
          <div>#{order.id}</div>
          <div className="text-[10px] text-indigo-600 dark:text-cyan-400">{paymentCode}</div>
        </td>
        <td className="text-sm font-semibold text-slate-900 dark:text-slate-100">
          {order.userFullName || (order.userId ? `Khách #${order.userId}` : '—')}
        </td>
        <td className="text-sm text-slate-600 dark:text-slate-300">{order.phone || '—'}</td>
        <td
          className="max-w-[150px] truncate text-sm text-slate-600 dark:text-slate-300"
          title={order.shippingAddress}
        >
          {truncate(order.shippingAddress, 26)}
        </td>
        <td className="text-sm font-mono font-bold text-indigo-600 dark:text-cyan-400">
          {order.totalPrice ? formatPrice(order.totalPrice) : '—'}
        </td>
        <td className="text-xs font-semibold">
          {(() => {
            const pb = PAYMENT_BADGES[order.paymentMethod] || { cls: 'bg-slate-100 text-slate-700', label: order.paymentMethod?.toUpperCase() || 'COD' }
            return (
              <div className="flex flex-col items-start gap-1">
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${pb.cls}`}>
                  {pb.label}
                </span>
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${payMeta.cls}`}>
                  {payMeta.label}
                </span>
              </div>
            )
          })()}
        </td>
        <td className="text-sm text-slate-800 dark:text-slate-200">{(order.items || []).length}</td>
        <td onClick={e => e.stopPropagation()}>
          <select
            value={localStatus}
            onChange={e => handleStatusChange(e.target.value)}
            disabled={updating}
            className="input py-1 px-2 text-xs h-8 w-36"
            onClick={e => e.stopPropagation()}
          >
            {STATUS_OPTIONS.map(s => (
              <option key={s.value} value={s.value}>{s.label}</option>
            ))}
          </select>
        </td>
        <td className="text-xs text-slate-500 dark:text-slate-400">{createdDate}</td>
        <td>
          <span className="text-slate-400">
            {expanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </span>
        </td>
      </tr>

      {/* Expanded detail row */}
      <AnimatePresence>
        {expanded && (
          <tr>
            <td colSpan={10} className="p-0">
              <motion.div
                variants={slideFromRight}
                initial="hidden"
                animate="show"
                exit="exit"
                className="border-t border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/70 px-6 py-4"
              >
                <div className="mb-3 flex flex-wrap items-center gap-4 text-xs sm:text-sm">
                  {order.phone && (
                    <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
                      <Phone className="h-3.5 w-3.5" /> {order.phone}
                    </span>
                  )}
                  {order.shippingAddress && (
                    <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
                      <MapPin className="h-3.5 w-3.5" /> {order.shippingAddress}
                    </span>
                  )}
                  <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
                    <CreditCard className="h-3.5 w-3.5 text-brand" /> Mã TT SePay: <strong className="font-mono">{paymentCode}</strong>
                  </span>
                  <span className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300">
                    Đã nhận: <strong className="font-mono text-emerald-600 dark:text-emerald-400">{formatPrice(order.paidAmount || 0)}</strong> / <strong className="font-mono">{formatPrice(order.totalPrice || 0)}</strong>
                  </span>
                </div>
                {(order.note || order.notes) && (
                  <div className="mb-4 text-sm text-slate-600 dark:text-slate-300 bg-white dark:bg-slate-900 p-3 rounded-lg border border-slate-200 dark:border-slate-800">
                    <span className="font-semibold text-slate-900 dark:text-white">Ghi chú:</span> {order.note || order.notes}
                  </div>
                )}
                {(order.items || []).length > 0 ? (
                  <div className="space-y-2">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-400 mb-2">
                      Danh sách sản phẩm
                    </p>
                    {order.items.map((item, idx) => (
                      <div key={idx} className="flex items-center justify-between rounded-xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 px-4 py-2.5">
                        <div className="flex items-center gap-3">
                          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-slate-100 dark:bg-slate-800">
                            <Package className="h-4 w-4 text-slate-400" />
                          </div>
                          <div>
                            <p className="text-sm font-medium text-slate-900 dark:text-white">{item.productName || `Sản phẩm #${item.productId}`}</p>
                            <p className="text-xs text-slate-500 dark:text-slate-400">
                              {item.unitPrice ? formatPrice(item.unitPrice) : ''} × {item.qty || 1}
                            </p>
                          </div>
                        </div>
                        <p className="text-sm font-semibold text-brand">
                          {item.subtotal ? formatPrice(item.subtotal) : formatPrice(Number(item.unitPrice || 0) * Number(item.qty || 1))}
                        </p>
                      </div>
                    ))}
                    <div className="flex justify-between items-center pt-2 mt-2">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation()
                          setShowInvoice(true)
                        }}
                        className="btn btn-outline btn-sm gap-1.5 bg-white dark:bg-slate-900 text-brand border-brand-200 dark:border-indigo-500/30 hover:bg-brand-50 dark:hover:bg-indigo-500/15 shadow-xs"
                      >
                        <Printer className="h-3.5 w-3.5" /> Xem & In hóa đơn VAT
                      </button>
                      <p className="text-sm font-bold text-slate-900 dark:text-white">
                        Tổng: <span className="text-brand">{formatPrice(order.totalPrice || 0)}</span>
                      </p>
                    </div>
                  </div>
                ) : (
                  <p className="text-sm text-slate-500 dark:text-slate-400">Không có thông tin sản phẩm.</p>
                )}
              </motion.div>
            </td>
          </tr>
        )}
      </AnimatePresence>

      <InvoiceModal
        isOpen={showInvoice}
        onClose={() => setShowInvoice(false)}
        order={order}
      />
    </>
  )
}

export default function ManageOrder() {
  const [orders,  setOrders]  = useState([])
  const [loading, setLoading] = useState(true)
  const [tab,     setTab]     = useState('')
  const [search,  setSearch]  = useState('')
  const [orderPage, setOrderPage] = useState(1)
  const ORDERS_PER_PAGE = 20
  const [viewMode, setViewMode] = useState('orders') // 'orders' | 'sepay_tx' | 'audit_logs'

  // SePay Transactions & Reconciliation states
  const [sepayTxs, setSepayTxs] = useState([])
  const [txLoading, setTxLoading] = useState(false)
  const [txStatusFilter, setTxStatusFilter] = useState('all')
  const [reconciling, setReconciling] = useState(false)
  const [reconcileSummary, setReconcileSummary] = useState(null)
  const [auditLogs, setAuditLogs] = useState([])
  const [connStatus, setConnStatus] = useState(null)
  const [simOrderId, setSimOrderId] = useState('')
  const [simulating, setSimulating] = useState(false)
  const [rawJsonModalTx, setRawJsonModalTx] = useState(null)
  const [resolveModalTx, setResolveModalTx] = useState(null)
  const [resolveForm, setResolveForm] = useState({ action: 'approve_order_payment', targetOrderId: '', reason: '' })
  const [resolving, setResolving] = useState(false)

  const { addToast } = useToast()

  const loadOrders = () => {
    setLoading(true)
    getAdminOrders()
      .then(setOrders)
      .finally(() => setLoading(false))
  }

  const loadSepayData = async () => {
    setTxLoading(true)
    try {
      const [txRes, logsRes, connRes] = await Promise.all([
        getAdminSepayTransactions(),
        getAdminPaymentAuditLogs(),
        getSepayConnectionStatus(),
      ])
      setSepayTxs(txRes?.items || [])
      setAuditLogs(Array.isArray(logsRes) ? logsRes : [])
      setConnStatus(connRes || null)
    } catch {
      // ignore
    } finally {
      setTxLoading(false)
    }
  }

  const handleSimulateWebhook = async (targetId) => {
    const oid = Number(targetId || simOrderId)
    if (!oid) {
      addToast('Vui lòng nhập Mã đơn hàng (Order ID) cần bắn Webhook SePay', 'warning')
      return
    }
    setSimulating(true)
    try {
      const res = await simulateSepayWebhookForOrder({ orderId: oid })
      addToast(
        `Đã gửi gói tin Webhook SePay HMAC-SHA256 cho Đơn #${oid} (SePay ID #${res?.simulatedPayload?.id}) -> Trạng thái: ${res?.webhookResponse?.paymentStatus?.toUpperCase()}`,
        'success'
      )
      await Promise.all([loadOrders(), loadSepayData()])
    } catch (e) {
      addToast(e?.response?.data?.detail || 'Giả lập Webhook thất bại', 'error')
    } finally {
      setSimulating(false)
    }
  }

  useEffect(() => {
    loadOrders()
    loadSepayData()
  }, [])

  const handleStatusChange = (orderId, newStatus, apiRes) => {
    setOrders(prev => prev.map(o => o.id === orderId ? {
      ...o,
      status: newStatus,
      paymentStatus: apiRes?.paymentStatus || (newStatus === 'delivered' ? 'paid' : o.paymentStatus),
      pointsEarned: apiRes?.pointsEarned ?? o.pointsEarned,
    } : o))
    if (newStatus === 'delivered' && apiRes?.pointsEarned > 0) {
      addToast(`Đơn #${orderId} đã hoàn thành! Hệ thống đã tự động cộng +${apiRes.pointsEarned.toLocaleString('vi-VN')} điểm thưởng (10.000đ = 1đ) cho khách hàng.`, 'success')
    } else {
      addToast(`Đã cập nhật trạng thái đơn #${orderId} sang "${newStatus}"`, 'info')
    }
  }

  const handleRunReconcile = async () => {
    setReconciling(true)
    try {
      const summary = await runSepayReconciliation()
      setReconcileSummary(summary)
      await Promise.all([loadOrders(), loadSepayData()])
      addToast(
        `Đối soát hoàn tất: ${summary.totalTransactions} giao dịch (${summary.matchedPaidCount} khớp PAID, ${summary.unmatchedOrderCount} chưa rõ đơn).`,
        'success'
      )
    } catch (e) {
      addToast(e?.response?.data?.detail || 'Đối soát thất bại', 'error')
    } finally {
      setReconciling(false)
    }
  }

  const handleManualResolveSubmit = async (e) => {
    e.preventDefault()
    if (!resolveModalTx) return
    if (!resolveForm.reason.trim()) {
      addToast('Vui lòng nhập lý do xử lý đối soát', 'warning')
      return
    }
    setResolving(true)
    try {
      await resolveSepayTransaction(resolveModalTx.id, {
        action: resolveForm.action,
        reason: resolveForm.reason.trim(),
        targetOrderId: resolveForm.targetOrderId ? Number(resolveForm.targetOrderId) : resolveModalTx.orderId,
      })
      addToast(`Đã xử lý giao dịch SePay #${resolveModalTx.sepayId} thành công`, 'success')
      setResolveModalTx(null)
      await Promise.all([loadOrders(), loadSepayData()])
    } catch (err) {
      addToast(err?.response?.data?.detail || 'Xử lý giao dịch thất bại', 'error')
    } finally {
      setResolving(false)
    }
  }

  const filtered = useMemo(() => {
    let result = tab ? orders.filter(o => o.status === tab) : [...orders]
    if (search) {
      const q = search.toLowerCase()
      result = result.filter(o =>
        o.phone?.toLowerCase().includes(q) ||
        o.shippingAddress?.toLowerCase().includes(q) ||
        o.paymentCode?.toLowerCase().includes(q) ||
        String(o.id).includes(q)
      )
    }
    // Luôn sắp xếp đơn mới nhất lên đầu
    return [...result].sort((a, b) => Number(b.id || 0) - Number(a.id || 0))
  }, [orders, tab, search])

  const totalOrderPages = Math.max(1, Math.ceil(filtered.length / ORDERS_PER_PAGE))
  const safeOrderPage = Math.min(orderPage, totalOrderPages)
  const paginatedOrders = useMemo(() => {
    const start = (safeOrderPage - 1) * ORDERS_PER_PAGE
    return filtered.slice(start, start + ORDERS_PER_PAGE)
  }, [filtered, safeOrderPage])

  const filteredTxs = useMemo(() => {
    let list = sepayTxs
    if (txStatusFilter !== 'all') {
      list = list.filter(t => t.verificationStatus === txStatusFilter)
    }
    if (search) {
      const q = search.toLowerCase()
      list = list.filter(t =>
        String(t.sepayId).includes(q) ||
        String(t.orderId || '').includes(q) ||
        (t.paymentCode || '').toLowerCase().includes(q) ||
        (t.content || '').toLowerCase().includes(q) ||
        (t.referenceCode || '').toLowerCase().includes(q)
      )
    }
    return list
  }, [sepayTxs, txStatusFilter, search])

  const tabCounts = useMemo(() =>
    STATUS_TABS.reduce((acc, t) => {
      acc[t.value] = t.value === '' ? orders.length : orders.filter(o => o.status === t.value).length
      return acc
    }, {}),
    [orders]
  )

  const handleExportCSV = async () => {
    try {
      const response = await api.get('/admin/orders/export-csv', { responseType: 'blob' })
      const url = URL.createObjectURL(new Blob([response.data]))
      const link = document.createElement('a')
      link.href = url
      link.download = `orders_${new Date().toISOString().slice(0,10)}.csv`
      link.click()
      URL.revokeObjectURL(url)
      addToast('Xuất CSV thành công', 'success')
    } catch {
      addToast('Xuất CSV thất bại', 'error')
    }
  }

  return (
    <AdminLayout>
      {/* Header */}
      <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="mb-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <p className="section-eyebrow">Quản trị Đơn hàng & Thanh toán SePay</p>
            <h1 className="section-title mt-0">Quản lý Đơn hàng & Đối soát Giao dịch</h1>
            <p className="text-slate-500 dark:text-slate-400 text-xs sm:text-sm">
              {orders.length} đơn hàng • {sepayTxs.length} giao dịch SePay Webhook đã ghi nhận
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            {/* Search */}
            <div className="relative flex-1 min-w-[220px] max-w-xs">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={e => setSearch(e.target.value)}
                placeholder="Tìm ID, Mã DH..., SĐT, nội dung CK..."
                className="input pl-9 w-full text-xs"
              />
            </div>
            <button
              type="button"
              onClick={handleRunReconcile}
              disabled={reconciling}
              className="btn btn-primary btn-sm gap-1.5 text-xs"
              title="Đối soát giao dịch với SePay API & kiểm tra lệch tiền"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${reconciling ? 'animate-spin' : ''}`} />
              <span>{reconciling ? 'Đang đối soát...' : 'Đối soát SePay'}</span>
            </button>
            <button type="button" onClick={handleExportCSV} className="btn btn-outline btn-sm gap-1.5 text-xs">
              <Download className="h-3.5 w-3.5" /> Xuất CSV
            </button>
          </div>
        </div>
      </motion.div>

      {/* Main View Switcher: Đơn đặt hàng | Giao dịch SePay & Đối soát | Nhật ký Webhook (Audit Log) */}
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-1.5 shadow-2xs gap-1">
          <button
            type="button"
            onClick={() => setViewMode('orders')}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-extrabold transition-all cursor-pointer ${
              viewMode === 'orders'
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
            }`}
          >
            <ShoppingBag className="h-3.5 w-3.5" />
            <span>Danh sách Đơn hàng ({orders.length})</span>
          </button>
          <button
            type="button"
            onClick={() => { setViewMode('sepay_tx'); loadSepayData(); }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-extrabold transition-all cursor-pointer ${
              viewMode === 'sepay_tx'
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
            }`}
          >
            <FileCheck2 className="h-3.5 w-3.5" />
            <span>Giao dịch SePay & Đối soát ({sepayTxs.length})</span>
          </button>
          <button
            type="button"
            onClick={() => { setViewMode('audit_logs'); loadSepayData(); }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-extrabold transition-all cursor-pointer ${
              viewMode === 'audit_logs'
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
            }`}
          >
            <History className="h-3.5 w-3.5" />
            <span>Nhật ký Webhook & Kiểm toán ({auditLogs.length})</span>
          </button>
          <button
            type="button"
            onClick={() => { setViewMode('connection_health'); loadSepayData(); }}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-xs font-extrabold transition-all cursor-pointer ${
              viewMode === 'connection_health'
                ? 'bg-emerald-600 text-white shadow-sm'
                : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
            }`}
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Trạng thái Kết nối SePay & Backend</span>
          </button>
        </div>

        {reconcileSummary && (
          <div className="flex flex-wrap items-center gap-3 text-xs rounded-xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 px-3.5 py-2 text-emerald-800 dark:text-emerald-200">
            <ShieldCheck className="h-4 w-4 text-emerald-600 shrink-0" />
            <span>
              Đối soát gần nhất: <b>{reconcileSummary.matchedPaidCount}</b> khớp PAID •{' '}
              <b>{reconcileSummary.unmatchedOrderCount}</b> chưa rõ đơn •{' '}
              <b>{reconcileSummary.amountMismatchCount}</b> lệch tiền
            </span>
          </div>
        )}
      </div>

      {/* ══════════════════════════════════════════════════════════
          VIEW 1: ORDERS TABLE
      ══════════════════════════════════════════════════════════ */}
      {viewMode === 'orders' && (
        <>
          <motion.div
            variants={fadeSlideUp}
            initial="hidden"
            animate="show"
            className="mb-5 flex items-center gap-1 overflow-x-auto rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-1.5 shadow-sm"
          >
            {STATUS_TABS.map(t => {
              const active = tab === t.value
              const count  = tabCounts[t.value] || 0
              return (
                <button
                  key={t.value}
                  type="button"
                  onClick={() => setTab(t.value)}
                  className={`flex shrink-0 items-center gap-1.5 rounded-xl px-4 py-2 text-sm font-medium transition-all duration-150
                    ${active
                      ? 'bg-brand text-white shadow-md shadow-indigo-200 dark:shadow-none'
                      : 'text-slate-500 dark:text-slate-400 hover:bg-slate-50 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white'
                    }`}
                >
                  {t.label}
                  <span className={`rounded-full px-1.5 py-0.5 text-xs font-bold
                    ${active ? 'bg-white/20 text-white' : 'bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400'}`}>
                    {count}
                  </span>
                </button>
              )
            })}
          </motion.div>

          <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="card p-0 overflow-hidden overflow-x-auto bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
            {loading ? (
              <div className="space-y-3 p-6">
                {Array.from({ length: 5 }).map((_, i) => (
                  <div key={i} className="skeleton shimmer h-12 rounded-lg" />
                ))}
              </div>
            ) : filtered.length === 0 ? (
              <div className="flex flex-col items-center gap-3 py-16 text-slate-500">
                <ShoppingBag className="h-10 w-10 opacity-30" />
                <p className="text-sm">Không có đơn hàng nào.</p>
              </div>
            ) : (
              <table className="data-table w-full">
                <thead>
                  <tr>
                    <th>ID / Mã TT</th>
                    <th>Khách hàng</th>
                    <th>SĐT</th>
                    <th>Địa chỉ</th>
                    <th>Tổng tiền</th>
                    <th>PTTT / SePay</th>
                    <th>SP</th>
                    <th>Trạng thái</th>
                    <th>Ngày</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {paginatedOrders.map(order => (
                    <OrderRow
                      key={order.id}
                      order={order}
                      onStatusChange={handleStatusChange}
                    />
                  ))}
                </tbody>
              </table>
            )}
            {!loading && filtered.length > ORDERS_PER_PAGE && (
              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 dark:border-slate-800 px-5 py-3.5 text-xs text-slate-600 dark:text-slate-400">
                <span>
                  Hiển thị <b>{(safeOrderPage - 1) * ORDERS_PER_PAGE + 1}</b>–<b>{Math.min(safeOrderPage * ORDERS_PER_PAGE, filtered.length)}</b> trên tổng <b>{filtered.length}</b> đơn hàng (mới nhất trước)
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    disabled={safeOrderPage <= 1}
                    onClick={() => setOrderPage(p => Math.max(1, p - 1))}
                    className="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-40 cursor-pointer"
                  >
                    ← Trước
                  </button>
                  <span className="px-2 font-bold text-slate-900 dark:text-white">
                    Trang {safeOrderPage} / {totalOrderPages}
                  </span>
                  <button
                    type="button"
                    disabled={safeOrderPage >= totalOrderPages}
                    onClick={() => setOrderPage(p => Math.min(totalOrderPages, p + 1))}
                    className="rounded-lg border border-slate-200 dark:border-slate-700 px-3 py-1.5 font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-40 cursor-pointer"
                  >
                    Sau →
                  </button>
                </div>
              </div>
            )}
          </motion.div>
        </>
      )}

      {/* ══════════════════════════════════════════════════════════
          VIEW 2: SEPAY TRANSACTIONS & RECONCILIATION TABLE
      ══════════════════════════════════════════════════════════ */}
      {viewMode === 'sepay_tx' && (
        <div className="space-y-4">
          {/* Filter bar */}
          <div className="flex flex-wrap items-center gap-1.5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-2">
            {[
              { id: 'all',                    label: 'Tất cả giao dịch' },
              { id: 'matched_paid',           label: 'Khớp 100% (PAID)' },
              { id: 'partially_paid',         label: 'Thanh toán thiếu' },
              { id: 'overpaid_review',        label: 'Thanh toán thừa' },
              { id: 'unmatched_order',        label: 'Sai / Không rõ mã đơn' },
              { id: 'cancelled_order_review', label: 'Đơn đã hủy' },
              { id: 'ignored_transfer_out',   label: 'Tiền ra' },
            ].map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setTxStatusFilter(f.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                  txStatusFilter === f.id
                    ? 'bg-indigo-600 text-white'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>

          <div className="card p-0 overflow-hidden overflow-x-auto bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
            {txLoading ? (
              <div className="p-12 text-center text-xs text-slate-500">Đang tải danh sách giao dịch SePay...</div>
            ) : filteredTxs.length === 0 ? (
              <div className="p-14 text-center space-y-2 text-slate-500 dark:text-slate-400">
                <CreditCard className="h-10 w-10 mx-auto opacity-30" />
                <p className="text-sm font-bold text-slate-800 dark:text-slate-200">Chưa có giao dịch SePay nào trong bộ lọc này</p>
                <p className="text-xs">Khi SePay gửi Webhook về `/api/v1/payments/sepay/webhook`, toàn bộ giao dịch sẽ hiển thị tức thời tại đây.</p>
              </div>
            ) : (
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="bg-slate-50 dark:bg-slate-900/80 border-b border-slate-200 dark:border-slate-800 text-[11px] font-bold uppercase text-slate-500 dark:text-slate-400">
                    <th className="py-3.5 px-4">SePay ID / Mã NH</th>
                    <th className="py-3.5 px-4">Ngân hàng / Số TK</th>
                    <th className="py-3.5 px-4">Đơn hàng</th>
                    <th className="py-3.5 px-4">Tiền yêu cầu</th>
                    <th className="py-3.5 px-4">Tiền thực nhận</th>
                    <th className="py-3.5 px-4">Nội dung chuyển khoản</th>
                    <th className="py-3.5 px-4">Thời gian</th>
                    <th className="py-3.5 px-4">Trạng thái đối soát</th>
                    <th className="py-3.5 px-4 text-right">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {filteredTxs.map((tx) => {
                    const vMeta = VERIFICATION_STATUS_META[tx.verificationStatus] || {
                      cls: 'bg-slate-100 text-slate-700',
                      label: tx.verificationStatus,
                    }
                    const needsAttention = ['unmatched_order', 'partially_paid', 'overpaid_review', 'cancelled_order_review', 'account_mismatch'].includes(tx.verificationStatus)

                    return (
                      <tr key={tx.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors">
                        <td className="py-3.5 px-4 font-mono">
                          <div className="font-bold text-slate-900 dark:text-white">#{tx.sepayId}</div>
                          <div className="text-[10px] text-slate-400">{tx.referenceCode || '—'}</div>
                        </td>
                        <td className="py-3.5 px-4">
                          <div className="font-bold text-slate-900 dark:text-white">{tx.gateway}</div>
                          <div className="font-mono text-[11px] text-slate-500">{tx.accountNumber}</div>
                        </td>
                        <td className="py-3.5 px-4 font-mono">
                          {tx.orderId ? (
                            <div>
                              <span className="font-bold text-indigo-600 dark:text-cyan-400">Đơn #{tx.orderId}</span>
                              <span className="block text-[10px] text-slate-400">{tx.paymentCode}</span>
                            </div>
                          ) : (
                            <span className="text-rose-500 font-semibold">Chưa ghép đơn</span>
                          )}
                        </td>
                        <td className="py-3.5 px-4 font-mono font-semibold text-slate-700 dark:text-slate-300">
                          {tx.requiredAmount > 0 ? formatPrice(tx.requiredAmount) : '—'}
                        </td>
                        <td className="py-3.5 px-4 font-mono font-black">
                          <span className={tx.transferType === 'in' ? 'text-emerald-600 dark:text-emerald-400' : 'text-rose-500'}>
                            {tx.transferType === 'in' ? '+' : '-'}{formatPrice(tx.transferAmount)}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 max-w-[220px]">
                          <div className="font-mono text-slate-900 dark:text-white truncate" title={tx.content}>
                            {tx.content || '—'}
                          </div>
                          {tx.statusNote && (
                            <div className="text-[10px] text-slate-500 dark:text-slate-400 line-clamp-1 mt-0.5" title={tx.statusNote}>
                              {tx.statusNote}
                            </div>
                          )}
                          {tx.resolvedBy && (
                            <div className="text-[10px] text-sky-600 dark:text-sky-400 font-semibold mt-0.5">
                              Xử lý bởi {tx.resolvedBy}: "{tx.resolutionNote}"
                            </div>
                          )}
                        </td>
                        <td className="py-3.5 px-4 font-mono text-[11px] text-slate-500">
                          {tx.transactionDate}
                        </td>
                        <td className="py-3.5 px-4">
                          <span className={`inline-flex items-center px-2.5 py-1 rounded-full text-[11px] font-bold ${vMeta.cls}`}>
                            {vMeta.label}
                          </span>
                        </td>
                        <td className="py-3.5 px-4 text-right">
                          <div className="inline-flex items-center gap-1.5">
                            {needsAttention && (
                              <button
                                type="button"
                                onClick={() => {
                                  setResolveModalTx(tx)
                                  setResolveForm({
                                    action: 'approve_order_payment',
                                    targetOrderId: tx.orderId || '',
                                    reason: '',
                                  })
                                }}
                                className="px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-bold text-[11px] cursor-pointer"
                              >
                                Xử lý
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => setRawJsonModalTx(tx)}
                              className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-slate-500 hover:text-indigo-600 cursor-pointer"
                              title="Xem Raw Webhook Payload"
                            >
                              <Code className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            )}
          </div>
        </div>
      )}

      {/* ══════════════════════════════════════════════════════════
          VIEW 3: WEBHOOK & RECONCILIATION AUDIT LOGS
      ══════════════════════════════════════════════════════════ */}
      {viewMode === 'audit_logs' && (
        <div className="card p-0 overflow-hidden overflow-x-auto bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
          {auditLogs.length === 0 ? (
            <div className="p-12 text-center text-xs text-slate-500">Chưa có nhật ký kiểm toán thanh toán nào.</div>
          ) : (
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-900/80 border-b border-slate-200 dark:border-slate-800 text-[11px] font-bold uppercase text-slate-500 dark:text-slate-400">
                  <th className="py-3.5 px-4">ID</th>
                  <th className="py-3.5 px-4">Thời gian</th>
                  <th className="py-3.5 px-4">Sự kiện</th>
                  <th className="py-3.5 px-4">Người/Nguồn thực hiện</th>
                  <th className="py-3.5 px-4">SePay ID / Đơn hàng</th>
                  <th className="py-3.5 px-4">Chi tiết / Lý do</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {auditLogs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="py-3 px-4 font-mono text-slate-400">#{log.id}</td>
                    <td className="py-3 px-4 font-mono text-[11px] text-slate-500">
                      {new Date(log.createdAt).toLocaleString('vi-VN')}
                    </td>
                    <td className="py-3 px-4 font-mono font-bold text-indigo-600 dark:text-cyan-400">
                      {log.eventType}
                    </td>
                    <td className="py-3 px-4 font-semibold text-slate-800 dark:text-slate-200">
                      {log.actor}
                    </td>
                    <td className="py-3 px-4 font-mono">
                      {log.sepayId ? `SePay #${log.sepayId}` : '—'}{' '}
                      {log.orderId ? `• Đơn #${log.orderId}` : ''}
                    </td>
                    <td className="py-3 px-4 text-slate-600 dark:text-slate-300">
                      {log.reason}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}

      {/* ══════════════════════════════════════════════════════════
          VIEW 4: TRẠNG THÁI KẾT NỐI SEPAY & BACKEND + BẮN WEBHOOK TEST
      ══════════════════════════════════════════════════════════ */}
      {viewMode === 'connection_health' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {/* Card 1: Backend & PostgreSQL Status */}
            <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-5 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-extrabold uppercase tracking-wider text-slate-500">1. Backend & PostgreSQL DB</span>
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 px-2.5 py-0.5 text-[11px] font-bold">
                  ● ONLINE (Đồng bộ 100%)
                </span>
              </div>
              <p className="text-sm font-black text-slate-900 dark:text-white">
                FastAPI (:5000) ↔ PostgreSQL (:5432)
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Mọi giao dịch SePay được lưu đồng thời vào bảng <code>sepay_transactions</code>, <code>payment_audit_logs</code>, <code>orders</code> trong PostgreSQL và <code>runtime_store.json</code>.
              </p>
            </div>

            {/* Card 2: SePay Webhook & HMAC-SHA256 */}
            <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-5 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-extrabold uppercase tracking-wider text-slate-500">2. SePay Webhook Receiver</span>
                <span className="inline-flex items-center gap-1 rounded-full bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 px-2.5 py-0.5 text-[11px] font-bold">
                  HMAC-SHA256 Ready
                </span>
              </div>
              <p className="text-sm font-black text-slate-900 dark:text-white">
                TK: {connStatus?.bankInfo?.accountName || 'VU HAI DANG'} ({connStatus?.bankInfo?.accountNumber || '0358893308'})
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Đã nhận: <b>{connStatus?.stats?.totalTransactions || sepayTxs.length}</b> gói tin Webhook • Khớp PAID: <b>{connStatus?.stats?.matchedPaidCount || 0}</b> đơn.
                {connStatus?.lastWebhookReceivedAt && (
                  <span className="block mt-1 font-mono text-[11px] text-emerald-600 dark:text-emerald-400">
                    Gói tin gần nhất: {new Date(connStatus.lastWebhookReceivedAt).toLocaleString('vi-VN')}
                  </span>
                )}
              </p>
            </div>

            {/* Card 3: SePay Cloud API / Ngrok Tunnel */}
            <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-5 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-extrabold uppercase tracking-wider text-slate-500">3. Kết nối Internet (Ngrok / API)</span>
                <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                  connStatus?.sepayApiReachable
                    ? 'bg-emerald-100 text-emerald-700'
                    : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                }`}>
                  {connStatus?.sepayApiReachable ? 'Cloud API Connected' : 'Local Docker Mode'}
                </span>
              </div>
              <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                {connStatus?.sepayApiNote || 'Để SePay Cloud trên Internet bắn Webhook tự động vào máy local của bạn khi chuyển tiền thật, cần bật đường hầm ngrok trỏ vào cổng 8080: "ngrok http 8080".'}
              </p>
            </div>
          </div>

        </div>
      )}

      {/* Modal: Xem Raw Webhook JSON */}
      <AnimatePresence>
        {rawJsonModalTx && (
          <AdminModal open onClose={() => setRawJsonModalTx(null)} backdropClassName="bg-black/70 backdrop-blur-sm">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="w-full max-w-xl max-h-[88dvh] overflow-y-auto rounded-2xl bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800 p-6 shadow-2xl"
              onClick={e => e.stopPropagation()}
            >
              <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100 dark:border-slate-800">
                <h3 className="text-sm font-black text-slate-900 dark:text-white">
                  Raw Webhook Payload — Giao dịch SePay #{rawJsonModalTx.sepayId}
                </h3>
                <button onClick={() => setRawJsonModalTx(null)} className="p-1 text-slate-400 hover:text-white">
                  <X className="h-4 w-4" />
                </button>
              </div>
              <pre className="rounded-xl bg-slate-950 text-emerald-400 p-4 font-mono text-xs overflow-auto max-h-96">
                {JSON.stringify(rawJsonModalTx.rawPayload, null, 2)}
              </pre>
            </motion.div>
          </AdminModal>
        )}
      </AnimatePresence>

      {/* Modal: Xử lý Đối soát Thủ công (Ghi nhận Audit Log: Người thực hiện, Thời gian, Lý do) */}
      <AnimatePresence>
        {resolveModalTx && (
          <AdminModal open onClose={() => setResolveModalTx(null)} backdropClassName="bg-black/70 backdrop-blur-sm">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.95 }}
              className="w-full max-w-md max-h-[88dvh] overflow-y-auto rounded-2xl bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800 p-6 shadow-2xl"
              onClick={e => e.stopPropagation()}
            >
              <div className="flex items-center justify-between pb-3 mb-4 border-b border-slate-100 dark:border-slate-800">
                <h3 className="text-base font-black text-slate-900 dark:text-white">
                  Xử lý Đối soát Giao dịch SePay #{resolveModalTx.sepayId}
                </h3>
                <button onClick={() => setResolveModalTx(null)} className="p-1 text-slate-400 hover:text-white">
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="mb-4 rounded-xl bg-slate-50 dark:bg-slate-900 p-3 text-xs space-y-1">
                <div>Số tiền thực nhận: <b className="font-mono text-emerald-600">{formatPrice(resolveModalTx.transferAmount)}</b></div>
                <div>Nội dung gốc (Không thể sửa): <b className="font-mono">{resolveModalTx.content}</b></div>
                <div>Trạng thái hiện tại: <b>{resolveModalTx.statusNote}</b></div>
              </div>

              <form onSubmit={handleManualResolveSubmit} className="space-y-4 text-xs">
                <div>
                  <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                    Hành động xử lý *
                  </label>
                  <select
                    value={resolveForm.action}
                    onChange={e => setResolveForm(f => ({ ...f, action: e.target.value }))}
                    className="input w-full text-xs"
                  >
                    <option value="approve_order_payment">Ghép đơn & Xác nhận Đơn hàng Đã Thanh Toán (PAID)</option>
                    <option value="mark_reviewed">Đánh dấu Đã kiểm tra / Hoàn tất đối soát</option>
                  </select>
                </div>

                {resolveForm.action === 'approve_order_payment' && (
                  <div>
                    <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                      Mã Đơn hàng (Order ID) cần ghép *
                    </label>
                    <input
                      type="number"
                      required
                      min="1"
                      value={resolveForm.targetOrderId}
                      onChange={e => setResolveForm(f => ({ ...f, targetOrderId: e.target.value }))}
                      placeholder="VD: 1"
                      className="input w-full text-xs font-mono"
                    />
                  </div>
                )}

                <div>
                  <label className="block font-bold text-slate-700 dark:text-slate-300 mb-1">
                    Lý do xử lý đối soát (Bắt buộc lưu Audit Log) *
                  </label>
                  <textarea
                    rows={3}
                    required
                    value={resolveForm.reason}
                    onChange={e => setResolveForm(f => ({ ...f, reason: e.target.value }))}
                    placeholder="VD: Khách ghi nhầm mã đơn trong nội dung chuyển khoản, đã đối chiếu biên lai FT..."
                    className="input w-full text-xs"
                  />
                </div>

                <div className="flex justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setResolveModalTx(null)} className="btn btn-ghost btn-sm text-xs">
                    Hủy
                  </button>
                  <button type="submit" disabled={resolving} className="btn btn-primary btn-sm text-xs">
                    {resolving ? 'Đang lưu...' : 'Xác nhận & Ghi Audit Log'}
                  </button>
                </div>
              </form>
            </motion.div>
          </AdminModal>
        )}
      </AnimatePresence>
    </AdminLayout>
  )
}
