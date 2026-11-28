import React, { useState } from 'react'
import { motion } from 'framer-motion'
import {
  MapPin, Phone, Calendar, Clock, User, CheckCircle2,
  Sparkles, Coffee, Wifi, Car, ShieldCheck, ArrowRight
} from 'lucide-react'
import { useToast } from '../context/ToastContext.jsx'
import api from '../services/api.js'
import { fadeSlideUp, staggerContainer, EASE_PREMIUM } from '../utils/motion.js'

const STORES = [
  {
    id: 1,
    name: 'LAPTOPAI Flagship Quận 1',
    address: '123 Lê Lợi, Phường Bến Nghé, Quận 1, TP. Hồ Chí Minh',
    phone: '028.3822.8899',
    hours: '08:30 - 21:30 (Thứ 2 - Chủ Nhật)',
    tags: ['Showroom Flagship', 'Khu Demo 3D PC', 'TT Bảo hành ủy quyền'],
    highlights: ['Trải nghiệm hơn 50 mẫu laptop cao cấp', 'Khu custom PC tản nhiệt nước', 'Bãi đỗ ô tô miễn phí']
  },
  {
    id: 2,
    name: 'LAPTOPAI Cầu Giấy — Hà Nội',
    address: '456 Xuân Thủy, Phường Dịch Vọng Hậu, Cầu Giấy, Hà Nội',
    phone: '024.3754.6688',
    hours: '08:30 - 21:30 (Thứ 2 - Chủ Nhật)',
    tags: ['Trung tâm Gaming Gear', 'Bảo hành siêu tốc 1h'],
    highlights: ['Khu vực test máy chuyên dụng', 'Kỹ thuật viên tư vấn 1-1', 'Cà phê & nước ngọt miễn phí']
  },
  {
    id: 3,
    name: 'LAPTOPAI Hải Châu — Đà Nẵng',
    address: '78 Nguyễn Văn Linh, Quận Hải Châu, TP. Đà Nẵng',
    phone: '0236.3688.999',
    hours: '08:30 - 21:00 (Thứ 2 - Chủ Nhật)',
    tags: ['Chi nhánh miền Trung', 'Giao hàng 2h nội thành'],
    highlights: ['Đầy đủ linh kiện PC & Màn hình', 'Hỗ trợ vệ sinh máy miễn phí', 'Trả góp 0% duyệt 5 phút']
  }
]

export default function Stores() {
  const { addToast } = useToast()
  const [formData, setFormData] = useState({
    name: '',
    phone: '',
    storeId: STORES[0].id,
    date: '',
    time: ''
  })
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [submittedApt, setSubmittedApt] = useState(null)

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!formData.name.trim() || !formData.phone.trim() || !formData.date || !formData.time) {
      addToast('Vui lòng điền đầy đủ tất cả các trường thông tin!', 'warning')
      return
    }

    const selectedStore = STORES.find(s => s.id === formData.storeId) || STORES[0]
    setIsSubmitting(true)

    try {
      const res = await api.post('/extra/appointments', {
        user_name: formData.name.trim(),
        phone: formData.phone.trim(),
        store_location: `${selectedStore.name} (${selectedStore.address})`,
        date: formData.date,
        time: formData.time
      })

      addToast('Đặt lịch trải nghiệm thành công! Chuyên viên LAPTOPAI sẽ liên hệ xác nhận trong 15 phút.', 'success')
      setSubmittedApt(res.data?.appointment || { ...formData, store_location: selectedStore.name })
      setFormData({ name: '', phone: '', storeId: STORES[0].id, date: '', time: '' })
    } catch (err) {
      addToast(err?.response?.data?.detail || 'Không thể gửi lịch hẹn. Vui lòng thử lại sau ít phút.', 'error')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="page-container py-12 space-y-12 max-w-6xl mx-auto">
      {/* Hero Title */}
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: EASE_PREMIUM }}
        className="text-center space-y-3"
      >
        <div className="inline-flex items-center gap-2 rounded-full border border-brand-200 dark:border-brand-800 bg-brand-50/60 dark:bg-brand-950/60 px-3.5 py-1 text-xs font-bold text-brand dark:text-cyan-400 shadow-xs">
          <Sparkles className="h-3.5 w-3.5" /> Không gian công nghệ đỉnh cao
        </div>
        <h1 className="text-3xl sm:text-4xl font-black text-ink dark:text-white tracking-tight">Hệ Thống Showroom & Trải Nghiệm</h1>
        <p className="text-ink-muted dark:text-slate-400 text-sm sm:text-base max-w-2xl mx-auto leading-relaxed">
          Ghé thăm showroom của LAPTOPAI để trực tiếp trải nghiệm thực tế các dòng máy mới nhất, tự do test game, thử đồ họa và nhận tư vấn 1-1 từ chuyên gia.
        </p>
      </motion.div>

      {/* Facilities Banner */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[
          { icon: ShieldCheck, title: 'Bảo hành ủy quyền', desc: 'Linh kiện chính hãng 100%' },
          { icon: Coffee, title: 'Lounge tiếp khách', desc: 'Cà phê & đồ uống miễn phí' },
          { icon: Wifi, title: 'Wifi 6 Siêu tốc', desc: 'Thỏa sức tải game & benchmark' },
          { icon: Car, title: 'Đỗ xe thuận tiện', desc: 'Bãi đỗ ô tô & xe máy an toàn' },
        ].map((item, idx) => {
          const Icon = item.icon
          return (
            <div key={idx} className="flex items-center gap-3 p-4 rounded-2xl bg-white dark:bg-slate-900 border border-surface-200 dark:border-slate-800 shadow-sm transition-colors">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 dark:bg-brand-950/60 text-brand dark:text-cyan-400">
                <Icon className="h-5 w-5" />
              </div>
              <div className="min-w-0">
                <p className="text-xs font-bold text-ink dark:text-white truncate">{item.title}</p>
                <p className="text-[11px] text-ink-muted dark:text-slate-400 truncate">{item.desc}</p>
              </div>
            </div>
          )
        })}
      </div>

      <div className="grid lg:grid-cols-[1.1fr_0.9fr] gap-8 items-start">
        {/* Stores List */}
        <motion.div variants={staggerContainer(0.08)} initial="hidden" animate="show" className="space-y-4">
          <h2 className="font-bold text-lg text-ink dark:text-white flex items-center gap-2">
            <MapPin className="h-5 w-5 text-brand dark:text-cyan-400" /> Danh sách Showroom Toàn quốc
          </h2>

          {STORES.map((store) => {
            const isSelected = formData.storeId === store.id
            return (
              <motion.div
                key={store.id}
                variants={fadeSlideUp}
                onClick={() => setFormData(prev => ({ ...prev, storeId: store.id }))}
                className={`card p-5 cursor-pointer transition-all border ${
                  isSelected
                    ? 'border-brand dark:border-cyan-500 ring-2 ring-brand-100 dark:ring-cyan-500/20 shadow-card-hover bg-brand-50/10 dark:bg-cyan-500/5'
                    : 'border-surface-200 dark:border-slate-800 hover:border-brand-200 dark:hover:border-slate-700'
                }`}
              >
                <div className="flex items-start justify-between gap-3 mb-2">
                  <h3 className="font-bold text-base text-ink dark:text-white">{store.name}</h3>
                  <div className="flex flex-wrap gap-1">
                    {store.tags.map((t, tidx) => (
                      <span key={tidx} className="badge badge-brand text-[10px]">{t}</span>
                    ))}
                  </div>
                </div>

                <div className="space-y-2 text-xs text-ink-muted dark:text-slate-400 mb-3">
                  <p className="flex items-start gap-2">
                    <MapPin className="h-4 w-4 text-brand dark:text-cyan-400 shrink-0 mt-0.5" />
                    <span className="font-medium text-ink dark:text-slate-200">{store.address}</span>
                  </p>
                  <p className="flex items-center gap-2">
                    <Phone className="h-4 w-4 text-ink-faint dark:text-slate-400 shrink-0" />
                    <span>Hotline: <strong className="text-ink dark:text-slate-200">{store.phone}</strong></span>
                  </p>
                  <p className="flex items-center gap-2">
                    <Clock className="h-4 w-4 text-ink-faint dark:text-slate-400 shrink-0" />
                    <span>Mở cửa: {store.hours}</span>
                  </p>
                </div>

                <div className="pt-3 border-t border-surface-100 dark:border-slate-800 flex items-center justify-between">
                  <div className="flex items-center gap-2 text-[11px] text-ink-light dark:text-slate-300">
                    <CheckCircle2 className="h-3.5 w-3.5 text-positive-600 dark:text-emerald-400" />
                    <span>{store.highlights[0]}</span>
                  </div>
                  <span className={`text-xs font-semibold ${isSelected ? 'text-brand dark:text-cyan-400' : 'text-ink-muted dark:text-slate-400'}`}>
                    {isSelected ? '✓ Đang chọn showroom này' : 'Bấm để chọn'}
                  </span>
                </div>
              </motion.div>
            )
          })}
        </motion.div>

        {/* Booking Form Card */}
        <motion.div
          initial={{ opacity: 0, x: 20 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.5, ease: EASE_PREMIUM }}
        >
          <div className="card p-6 shadow-card-hover border border-surface-200 dark:border-slate-800 bg-white dark:bg-slate-900 transition-colors">
            <div className="mb-6 border-b border-surface-100 dark:border-slate-800 pb-4">
              <span className="badge badge-brand mb-2">Dịch vụ VIP</span>
              <h2 className="font-black text-ink dark:text-white text-xl tracking-tight">Đặt Lịch Trải Nghiệm Thực Tế</h2>
              <p className="text-xs text-ink-muted dark:text-slate-400 mt-1">
                Đặt lịch hẹn trước để được kỹ thuật viên chuẩn bị sẵn dàn máy, game và cấu hình theo yêu cầu của bạn.
              </p>
            </div>

            {submittedApt && (
              <div className="mb-6 rounded-2xl border border-positive-200 bg-positive-50/80 p-4 text-xs space-y-2">
                <div className="flex items-center gap-2 text-positive-800 font-bold">
                  <CheckCircle2 className="h-4 w-4 text-positive-600" />
                  <span>Lịch hẹn gần nhất đã được ghi nhận:</span>
                </div>
                <p className="text-positive-900 font-medium">
                  {submittedApt.user_name} — {submittedApt.phone} vào lúc <strong>{submittedApt.time}</strong> ngày <strong>{submittedApt.date}</strong>
                </p>
              </div>
            )}

            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="input-label text-xs">Họ và tên quý khách</label>
                <div className="relative">
                  <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5">
                    <User className="h-4 w-4 text-ink-faint" />
                  </div>
                  <input
                    type="text"
                    required
                    className="input pl-10"
                    placeholder="Nguyễn Văn A"
                    value={formData.name}
                    onChange={e => setFormData({ ...formData, name: e.target.value })}
                  />
                </div>
              </div>

              <div>
                <label className="input-label text-xs">Số điện thoại liên hệ</label>
                <div className="relative">
                  <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5">
                    <Phone className="h-4 w-4 text-ink-faint" />
                  </div>
                  <input
                    type="tel"
                    required
                    className="input pl-10"
                    placeholder="0912 345 678"
                    value={formData.phone}
                    onChange={e => setFormData({ ...formData, phone: e.target.value })}
                  />
                </div>
              </div>

              <div>
                <label className="input-label text-xs">Chi nhánh tiếp đón</label>
                <div className="relative">
                  <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5">
                    <MapPin className="h-4 w-4 text-ink-faint" />
                  </div>
                  <select
                    className="input pl-10"
                    value={formData.storeId}
                    onChange={e => setFormData({ ...formData, storeId: Number(e.target.value) })}
                  >
                    {STORES.map(s => (
                      <option key={s.id} value={s.id}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="input-label text-xs">Ngày hẹn</label>
                  <div className="relative">
                    <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5">
                      <Calendar className="h-4 w-4 text-ink-faint" />
                    </div>
                    <input
                      type="date"
                      required
                      className="input pl-10 text-xs"
                      value={formData.date}
                      onChange={e => setFormData({ ...formData, date: e.target.value })}
                    />
                  </div>
                </div>

                <div>
                  <label className="input-label text-xs">Khung giờ</label>
                  <div className="relative">
                    <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3.5">
                      <Clock className="h-4 w-4 text-ink-faint" />
                    </div>
                    <input
                      type="time"
                      required
                      className="input pl-10 text-xs"
                      value={formData.time}
                      onChange={e => setFormData({ ...formData, time: e.target.value })}
                    />
                  </div>
                </div>
              </div>

              <button
                type="submit"
                disabled={isSubmitting}
                className="btn btn-primary w-full mt-2 py-3 text-sm justify-center shadow-brand-md"
              >
                {isSubmitting ? 'Đang gửi thông tin...' : (
                  <>
                    <span>Xác nhận đặt lịch trải nghiệm</span>
                    <ArrowRight className="h-4 w-4" />
                  </>
                )}
              </button>

              <p className="text-[11px] text-ink-faint text-center leading-relaxed">
                Chúng tôi cam kết bảo mật thông tin cá nhân của bạn và không gửi tin nhắn rác.
              </p>
            </form>
          </div>
        </motion.div>
      </div>
    </div>
  )
}
