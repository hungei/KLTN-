import React, { useState, useEffect } from 'react'
import {
  Megaphone, Flame, Sparkles, Mail, Send, Eye, Trash2,
  Plus, RefreshCw, CheckCircle2, XCircle, Tag, ExternalLink,
  Layers, AlertCircle, Calendar, Percent, Image as ImageIcon,
  Check, ArrowRight, ShieldCheck, UploadCloud, Upload, X, FileImage
} from 'lucide-react'
import { AdminLayout } from './Dashboard.jsx'
import {
  fetchAdminPromotions,
  createPromotion,
  updatePromotion,
  deletePromotion,
  broadcastPromotionEmail,
  fetchPromotionEmailPreview,
  uploadBannerImage,
} from '../../services/promotion.service.js'
import { useToast } from '../../context/ToastContext.jsx'
import laptopHeroImg from '../../assets/images/laptop_hero.png'
import pcHeroImg from '../../assets/images/pc_hero.png'
import accessoriesHeroImg from '../../assets/images/accessories_hero.png'
import aiBuildLogo from '../../assets/images/ai_build_logo.jpg'
import componentCategoryImg from '../../assets/images/home-hardware/gpu.webp'

const PRESET_BANNERS = [
  { label: 'Laptop Gaming AI', value: '/assets/images/laptop_hero.png', preview: laptopHeroImg },
  { label: 'Dàn PC 3D Simulation', value: '/assets/images/pc_hero.png', preview: pcHeroImg },
  { label: 'Card Đồ Họa & Linh Kiện', value: '/assets/images/home-hardware/gpu.webp', preview: componentCategoryImg },
  { label: 'Trợ Lý Tư Vấn AI', value: '/assets/images/ai_build_logo.jpg', preview: aiBuildLogo },
  { label: 'Phụ Kiện & Màn Hình', value: '/assets/images/accessories_hero.png', preview: accessoriesHeroImg },
]

const THEME_OPTIONS = [
  { id: 'theme-fire', label: 'Lửa Đỏ Siêu Sale', color: '#f43f5e', bg: 'from-rose-950 via-rose-900 to-red-950' },
  { id: 'theme-cyber', label: 'Cyberpunk Xanh', color: '#06b6d4', bg: 'from-slate-950 via-cyan-950 to-blue-950' },
  { id: 'theme-laptop', label: 'Tím Hologram AI', color: '#c084fc', bg: 'from-slate-950 via-purple-950 to-indigo-950' },
  { id: 'theme-linhkien', label: 'Xanh Emerald Tech', color: '#10b981', bg: 'from-slate-950 via-emerald-950 to-teal-950' },
  { id: 'theme-gold', label: 'Hoàng Kim VIP', color: '#f59e0b', bg: 'from-slate-950 via-amber-950 to-yellow-950' },
]

const DEFAULT_FORM = {
  title: '',
  subtitle: '',
  description: '',
  badgeText: 'SIÊU KHUYẾN MÃI • HOT DEAL',
  imageUrl: '/assets/images/laptop_hero.png',
  ctaText: 'Săn Deal Ngay',
  ctaLink: '/products?category=laptop',
  couponCode: '',
  discountPercent: 15,
  themeClass: 'theme-fire',
  accentColor: '#f43f5e',
  isActive: true,
  sendEmail: true,
}

export default function ManagePromotions() {
  const [promotions, setPromotions] = useState([])
  const [loading, setLoading] = useState(true)
  const [stats, setStats] = useState({ total: 0, activeCount: 0, totalCustomerEmails: 0 })
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formData, setFormData] = useState(DEFAULT_FORM)

  // Preview Email Modal State
  const [previewModal, setPreviewModal] = useState({ open: false, title: '', html: '', loading: false })
  const [broadcastingId, setBroadcastingId] = useState(null)
  const [isUploading, setIsUploading] = useState(false)

  const { addToast } = useToast()

  const handleBannerFileUpload = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setIsUploading(true)
    try {
      const res = await uploadBannerImage(file)
      if (res && res.imageUrl) {
        setFormData(prev => ({ ...prev, imageUrl: res.imageUrl }))
        addToast('Tải ảnh banner lên thành công!', 'success')
      }
    } catch (err) {
      console.error(err)
      const msg = err.response?.data?.detail || err.message || 'Lỗi tải ảnh'
      addToast('Lỗi khi tải ảnh banner: ' + msg, 'error')
    } finally {
      setIsUploading(false)
      e.target.value = ''
    }
  }

  const loadData = async () => {
    try {
      setLoading(true)
      const data = await fetchAdminPromotions()
      if (data) {
        setPromotions(data.promotions || [])
        setStats({
          total: data.total || 0,
          activeCount: data.activeCount || 0,
          totalCustomerEmails: data.totalCustomerEmails || 0,
        })
      }
    } catch (err) {
      console.error(err)
      addToast('Không thể tải danh sách chương trình khuyến mãi', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleCreatePromotion = async (e) => {
    e.preventDefault()
    if (!formData.title.trim()) {
      addToast('Vui lòng nhập tên chương trình khuyến mãi', 'warning')
      return
    }

    try {
      setSubmitting(true)
      const res = await createPromotion(formData)
      addToast(
        res.message || `Đã tạo chương trình '${formData.title}' thành công! ${formData.sendEmail ? 'Đang gửi mail cho khách hàng...' : ''}`,
        'success'
      )
      setIsModalOpen(false)
      setFormData(DEFAULT_FORM)
      await loadData()
    } catch (err) {
      console.error(err)
      addToast(err.response?.data?.detail || 'Lỗi khi tạo chương trình khuyến mãi', 'error')
    } finally {
      setSubmitting(false)
    }
  }

  const handleToggleActive = async (promo) => {
    try {
      const nextActive = !promo.isActive
      await updatePromotion(promo.id, { isActive: nextActive })
      addToast(`Đã ${nextActive ? 'bật hiển thị' : 'tắt hiển thị'} banner trên trang chủ`, 'success')
      await loadData()
    } catch (err) {
      console.error(err)
      addToast('Không thể cập nhật trạng thái banner', 'error')
    }
  }

  const handleDelete = async (promo) => {
    if (!window.confirm(`Bạn có chắc muốn xóa chương trình khuyến mãi "${promo.title}"?`)) return
    try {
      await deletePromotion(promo.id)
      addToast('Đã xóa chương trình khuyến mãi thành công', 'success')
      await loadData()
    } catch (err) {
      console.error(err)
      addToast('Lỗi khi xóa chương trình', 'error')
    }
  }

  const handleBroadcastEmail = async (promo) => {
    if (!window.confirm(`Gửi email quảng cáo chương trình "${promo.title}" tới toàn bộ khách hàng có email (${stats.totalCustomerEmails} người nhận)?`)) return
    try {
      setBroadcastingId(promo.id)
      const res = await broadcastPromotionEmail(promo.id)
      addToast(res.message || `Đã bắt đầu gửi email tới ${res.recipientsCount} khách hàng!`, 'success')
      await loadData()
    } catch (err) {
      console.error(err)
      addToast('Lỗi khi gửi email quảng cáo', 'error')
    } finally {
      setBroadcastingId(null)
    }
  }

  const handleOpenEmailPreview = async (promo) => {
    setPreviewModal({ open: true, title: promo.title, html: '', loading: true })
    try {
      const res = await fetchPromotionEmailPreview(promo.id)
      setPreviewModal({ open: true, title: promo.title, html: res.html, loading: false })
    } catch (err) {
      console.error(err)
      addToast('Không thể tải bản xem trước email', 'error')
      setPreviewModal({ open: false, title: '', html: '', loading: false })
    }
  }

  return (
    <AdminLayout>
      <div className="p-6 max-w-7xl mx-auto space-y-6">
        {/* Header Bar */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-5">
          <div>
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-gradient-to-br from-rose-500 to-red-600 text-white shadow-lg shadow-rose-500/25">
                <Megaphone className="h-6 w-6" />
              </div>
              <div>
                <h1 className="text-2xl font-black tracking-tight text-slate-900 dark:text-white">
                  Chương Trình Khuyến Mãi & Banner Trang Chủ
                </h1>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                  Tạo chiến dịch ưu đãi, tự động hiển thị banner quay ở trang chủ và tự gửi email quảng cáo tới khách hàng.
                </p>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={loadData}
              disabled={loading}
              className="p-2 rounded-xl border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 transition-colors"
              title="Làm mới dữ liệu"
            >
              <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
            <button
              type="button"
              onClick={() => setIsModalOpen(true)}
              className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white text-xs font-bold shadow-md shadow-rose-600/30 transition-all hover:scale-[1.02] active:scale-[0.98]"
            >
              <Plus className="h-4 w-4" />
              <span>Tạo Khuyến Mãi Mới</span>
            </button>
          </div>
        </div>

        {/* Stats Row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-4 rounded-2xl bg-white dark:bg-[#0d111d] border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Tổng Chiến Dịch</span>
              <span className="text-2xl font-black text-slate-900 dark:text-white mt-1 block">{stats.total}</span>
              <span className="text-[10px] text-slate-400 block mt-0.5">Khuyến mãi đã tạo</span>
            </div>
            <div className="h-11 w-11 rounded-xl bg-indigo-50 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
              <Layers className="h-5 w-5" />
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-[#0d111d] border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Banner Đang Chạy</span>
              <span className="text-2xl font-black text-emerald-600 dark:text-emerald-400 mt-1 block">{stats.activeCount}</span>
              <span className="text-[10px] text-slate-400 block mt-0.5">Hiển thị ở trang chủ</span>
            </div>
            <div className="h-11 w-11 rounded-xl bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400 flex items-center justify-center">
              <Flame className="h-5 w-5" />
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-[#0d111d] border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Khách Hàng Có Email</span>
              <span className="text-2xl font-black text-blue-600 dark:text-blue-400 mt-1 block">{stats.totalCustomerEmails}</span>
              <span className="text-[10px] text-slate-400 block mt-0.5">Tài khoản & người nhận tin</span>
            </div>
            <div className="h-11 w-11 rounded-xl bg-blue-50 dark:bg-blue-950/40 text-blue-600 dark:text-blue-400 flex items-center justify-center">
              <Mail className="h-5 w-5" />
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-white dark:bg-[#0d111d] border border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between">
            <div>
              <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Tự Động Marketing</span>
              <span className="text-sm font-black text-rose-600 dark:text-rose-400 mt-2 block flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4" /> Kích Hoạt Sẵn Sàng
              </span>
              <span className="text-[10px] text-slate-400 block mt-0.5">Banner + Email HTML</span>
            </div>
            <div className="h-11 w-11 rounded-xl bg-rose-50 dark:bg-rose-950/40 text-rose-600 dark:text-rose-400 flex items-center justify-center">
              <Sparkles className="h-5 w-5" />
            </div>
          </div>
        </div>

        {/* Promotions List */}
        <div className="rounded-2xl bg-white dark:bg-[#0d111d] border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
          <div className="px-6 py-4 border-b border-slate-100 dark:border-slate-800/80 flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <Flame className="h-4 w-4 text-rose-500" />
              <span>Danh Sách Chiến Dịch & Banner Trang Chủ</span>
            </h2>
            <span className="text-xs text-slate-400 font-medium">
              Hiển thị {promotions.length} chiến dịch
            </span>
          </div>

          {loading ? (
            <div className="py-16 flex flex-col items-center justify-center gap-3 text-slate-400">
              <div className="h-8 w-8 rounded-full border-2 border-rose-500/20 border-t-rose-500 animate-spin" />
              <span className="text-xs font-semibold">Đang tải danh sách khuyến mãi...</span>
            </div>
          ) : promotions.length === 0 ? (
            <div className="py-16 text-center text-slate-400 space-y-3">
              <div className="h-14 w-14 rounded-full bg-slate-100 dark:bg-slate-800/60 mx-auto flex items-center justify-center text-slate-400">
                <Megaphone className="h-7 w-7" />
              </div>
              <p className="text-sm font-medium">Chưa có chương trình khuyến mãi nào được tạo.</p>
              <button
                type="button"
                onClick={() => setIsModalOpen(true)}
                className="px-4 py-2 rounded-xl bg-rose-600 text-white text-xs font-bold hover:bg-rose-500 transition-colors"
              >
                Tạo chiến dịch đầu tiên ngay
              </button>
            </div>
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800/60">
              {promotions.map((promo) => {
                const isBroadcasting = broadcastingId === promo.id

                return (
                  <div
                    key={promo.id}
                    className="p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-5 hover:bg-slate-50/60 dark:hover:bg-slate-800/30 transition-colors"
                  >
                    {/* Left Banner Info */}
                    <div className="flex items-start sm:items-center gap-4 flex-1">
                      <div className="h-20 w-28 sm:h-24 sm:w-36 rounded-xl bg-slate-900 overflow-hidden shrink-0 border border-slate-200 dark:border-slate-800 relative group shadow-sm">
                        <img
                          src={promo.imageUrl || laptopHeroImg}
                          alt={promo.title}
                          className="h-full w-full object-cover group-hover:scale-105 transition-transform"
                        />
                        {promo.isActive && (
                          <span className="absolute top-1.5 left-1.5 px-2 py-0.5 rounded-full text-[9px] font-black uppercase tracking-wider bg-emerald-500 text-white shadow">
                            Live Banner
                          </span>
                        )}
                      </div>

                      <div className="space-y-1.5 flex-1 min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="px-2 py-0.5 rounded-md text-[10px] font-black uppercase tracking-wider bg-rose-50 dark:bg-rose-950/40 text-rose-600 dark:text-rose-400 border border-rose-200 dark:border-rose-900/50">
                            {promo.badgeText || 'HOT DEAL'}
                          </span>
                          {promo.couponCode && (
                            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[10px] font-mono font-bold bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-400 border border-amber-200 dark:border-amber-900/50">
                              <Tag className="h-3 w-3" />
                              {promo.couponCode} {promo.discountPercent > 0 && `(-${promo.discountPercent}%)`}
                            </span>
                          )}
                          <span className="text-[10px] text-slate-400">
                            ID #{promo.id}
                          </span>
                        </div>

                        <h3 className="text-base font-bold text-slate-900 dark:text-white truncate">
                          {promo.title}
                        </h3>

                        <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2 max-w-2xl">
                          {promo.subtitle || promo.description || 'Không có mô tả phụ'}
                        </p>

                        <div className="flex flex-wrap items-center gap-3 pt-1 text-[11px] text-slate-400 font-medium">
                          <span className="flex items-center gap-1 text-blue-600 dark:text-blue-400">
                            <Mail className="h-3.5 w-3.5" />
                            Đã gửi mail: <strong className="font-bold">{promo.sentEmailCount || 0}</strong> khách hàng
                          </span>
                          <span>•</span>
                          <span>Link: <code className="text-slate-600 dark:text-slate-300 font-mono text-[10px]">{promo.ctaLink}</code></span>
                        </div>
                      </div>
                    </div>

                    {/* Right Controls */}
                    <div className="flex flex-wrap items-center gap-3 shrink-0 pt-2 lg:pt-0 border-t lg:border-t-0 border-slate-100 dark:border-slate-800">
                      {/* Banner Toggle Switch */}
                      <div className="flex items-center gap-2 mr-2">
                        <button
                          type="button"
                          onClick={() => handleToggleActive(promo)}
                          className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors duration-200 ease-in-out focus:outline-none ${
                            promo.isActive ? 'bg-emerald-500' : 'bg-slate-300 dark:bg-slate-700'
                          }`}
                          role="switch"
                          aria-checked={promo.isActive}
                          title={promo.isActive ? 'Nhấn để tắt banner trang chủ' : 'Nhấn để bật banner trang chủ'}
                        >
                          <span
                            className={`pointer-events-none inline-block h-5 w-5 transform rounded-full bg-white shadow ring-0 transition duration-200 ease-in-out ${
                              promo.isActive ? 'translate-x-5' : 'translate-x-0'
                            }`}
                          />
                        </button>
                        <span className="text-xs font-semibold text-slate-600 dark:text-slate-300 min-w-[70px]">
                          {promo.isActive ? 'Đang chạy' : 'Tạm dừng'}
                        </span>
                      </div>

                      {/* Action buttons */}
                      <button
                        type="button"
                        onClick={() => handleOpenEmailPreview(promo)}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-800 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-semibold transition-colors"
                        title="Xem trước mẫu email gửi cho khách hàng"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        <span>Xem mail</span>
                      </button>

                      <button
                        type="button"
                        onClick={() => handleBroadcastEmail(promo)}
                        disabled={isBroadcasting}
                        className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-50 dark:bg-blue-950/50 hover:bg-blue-100 dark:hover:bg-blue-900/50 text-blue-600 dark:text-blue-400 border border-blue-200 dark:border-blue-900/60 text-xs font-semibold transition-colors"
                        title="Gửi lại email cho toàn bộ khách hàng"
                      >
                        <Send className={`h-3.5 w-3.5 ${isBroadcasting ? 'animate-bounce' : ''}`} />
                        <span>{isBroadcasting ? 'Đang gửi...' : 'Gửi lại mail'}</span>
                      </button>

                      <button
                        type="button"
                        onClick={() => handleDelete(promo)}
                        className="p-1.5 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40 text-slate-400 hover:text-rose-600 dark:hover:text-rose-400 transition-colors"
                        title="Xóa chương trình"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
        </div>

        {/* Modal Tạo Khuyến Mãi Mới */}
        {isModalOpen && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in overflow-y-auto">
            <div className="bg-white dark:bg-[#0f1422] rounded-2xl shadow-2xl border border-slate-200 dark:border-slate-800 max-w-2xl w-full my-8 overflow-hidden">
              {/* Modal Header */}
              <div className="px-6 py-4 bg-gradient-to-r from-rose-600 to-red-600 text-white flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <Flame className="h-5 w-5" />
                  <h3 className="text-base font-bold">Tạo Chương Trình Khuyến Mãi Mới</h3>
                </div>
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="text-white/80 hover:text-white text-lg font-bold p-1 leading-none"
                >
                  ✕
                </button>
              </div>

              {/* Modal Body Form */}
              <form onSubmit={handleCreatePromotion} className="p-6 space-y-4 max-h-[75vh] overflow-y-auto">
                {/* 1. Tên chương trình */}
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                    Tên chương trình khuyến mãi *
                  </label>
                  <input
                    type="text"
                    required
                    placeholder="VD: Siêu Hội Công Nghệ & AI 2026 - Giảm Đến 30%"
                    value={formData.title}
                    onChange={(e) => setFormData({ ...formData, title: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-rose-500 font-semibold"
                  />
                </div>

                {/* 2. Tiêu đề phụ */}
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                    Tiêu đề phụ / Mô tả ngắn gọn
                  </label>
                  <input
                    type="text"
                    placeholder="VD: Sắm Laptop Gaming, Card Đồ Họa RTX 40 Series với giá sốc nhất năm."
                    value={formData.subtitle}
                    onChange={(e) => setFormData({ ...formData, subtitle: e.target.value })}
                    className="w-full px-3.5 py-2.5 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-sm focus:outline-none focus:ring-2 focus:ring-rose-500"
                  />
                </div>

                {/* 3. Badge & Theme Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                      Nhãn nổi bật (Badge)
                    </label>
                    <input
                      type="text"
                      placeholder="VD: SIÊU ƯU ĐÃI • FLASH SALE"
                      value={formData.badgeText}
                      onChange={(e) => setFormData({ ...formData, badgeText: e.target.value })}
                      className="w-full px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-rose-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                      Màu sắc chủ đạo Banner
                    </label>
                    <select
                      value={formData.themeClass}
                      onChange={(e) => {
                        const sel = THEME_OPTIONS.find(t => t.id === e.target.value)
                        setFormData({
                          ...formData,
                          themeClass: e.target.value,
                          accentColor: sel ? sel.color : '#f43f5e',
                        })
                      }}
                      className="w-full px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-rose-500"
                    >
                      {THEME_OPTIONS.map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {/* 4. Hình ảnh Banner trang chủ (Upload từ máy tính hoặc chọn mẫu) */}
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
                      Hình ảnh Banner trang chủ
                    </label>
                    <span className="text-[11px] text-slate-400">Hỗ trợ PNG, JPG, WEBP, GIF</span>
                  </div>

                  {/* Khu vực Upload ảnh trực tiếp từ máy tính */}
                  <div className="p-3.5 rounded-xl border-2 border-dashed border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-900/50 flex flex-col sm:flex-row items-center gap-4">
                    {/* Thumbnail Preview */}
                    <div className="h-20 w-32 rounded-lg bg-slate-950 overflow-hidden relative shrink-0 border border-slate-200 dark:border-slate-800 shadow-xs flex items-center justify-center">
                      {formData.imageUrl ? (
                        <img
                          src={formData.imageUrl}
                          alt="Banner Preview"
                          className="h-full w-full object-cover"
                        />
                      ) : (
                        <FileImage className="h-8 w-8 text-slate-600" />
                      )}
                      {isUploading && (
                        <div className="absolute inset-0 bg-black/70 flex items-center justify-center">
                          <RefreshCw className="h-5 w-5 text-rose-400 animate-spin" />
                        </div>
                      )}
                    </div>

                    {/* Upload actions */}
                    <div className="flex-1 space-y-1.5 text-center sm:text-left">
                      <div className="flex flex-wrap items-center gap-2">
                        <label className="cursor-pointer inline-flex items-center gap-2 px-3 py-1.5 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-bold transition-all shadow-sm">
                          <UploadCloud className="h-4 w-4" />
                          <span>{isUploading ? 'Đang tải lên...' : 'Chọn ảnh từ máy tính (Upload)'}</span>
                          <input
                            type="file"
                            accept="image/*"
                            disabled={isUploading}
                            onChange={handleBannerFileUpload}
                            className="hidden"
                          />
                        </label>
                        {formData.imageUrl && (
                          <button
                            type="button"
                            onClick={() => setFormData({ ...formData, imageUrl: '' })}
                            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-slate-200 dark:hover:bg-slate-800 text-xs font-semibold text-slate-600 dark:text-slate-400"
                          >
                            <X className="h-3.5 w-3.5" />
                            <span>Xóa ảnh</span>
                          </button>
                        )}
                      </div>
                      <p className="text-[11px] text-slate-500 dark:text-slate-400 leading-tight">
                        Tải hình ảnh từ máy tính của bạn lên máy chủ để làm banner chạy ngoài trang chủ.
                      </p>
                    </div>
                  </div>

                  {/* Bộ sưu tập mẫu có sẵn */}
                  <div>
                    <span className="text-[11px] font-bold text-slate-500 dark:text-slate-400 block mb-1.5">
                      Hoặc chọn nhanh từ bộ sưu tập có sẵn:
                    </span>
                    <div className="grid grid-cols-5 gap-2 mb-2">
                      {PRESET_BANNERS.map((b) => {
                        const isSelected = formData.imageUrl === b.value
                        return (
                          <button
                            key={b.value}
                            type="button"
                            onClick={() => setFormData({ ...formData, imageUrl: b.value })}
                            className={`relative rounded-lg overflow-hidden border-2 text-center p-1 transition-all ${
                              isSelected
                                ? 'border-rose-500 ring-2 ring-rose-500/30'
                                : 'border-slate-200 dark:border-slate-800 opacity-70 hover:opacity-100'
                            }`}
                          >
                            <img src={b.preview} alt={b.label} className="h-10 w-full object-cover rounded" />
                            <span className="text-[9px] font-semibold block truncate mt-1 text-slate-700 dark:text-slate-300">
                              {b.label}
                            </span>
                            {isSelected && (
                              <div className="absolute top-1 right-1 h-3.5 w-3.5 bg-rose-500 text-white rounded-full flex items-center justify-center">
                                <Check className="h-2 w-2 stroke-[3]" />
                              </div>
                            )}
                          </button>
                        )
                      })}
                    </div>
                  </div>

                  {/* Nhập URL thủ công */}
                  <input
                    type="text"
                    placeholder="Hoặc nhập đường dẫn ảnh (URL hoặc /images/...)"
                    value={formData.imageUrl}
                    onChange={(e) => setFormData({ ...formData, imageUrl: e.target.value })}
                    className="w-full px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-rose-500"
                  />
                </div>

                {/* 5. Mã Coupon & Mức giảm % */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                      Mã Voucher tặng kèm (Tùy chọn)
                    </label>
                    <input
                      type="text"
                      placeholder="VD: TECHSALE20"
                      value={formData.couponCode}
                      onChange={(e) => setFormData({ ...formData, couponCode: e.target.value.toUpperCase() })}
                      className="w-full px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs font-mono font-bold focus:outline-none focus:ring-2 focus:ring-rose-500"
                    />
                    <span className="text-[10px] text-slate-400 mt-0.5 block">
                      Tự động tạo mã trong kho voucher nếu chưa có
                    </span>
                  </div>

                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                      Mức giảm giá (%)
                    </label>
                    <div className="relative">
                      <input
                        type="number"
                        min="0"
                        max="100"
                        placeholder="15"
                        value={formData.discountPercent}
                        onChange={(e) => setFormData({ ...formData, discountPercent: Number(e.target.value) })}
                        className="w-full px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-rose-500 pl-8 font-semibold"
                      />
                      <Percent className="h-3.5 w-3.5 absolute left-2.5 top-2.5 text-slate-400" />
                    </div>
                  </div>
                </div>

                {/* 6. Nút CTA & Link */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                      Chữ trên nút Banner (CTA)
                    </label>
                    <input
                      type="text"
                      placeholder="VD: Săn Deal Ngay"
                      value={formData.ctaText}
                      onChange={(e) => setFormData({ ...formData, ctaText: e.target.value })}
                      className="w-full px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-rose-500"
                    />
                  </div>

                  <div>
                    <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                      Đường dẫn chuyển hướng
                    </label>
                    <input
                      type="text"
                      placeholder="VD: /products?category=laptop"
                      value={formData.ctaLink}
                      onChange={(e) => setFormData({ ...formData, ctaLink: e.target.value })}
                      className="w-full px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-rose-500"
                    />
                  </div>
                </div>

                {/* 7. Nội dung chi tiết email */}
                <div>
                  <label className="block text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300 mb-1">
                    Nội dung thư gửi quảng cáo cho khách hàng
                  </label>
                  <textarea
                    rows="3"
                    placeholder="Mô tả các ưu đãi nổi bật, quà tặng đi kèm và điều kiện áp dụng để gửi đến hộp thư của khách hàng..."
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    className="w-full px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-900 dark:text-white text-xs focus:outline-none focus:ring-2 focus:ring-rose-500"
                  />
                </div>

                {/* 8. Tùy chọn Tự động hóa */}
                <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200 dark:border-slate-800 space-y-3">
                  <label className="flex items-center gap-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.isActive}
                      onChange={(e) => setFormData({ ...formData, isActive: e.target.checked })}
                      className="h-4 w-4 rounded border-slate-300 text-rose-600 focus:ring-rose-500"
                    />
                    <div>
                      <span className="text-xs font-bold text-slate-800 dark:text-slate-200 block">
                        Hiển thị Banner chạy ở Trang chủ ngay lập tức
                      </span>
                      <span className="text-[10px] text-slate-500 block">
                        Banner sẽ được đưa vào danh sách slider xoay vòng tự động tại trang chủ cửa hàng
                      </span>
                    </div>
                  </label>

                  <label className="flex items-center gap-3 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={formData.sendEmail}
                      onChange={(e) => setFormData({ ...formData, sendEmail: e.target.checked })}
                      className="h-4 w-4 rounded border-slate-300 text-rose-600 focus:ring-rose-500"
                    />
                    <div>
                      <span className="text-xs font-bold text-slate-800 dark:text-slate-200 block flex items-center gap-1.5">
                        <Mail className="h-3.5 w-3.5 text-blue-500" />
                        Tự động gửi mail quảng cáo cho danh sách khách hàng có email ({stats.totalCustomerEmails} người nhận)
                      </span>
                      <span className="text-[10px] text-slate-500 block">
                        Hệ thống sẽ tự động gửi email HTML chuẩn chuyên nghiệp qua Background Task mà không làm đơ trang
                      </span>
                    </div>
                  </label>
                </div>

                {/* Modal Footer Buttons */}
                <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-200 dark:border-slate-800">
                  <button
                    type="button"
                    onClick={() => setIsModalOpen(false)}
                    className="px-4 py-2 rounded-xl border border-slate-200 dark:border-slate-800 text-xs font-semibold text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                  >
                    Hủy bỏ
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white text-xs font-bold shadow-lg shadow-rose-600/30 transition-all hover:scale-[1.02] active:scale-[0.98] disabled:opacity-60"
                  >
                    {submitting ? (
                      <>
                        <RefreshCw className="h-4 w-4 animate-spin" />
                        <span>Đang xử lý & gửi mail...</span>
                      </>
                    ) : (
                      <>
                        <Sparkles className="h-4 w-4" />
                        <span>Tạo Chương Trình & Tự Gửi Mail Quảng Cáo</span>
                      </>
                    )}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Xem Trước Email HTML (Email Preview Modal) */}
        {previewModal.open && (
          <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-fade-in">
            <div className="bg-white dark:bg-[#0f1422] rounded-2xl shadow-2xl border border-slate-200 dark:border-slate-800 max-w-3xl w-full my-6 overflow-hidden flex flex-col max-h-[90vh]">
              {/* Header */}
              <div className="px-6 py-4 bg-slate-900 text-white flex items-center justify-between border-b border-slate-800">
                <div className="flex items-center gap-2.5">
                  <Mail className="h-5 w-5 text-rose-500" />
                  <div>
                    <h3 className="text-sm font-bold truncate max-w-lg">
                      Xem Trước Email Quảng Cáo: {previewModal.title}
                    </h3>
                    <span className="text-[10px] text-slate-400">
                      Mẫu email khách hàng sẽ nhận được trong hòm thư cá nhân
                    </span>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => setPreviewModal({ open: false, title: '', html: '', loading: false })}
                  className="text-white/80 hover:text-white text-lg font-bold p-1 leading-none"
                >
                  ✕
                </button>
              </div>

              {/* Body */}
              <div className="p-4 flex-1 overflow-y-auto bg-slate-100 dark:bg-slate-950 flex items-center justify-center min-h-[450px]">
                {previewModal.loading ? (
                  <div className="flex flex-col items-center gap-2 text-slate-400">
                    <RefreshCw className="h-6 w-6 animate-spin text-rose-500" />
                    <span className="text-xs">Đang tải bản mẫu email...</span>
                  </div>
                ) : (
                  <iframe
                    srcDoc={previewModal.html}
                    title="Email Preview"
                    className="w-full h-[520px] rounded-xl border border-slate-300 dark:border-slate-800 bg-white shadow-sm"
                  />
                )}
              </div>

              {/* Footer */}
              <div className="px-6 py-3 bg-white dark:bg-[#0f1422] border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
                <span className="text-[11px] text-slate-500 flex items-center gap-1.5">
                  <ShieldCheck className="h-3.5 w-3.5 text-emerald-500" />
                  Chuẩn Responsive trên cả Điện thoại & Máy tính
                </span>
                <button
                  type="button"
                  onClick={() => setPreviewModal({ open: false, title: '', html: '', loading: false })}
                  className="px-4 py-1.5 rounded-lg bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-semibold hover:bg-slate-300 transition-colors"
                >
                  Đóng
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AdminLayout>
  )
}
