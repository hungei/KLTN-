import React, { useEffect, useState, useCallback, useRef } from 'react'
import { createPortal } from 'react-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  X, Copy, CheckCircle2, ShieldCheck,
  RefreshCw, AlertTriangle, Download, HelpCircle, Loader2,
  Building2, UserCheck, CreditCard, Printer, FileCheck2, Sparkles, ArrowRight, ArrowLeft, Package,
  Clock, Link2, XCircle, QrCode
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useToast } from '../../context/ToastContext.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { formatPrice } from '../../utils/formatPrice.js'
import { getOrderPaymentInfo, pollOrderPaymentStatus } from '../../services/payment.service.js'
import { cancelOrder } from '../../services/order.service.js'
import InvoiceModal from '../InvoiceModal/InvoiceModal.jsx'
import sepayStaticQrImg from '../../assets/images/sepay_bank_qr.png'
import api from '../../services/api.js'

/**
 * VietQRModal — Cổng Thanh Toán Tự Động 100% qua SePay (Auto-Verify & Auto-Receipt)
 * - Giữ nguyên 100% ảnh QR tĩnh của tài khoản MB Bank đã liên kết SePay (VU HAI DANG - 035*****308).
 * - TUYỆT ĐỐI KHÔNG CÓ nút bấm thủ công "Tôi đã chuyển khoản".
 * - Tự động lắng nghe kết quả biến động số dư từ SePay (Webhook + Auto-Sync) mỗi 2.5 giây.
 * - Ngay khi phát hiện đã thanh toán đủ 100% (paymentStatus === 'paid'), tự động chuyển giao diện
 *   sang PHIẾU XÁC NHẬN ĐƠN HÀNG ĐÃ THANH TOÁN (Paid Order Receipt Voucher) kèm mã giao dịch SePay,
 *   chi tiết mặt hàng và nút xem/in Hóa đơn VAT điện tử.
 */
export default function VietQRModal({ isOpen, onClose, order, onSuccess, onCancelled }) {
  const { addToast } = useToast()
  const { user } = useAuth()
  const navigate = useNavigate()

  const INITIAL_TIME = 1800 // 30 phút cố định từ lúc tạo đơn hàng
  const [countdown, setCountdown] = useState(INITIAL_TIME)
  const [isExpired, setIsExpired] = useState(false)
  const [expiresAtMs, setExpiresAtMs] = useState(null)
  const [lastCheckedTime, setLastCheckedTime] = useState(() =>
    new Date().toLocaleTimeString('vi-VN', { hour12: false })
  )
  const [cancellingOrder, setCancellingOrder] = useState(false)

  // Dữ liệu thanh toán đồng bộ tự động từ Backend & SePay
  const [paymentInfo, setPaymentInfo] = useState(null)
  const [loadingInfo, setLoadingInfo] = useState(true)
  const [showFullInvoice, setShowFullInvoice] = useState(false)
  const [qrMode, setQrMode] = useState('dynamic') // 'dynamic' (tự điền số tiền & nội dung) | 'static' (ảnh QR gốc)
  const [dynamicQrFailed, setDynamicQrFailed] = useState(false)
  const [checkingManual, setCheckingManual] = useState(false)
  const successTriggeredRef = useRef(false)
  const lastPartialAmountRef = useRef(0)

  const orderId = order?.id

  // Tính mốc hết hạn cố định cho đơn hàng (ưu tiên expiresAt từ server, fallback createdAt + 30p, fallback localStorage)
  const resolveOrderExpiresAtMs = useCallback((infoObj) => {
    if (infoObj?.expiresAt) {
      const parsed = Date.parse(infoObj.expiresAt)
      if (!Number.isNaN(parsed)) return parsed
    }
    if (typeof infoObj?.remainingSeconds === 'number') {
      return Date.now() + Math.max(0, infoObj.remainingSeconds) * 1000
    }
    if (order?.createdAt) {
      const createdMs = Date.parse(order.createdAt)
      if (!Number.isNaN(createdMs)) return createdMs + INITIAL_TIME * 1000
    }
    const storageKey = `qr_expires_at_${orderId}`
    try {
      const saved = Number(localStorage.getItem(storageKey))
      if (saved && !Number.isNaN(saved)) return saved
      const fresh = Date.now() + INITIAL_TIME * 1000
      localStorage.setItem(storageKey, String(fresh))
      return fresh
    } catch {
      return Date.now() + INITIAL_TIME * 1000
    }
  }, [orderId, order?.createdAt])
  const defaultPaymentCode = order?.paymentCode || `DH${String(orderId || 1).padStart(6, '0')}`
  const paymentCode = paymentInfo?.paymentCode || defaultPaymentCode
  const transferContent = paymentInfo?.transferContent || order?.transferContent || `THANHTOAN ${paymentCode}`
  const requiredAmount = Math.round(Number(paymentInfo?.requiredAmount ?? order?.totalPrice ?? 0))
  const paidAmount = Math.round(Number(paymentInfo?.paidAmount ?? order?.paidAmount ?? 0))
  const remainingAmount = Math.max(0, requiredAmount - paidAmount)
  const paymentStatus = paymentInfo?.paymentStatus || order?.paymentStatus || 'unpaid'
  const amountToTransfer = Math.round(paymentStatus === 'partially_paid' ? remainingAmount : requiredAmount)

  // Ảnh QR Động chuẩn EMVCo VietQR Napas247 được tạo trực tiếp qua Proxy Bảo mật của Backend (template=qronly):
  // Luôn chờ dynamicQrUrl có chữ ký HMAC (exp/sig) từ /info để không bị 403 rồi rơi nhầm sang ảnh QR tĩnh.
  const rawBase = api.defaults?.baseURL || ''
  const apiBase = rawBase.startsWith('/') ? '' : (rawBase.replace(/\/api\/?$/, '') || (import.meta.env.PROD ? '' : 'http://localhost:5000'))
  const rawQrUrl = paymentInfo?.dynamicQrUrl || ''
  const dynamicQrSrc = rawQrUrl ? (rawQrUrl.startsWith('http') ? rawQrUrl : `${apiBase}${rawQrUrl}`) : ''

  const qrImageSrc = dynamicQrSrc && !dynamicQrFailed ? dynamicQrSrc : sepayStaticQrImg

  useEffect(() => {
    if (dynamicQrSrc) {
      setDynamicQrFailed(false)
    }
  }, [dynamicQrSrc])

  const latestTx = paymentInfo?.transactions?.[0] || null
  const sepayTxId = paymentInfo?.sepayId || latestTx?.sepayId || order?.sepayTransactionId || null
  const referenceCode = paymentInfo?.referenceCode || latestTx?.referenceCode || ''
  const paidAtStr = paymentInfo?.paidAt || paymentInfo?.transactionDate || latestTx?.transactionDate || order?.paidAt || ''

  const fetchFullPaymentInfo = useCallback(async () => {
    if (!orderId) return
    try {
      const info = await getOrderPaymentInfo(orderId)
      if (info) {
        setPaymentInfo(info)
        const expMs = resolveOrderExpiresAtMs(info)
        setExpiresAtMs(expMs)
        const rem = Math.max(0, Math.floor((expMs - Date.now()) / 1000))
        setCountdown(rem)
        setIsExpired(rem <= 0)
        if (info.paymentStatus === 'paid') {
          successTriggeredRef.current = true
        }
      }
    } catch {
      // Fallback sang thông tin sẵn có trên object order
    } finally {
      setLoadingInfo(false)
    }
  }, [orderId, resolveOrderExpiresAtMs])

  // Tự động kiểm tra biến động số dư từ SePay ngầm mỗi 3 giây
  const autoPollSePayBalance = useCallback(async (isForced = false) => {
    if (!orderId) return
    if (isForced) setCheckingManual(true)
    try {
      const statusData = await pollOrderPaymentStatus(orderId, isForced ? { force: true } : {})
      setLastCheckedTime(new Date().toLocaleTimeString('vi-VN', { hour12: false }))
      if (statusData) {
        setPaymentInfo((prev) => ({ ...(prev || {}), ...statusData }))
        if (statusData.expiresAt) {
          const parsed = Date.parse(statusData.expiresAt)
          if (!Number.isNaN(parsed)) setExpiresAtMs(parsed)
        }

        // Thông báo tự động khi phát hiện khách vừa chuyển khoản một phần
        if (
          statusData.paymentStatus === 'partially_paid' &&
          Number(statusData.paidAmount || 0) > lastPartialAmountRef.current
        ) {
          lastPartialAmountRef.current = Number(statusData.paidAmount || 0)
          addToast(
            `SePay vừa ghi nhận biến động +${formatPrice(statusData.paidAmount)}. Còn thiếu ${formatPrice(statusData.remainingAmount)}.`,
            'warning'
          )
          fetchFullPaymentInfo()
        }

        // Tự động chuyển sang Phiếu Đơn Hàng Đã Thanh Toán ngay khi SePay xác nhận đủ tiền
        if (statusData.paymentStatus === 'paid' && !successTriggeredRef.current) {
          successTriggeredRef.current = true
          addToast(
            `Thanh toán thành công! SePay đã xác nhận +${formatPrice(statusData.paidAmount)} cho đơn hàng ${statusData.paymentCode}.`,
            'success'
          )
          fetchFullPaymentInfo()
        } else if (isForced && statusData.paymentStatus !== 'paid') {
          addToast('Chưa ghi nhận giao dịch mới từ ngân hàng. Nếu bạn vừa chuyển khoản, vui lòng chờ vài giây rồi thử lại.', 'info')
        }
      }
    } catch {
      if (isForced) {
        addToast('Không thể kiểm tra lúc này, hệ thống sẽ tự thử lại sau 3 giây.', 'warning')
      }
    } finally {
      if (isForced) setCheckingManual(false)
    }
  }, [orderId, addToast, fetchFullPaymentInfo])

  useEffect(() => {
    if (!isOpen || !orderId) return
    successTriggeredRef.current = order?.paymentStatus === 'paid'
    lastPartialAmountRef.current = Number(order?.paidAmount || 0)

    // Chờ /info trả về mốc expiresAt chuẩn UTC và link QR động đã ký, tránh chớp "QR đã hết hạn" hoặc 403
    setLoadingInfo(true)
    setIsExpired(false)
    setExpiresAtMs(null)
    setDynamicQrFailed(false)
    setPaymentInfo(null)

    fetchFullPaymentInfo()
    if (order?.paymentStatus !== 'paid') {
      autoPollSePayBalance()
    }

    const pollInterval = setInterval(() => {
      if (!successTriggeredRef.current) {
        autoPollSePayBalance()
      }
    }, 3000)

    document.body.style.overflow = 'hidden'

    return () => {
      clearInterval(pollInterval)
      document.body.style.overflow = 'unset'
    }
  }, [isOpen, orderId, order?.paymentStatus, order?.paidAmount, fetchFullPaymentInfo, autoPollSePayBalance])

  // Đồng hồ đếm ngược bám chặt mốc expiresAtMs cố định — đóng mở nhiều lần hay reload đều không bị reset
  useEffect(() => {
    if (!isOpen || !expiresAtMs || paymentStatus === 'paid') return
    const tick = () => {
      const rem = Math.max(0, Math.floor((expiresAtMs - Date.now()) / 1000))
      setCountdown(rem)
      setIsExpired(rem <= 0)
    }
    tick()
    const timer = setInterval(tick, 1000)
    return () => clearInterval(timer)
  }, [isOpen, expiresAtMs, paymentStatus])

  if (!isOpen || !order) return null

  const copyToClipboard = (text, label) => {
    navigator.clipboard.writeText(String(text))
    addToast(`Đã sao chép ${label}: ${text}`, 'success')
  }

  const handleDownloadQR = () => {
    const link = document.createElement('a')
    link.href = qrImageSrc
    link.download = `SePay_MBBank_${paymentCode}.png`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    addToast('Đã tải ảnh QR ngân hàng SePay', 'info')
  }

  const handleCopyQrLink = () => {
    const fullUrl = dynamicQrSrc.startsWith('http')
      ? dynamicQrSrc
      : `${window.location.origin}${dynamicQrSrc}`
    navigator.clipboard.writeText(fullUrl)
    addToast('Đã sao chép đường dẫn mã QR thanh toán', 'success')
  }

  const handleCancelTransaction = async () => {
    if (!orderId) return
    if (!window.confirm(`Bạn có chắc chắn muốn hủy giao dịch đơn hàng #${orderId}?`)) return
    setCancellingOrder(true)
    try {
      await cancelOrder(orderId)
      addToast(`Đã hủy đơn hàng #${orderId} thành công`, 'info')
      if (onCancelled) onCancelled(orderId)
      else if (onClose) onClose()
    } catch (e) {
      addToast(e?.response?.data?.detail || 'Không thể hủy giao dịch lúc này', 'error')
    } finally {
      setCancellingOrder(false)
    }
  }

  const handleCloseModal = () => {
    if (paymentStatus === 'paid' && onSuccess) {
      onSuccess({ ...order, ...(paymentInfo || {}), paymentStatus: 'paid' })
      return
    }
    if (onClose) onClose()
  }

  const handleTrackOrder = () => {
    if (onSuccess) {
      onSuccess({ ...order, ...(paymentInfo || {}), paymentStatus: 'paid' })
      return
    }
    if (onClose) onClose()
    navigate('/orders', { state: { newOrderId: order.id, justOrdered: true } })
  }

  const minutes = Math.floor(countdown / 60)
  const seconds = countdown % 60
  const formattedCountdown = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
  const orderItems = order?.items || []
  const enrichOrderForInvoice = {
    ...order,
    paymentStatus,
    paymentCode,
    paidAmount: paidAmount || requiredAmount,
    paidAt: paidAtStr,
    sepayTransactionId: sepayTxId,
    referenceCode,
  }

  const modalContent = (
    <AnimatePresence>
      <div className="fixed inset-0 z-[99999] flex items-center justify-center p-3 sm:p-5 overflow-y-auto">
        {/* Backdrop — KHÔNG đóng modal ngoài ý muốn khi đang chờ quét QR */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-slate-950/75 backdrop-blur-sm"
          onClick={paymentStatus === 'paid' ? handleCloseModal : undefined}
        />

        {/* Payment Gateway / Paid Receipt Container */}
        <motion.div
          initial={{ opacity: 0, scale: 0.96, y: 12 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.96, y: 12 }}
          transition={{ duration: 0.25 }}
          className={`relative w-full ${
            paymentStatus === 'paid'
              ? 'max-w-4xl rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100'
              : 'max-w-[440px] rounded-2xl bg-white border border-slate-200/90 text-slate-800'
          } shadow-2xl z-10 overflow-hidden my-auto`}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Close button */}
          <button
            type="button"
            onClick={handleCloseModal}
            className="absolute right-3 top-3 rounded-full p-1.5 text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors cursor-pointer z-20"
            title="Đóng cửa sổ"
          >
            <X className="h-4 w-4" />
          </button>

          {/* ══════════════════════════════════════════════════════════════════════════════
              TRẠNG THÁI 1: ĐÃ NHẬN CHUYỂN TIỀN THÀNH CÔNG -> HIỂN THỊ PHIẾU ĐƠN HÀNG ĐÃ THANH TOÁN
          ══════════════════════════════════════════════════════════════════════════════ */}
          {paymentStatus === 'paid' ? (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.3 }}
              className="p-6 sm:p-8 space-y-6 bg-white dark:bg-slate-900"
            >
              {/* Top Paid Voucher Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b-2 border-dashed border-emerald-300 dark:border-emerald-800">
                <div className="flex items-center gap-3.5">
                  <div className="h-14 w-14 rounded-2xl bg-emerald-500 text-white flex items-center justify-center shadow-lg shadow-emerald-500/25 shrink-0">
                    <CheckCircle2 className="h-8 w-8" />
                  </div>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 dark:bg-emerald-950/90 text-emerald-700 dark:text-emerald-300 px-3 py-0.5 text-[11px] font-black uppercase tracking-wider border border-emerald-300 dark:border-emerald-700">
                        <Sparkles className="h-3 w-3" /> ĐÃ THANH TOÁN 100% QUA SEPAY
                      </span>
                      <span className="font-mono text-xs font-bold text-slate-500 dark:text-slate-400">
                        #{order.id} • {paymentCode}
                      </span>
                    </div>
                    <h2 className="text-xl sm:text-2xl font-black text-slate-900 dark:text-white tracking-tight mt-1">
                      PHIẾU XÁC NHẬN ĐƠN HÀNG ĐÃ THANH TOÁN
                    </h2>
                    <p className="text-xs text-slate-500 dark:text-slate-400">
                      Hệ thống SePay đã tự động ghi nhận biến động số dư và kích hoạt xuất kho cho đơn hàng của bạn.
                    </p>
                  </div>
                </div>

                {/* Digital Paid Stamp */}
                <div className="self-start sm:self-center shrink-0 rounded-xl border-2 border-emerald-600 dark:border-emerald-400 px-3.5 py-1.5 text-center rotate-[-2deg] bg-emerald-50/70 dark:bg-emerald-950/40">
                  <span className="block text-[9px] font-black uppercase tracking-widest text-emerald-700 dark:text-emerald-300">
                    XÁC THỰC TỰ ĐỘNG
                  </span>
                  <span className="block text-sm font-black font-mono text-emerald-600 dark:text-emerald-400">
                    ĐÃ THU TIỀN
                  </span>
                </div>
              </div>

              {/* 2-Column Receipt Details: Bank Transaction Info & Customer Delivery Info */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                  {/* Box 1: Chứng từ xác nhận đơn hàng hoàn thành của khách (Bảo mật tuyệt đối thông tin chủ TK) */}
                <div className="rounded-2xl bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-200/80 dark:border-emerald-800/70 p-4 space-y-2.5 text-xs">
                  <div className="font-extrabold text-emerald-800 dark:text-emerald-300 uppercase tracking-wider text-[11px] flex items-center gap-1.5 pb-1.5 border-b border-emerald-200/60 dark:border-emerald-800/60">
                    <FileCheck2 className="h-4 w-4" /> Chứng từ xác nhận đơn hàng đã hoàn thành
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500 dark:text-slate-400">Mã đơn hàng / Mã TT:</span>
                    <span className="font-mono font-black text-slate-900 dark:text-white">#{order.id} ({paymentCode})</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500 dark:text-slate-400">Mã đối soát SePay:</span>
                    <span className="font-mono font-bold text-indigo-600 dark:text-cyan-400">
                      {sepayTxId ? `#${sepayTxId}` : 'Đã đối soát tự động'}
                    </span>
                  </div>
                  {referenceCode && (
                    <div className="flex justify-between">
                      <span className="text-slate-500 dark:text-slate-400">Mã tham chiếu GD:</span>
                      <span className="font-mono font-bold text-slate-800 dark:text-slate-200">{referenceCode}</span>
                    </div>
                  )}
                  <div className="flex justify-between">
                    <span className="text-slate-500 dark:text-slate-400">Cổng thanh toán:</span>
                    <span className="font-bold text-emerald-700 dark:text-emerald-300">
                      SePay Auto-Verify • Bảo mật cấp cao
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500 dark:text-slate-400">Số tiền đã thanh toán:</span>
                    <span className="font-mono font-black text-sm text-emerald-600 dark:text-emerald-400">
                      {formatPrice(paidAmount || requiredAmount)}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500 dark:text-slate-400">Thời gian hoàn thành:</span>
                    <span className="font-mono text-slate-700 dark:text-slate-300">
                      {paidAtStr ? new Date(paidAtStr).toLocaleString('vi-VN') : new Date().toLocaleString('vi-VN')}
                    </span>
                  </div>
                </div>

                {/* Box 2: Thông tin người nhận & trạng thái đơn hàng */}
                <div className="rounded-2xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200/80 dark:border-slate-700/80 p-4 space-y-2.5 text-xs">
                  <div className="font-extrabold text-slate-700 dark:text-slate-200 uppercase tracking-wider text-[11px] flex items-center gap-1.5 pb-1.5 border-b border-slate-200 dark:border-slate-700">
                    <UserCheck className="h-4 w-4 text-indigo-500" /> Thông tin nhận hàng & Xuất kho
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500 dark:text-slate-400">Khách hàng:</span>
                    <span className="font-bold text-slate-900 dark:text-white">
                      {user?.fullName || user?.email || 'Khách hàng thành viên'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500 dark:text-slate-400">Số điện thoại:</span>
                    <span className="font-mono font-bold text-slate-900 dark:text-white">{order.phone || user?.phone || 'Đã xác thực'}</span>
                  </div>
                  <div className="flex justify-between gap-3">
                    <span className="text-slate-500 dark:text-slate-400 shrink-0">Địa chỉ giao:</span>
                    <span className="font-semibold text-slate-800 dark:text-slate-200 text-right line-clamp-2">
                      {order.shippingAddress || 'Giao tận nơi theo địa chỉ đơn hàng'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-500 dark:text-slate-400">Trạng thái xử lý:</span>
                    <span className="inline-flex items-center gap-1 font-bold text-sky-600 dark:text-sky-400">
                      Đã xác nhận • Đang đóng gói xuất kho
                    </span>
                  </div>
                </div>
              </div>

              {/* Order Items Table inside Paid Receipt */}
              {orderItems.length > 0 && (
                <div className="rounded-2xl border border-slate-200 dark:border-slate-800 overflow-hidden">
                  <div className="bg-slate-100/80 dark:bg-slate-800/80 px-4 py-2.5 text-xs font-extrabold text-slate-700 dark:text-slate-200 flex items-center justify-between">
                    <span className="flex items-center gap-1.5">
                      <Package className="h-4 w-4 text-indigo-500" /> Chi tiết sản phẩm trong phiếu đơn hàng ({orderItems.length} mặt hàng)
                    </span>
                    <span className="font-mono text-emerald-600 dark:text-emerald-400">ĐÃ THANH TOÁN ĐỦ</span>
                  </div>
                  <div className="divide-y divide-slate-100 dark:divide-slate-800 max-h-48 overflow-y-auto">
                    {orderItems.map((it, idx) => {
                      const sub = Number(it.subtotal || (Number(it.unitPrice || it.price || 0) * Number(it.qty || 1)))
                      return (
                        <div key={idx} className="px-4 py-2.5 flex items-center justify-between gap-4 text-xs bg-white dark:bg-slate-900">
                          <div className="min-w-0 flex-1">
                            <p className="font-bold text-slate-900 dark:text-white truncate">
                              {idx + 1}. {it.productName || it.name || `Sản phẩm #${it.productId}`}
                            </p>
                            <p className="text-[11px] text-slate-500 dark:text-slate-400">
                              Đơn giá: {formatPrice(it.unitPrice || it.price || 0)} × <b>{it.qty || 1}</b>
                            </p>
                          </div>
                          <span className="font-mono font-black text-slate-900 dark:text-white shrink-0">
                            {formatPrice(sub)}
                          </span>
                        </div>
                      )
                    })}
                  </div>
                  <div className="bg-slate-50 dark:bg-slate-800/50 px-4 py-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-700 dark:text-slate-300">
                      TỔNG TIỀN ĐÃ THANH TOÁN (ĐÃ BAO GỒM VAT):
                    </span>
                    <span className="text-lg font-black font-mono text-emerald-600 dark:text-emerald-400">
                      {formatPrice(paidAmount || requiredAmount)}
                    </span>
                  </div>
                </div>
              )}

              {/* Bottom Receipt Actions */}
              <div className="flex flex-col sm:flex-row items-center justify-end gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowFullInvoice(true)}
                  className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl border-2 border-indigo-600 dark:border-indigo-400 px-5 py-2.5 text-xs sm:text-sm font-extrabold text-indigo-600 dark:text-indigo-300 hover:bg-indigo-50 dark:hover:bg-indigo-950/50 transition-colors cursor-pointer"
                >
                  <Printer className="h-4 w-4" />
                  <span>Xem & In Phiếu Hóa Đơn VAT (A4)</span>
                </button>
                <button
                  type="button"
                  onClick={handleTrackOrder}
                  className="w-full sm:w-auto inline-flex items-center justify-center gap-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 px-6 py-2.5 text-xs sm:text-sm font-extrabold text-white shadow-lg shadow-emerald-600/25 transition-all cursor-pointer"
                >
                  <span>Theo dõi đơn hàng</span>
                  <ArrowRight className="h-4 w-4" />
                </button>
              </div>
            </motion.div>
          ) : (
            /* ══════════════════════════════════════════════════════════════════════════════
               TRẠNG THÁI 2: GIAO DIỆN THANH TOÁN QR SEPAY CHUẨN MẪU
            ══════════════════════════════════════════════════════════════════════════════ */
            <div className="p-5 sm:p-6 flex flex-col items-center space-y-3.5 text-slate-800 bg-white max-h-[92vh] overflow-y-auto">
              {/* Header: Icon + Title + Subtitle + Amount + Expiry Badge */}
              <div className="flex flex-col items-center text-center space-y-1.5 w-full pt-0.5">
                <div className="flex items-center gap-2">
                  <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-blue-600 text-white shadow-sm">
                    <QrCode className="h-4 w-4" />
                  </span>
                  <h3 className="text-base font-extrabold text-slate-900 tracking-tight">
                    Thanh toán QR SePay
                  </h3>
                </div>
                <p className="text-xs text-slate-500">
                  Thanh toán đơn hàng #{order.id} • AI BUILD
                </p>
                <div className="text-3xl font-black text-blue-600 tracking-tight pt-0.5">
                  {formatPrice(amountToTransfer)}
                </div>
                <div
                  className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold border ${
                    !loadingInfo && isExpired
                      ? 'bg-rose-50 text-rose-700 border-rose-200'
                      : 'bg-amber-50 text-amber-800 border-amber-200'
                  }`}
                >
                  <Clock className="h-3.5 w-3.5" />
                  <span>
                    {loadingInfo
                      ? 'Đang tải phiên QR...'
                      : isExpired
                        ? 'Mã QR đã hết hạn'
                        : `Hết hạn sau ${formattedCountdown}`}
                  </span>
                </div>
              </div>

              {/* Center QR Card */}
              <div className="w-full max-w-[270px] rounded-2xl border border-slate-200/90 bg-white p-4 shadow-xs flex flex-col items-center">
                {/* Top SePay Brand */}
                <div className="flex items-center gap-1.5 mb-2.5">
                  <span className="inline-flex h-5 w-5 items-center justify-center rounded-md bg-blue-600 text-white text-[10px] font-black">
                    S
                  </span>
                  <span className="text-base font-black tracking-tight text-blue-700">
                    SePay
                  </span>
                </div>

                {/* QR Image */}
                <div className="relative w-full aspect-square max-w-[210px] flex items-center justify-center">
                  {loadingInfo && !dynamicQrSrc ? (
                    <div className="flex flex-col items-center justify-center gap-2 text-slate-500">
                      <Loader2 className="h-7 w-7 animate-spin text-blue-600" />
                      <span className="text-[11px] font-semibold">Đang tạo mã QR động...</span>
                    </div>
                  ) : (
                    <img
                      src={qrImageSrc}
                      alt={`Mã QR Thanh Toán ${paymentCode}`}
                      className={`w-full h-full object-contain select-none transition-opacity ${
                        !loadingInfo && isExpired ? 'opacity-20 grayscale' : 'opacity-100'
                      }`}
                      onError={() => {
                        if (dynamicQrSrc) setDynamicQrFailed(true)
                      }}
                    />
                  )}
                  {!loadingInfo && isExpired && (
                    <div className="absolute inset-0 flex flex-col items-center justify-center text-center p-2">
                      <AlertTriangle className="h-7 w-7 text-rose-500 mb-1" />
                      <span className="text-xs font-extrabold text-rose-700">
                        Phiên QR đã hết hạn
                      </span>
                      <span className="text-[11px] text-slate-600 mt-0.5">
                        Vui lòng hủy và đặt lại đơn mới
                      </span>
                    </div>
                  )}
                </div>

                {/* Partner Strip */}
                <div className="mt-2.5 pt-2 border-t border-slate-100 w-full flex items-center justify-center gap-2 text-[10px] font-extrabold tracking-tight text-slate-500">
                  <span className="text-blue-700 italic">napas 247</span>
                  <span className="text-slate-300">|</span>
                  <span className="text-slate-700 uppercase">{paymentInfo?.bankCode || 'MBBank'}</span>
                  <span className="text-slate-300">|</span>
                  <span className="text-rose-600">VIETQR</span>
                </div>
              </div>

              {/* Copy QR Link & Download QR */}
              <div className="flex items-center justify-center gap-2">
                <button
                  type="button"
                  onClick={handleCopyQrLink}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition-colors cursor-pointer shadow-2xs"
                >
                  <Link2 className="h-3.5 w-3.5 text-slate-500" />
                  <span>Sao chép link QR</span>
                </button>
                <button
                  type="button"
                  onClick={handleDownloadQR}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 px-3 py-1.5 text-xs font-semibold text-slate-700 transition-colors cursor-pointer shadow-2xs"
                >
                  <Download className="h-3.5 w-3.5 text-slate-500" />
                  <span>Tải ảnh QR</span>
                </button>
              </div>

              {/* Transfer Details Box */}
              <div className="w-full rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800/80 p-3.5 space-y-2.5 text-xs">
                <div className="flex items-center justify-between gap-2 pb-2 border-b border-slate-200/70 dark:border-slate-700/70">
                  <span className="text-slate-500 dark:text-slate-400">Ngân hàng</span>
                  <span className="font-bold text-slate-900 dark:text-white text-right">
                    {paymentInfo?.bankCode || 'MBBank'} • Napas 247
                  </span>
                </div>
                <div className="flex items-center justify-between gap-2 pb-2 border-b border-slate-200/70 dark:border-slate-700/70">
                  <span className="text-slate-500 dark:text-slate-400">Số tài khoản</span>
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono font-bold text-slate-900 dark:text-white">
                      {paymentInfo?.accountNumber || 'Định danh tự động theo mã QR'}
                    </span>
                  </div>
                </div>
                <div className="flex items-center justify-between gap-2 pb-2 border-b border-slate-200/70 dark:border-slate-700/70">
                  <span className="text-slate-500 dark:text-slate-400">Chủ tài khoản</span>
                  <span className="font-bold text-slate-900 dark:text-white uppercase text-right">
                    {paymentInfo?.accountName || 'CỔNG THANH TOÁN ĐỊNH DANH AI BUILD'}
                  </span>
                </div>
                <div className="space-y-1.5 pt-0.5">
                  <span className="block text-[11px] text-slate-500 dark:text-slate-400">
                    Nội dung chuyển khoản (giữ nguyên để tự động xác nhận):
                  </span>
                  <div className="flex items-center justify-between gap-2 rounded-lg border border-amber-300 dark:border-amber-600/80 bg-amber-50 dark:bg-amber-950/60 px-3 py-2">
                    <span className="font-mono text-xs font-black text-amber-950 dark:text-amber-200 tracking-wide">
                      {transferContent}
                    </span>
                    <button
                      type="button"
                      onClick={() => copyToClipboard(transferContent, 'nội dung chuyển khoản')}
                      className="inline-flex items-center gap-1 rounded-md border border-amber-300 dark:border-amber-600 bg-white dark:bg-slate-900 hover:bg-amber-100/60 dark:hover:bg-slate-800 px-2.5 py-1 text-[11px] font-bold text-slate-800 dark:text-amber-200 transition-colors cursor-pointer shrink-0"
                    >
                      <Copy className="h-3 w-3" />
                      <span>Chép mã</span>
                    </button>
                  </div>
                </div>
              </div>

              {/* Live Auto-Reconcile Indicator */}
              <div className="flex items-center justify-center gap-1.5 text-[11px] text-slate-500 dark:text-slate-400">
                <span className="inline-block h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
                <span>
                  Đang tự động đối soát mỗi 3 giây • <b className="font-mono text-slate-700 dark:text-slate-200">{lastCheckedTime}</b>
                </span>
              </div>

              {/* Primary Action: Check Transaction Now */}
              <button
                type="button"
                disabled={checkingManual}
                onClick={() => autoPollSePayBalance(true)}
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-blue-600 hover:bg-blue-700 active:scale-[0.99] disabled:opacity-60 px-4 py-2.5 text-sm font-bold text-white shadow-sm transition-all cursor-pointer"
              >
                <RefreshCw className={`h-4 w-4 ${checkingManual ? 'animate-spin' : ''}`} />
                <span>{checkingManual ? 'Đang kiểm tra giao dịch...' : 'Kiểm tra giao dịch ngay'}</span>
              </button>

              {/* Secondary Row: Cancel Transaction | Go Back */}
              <div className="w-full grid grid-cols-2 gap-2.5">
                <button
                  type="button"
                  disabled={cancellingOrder || paymentStatus === 'partially_paid'}
                  onClick={handleCancelTransaction}
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-rose-200 bg-rose-50 hover:bg-rose-100 disabled:opacity-50 px-3 py-2 text-xs font-bold text-rose-700 transition-colors cursor-pointer"
                >
                  <XCircle className="h-3.5 w-3.5" />
                  <span>{cancellingOrder ? 'Đang hủy...' : 'Hủy giao dịch'}</span>
                </button>
                <button
                  type="button"
                  onClick={handleCloseModal}
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 px-3 py-2 text-xs font-bold text-slate-700 transition-colors cursor-pointer"
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  <span>Quay lại</span>
                </button>
              </div>
            </div>
          )}
        </motion.div>
      </div>

      {/* Modal Hóa đơn A4 đầy đủ khi bấm "Xem & In Phiếu Hóa Đơn VAT (A4)" từ Phiếu Đã Thanh Toán */}
      {showFullInvoice && (
        <InvoiceModal
          isOpen={showFullInvoice}
          onClose={() => setShowFullInvoice(false)}
          order={enrichOrderForInvoice}
          currentUser={user}
        />
      )}
    </AnimatePresence>
  )

  return createPortal(modalContent, document.body)
}
