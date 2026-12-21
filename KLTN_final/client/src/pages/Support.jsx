import React, { useState, useEffect } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  ShieldCheck, Mail, Send, Clock, CheckCircle2,
  AlertCircle, RotateCcw, Phone, ArrowRight, Loader2, Sparkles, HelpCircle,
  Package, Filter, RefreshCw, MessageSquare
} from 'lucide-react'
import { createSupportTicket, getMyTickets } from '../services/support.service.js'
import { getMyOrders } from '../services/order.service.js'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { formatPrice } from '../utils/formatPrice.js'
import { motion, AnimatePresence } from 'framer-motion'
import { fadeSlideUp, EASE_PREMIUM } from '../utils/motion.js'

export default function Support() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const location = useLocation()

  const [orderId, setOrderId] = useState('')
  const [subject, setSubject] = useState('Đổi trả hàng (1 đổi 1 30 ngày)')
  const [message, setMessage] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [myTickets, setMyTickets] = useState([])
  const [isLoadingTickets, setIsLoadingTickets] = useState(false)
  const [userOrders, setUserOrders] = useState([])
  const [statusFilter, setStatusFilter] = useState('all')

  // Parse query params
  useEffect(() => {
    const params = new URLSearchParams(location.search)
    const paramOrderId = params.get('orderId')
    const paramType = params.get('type')

    if (paramOrderId) setOrderId(paramOrderId)
    if (paramType === 'doi-tra') {
      setSubject('Đổi trả hàng (1 đổi 1 30 ngày)')
    } else if (paramType === 'bao-hanh') {
      setSubject('Bảo hành sản phẩm')
    } else if (paramType === 'tu-van') {
      setSubject('Tư vấn & Hỗ trợ từ nhân viên (AI Handoff)')
    }
    if (location.state?.handoffContext) {
      setMessage(
        `[Chuyển tiếp từ Trợ lý AI Build]\nNội dung cần nhân viên hỗ trợ thêm:\n${location.state.handoffContext}`
      )
    }
  }, [location.search, location.state])

  // Load tickets and user orders if logged in
  const fetchData = async () => {
    if (!user) return
    setIsLoadingTickets(true)
    try {
      const [ticketsRes, ordersRes] = await Promise.allSettled([
        getMyTickets(),
        getMyOrders()
      ])
      if (ticketsRes.status === 'fulfilled') {
        setMyTickets(Array.isArray(ticketsRes.value) ? ticketsRes.value : [])
      }
      if (ordersRes.status === 'fulfilled') {
        setUserOrders(Array.isArray(ordersRes.value) ? ordersRes.value : [])
        if (!orderId && ordersRes.value?.length > 0) {
          setOrderId(String(ordersRes.value[0].id))
        }
      }
    } catch (e) {
      console.error(e)
    } finally {
      setIsLoadingTickets(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [user])

  const handleSubmit = async (e) => {
    e.preventDefault()
    const cleanId = parseInt(String(orderId).replace(/\D/g, ''), 10)
    if (!cleanId) {
      addToast('Vui lòng chọn hoặc nhập Mã đơn hàng hợp lệ', 'warning')
      return
    }
    if (!message.trim()) {
      addToast('Vui lòng điền nội dung chi tiết sự cố', 'warning')
      return
    }

    if (!user) {
      addToast('Vui lòng đăng nhập để gửi và theo dõi yêu cầu hỗ trợ', 'info')
      return
    }

    setIsSubmitting(true)
    try {
      await createSupportTicket({
        orderId: cleanId,
        subject,
        message: message.trim()
      })
      addToast('Gửi yêu cầu thành công! Đội ngũ CSKH sẽ liên hệ trong 2 giờ.', 'success')
      setMessage('')
      fetchData()
    } catch (err) {
      addToast(err?.response?.data?.detail || 'Gửi yêu cầu thất bại, vui lòng thử lại', 'error')
    } finally {
      setIsSubmitting(false)
    }
  }

  const filteredTickets = myTickets.filter(t => {
    if (statusFilter === 'all') return true
    return t.status === statusFilter
  })

  return (
    <div className="page-container py-12 max-w-5xl mx-auto space-y-10">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: EASE_PREMIUM }}
        className="text-center space-y-3"
      >
        <div className="inline-flex items-center justify-center h-14 w-14 rounded-2xl bg-brand-50 text-brand mb-1 shadow-brand-glow">
          <ShieldCheck className="h-7 w-7" />
        </div>
        <span className="badge badge-brand block mx-auto w-fit">Hỗ trợ khách hàng 24/7</span>
        <h1 className="text-3xl sm:text-4xl font-black text-ink dark:text-white tracking-tight">
          Trung Tâm Bảo Hành & Đổi Trả
        </h1>
        <p className="text-ink-muted dark:text-slate-300 max-w-xl mx-auto text-sm leading-relaxed">
          Chúng tôi luôn sẵn sàng đồng hành cùng bạn. Điền thông tin bên dưới để gửi yêu cầu 1 đổi 1, bảo hành hoặc giải đáp kỹ thuật nhanh chóng.
        </p>

        {/* Quick policy links */}
        <div className="flex flex-wrap items-center justify-center gap-3 pt-2 text-xs">
          <Link to="/policy" className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-surface-100 dark:bg-slate-800 text-ink dark:text-slate-300 hover:text-brand dark:hover:text-brand-300 hover:bg-brand-50 dark:hover:bg-slate-750 transition-colors font-medium">
            <RotateCcw className="h-3.5 w-3.5 text-brand" /> Chính sách Đổi trả 30 ngày
          </Link>
          <Link to="/policy" className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-surface-100 dark:bg-slate-800 text-ink dark:text-slate-300 hover:text-brand dark:hover:text-brand-300 hover:bg-brand-50 dark:hover:bg-slate-750 transition-colors font-medium">
            <ShieldCheck className="h-3.5 w-3.5 text-brand" /> Chính sách Bảo hành 1-1
          </Link>
          <Link to="/warranty" className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-surface-100 dark:bg-slate-800 text-ink dark:text-slate-300 hover:text-brand dark:hover:text-brand-300 hover:bg-brand-50 dark:hover:bg-slate-750 transition-colors font-medium">
            <Sparkles className="h-3.5 w-3.5 text-brand" /> Tra cứu bảo hành điện tử
          </Link>
        </div>
      </motion.div>

      {/* Main Form & Info Grid */}
      <div className="grid lg:grid-cols-[1.1fr_0.9fr] gap-8 items-start">
        {/* Ticket Form */}
        <div className="card p-6 md:p-8 border border-surface-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-card">
          <div className="flex items-center justify-between mb-5 border-b border-surface-100 dark:border-slate-700 pb-4">
            <h2 className="text-lg font-bold text-ink dark:text-white flex items-center gap-2">
              <Send className="h-5 w-5 text-brand" /> Gửi yêu cầu hỗ trợ mới
            </h2>
            <span className="text-xs text-ink-muted dark:text-slate-400">Phản hồi trong 2 giờ</span>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="input-label text-xs dark:text-slate-300">
                Mã đơn hàng áp dụng *
              </label>

              {userOrders.length > 0 ? (
                <div className="space-y-2">
                  <select
                    value={orderId}
                    onChange={e => setOrderId(e.target.value)}
                    className="input text-sm py-2.5 bg-white dark:bg-slate-900 dark:border-slate-700 dark:text-white"
                  >
                    {userOrders.map(o => {
                      const statusMap = {
                        pending: 'Chờ xác nhận',
                        confirmed: 'Đã xác nhận',
                        processing: 'Đang xử lý',
                        shipping: 'Đang giao hàng',
                        delivered: 'Đã giao hàng',
                        completed: 'Hoàn thành',
                        cancelled: 'Đã hủy',
                      }
                      const viStatus = statusMap[String(o.status || '').toLowerCase()] || o.status
                      return (
                        <option key={o.id} value={o.id}>
                          Đơn #{o.id} — {formatPrice(o.totalPrice)} ({o.items?.length || 1} sản phẩm) — {viStatus}
                        </option>
                      )
                    })}
                    <option value="custom">Nhập mã đơn khác...</option>
                  </select>

                  {orderId === 'custom' && (
                    <input
                      type="text"
                      required
                      onChange={e => setOrderId(e.target.value)}
                      className="input text-sm py-2 dark:bg-slate-900 dark:border-slate-700 dark:text-white"
                      placeholder="Nhập mã số đơn hàng (VD: 5)"
                      autoFocus
                    />
                  )}
                </div>
              ) : (
                <input
                  type="text"
                  required
                  value={orderId}
                  onChange={e => setOrderId(e.target.value)}
                  className="input text-sm py-2.5 dark:bg-slate-900 dark:border-slate-700 dark:text-white"
                  placeholder="VD: 1 hoặc 1024"
                />
              )}

              <span className="text-[11px] text-ink-faint mt-1 block">
                Xem lại danh sách mã đơn trong trang <Link to="/orders" className="text-brand font-semibold underline">Đơn hàng của tôi</Link>
              </span>
            </div>

            <div>
              <label className="input-label text-xs dark:text-slate-300">
                Phân loại sự cố *
              </label>
              <select
                value={subject}
                onChange={e => setSubject(e.target.value)}
                className="input text-sm py-2.5 bg-white dark:bg-slate-900 dark:border-slate-700 dark:text-white"
              >
                <option value="Tư vấn & Hỗ trợ từ nhân viên (AI Handoff)">Tư vấn & Hỗ trợ từ nhân viên (Chuyển tiếp từ AI Chat)</option>
                <option value="Đổi trả hàng (1 đổi 1 30 ngày)">Đổi trả hàng (1 đổi 1 trong 30 ngày nếu lỗi NSX)</option>
                <option value="Đổi trả theo nhu cầu (khấu hao 15 ngày)">Đổi trả đổi mẫu mới (trong 15 ngày đầu)</option>
                <option value="Bảo hành sản phẩm">Bảo hành linh kiện / máy tính chính hãng</option>
                <option value="Yêu cầu bảo hành tận nơi On-site">Yêu cầu kỹ thuật viên đến tận nơi (On-site)</option>
                <option value="Hỗ trợ kỹ thuật">Hỗ trợ cài đặt phần mềm / tối ưu Windows</option>
                <option value="Khác">Vấn đề khác</option>
              </select>
            </div>

            <div>
              <label className="input-label text-xs dark:text-slate-300">
                Mô tả chi tiết tình trạng *
              </label>
              <textarea
                required
                rows={4}
                value={message}
                onChange={e => setMessage(e.target.value)}
                className="input text-sm py-2.5 min-h-[120px] dark:bg-slate-900 dark:border-slate-700 dark:text-white"
                placeholder="Mô tả cụ thể sự cố (màn hình chớp nháy, máy không lên nguồn, quạt kêu to, lỗi pin...). Cung cấp địa chỉ nếu quý khách muốn thu hồi tận nhà..."
              />
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="btn btn-primary w-full py-3 mt-2 font-bold flex items-center justify-center gap-2 shadow-brand-md"
            >
              {isSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
              {isSubmitting ? 'Đang gửi yêu cầu...' : 'Gửi Yêu Cầu Hỗ Trợ'}
            </button>
          </form>
        </div>

        {/* Support Sidebar & Ticket History */}
        <div className="space-y-6">
          {/* Direct contact card */}
          <div className="card p-6 md:p-7 bg-gradient-to-br from-brand-700 to-brand text-white border-0 shadow-brand-md relative overflow-hidden">
            <div className="absolute top-0 right-0 -mr-6 -mt-6 w-28 h-28 rounded-full bg-white/10 blur-xl pointer-events-none" />
            <h3 className="text-base font-bold mb-1.5 text-white flex items-center gap-2">
              <Phone className="h-4 w-4 text-brand-200" /> Kênh tiếp nhận khẩn cấp
            </h3>
            <p className="text-brand-100 text-xs mb-4 leading-relaxed">
              Cần hỗ trợ kỹ thuật gấp hoặc kiểm tra tình trạng đổi máy ngay lập tức?
            </p>
            <div className="space-y-2.5 text-xs font-medium">
              <p className="flex items-center gap-2 bg-white/10 rounded-xl p-2.5">
                <Phone className="h-4 w-4 text-emerald-300" />
                <span>Hotline CSKH: <strong className="text-white text-sm">1900 1234</strong> (Miễn phí cước)</span>
              </p>
              <p className="flex items-center gap-2 bg-white/10 rounded-xl p-2.5">
                <Mail className="h-4 w-4 text-cyan-300" />
                <span>Email hỗ trợ: <strong className="text-white">support@aibuild.ap.vn</strong></span>
              </p>
              <p className="flex items-center gap-2 bg-white/10 rounded-xl p-2.5">
                <Clock className="h-4 w-4 text-amber-300" />
                <span>Thời gian: 08:00 - 21:30 (Cả Thứ 7, CN & Lễ)</span>
              </p>
            </div>
          </div>

          {/* Ticket history */}
          <div className="card p-6 border border-surface-200 dark:border-slate-700 bg-white dark:bg-slate-800 shadow-card">
            <div className="flex items-center justify-between mb-4 border-b border-surface-100 dark:border-slate-700 pb-3">
              <div>
                <h3 className="text-sm font-bold text-ink dark:text-white">Lịch sử yêu cầu của bạn</h3>
                <p className="text-[11px] text-ink-muted dark:text-slate-400">Theo dõi tiến độ xử lý của kỹ thuật viên</p>
              </div>
              {user && (
                <button
                  onClick={fetchData}
                  disabled={isLoadingTickets}
                  className="flex items-center gap-1 text-xs text-brand dark:text-brand-300 hover:underline font-semibold"
                >
                  <RefreshCw className={`h-3 w-3 ${isLoadingTickets ? 'animate-spin' : ''}`} /> Làm mới
                </button>
              )}
            </div>

            {/* Filter Pills */}
            {user && myTickets.length > 0 && (
              <div className="flex items-center gap-1.5 mb-3 overflow-x-auto pb-1 text-[11px]">
                {[
                  { key: 'all', label: `Tất cả (${myTickets.length})` },
                  { key: 'pending', label: 'Chờ xử lý' },
                  { key: 'processing', label: 'Đang xử lý' },
                  { key: 'resolved', label: 'Đã giải quyết' },
                ].map(f => (
                  <button
                    key={f.key}
                    onClick={() => setStatusFilter(f.key)}
                    className={`px-2.5 py-1 rounded-full font-medium transition-colors ${
                      statusFilter === f.key
                        ? 'bg-brand text-white font-bold'
                        : 'bg-surface-100 dark:bg-slate-700 text-ink-muted dark:text-slate-300 hover:bg-surface-200 dark:hover:bg-slate-600'
                    }`}
                  >
                    {f.label}
                  </button>
                ))}
              </div>
            )}

            {!user ? (
              <div className="text-center py-8 border border-dashed rounded-xl border-surface-200 dark:border-slate-700 bg-surface-50/50 dark:bg-slate-850/50">
                <MessageSquare className="h-8 w-8 text-ink-faint mx-auto mb-2" />
                <p className="text-xs text-ink-muted dark:text-slate-400">Vui lòng đăng nhập để xem tiến độ yêu cầu hỗ trợ.</p>
                <Link to="/login" className="btn btn-outline btn-sm mt-3 text-xs dark:border-slate-700 dark:text-white">
                  Đăng nhập ngay
                </Link>
              </div>
            ) : isLoadingTickets ? (
              <div className="py-8 text-center text-xs text-ink-muted dark:text-slate-400 flex items-center justify-center gap-2">
                <Loader2 className="h-4 w-4 animate-spin text-brand" /> Đang tải dữ liệu...
              </div>
            ) : filteredTickets.length === 0 ? (
              <div className="text-center py-8 border border-dashed rounded-xl border-surface-200 dark:border-slate-700 bg-surface-50/50 dark:bg-slate-850/50">
                <Mail className="h-8 w-8 text-ink-faint mx-auto mb-2" />
                <p className="text-xs text-ink-muted dark:text-slate-400">
                  {statusFilter === 'all' ? 'Bạn chưa có yêu cầu hỗ trợ nào.' : 'Không có yêu cầu nào trong mục này.'}
                </p>
              </div>
            ) : (
              <div className="space-y-3 max-h-[340px] overflow-y-auto pr-1">
                {filteredTickets.map((t) => {
                  const isResolved = t.status === 'resolved' || t.status === 'completed'
                  const isProcessing = t.status === 'processing'
                  const isRejected = t.status === 'rejected'
                  return (
                    <div key={t.id} className="p-3.5 rounded-xl border border-surface-200 dark:border-slate-700 bg-surface-50/60 dark:bg-slate-850/60 space-y-1.5 hover:border-brand-200 dark:hover:border-slate-600 transition-colors">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-xs text-ink dark:text-white">Ticket #{t.id} · Đơn #{t.order_id || t.orderId}</span>
                        <span className={`badge text-[10px] ${
                          isResolved ? 'badge-success' : isProcessing ? 'badge-brand' : isRejected ? 'badge-danger' : 'badge-warning'
                        }`}>
                          <span className={`h-1.5 w-1.5 rounded-full mr-1 ${
                            isResolved ? 'bg-emerald-500' : isProcessing ? 'bg-cyan-500 animate-pulse' : isRejected ? 'bg-rose-500' : 'bg-amber-500'
                          }`} />
                          {isResolved ? 'Đã giải quyết' : isProcessing ? 'Đang xử lý' : isRejected ? 'Từ chối' : 'Chờ tiếp nhận'}
                        </span>
                      </div>
                      <p className="text-xs font-bold text-brand dark:text-brand-400 truncate">{t.subject}</p>
                      <p className="text-[11px] text-ink-muted dark:text-slate-400 line-clamp-3 leading-relaxed">{t.message}</p>
                    </div>
                  )
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
