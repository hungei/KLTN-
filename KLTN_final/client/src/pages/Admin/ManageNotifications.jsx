import React, { useState, useEffect, useMemo } from 'react'
import AdminModal from '../../components/Admin/AdminModal.jsx'
import {
  Bell, Send, Plus, Trash2, Edit3, RefreshCw, Users, User,
  Sparkles, Tag, ShoppingBag, ShieldCheck, Search, CheckCircle2, X, ExternalLink
} from 'lucide-react'
import { AdminLayout } from './Dashboard.jsx'
import {
  getAdminNotifications,
  createAdminNotification,
  updateAdminNotification,
  deleteAdminNotification,
  getAdminUsers,
} from '../../services/admin.service.js'
import { useToast } from '../../context/ToastContext.jsx'

const TYPE_META = {
  promo:  { label: 'Khuyến mãi & Voucher', cls: 'bg-rose-100 text-rose-700 dark:bg-rose-950/70 dark:text-rose-300 border-rose-200 dark:border-rose-800', icon: Tag },
  reward: { label: 'Điểm thưởng tích lũy', cls: 'bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300 border-amber-200 dark:border-amber-800', icon: Sparkles },
  order:  { label: 'Đơn hàng & Giao vận',  cls: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800', icon: ShoppingBag },
  system: { label: 'Thông báo hệ thống',   cls: 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800', icon: ShieldCheck },
}

const QUICK_TEMPLATES = [
  {
    title: '🔥 Siêu Sale Cuối Tuần - Giảm Tới 20% Toàn Bộ Laptop & Linh Kiện',
    message: 'Nhập mã SUMMER20 giảm ngay 20% cho đơn từ 10.000.000đ. Đặc biệt hoàn tất đơn nhận ngay điểm thưởng 10.000đ = 1 điểm!',
    type: 'promo',
    link: '/products',
  },
  {
    title: '🎁 Chính Sách Tích Điểm Thưởng Mới: 10.000đ = 1 Điểm',
    message: 'Mọi đơn hàng sau khi thanh toán và giao thành công sẽ được cộng tự động điểm thưởng thành viên. Dùng điểm trừ trực tiếp khi mua hàng (1 điểm = 1.000đ)!',
    type: 'reward',
    link: '/profile',
  },
  {
    title: '🎡 Vòng Quay May Mắn Đã Mở Thêm Lượt Quay Mới!',
    message: 'Quay ngay Vòng Quay May Mắn để săn Voucher giảm 15%, Lót chuột Gaming RGB XXL và Keo tản nhiệt Arctic MX-6 miễn phí.',
    type: 'promo',
    link: '/products',
  },
  {
    title: '🤖 Ra Mắt Phòng Máy 3D PC Builder & Trợ Lý AI Multi-Agent',
    message: 'Tự tay lắp ráp cấu hình PC 3D sống động và trò chuyện cùng hội đồng chuyên gia AI tư vấn cấu hình chuẩn xác theo ngân sách.',
    type: 'system',
    link: '/builder',
  },
]

const DEFAULT_FORM = {
  title: '',
  message: '',
  type: 'promo',
  targetType: 'all',
  userId: '',
  link: '/products',
}

export default function ManageNotifications() {
  const [notifications, setNotifications] = useState([])
  const [users, setUsers] = useState([])
  const [stats, setStats] = useState({ total: 0, broadcastCount: 0, personalCount: 0, unreadCount: 0 })
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState('all')
  const [modalOpen, setModalOpen] = useState(false)
  const [editingNoti, setEditingNoti] = useState(null)
  const [formData, setFormData] = useState(DEFAULT_FORM)

  const { addToast } = useToast()

  const loadData = async () => {
    setLoading(true)
    try {
      const [notiRes, usersRes] = await Promise.all([
        getAdminNotifications(),
        getAdminUsers(),
      ])
      if (notiRes) {
        setNotifications(notiRes.items || [])
        setStats({
          total: notiRes.total || 0,
          broadcastCount: notiRes.broadcastCount || 0,
          personalCount: notiRes.personalCount || 0,
          unreadCount: notiRes.unreadCount || 0,
        })
      }
      if (Array.isArray(usersRes)) {
        setUsers(usersRes)
      }
    } catch (err) {
      addToast(err?.response?.data?.detail || 'Không thể tải danh sách thông báo', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const filteredItems = useMemo(() => {
    return notifications.filter((n) => {
      if (typeFilter !== 'all' && n.type !== typeFilter) return false
      if (!search.trim()) return true
      const q = search.toLowerCase().trim()
      return (
        (n.title || '').toLowerCase().includes(q) ||
        (n.message || '').toLowerCase().includes(q) ||
        (n.userEmail || '').toLowerCase().includes(q) ||
        (n.userFullName || '').toLowerCase().includes(q)
      )
    })
  }, [notifications, typeFilter, search])

  const openCreateModal = (template = null) => {
    setEditingNoti(null)
    if (template) {
      setFormData({
        ...DEFAULT_FORM,
        title: template.title,
        message: template.message,
        type: template.type,
        link: template.link,
      })
    } else {
      setFormData(DEFAULT_FORM)
    }
    setModalOpen(true)
  }

  const openEditModal = (noti) => {
    setEditingNoti(noti)
    setFormData({
      title: noti.title || '',
      message: noti.message || '',
      type: noti.type || 'system',
      targetType: noti.userId ? 'user' : 'all',
      userId: noti.userId || '',
      link: noti.link || '',
    })
    setModalOpen(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!formData.title.trim() || !formData.message.trim()) {
      addToast('Vui lòng nhập đầy đủ tiêu đề và nội dung thông báo', 'warning')
      return
    }
    if (formData.targetType === 'user' && !formData.userId) {
      addToast('Vui lòng chọn khách hàng nhận thông báo', 'warning')
      return
    }

    setSubmitting(true)
    try {
      const payload = {
        title: formData.title.trim(),
        message: formData.message.trim(),
        type: formData.type,
        targetType: formData.targetType,
        userId: formData.targetType === 'user' ? Number(formData.userId) : null,
        link: formData.link.trim(),
      }
      if (editingNoti) {
        await updateAdminNotification(editingNoti.id, payload)
        addToast('Đã cập nhật thông báo và đồng bộ xuống PostgreSQL & MongoDB!', 'success')
      } else {
        await createAdminNotification(payload)
        addToast(
          payload.targetType === 'all'
            ? 'Đã phát thông báo tới toàn bộ khách hàng và đồng bộ xuống PostgreSQL & MongoDB!'
            : `Đã gửi thông báo riêng cho khách hàng #${payload.userId} và đồng bộ CSDL!`,
          'success'
        )
      }
      setModalOpen(false)
      window.dispatchEvent(new Event('notificationsUpdated'))
      await loadData()
    } catch (err) {
      addToast(err?.response?.data?.detail || 'Lỗi khi lưu thông báo', 'error')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (noti) => {
    if (!window.confirm(`Bạn có chắc chắn muốn xóa thông báo "${noti.title}"?`)) return
    try {
      await deleteAdminNotification(noti.id)
      addToast('Đã xóa thông báo và đồng bộ PostgreSQL & MongoDB', 'info')
      window.dispatchEvent(new Event('notificationsUpdated'))
      await loadData()
    } catch (err) {
      addToast(err?.response?.data?.detail || 'Không thể xóa thông báo', 'error')
    }
  }

  return (
    <AdminLayout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-200 dark:border-slate-800 pb-5">
          <div className="flex items-center gap-3">
            <div className="h-12 w-12 rounded-2xl bg-gradient-to-br from-indigo-600 to-violet-600 text-white flex items-center justify-center shadow-lg shadow-indigo-500/25">
              <Bell className="h-6 w-6" />
            </div>
            <div>
              <h1 className="text-2xl font-black text-slate-900 dark:text-white tracking-tight">
                Quản Lý & Phát Thông Báo Khách Hàng
              </h1>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                Phát thông báo thời gian thực tới chuông thông báo của khách hàng, đồng bộ 2 chiều với PostgreSQL (DBeaver) & MongoDB Compass
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={loadData}
              disabled={loading}
              className="btn btn-outline btn-sm gap-1.5 text-xs font-bold"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              <span>Làm mới</span>
            </button>
            <button
              type="button"
              onClick={() => openCreateModal()}
              className="btn btn-primary btn-sm gap-1.5 text-xs font-bold shadow-md shadow-indigo-500/25"
            >
              <Plus className="h-4 w-4" />
              <span>Phát Thông Báo Mới</span>
            </button>
          </div>
        </div>

        {/* KPI Cards */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="card p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl">
            <span className="text-[11px] font-bold uppercase text-slate-400 block">Tổng Thông Báo</span>
            <span className="text-2xl font-black text-slate-900 dark:text-white mt-1 block">{stats.total}</span>
            <span className="text-[10px] text-emerald-600 font-semibold mt-0.5 block">Đồng bộ PostgreSQL & Mongo</span>
          </div>
          <div className="card p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl">
            <span className="text-[11px] font-bold uppercase text-slate-400 block">Phát Toàn Hệ Thống</span>
            <span className="text-2xl font-black text-indigo-600 dark:text-indigo-400 mt-1 block">{stats.broadcastCount}</span>
            <span className="text-[10px] text-slate-400 mt-0.5 block">Gửi tất cả khách hàng</span>
          </div>
          <div className="card p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl">
            <span className="text-[11px] font-bold uppercase text-slate-400 block">Thông Báo Cá Nhân</span>
            <span className="text-2xl font-black text-emerald-600 dark:text-emerald-400 mt-1 block">{stats.personalCount}</span>
            <span className="text-[10px] text-slate-400 mt-0.5 block">Đơn hàng & Điểm thưởng</span>
          </div>
          <div className="card p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl">
            <span className="text-[11px] font-bold uppercase text-slate-400 block">Chưa Đọc</span>
            <span className="text-2xl font-black text-rose-600 dark:text-rose-400 mt-1 block">{stats.unreadCount}</span>
            <span className="text-[10px] text-slate-400 mt-0.5 block">Hiển thị chấm đỏ trên Header</span>
          </div>
        </div>

        {/* Quick Broadcast Templates */}
        <div className="card p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl space-y-3">
          <div className="flex items-center justify-between">
            <span className="text-xs font-extrabold uppercase tracking-wider text-slate-500 dark:text-slate-400 flex items-center gap-1.5">
              <Sparkles className="h-3.5 w-3.5 text-amber-500" />
              Mẫu phát thông báo nhanh (1 chạm)
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {QUICK_TEMPLATES.map((tpl, idx) => (
              <button
                key={idx}
                type="button"
                onClick={() => openCreateModal(tpl)}
                className="text-left p-3 rounded-xl border border-slate-200 dark:border-slate-800 hover:border-indigo-400 dark:hover:border-indigo-600 bg-slate-50/70 dark:bg-slate-800/40 transition-all group cursor-pointer"
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="text-xs font-bold text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-indigo-400 truncate">
                    {tpl.title}
                  </span>
                  <span className="text-[10px] font-bold text-indigo-600 dark:text-indigo-400 shrink-0">
                    Dùng mẫu →
                  </span>
                </div>
                <p className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-1">
                  {tpl.message}
                </p>
              </button>
            ))}
          </div>
        </div>

        {/* Filter & Search Bar */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-white dark:bg-slate-900 p-3.5 rounded-2xl border border-slate-200 dark:border-slate-800">
          <div className="flex flex-wrap items-center gap-1.5">
            {[
              { id: 'all', label: 'Tất cả' },
              { id: 'promo', label: 'Khuyến mãi' },
              { id: 'reward', label: 'Điểm thưởng' },
              { id: 'order', label: 'Đơn hàng' },
              { id: 'system', label: 'Hệ thống' },
            ].map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setTypeFilter(t.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold transition-colors cursor-pointer ${
                  typeFilter === t.id
                    ? 'bg-indigo-600 text-white'
                    : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-72">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Tìm tiêu đề, nội dung, email KH..."
              className="input pl-9 py-1.5 text-xs w-full"
            />
          </div>
        </div>

        {/* Notifications Table */}
        <div className="card overflow-hidden bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-800/80 border-b border-slate-200 dark:border-slate-700 text-[10px] font-bold uppercase text-slate-500">
                <tr>
                  <th className="p-3.5">ID</th>
                  <th className="p-3.5">Phân loại</th>
                  <th className="p-3.5">Đối tượng nhận</th>
                  <th className="p-3.5">Tiêu đề & Nội dung thông báo</th>
                  <th className="p-3.5">Liên kết</th>
                  <th className="p-3.5">Thời gian</th>
                  <th className="p-3.5 text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {filteredItems.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-slate-400">
                      {loading ? 'Đang tải thông báo...' : 'Không có thông báo nào phù hợp'}
                    </td>
                  </tr>
                ) : (
                  filteredItems.map((n) => {
                    const meta = TYPE_META[n.type] || TYPE_META.system
                    return (
                      <tr key={n.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                        <td className="p-3.5 font-mono font-bold text-indigo-600 dark:text-indigo-400">#{n.id}</td>
                        <td className="p-3.5">
                          <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold border ${meta.cls}`}>
                            {meta.label}
                          </span>
                        </td>
                        <td className="p-3.5">
                          {n.userId === null ? (
                            <span className="inline-flex items-center gap-1 font-bold text-indigo-600 dark:text-cyan-400">
                              <Users className="h-3.5 w-3.5" /> Toàn bộ khách hàng
                            </span>
                          ) : (
                            <div>
                              <div className="font-bold text-slate-900 dark:text-white flex items-center gap-1">
                                <User className="h-3 w-3 text-emerald-500" /> {n.userFullName} (#{n.userId})
                              </div>
                              <div className="text-[10px] font-mono text-slate-400">{n.userEmail}</div>
                            </div>
                          )}
                        </td>
                        <td className="p-3.5 max-w-md">
                          <div className="font-bold text-slate-900 dark:text-white">{n.title}</div>
                          <div className="text-slate-600 dark:text-slate-300 mt-0.5 line-clamp-2">{n.message}</div>
                        </td>
                        <td className="p-3.5 font-mono text-[11px] text-indigo-600 dark:text-cyan-400">
                          {n.link || '—'}
                        </td>
                        <td className="p-3.5 font-mono text-[11px] text-slate-400">
                          {n.createdAt ? new Date(n.createdAt).toLocaleString('vi-VN') : '—'}
                        </td>
                        <td className="p-3.5 text-right">
                          <div className="inline-flex items-center gap-1.5">
                            <button
                              type="button"
                              onClick={() => openEditModal(n)}
                              className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300"
                              title="Chỉnh sửa thông báo"
                            >
                              <Edit3 className="h-3.5 w-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => handleDelete(n)}
                              className="p-1.5 rounded-lg border border-rose-200 dark:border-rose-900/60 hover:bg-rose-50 dark:hover:bg-rose-950/50 text-rose-600"
                              title="Xóa thông báo"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    )
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Create / Edit Modal */}
      <AdminModal open={modalOpen} onClose={() => setModalOpen(false)}>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl max-w-lg w-full max-h-[88dvh] overflow-y-auto p-6 shadow-2xl space-y-5">
            <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
              <div className="flex items-center gap-2.5">
                <div className="h-9 w-9 rounded-xl bg-indigo-600 text-white flex items-center justify-center">
                  <Send className="h-4 w-4" />
                </div>
                <div>
                  <h3 className="text-base font-black text-slate-900 dark:text-white">
                    {editingNoti ? `Chỉnh sửa Thông báo #${editingNoti.id}` : 'Phát Thông Báo Mới Cho Khách Hàng'}
                  </h3>
                  <p className="text-[11px] text-slate-400">
                    Đồng bộ tức thì lên chuông thông báo Web, PostgreSQL (DBeaver) & MongoDB
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                className="p-1.5 rounded-xl text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="space-y-4 text-xs">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="font-bold text-slate-700 dark:text-slate-300 block mb-1">
                    Loại thông báo
                  </label>
                  <select
                    className="input w-full text-xs"
                    value={formData.type}
                    onChange={(e) => setFormData((p) => ({ ...p, type: e.target.value }))}
                  >
                    <option value="promo">Khuyến mãi & Voucher</option>
                    <option value="reward">Điểm thưởng tích lũy</option>
                    <option value="order">Đơn hàng & Giao vận</option>
                    <option value="system">Thông báo hệ thống</option>
                  </select>
                </div>

                <div>
                  <label className="font-bold text-slate-700 dark:text-slate-300 block mb-1">
                    Đối tượng khách hàng nhận
                  </label>
                  <select
                    className="input w-full text-xs"
                    value={formData.targetType}
                    onChange={(e) => setFormData((p) => ({ ...p, targetType: e.target.value }))}
                  >
                    <option value="all">Toàn bộ khách hàng (Broadcast)</option>
                    <option value="user">Một khách hàng cụ thể</option>
                  </select>
                </div>
              </div>

              {formData.targetType === 'user' && (
                <div>
                  <label className="font-bold text-slate-700 dark:text-slate-300 block mb-1">
                    Chọn khách hàng nhận thông báo <span className="text-rose-500">*</span>
                  </label>
                  <select
                    className="input w-full text-xs"
                    value={formData.userId}
                    onChange={(e) => setFormData((p) => ({ ...p, userId: e.target.value }))}
                    required
                  >
                    <option value="">-- Chọn tài khoản khách hàng --</option>
                    {users.map((u) => (
                      <option key={u.id} value={u.id}>
                        #{u.id} - {u.fullName} ({u.email}) — {u.points || 0} điểm
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="font-bold text-slate-700 dark:text-slate-300 block mb-1">
                  Tiêu đề thông báo <span className="text-rose-500">*</span>
                </label>
                <input
                  type="text"
                  className="input w-full text-xs font-bold"
                  value={formData.title}
                  onChange={(e) => setFormData((p) => ({ ...p, title: e.target.value }))}
                  placeholder="VD: Ưu đãi giảm 20% toàn bộ Laptop & Linh kiện PC..."
                  required
                />
              </div>

              <div>
                <label className="font-bold text-slate-700 dark:text-slate-300 block mb-1">
                  Nội dung thông báo chi tiết <span className="text-rose-500">*</span>
                </label>
                <textarea
                  rows={3}
                  className="input w-full text-xs resize-none"
                  value={formData.message}
                  onChange={(e) => setFormData((p) => ({ ...p, message: e.target.value }))}
                  placeholder="Nhập nội dung thông báo hiển thị cho khách hàng..."
                  required
                />
              </div>

              <div>
                <label className="font-bold text-slate-700 dark:text-slate-300 block mb-1">
                  Đường dẫn điều hướng khi khách bấm vào (Tùy chọn)
                </label>
                <input
                  type="text"
                  className="input w-full text-xs font-mono"
                  value={formData.link}
                  onChange={(e) => setFormData((p) => ({ ...p, link: e.target.value }))}
                  placeholder="/products, /orders, /profile, /builder..."
                />
              </div>

              <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-100 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setModalOpen(false)}
                  className="btn btn-outline btn-sm text-xs"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  className="btn btn-primary btn-sm text-xs font-bold gap-1.5"
                >
                  <Send className="h-3.5 w-3.5" />
                  <span>{submitting ? 'Đang phát & đồng bộ DB...' : editingNoti ? 'Lưu cập nhật' : 'Phát thông báo ngay'}</span>
                </button>
              </div>
            </form>
          </div>
      </AdminModal>
    </AdminLayout>
  )
}
