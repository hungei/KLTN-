import React, { useState, useEffect } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  ShieldCheck, Search, Clock, CheckCircle2, AlertCircle,
  RotateCcw, Laptop, Wrench, MapPin, Phone,
  ArrowRight, FileText, Send, ShieldAlert, Sparkles, Loader2
} from 'lucide-react'
import { searchWarranty } from '../services/order.service.js'
import { createSupportTicket } from '../services/support.service.js'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { EASE_PREMIUM, fadeSlideUp } from '../utils/motion.js'
import './Warranty.css'

const BRAND_WARRANTY = [
  { brand: 'ASUS (ROG, TUF, Zenbook)', time: '24 Tháng', detail: 'Bảo hành chính hãng toàn cầu 2 năm. Chính sách Zero Bright Dot (0 điểm sáng) trong 30 ngày.' },
  { brand: 'Acer (Predator, Nitro, Swift)', time: '12 – 24 Tháng', detail: 'Bảo hành siêu tốc 3S1: Quá 72h chưa xử lý xong được đổi ngay máy mới tương đương.' },
  { brand: 'Lenovo (Legion, ThinkPad, LOQ)', time: '24 – 36 Tháng', detail: 'Gói bảo hành Premium Care tận nhà 24/7. Hỗ trợ phần cứng và phần mềm chuyên sâu.' },
  { brand: 'Dell (Alienware, XPS, Inspiron)', time: '12 – 24 Tháng', detail: 'Dịch vụ ProSupport Onsite: Kỹ thuật viên Dell tới tận nhà hỗ trợ trong 24 - 48h.' },
  { brand: 'Apple (MacBook Pro / Air)', time: '12 Tháng', detail: 'Bảo hành chính hãng tại các trung tâm ủy quyền Apple AASP (CareS, Thakral One...).' },
  { brand: 'PC Build & Linh kiện LAPTOPAI', time: '12 – 36 Tháng', detail: 'Bảo hành theo linh kiện từ 1 đến 3 năm. Miễn phí vệ sinh tra keo tản nhiệt trọn đời máy.' },
]

const WARRANTY_CENTERS = [
  { city: 'TP. Hồ Chí Minh', name: 'Trung Tâm Bảo Hành LAPTOPAI Q.1', address: '123 Lê Lợi, Phường Bến Thành, Quận 1', phone: '028 7777 1234', time: '8:00 - 21:00 (T2 - CN)' },
  { city: 'Hà Nội', name: 'Trung Tâm Bảo Hành LAPTOPAI Cầu Giấy', address: '456 Xuân Thủy, Dịch Vọng Hậu, Cầu Giấy', phone: '024 7777 1234', time: '8:00 - 21:00 (T2 - CN)' },
  { city: 'Đà Nẵng', name: 'Showroom Tiếp Nhận LAPTOPAI Hải Châu', address: '78 Nguyễn Văn Linh, Nam Dương, Hải Châu', phone: '0236 777 1234', time: '8:00 - 20:30 (T2 - CN)' },
]

const GOLDEN_BENEFITS = [
  {
    id: 'swap30',
    icon: RotateCcw,
    title: '1 Đổi 1 trong 30 ngày',
    badge: 'Đặc quyền Đổi mới',
    desc: 'Áp dụng cho mọi lỗi phần cứng do NSX trong 30 ngày đầu',
    details: [
      'Áp dụng trong 30 ngày đầu tiên tính từ thời điểm nhận máy thành công.',
      'Áp dụng cho tất cả lỗi phần cứng do nhà sản xuất (Màn hình sọc/điểm chết, mất nguồn, lỗi mainboard, liệt phím, loa rè, pin không sạc...).',
      'Đổi ngay máy mới nguyên seal 100% cùng model hoặc đổi sang model khác bù trừ chênh lệch giá niêm yết.',
      'Điều kiện: Thân máy không cấn móp biến dạng, không vô nước; còn nguyên hộp phụ kiện đi kèm.',
    ],
    actionSubject: 'Yêu cầu 1 đổi 1 trong 30 ngày',
    actionText: 'Đăng ký đổi mới 1 đổi 1'
  },
  {
    id: 'loaner',
    icon: Laptop,
    title: 'Cho mượn máy dùng tạm',
    badge: 'Zero-Downtime Guarantee',
    desc: 'Cấp laptop tương đương miễn phí nếu thời gian bảo hành vượt quá 7 ngày',
    details: [
      'Chính sách độc quyền Zero-Downtime duy nhất tại LAPTOPAI.',
      'Nếu thiết bị của quý khách cần gửi về hãng thẩm định hoặc thời gian bảo hành vượt quá 7 ngày làm việc, LAPTOPAI sẽ cấp 01 laptop có cấu hình tương đương để bạn làm việc, học tập.',
      'Kỹ thuật viên hỗ trợ chuyển dữ liệu quan trọng sang máy tạm để công việc không bị gián đoạn.',
      'Hoàn trả máy mượn khi thiết bị chính của bạn đã hoàn tất bảo hành và sẵn sàng bàn giao.',
    ],
    actionSubject: 'Yêu cầu mượn máy dùng tạm (Zero-Downtime)',
    actionText: 'Đăng ký mượn máy dùng tạm'
  },
  {
    id: 'cleaning',
    icon: Wrench,
    title: 'Vệ sinh máy trọn đời',
    badge: 'Miễn phí Trọn đời',
    desc: 'Tra keo tản nhiệt cao cấp định kỳ miễn phí trọn đời sản phẩm',
    details: [
      'Áp dụng cho toàn bộ Laptop & máy tính PC mua tại LAPTOPAI trong suốt vòng đời sử dụng.',
      'Bao gồm: Thổi sạch bụi bẩn quạt tản nhiệt, vệ sinh khe thoát nhiệt, làm sạch phím và màn hình chuyên dụng.',
      'Đặc biệt: Miễn phí tra keo tản nhiệt cao cấp chính hãng (Thermal Grizzly / Arctic MX-4) giúp máy mát hơn 5 - 15°C.',
      'Thời gian thực hiện chỉ 30 - 45 phút, quý khách có thể ngồi đợi lấy ngay tại Showroom.',
    ],
    actionSubject: 'Đăng ký vệ sinh tra keo tản nhiệt',
    actionText: 'Đặt lịch vệ sinh, tra keo tản nhiệt'
  },
  {
    id: 'onsite',
    icon: ShieldCheck,
    title: 'Bảo hành On-site tại nhà',
    badge: 'Dịch vụ Tận nơi',
    desc: 'Kỹ thuật viên đến tận nơi cho Laptop Doanh nhân VIP & PC Workstation',
    details: [
      'Dịch vụ kỹ thuật viên đến tận nơi kiểm tra và khắc phục sự cố tại nhà hoặc văn phòng của quý khách.',
      'Khu vực hỗ trợ: TP. Hồ Chí Minh, Hà Nội, Đà Nẵng và các quận nội thành lân cận.',
      'Thời gian tiếp nhận và có mặt: Trong vòng 24 - 48 giờ làm việc kể từ khi tiếp nhận thông tin.',
      'Nếu cần thay thế linh kiện chuyên sâu, kỹ thuật viên sẽ làm thủ tục biên nhận và vận chuyển an toàn về trung tâm hoàn toàn miễn phí.',
    ],
    actionSubject: 'Yêu cầu bảo hành On-site tại nhà (VIP)',
    actionText: 'Yêu cầu kỹ thuật viên đến tận nhà'
  },
]

export default function Warranty() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const location = useLocation()

  // State
  const [activeTab, setActiveTab] = useState('lookup') // 'lookup' | 'policy' | 'centers' | 'request'
  const [searchTerm, setSearchTerm] = useState('')
  const [isSearching, setIsSearching] = useState(false)
  const [results, setResults] = useState(null)
  const [searchFailed, setSearchFailed] = useState(false)
  const [searchedQuery, setSearchedQuery] = useState('')

  // Quick ticket form state
  const [ticketForm, setTicketForm] = useState({
    orderId: '',
    subject: 'Yêu cầu bảo hành phần cứng',
    message: '',
    phone: '',
  })
  const [isSubmittingTicket, setIsSubmittingTicket] = useState(false)
  const [selectedBenefit, setSelectedBenefit] = useState(null)

  const handleApplyBenefit = (benefit) => {
    setActiveTab('request')
    setTicketForm(prev => ({
      ...prev,
      subject: benefit.actionSubject,
      message: `[Đăng ký ${benefit.title}] Tôi muốn đăng ký dịch vụ này cho thiết bị của mình. Vui lòng hỗ trợ.`
    }))
    setSelectedBenefit(null)
    setTimeout(() => {
      document.getElementById('warranty-request-section')?.scrollIntoView({ behavior: 'smooth' })
    }, 100)
  }

  // Auto trigger search or tab if navigated with state/query
  useEffect(() => {
    const params = new URLSearchParams(location.search)
    const q = params.get('q') || params.get('phone') || params.get('orderId')
    const tab = params.get('tab')
    if (tab && ['lookup', 'policy', 'centers', 'request'].includes(tab)) {
      setActiveTab(tab)
    }
    if (q) {
      setSearchTerm(q)
      executeSearch(q)
    }
  }, [location.search])

  const executeSearch = async (queryToSearch) => {
    const q = (queryToSearch !== undefined ? queryToSearch : searchTerm).trim()
    if (!q) {
      addToast('Vui lòng nhập số điện thoại hoặc mã đơn hàng để tra cứu', 'warning')
      return
    }

    setIsSearching(true)
    setSearchFailed(false)
    setResults(null)
    setSearchedQuery(q)
    try {
      const data = await searchWarranty(q)
      setResults(Array.isArray(data) ? data : [])
    } catch {
      setSearchFailed(true)
    } finally {
      setIsSearching(false)
    }
  }

  const handleSearchSubmit = (e) => {
    e.preventDefault()
    executeSearch()
  }

  const handleCreateTicket = async (e) => {
    e.preventDefault()
    if (!ticketForm.orderId || !ticketForm.message) {
      addToast('Vui lòng nhập mã đơn hàng và mô tả lỗi gặp phải', 'warning')
      return
    }

    if (!user) {
      addToast('Vui lòng đăng nhập để gửi yêu cầu bảo hành chính thức', 'info')
      return
    }

    setIsSubmittingTicket(true)
    try {
      await createSupportTicket({
        orderId: ticketForm.orderId,
        subject: ticketForm.subject,
        message: `${ticketForm.message} (SĐT: ${ticketForm.phone || user.phone || 'N/A'})`
      })
      addToast('Đã gửi yêu cầu bảo hành thành công! Kỹ thuật viên sẽ liên hệ trong 2h.', 'success')
      setTicketForm({ orderId: '', subject: 'Yêu cầu bảo hành phần cứng', message: '', phone: '' })
      setActiveTab('lookup')
    } catch (err) {
      addToast(err?.response?.data?.detail || 'Không thể gửi yêu cầu, vui lòng thử lại', 'error')
    } finally {
      setIsSubmittingTicket(false)
    }
  }

  return (
    <div className="warranty-page page-container">
      <header className="warranty-hero">
        <div className="warranty-hero-copy">
          <h1>Bảo hành & hỗ trợ</h1>
          <p>Kiểm tra thời hạn bảo hành, tìm nơi tiếp nhận hoặc gửi yêu cầu hỗ trợ cho thiết bị của bạn.</p>
        </div>
        <div className="warranty-hotline">
          <span><Phone aria-hidden="true" /> Tổng đài kỹ thuật</span>
          <a href="tel:19006868">1900 6868 <small>Nhánh 2</small></a>
          <p>08:00–21:00 · Thứ Hai đến Chủ Nhật</p>
        </div>
      </header>

      {/* ── Benefit Detail Modal ── */}
      <AnimatePresence>
        {selectedBenefit && (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm"
            onClick={() => setSelectedBenefit(null)}
          >
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 16 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 16 }}
              transition={{ duration: 0.25, ease: EASE_PREMIUM }}
              onClick={(e) => e.stopPropagation()}
              role="dialog"
              aria-modal="true"
              aria-labelledby="warranty-benefit-detail"
              className="bg-white dark:bg-slate-900 rounded-3xl p-6 sm:p-8 max-w-lg w-full max-h-[calc(100dvh-2rem)] overflow-y-auto shadow-2xl border border-surface-200 dark:border-slate-800 relative transition-colors"
            >
              <div className="flex items-start justify-between gap-4 mb-4">
                <div className="flex items-center gap-3">
                  <div className="h-12 w-12 rounded-2xl bg-brand-50 dark:bg-brand-950/60 text-brand dark:text-cyan-400 flex items-center justify-center shrink-0">
                    {React.createElement(selectedBenefit.icon, { className: 'h-6 w-6' })}
                  </div>
                  <div>
                    <span className="text-xs font-bold text-brand dark:text-cyan-400 uppercase tracking-wider">{selectedBenefit.badge}</span>
                    <h3 id="warranty-benefit-detail" className="text-xl font-black text-ink dark:text-white">{selectedBenefit.title}</h3>
                  </div>
                </div>
                <button
                  type="button"
                  aria-label="Đóng chi tiết dịch vụ"
                  onClick={() => setSelectedBenefit(null)}
                  className="h-8 w-8 rounded-full bg-surface-100 dark:bg-slate-800 text-ink-muted dark:text-slate-400 hover:text-ink dark:hover:text-white hover:bg-surface-200 dark:hover:bg-slate-700 flex items-center justify-center font-bold"
                >
                  ✕
                </button>
              </div>

              <p className="text-sm font-semibold text-ink-light dark:text-slate-300 mb-4">
                {selectedBenefit.desc}
              </p>

              <div className="space-y-2.5 bg-surface-50 dark:bg-slate-800/50 p-4 rounded-2xl border border-surface-100 dark:border-slate-800 text-xs text-ink-muted dark:text-slate-400 mb-6">
                <p className="font-bold text-ink dark:text-white uppercase text-[11px] tracking-wide">Chi tiết & Điều kiện áp dụng:</p>
                {selectedBenefit.details.map((detail, idx) => (
                  <div key={idx} className="flex items-start gap-2">
                    <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0 mt-0.5" />
                    <span className="leading-relaxed">{detail}</span>
                  </div>
                ))}
              </div>

              <div className="flex flex-col sm:flex-row items-center gap-3">
                <button
                  type="button"
                  onClick={() => handleApplyBenefit(selectedBenefit)}
                  className="btn btn-primary w-full py-2.5 text-sm font-bold flex items-center justify-center gap-2 shadow-brand-sm"
                >
                  <Send className="h-4 w-4" />
                  {selectedBenefit.actionText}
                </button>
                <Link
                  to="/policy/bao-hanh"
                  onClick={() => setSelectedBenefit(null)}
                  className="btn btn-outline w-full sm:w-auto text-xs py-2.5 whitespace-nowrap"
                >
                  Xem điều khoản
                </Link>
              </div>
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      {/* ── Tab Switcher ── */}
      <div role="group" aria-label="Chức năng bảo hành" className="warranty-tabs">
        {[
          { key: 'lookup', label: 'Tra cứu bảo hành', icon: Search },
          { key: 'policy', label: 'Thời hạn theo hãng', icon: FileText },
          { key: 'centers', label: 'Trung tâm tiếp nhận', icon: MapPin },
          { key: 'request', label: 'Đăng ký bảo hành', icon: Send },
        ].map((t) => {
          const TabIcon = t.icon
          const isActive = activeTab === t.key
          return (
            <button
              key={t.key}
              onClick={() => setActiveTab(t.key)}
              type="button"
              aria-pressed={isActive}
              className="warranty-tab"
            >
              <TabIcon aria-hidden="true" className="h-5 w-5" />
              {t.label}
            </button>
          )
        })}
      </div>

      {/* ── TAB 1: E-WARRANTY LOOKUP ── */}
      {activeTab === 'lookup' && (
        <div className="space-y-8">
          <div className="warranty-lookup warranty-surface">
            <div className="warranty-lookup-content">
              <h2>Tra cứu bảo hành</h2>
              <p id="warranty-lookup-hint">Dùng số điện thoại đã đặt hàng hoặc mã đơn trên xác nhận mua hàng.</p>

              <form onSubmit={handleSearchSubmit}>
                <label htmlFor="warranty-query">Số điện thoại hoặc mã đơn hàng</label>
                <div className="warranty-lookup-row">
                  <input
                    id="warranty-query"
                    type="search"
                    value={searchTerm}
                    onChange={event => setSearchTerm(event.target.value)}
                    placeholder="Ví dụ: 0987654321"
                    aria-describedby="warranty-lookup-hint"
                    className="input"
                    required
                  />
                  <button type="submit" disabled={isSearching} className="btn btn-primary">
                    {isSearching ? <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin" /> : <Search aria-hidden="true" className="h-5 w-5" />}
                    {isSearching ? 'Đang tra cứu…' : 'Tra cứu'}
                  </button>
                </div>
              </form>
              {searchFailed && <p className="warranty-error" role="alert">Chưa thể tra cứu. Vui lòng thử lại sau.</p>}
            </div>
          </div>

          {/* Results Display */}
          <AnimatePresence>
            {results !== null && (
              <motion.div
                initial={{ opacity: 0, y: 16 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: 16 }}
                transition={{ duration: 0.35, ease: EASE_PREMIUM }}
                className="space-y-4"
              >
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-slate-900 dark:text-white">
                    Kết quả tra cứu cho "{searchedQuery}": {results.length} thiết bị
                  </h3>
                  <button
                    onClick={() => { setResults(null); setSearchTerm('') }}
                    className="text-xs text-slate-400 hover:text-slate-900 dark:hover:text-white"
                  >
                    Xóa kết quả
                  </button>
                </div>

                {results.length === 0 ? (
                  <div className="card p-10 text-center text-slate-500 dark:text-slate-400 border-dashed border-2 border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900">
                    <AlertCircle className="h-10 w-10 text-amber-500 mx-auto mb-2" />
                    <h4 className="font-bold text-slate-900 dark:text-white">Không tìm thấy thông tin bảo hành</h4>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-md mx-auto">
                      Vui lòng kiểm tra lại số điện thoại hoặc mã đơn hàng chính xác lúc bạn đặt mua tại LAPTOPAI.
                      Nếu bạn vừa mua tại cửa hàng, dữ liệu có thể cần 2 - 4 tiếng để đồng bộ.
                    </p>
                    <div className="mt-4 flex justify-center gap-3">
                      <a href="tel:19006868" className="btn btn-outline btn-sm">Gọi tổng đài hỗ trợ 1900 6868</a>
                      <button onClick={() => setActiveTab('request')} className="btn btn-primary btn-sm">
                        Đăng ký hỗ trợ bảo hành
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="grid md:grid-cols-2 gap-5">
                    {results.map((item, index) => {
                      const isActive = item.is_active !== false && item.status !== 'expired'
                      return (
                        <motion.div
                          key={index}
                          variants={fadeSlideUp}
                          initial="hidden"
                          animate="show"
                          className="card p-6 bg-white dark:bg-slate-900 border border-surface-200 dark:border-slate-800 shadow-sm hover:shadow-card transition-shadow space-y-4 relative overflow-hidden"
                        >
                          {/* Status Tag */}
                          <div className="flex items-center justify-between">
                            <span className="badge badge-neutral text-xs font-mono">
                              Đơn hàng #{item.order_id}
                            </span>
                            <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-bold ${
                              isActive
                                ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800'
                                : 'bg-red-50 dark:bg-red-950/60 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800'
                            }`}>
                              {isActive ? <CheckCircle2 className="h-3 w-3" /> : <AlertCircle className="h-3 w-3" />}
                              {item.status_label || (isActive ? 'Còn hạn bảo hành' : 'Hết hạn bảo hành')}
                            </span>
                          </div>

                          {/* Product Info */}
                          <div>
                            <h4 className="text-base font-black text-ink dark:text-white">{item.product_name}</h4>
                            <p className="text-xs text-ink-faint dark:text-slate-400 font-mono mt-0.5">
                              Serial: {item.serial_number || 'Chưa định danh'}
                            </p>
                          </div>

                          {/* Progress bar of warranty */}
                          <div className="space-y-1.5 bg-surface-50 dark:bg-slate-800/50 p-3 rounded-xl border border-surface-100 dark:border-slate-800">
                            <div className="flex items-center justify-between text-xs">
                              <span className="text-ink-muted dark:text-slate-400">Thời hạn bảo hành:</span>
                              <span className="font-bold text-ink dark:text-white">{item.warranty_months || 24} Tháng</span>
                            </div>
                            <div className="w-full bg-surface-200 dark:bg-slate-700 h-2 rounded-full overflow-hidden">
                              <div
                                className={`h-full rounded-full ${isActive ? 'bg-emerald-500' : 'bg-red-400'}`}
                                style={{ width: `${item.percent_used || 20}%` }}
                              />
                            </div>
                            <div className="flex items-center justify-between text-[11px] text-ink-faint dark:text-slate-400">
                              <span>Bắt đầu: {item.start_date || 'N/A'}</span>
                              <span>Hết hạn: {item.expiry_date || 'N/A'}</span>
                            </div>
                          </div>

                          {/* Details details */}
                          <div className="space-y-1.5 text-xs text-ink-muted dark:text-slate-400 pt-1">
                            <p className="flex items-center justify-between">
                              <span>Khách hàng:</span>
                              <span className="font-semibold text-ink dark:text-slate-200">{item.customer_name || 'Khách hàng LAPTOPAI'}</span>
                            </p>
                            <p className="flex items-center justify-between">
                              <span>Số điện thoại:</span>
                              <span className="font-semibold text-ink dark:text-slate-200">{item.phone}</span>
                            </p>
                            <p className="flex items-center justify-between">
                              <span>Chính sách áp dụng:</span>
                              <span className="font-medium text-brand dark:text-cyan-400 text-right">{item.warranty_type || '1 đổi 1 30 ngày & BH 24T'}</span>
                            </p>
                          </div>

                          {/* Action Button */}
                          <div className="pt-2 border-t border-surface-100 dark:border-slate-800 flex items-center justify-between gap-2">
                            <Link
                              to={`/policy/bao-hanh`}
                              className="text-xs text-brand dark:text-cyan-400 hover:underline font-semibold flex items-center gap-1"
                            >
                              Xem điều khoản <ArrowRight className="h-3 w-3" />
                            </Link>
                            <button
                              type="button"
                              onClick={() => {
                                setTicketForm({
                                  orderId: String(item.order_id),
                                  subject: `Yêu cầu bảo hành cho ${item.product_name}`,
                                  message: `Sản phẩm ${item.product_name} (Serial: ${item.serial_number || 'N/A'}) gặp sự cố: `,
                                  phone: item.phone,
                                })
                                setActiveTab('request')
                              }}
                              className="btn btn-primary btn-sm text-xs py-1.5 px-3"
                            >
                              Gửi yêu cầu bảo hành
                            </button>
                          </div>
                        </motion.div>
                      )
                    })}
                  </div>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>
      )}

      {/* ── TAB 2: BRAND POLICY TABLE ── */}
      {activeTab === 'policy' && (
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: EASE_PREMIUM }}
          className="space-y-6"
        >
          <div className="warranty-surface p-5 md:p-8">
            <h2 className="text-xl font-black text-slate-900 dark:text-white mb-2">Thời Hạn Bảo Hành Tiêu Chuẩn Các Hãng</h2>
            <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">
              LAPTOPAI là đại lý ủy quyền chính thức của các thương hiệu máy tính hàng đầu thế giới. Mọi sản phẩm đều được hưởng chế độ bảo hành chuẩn hãng.
            </p>

            <div className="grid gap-4 md:grid-cols-2">
              {BRAND_WARRANTY.map((item, idx) => (
                <div key={idx} className="p-4 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/60 dark:bg-slate-800/40 hover:border-brand-200 dark:hover:border-indigo-500/40 transition-colors space-y-2">
                  <div className="flex items-center justify-between">
                    <h3 className="font-bold text-sm md:text-base text-slate-900 dark:text-white">{item.brand}</h3>
                    <span className="badge badge-brand font-bold text-xs">{item.time}</span>
                  </div>
                  <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">{item.detail}</p>
                </div>
              ))}
            </div>

            <div className="mt-8 p-4 rounded-2xl bg-brand-50 dark:bg-indigo-500/10 border border-brand-100 dark:border-indigo-500/20 flex items-start gap-3">
              <Sparkles className="h-5 w-5 text-brand shrink-0 mt-0.5" />
              <div className="text-xs md:text-sm text-slate-600 dark:text-slate-300 space-y-1">
                <p className="font-bold text-brand dark:text-indigo-400">Đặc quyền Bảo Dưỡng Miễn Phí Trọn Đời</p>
                <p className="leading-relaxed">
                  Tất cả khách hàng mua Laptop hoặc PC tại LAPTOPAI đều được hỗ trợ vệ sinh linh kiện, hút bụi, thổi bụi và tra keo tản nhiệt cao cấp hoàn toàn miễn phí trọn đời sản phẩm.
                </p>
              </div>
            </div>

            <div className="mt-6 flex justify-end">
              <Link to="/policy/bao-hanh" className="btn btn-outline btn-sm flex items-center gap-1.5">
                Xem toàn văn Chính sách Bảo hành <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </motion.div>
      )}

      {/* ── TAB 3: WARRANTY CENTERS ── */}
      {activeTab === 'centers' && (
        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: EASE_PREMIUM }}
          className="space-y-6"
        >
          <div className="warranty-surface p-5 md:p-8 space-y-6">
            <div>
              <h2 className="text-xl font-black text-slate-900 dark:text-white mb-1">Mạng Lưới Tiếp Nhận & Trung Tâm Bảo Hành</h2>
              <p className="text-sm text-slate-500 dark:text-slate-400">
                Quý khách có thể mang trực tiếp thiết bị đến các Showroom và Trung tâm kỹ thuật của LAPTOPAI dưới đây để được hỗ trợ kiểm tra nhanh:
              </p>
            </div>

            <div className="grid md:grid-cols-3 gap-5">
              {WARRANTY_CENTERS.map((c, idx) => (
                <div key={idx} className="p-5 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-800/50 hover:border-brand transition-colors space-y-3 flex flex-col justify-between">
                  <div className="space-y-2">
                    <span className="badge badge-brand text-[11px] font-bold">{c.city}</span>
                    <h3 className="font-bold text-base text-slate-900 dark:text-white">{c.name}</h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400 flex items-start gap-1.5">
                      <MapPin className="h-4 w-4 text-brand shrink-0 mt-0.5" />
                      <span>{c.address}</span>
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                      <Phone className="h-3.5 w-3.5 text-brand shrink-0" />
                      <a href={`tel:${c.phone.replace(/\s/g, '')}`} className="hover:text-brand font-semibold text-slate-800 dark:text-slate-200">{c.phone}</a>
                    </p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
                      <Clock className="h-3.5 w-3.5 text-brand shrink-0" />
                      <span>{c.time}</span>
                    </p>
                  </div>

                  <a
                    href={`https://maps.google.com/?q=${encodeURIComponent(c.address)}`}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-outline btn-sm w-full text-xs text-center justify-center mt-2"
                  >
                    Xem chỉ đường Google Maps
                  </a>
                </div>
              ))}
            </div>

            {/* Home pickup banner */}
            <div className="p-5 rounded-2xl border border-dashed border-brand-300 dark:border-indigo-500/40 bg-slate-50 dark:bg-slate-800/40 flex flex-col sm:flex-row items-center justify-between gap-4">
              <div className="space-y-1 text-center sm:text-left">
                <h4 className="font-bold text-sm text-slate-900 dark:text-white">Bạn ở xa hoặc bận công việc không thể đến trực tiếp?</h4>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  LAPTOPAI hỗ trợ nhân viên giao nhận đến tận nơi lấy máy bảo hành miễn phí trên phạm vi toàn quốc.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setActiveTab('request')}
                className="btn btn-primary btn-sm shrink-0"
              >
                Đăng ký lấy hàng tại nhà
              </button>
            </div>
          </div>
        </motion.div>
      )}

      {/* ── TAB 4: REQUEST WARRANTY / RETURN ONLINE ── */}
      {activeTab === 'request' && (
        <motion.div
          id="warranty-request-section"
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35, ease: EASE_PREMIUM }}
          className="warranty-surface p-5 md:p-8 max-w-3xl mx-auto space-y-6 scroll-mt-24"
        >
          <div>
            <h2 className="text-xl font-black text-slate-900 dark:text-white mb-1">Đăng Ký Yêu Cầu Bảo Hành / Đổi Trả</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Điền thông tin sự cố bên dưới. Bộ phận kỹ thuật LAPTOPAI sẽ tiếp nhận và phản hồi xử lý trong vòng 2 giờ.
            </p>
          </div>

          <form onSubmit={handleCreateTicket} className="space-y-4">
            <div className="grid sm:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase mb-1.5">
                  Mã đơn hàng *
                </label>
                <input
                  type="text"
                  required
                  value={ticketForm.orderId}
                  onChange={(e) => setTicketForm({ ...ticketForm, orderId: e.target.value })}
                  placeholder="VD: 1 hoặc ORD-1234"
                  className="input text-sm py-2"
                />
              </div>
              <div>
                <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase mb-1.5">
                  Số điện thoại liên hệ *
                </label>
                <input
                  type="tel"
                  value={ticketForm.phone}
                  onChange={(e) => setTicketForm({ ...ticketForm, phone: e.target.value })}
                  placeholder="VD: 0987654321"
                  className="input text-sm py-2"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase mb-1.5">
                Loại yêu cầu hỗ trợ
              </label>
              <select
                value={ticketForm.subject}
                onChange={(e) => setTicketForm({ ...ticketForm, subject: e.target.value })}
                className="input text-sm py-2"
              >
                <option value="Yêu cầu bảo hành phần cứng">Bảo hành phần cứng (Lỗi máy, không lên nguồn, sọc màn hình)</option>
                <option value="Yêu cầu 1 đổi 1 trong 30 ngày">Đổi mới 1 đổi 1 trong 30 ngày đầu</option>
                <option value="Yêu cầu mượn máy dùng tạm (Zero-Downtime)">Mượn máy dùng tạm trong thời gian bảo hành</option>
                <option value="Đăng ký vệ sinh tra keo tản nhiệt">Đăng ký vệ sinh, tra keo tản nhiệt định kỳ</option>
                <option value="Yêu cầu bảo hành On-site tại nhà (VIP)">Bảo hành On-site tại nhà (Kỹ thuật đến tận nơi)</option>
                <option value="Yêu cầu đổi trả theo nhu cầu">Đổi trả sản phẩm theo nhu cầu (khấu hao)</option>
                <option value="Hỗ trợ kỹ thuật phần mềm">Hỗ trợ cài đặt & khắc phục phần mềm</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-bold text-slate-900 dark:text-slate-200 uppercase mb-1.5">
                Mô tả chi tiết sự cố gặp phải *
              </label>
              <textarea
                required
                rows={4}
                value={ticketForm.message}
                onChange={(e) => setTicketForm({ ...ticketForm, message: e.target.value })}
                placeholder="Vui lòng mô tả chi tiết: Triệu chứng lỗi (máy tự khởi động, màn hình sọc, quạt kêu to...), tần suất xảy ra, và địa chỉ nếu cần lấy hàng tại nhà..."
                className="input text-sm py-2 w-full"
              />
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={isSubmittingTicket}
                className="btn btn-primary w-full py-3 text-sm font-bold flex items-center justify-center gap-2 shadow-brand-sm"
              >
                {isSubmittingTicket ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                {isSubmittingTicket ? 'Đang gửi yêu cầu...' : 'Gửi Yêu Cầu Bảo Hành'}
              </button>
            </div>

            <p className="text-[11px] text-slate-400 text-center">
              Quý khách cũng có thể liên hệ trực tiếp hotline kỹ thuật: <a href="tel:19006868" className="text-brand font-bold">1900 6868 (Phím 2)</a>
            </p>
          </form>
        </motion.div>
      )}

      <section aria-labelledby="warranty-benefits-title">
        <h2 id="warranty-benefits-title" className="warranty-section-title">Các dịch vụ hỗ trợ</h2>
        <div className="warranty-benefits">
          {GOLDEN_BENEFITS.map(item => {
            const Icon = item.icon
            return (
              <button key={item.id} type="button" className="warranty-benefit warranty-surface" onClick={() => setSelectedBenefit(item)}>
                <Icon aria-hidden="true" className="warranty-benefit-icon" />
                <strong>{item.title}</strong>
                <span>{item.desc}</span>
                <span className="warranty-benefit-action">Xem chi tiết <ArrowRight aria-hidden="true" /></span>
              </button>
            )
          })}
        </div>
      </section>
      {/* ── FAQ Quick Accordion ── */}
      <div className="warranty-surface p-5 md:p-8 space-y-4">
        <h2 className="warranty-section-title flex items-center gap-2">
          <ShieldAlert aria-hidden="true" className="h-5 w-5 text-brand" /> Câu hỏi thường gặp
        </h2>
        <div className="grid items-start gap-3 text-sm leading-relaxed md:grid-cols-2">
          <details className="warranty-faq"><summary>Bảo hành mất bao lâu thời gian?</summary><p>Thông thường các lỗi linh kiện cơ bản xử lý trong 24 - 48 giờ. Nếu phải gửi hãng thẩm định chuyên sâu, thời gian từ 3 - 7 ngày làm việc.</p></details>
          <details className="warranty-faq"><summary>Máy xách tay có được bảo hành không?</summary><p>LAPTOPAI chỉ kinh doanh sản phẩm phân phối chính hãng 100% đầy đủ hóa đơn VAT, được bảo hành tại tất cả TTBH ủy quyền tại Việt Nam.</p></details>
          <details className="warranty-faq"><summary>Mất phiếu mua hàng có được bảo hành không?</summary><p>Có. LAPTOPAI áp dụng bảo hành điện tử theo Số điện thoại và Số Serial Number (Service Tag) lưu trên hệ thống, không bắt buộc giữ hóa đơn giấy.</p></details>
          <details className="warranty-faq"><summary>Tôi có được mượn máy khác dùng không?</summary><p>Có. Với cam kết Zero-Downtime, nếu sản phẩm cần gửi bảo hành hãng quá 7 ngày, LAPTOPAI cung cấp máy tương đương để bạn làm việc.</p></details>
        </div>
      </div>
    </div>
  )
}
