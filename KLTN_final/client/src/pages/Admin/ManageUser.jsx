import { useEffect, useMemo, useRef, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Users, Search, Download, MoreHorizontal, X, Shield, Trash2, CheckCircle2, AlertCircle } from 'lucide-react'
import { getAdminUsers, updateUserRole, deleteAdminUser } from '../../services/admin.service.js'
import { AdminLayout } from './Dashboard.jsx'
import { fadeSlideUp, staggerContainer, EASE_PREMIUM } from '../../utils/motion.js'
import { useAuth } from '../../context/AuthContext.jsx'

function RoleBadge({ role }) {
  if (role === 'admin') return <span className="badge badge-brand">Admin</span>
  return <span className="badge badge-neutral">Người dùng</span>
}

function Avatar({ name, email }) {
  const initials = (name || email || '?')
    .split(' ')
    .map(w => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()

  const colors = [
    'bg-indigo-100 text-brand',
    'bg-emerald-100 text-emerald-700',
    'bg-amber-100 text-amber-700',
    'bg-pink-100 text-pink-700',
    'bg-sky-100 text-sky-700',
  ]
  const idx   = (name || email || '').charCodeAt(0) % colors.length
  const color = colors[idx]

  return (
    <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold ${color}`}>
      {initials}
    </div>
  )
}

// User action dropdown
function UserActionsMenu({ user, currentUserId, onRoleChange, onDelete }) {
  const [open, setOpen] = useState(false)
  const [loading, setLoading] = useState(false)
  const menuRef = useRef(null)

  // Close on outside click
  useEffect(() => {
    const handler = (e) => { if (menuRef.current && !menuRef.current.contains(e.target)) setOpen(false) }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [])

  const toggleRole = async () => {
    const newRole = user.role === 'admin' ? 'user' : 'admin'
    setLoading(true)
    setOpen(false)
    try {
      await updateUserRole(user.id, newRole)
      onRoleChange(user.id, newRole)
    } catch { /* ignore */ }
    finally { setLoading(false) }
  }

  const handleDelete = async () => {
    if (!window.confirm(`Bạn có chắc muốn xóa tài khoản "${user.fullName || user.email}"?`)) return
    setLoading(true)
    setOpen(false)
    try {
      await deleteAdminUser(user.id)
      onDelete(user.id)
    } catch { /* ignore */ }
    finally { setLoading(false) }
  }

  const isSelf = user.id === currentUserId

  return (
    <div className="relative" ref={menuRef}>
      <button
        type="button"
        title="Tùy chọn"
        disabled={loading}
        onClick={() => setOpen(v => !v)}
        className="rounded-lg p-1.5 text-ink-faint hover:bg-surface-100 hover:text-ink transition-colors disabled:opacity-40"
      >
        {loading
          ? <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/></svg>
          : <MoreHorizontal className="h-4 w-4" />}
      </button>

      <AnimatePresence>
        {open && (
          <motion.div
            initial={{ opacity: 0, scale: 0.9, y: -5 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.9, y: -5 }}
            transition={{ duration: 0.15, ease: EASE_PREMIUM }}
            className="absolute right-0 top-8 z-30 min-w-[180px] rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-xl p-1.5"
          >
            <button
              type="button"
              className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm text-slate-900 dark:text-slate-100 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
              onClick={toggleRole}
              disabled={isSelf}
            >
              <Shield className="h-4 w-4 text-brand" />
              {user.role === 'admin' ? 'Đổi thành User' : 'Đổi thành Admin'}
              {isSelf && <span className="ml-auto text-xs text-slate-400">(bạn)</span>}
            </button>
            <div className="my-1 border-t border-slate-100 dark:border-slate-800" />
            <button
              type="button"
              className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-sm text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-500/15 transition-colors disabled:opacity-50"
              onClick={handleDelete}
              disabled={isSelf}
            >
              <Trash2 className="h-4 w-4" />
              Xóa tài khoản
              {isSelf && <span className="ml-auto text-xs text-slate-400">(bạn)</span>}
            </button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

export default function ManageUser() {
  const { user: currentUser } = useAuth()
  const [users,   setUsers]   = useState([])
  const [loading, setLoading] = useState(true)
  const [search,  setSearch]  = useState('')
  const [toast,   setToast]   = useState(null)

  useEffect(() => {
    setLoading(true)
    getAdminUsers()
      .then(setUsers)
      .finally(() => setLoading(false))
  }, [])

  const showToast = (type, text) => {
    setToast({ type, text })
    setTimeout(() => setToast(null), 3500)
  }

  const filtered = useMemo(() => {
    if (!search) return users
    const q = search.toLowerCase()
    return users.filter(u =>
      u.fullName?.toLowerCase().includes(q) ||
      u.email?.toLowerCase().includes(q)
    )
  }, [users, search])

  const handleRoleChange = (userId, newRole) => {
    setUsers(prev => prev.map(u => u.id === userId ? { ...u, role: newRole } : u))
    showToast('ok', `Cập nhật vai trò thành công`)
  }

  const handleDelete = (userId) => {
    setUsers(prev => prev.filter(u => u.id !== userId))
    showToast('ok', 'Đã xóa tài khoản thành công')
  }

  // Export CSV
  const handleExportCSV = () => {
    const header = ['ID', 'Họ tên', 'Email', 'Vai trò', 'Ngày tham gia']
    const rows = users.map(u => [
      u.id,
      `"${u.fullName || ''}"`,
      u.email,
      u.role,
      u.createdAt ? new Date(u.createdAt).toLocaleDateString('vi-VN') : 'N/A'
    ])
    const csvContent = [header, ...rows].map(row => row.join(',')).join('\n')
    const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `users_${new Date().toISOString().slice(0,10)}.csv`
    link.click()
    URL.revokeObjectURL(url)
    showToast('ok', `Đã xuất ${users.length} người dùng thành công`)
  }

  return (
    <AdminLayout>
      {/* Toast */}
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className={`fixed top-20 right-6 z-50 flex items-center gap-3 rounded-2xl border px-5 py-3 shadow-lg text-sm font-medium
              ${toast.type === 'ok'
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                : 'border-red-200 bg-red-50 text-red-700'
              }`}
          >
            {toast.type === 'ok'
              ? <CheckCircle2 className="h-4 w-4 shrink-0" />
              : <AlertCircle className="h-4 w-4 shrink-0" />}
            {toast.text}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Header */}
      <motion.div
        variants={fadeSlideUp}
        initial="hidden"
        animate="show"
        className="mb-6 flex items-center justify-between"
      >
        <div>
          <p className="section-eyebrow">Quản trị</p>
          <h1 className="section-title mt-0">Quản lý người dùng</h1>
          <p className="text-ink-muted">{users.length} tài khoản trong hệ thống</p>
        </div>
        <button
          type="button"
          className="btn btn-outline gap-2"
          onClick={handleExportCSV}
          disabled={users.length === 0}
        >
          <Download className="h-4 w-4" /> Xuất CSV
        </button>
      </motion.div>

      {/* Search bar */}
      <motion.div
        variants={fadeSlideUp}
        initial="hidden"
        animate="show"
        className="mb-5 relative max-w-md"
      >
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-faint" />
        <input
          type="text"
          value={search}
          onChange={e => setSearch(e.target.value)}
          placeholder="Tìm theo tên hoặc email..."
          className="input pl-9 w-full"
        />
      </motion.div>

      {/* Table */}
      <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="card p-0 overflow-hidden">
        {loading ? (
          <div className="space-y-3 p-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="skeleton shimmer h-14 rounded-lg" />
            ))}
          </div>
        ) : filtered.length === 0 ? (
          <div className="flex flex-col items-center gap-3 py-16 text-ink-muted">
            <Users className="h-10 w-10 opacity-30" />
            <p className="text-sm">Không tìm thấy người dùng nào.</p>
          </div>
        ) : (
          <motion.table
            variants={staggerContainer(0.04)}
            initial="hidden"
            animate="show"
            className="data-table w-full"
          >
            <thead>
              <tr>
                <th>Người dùng</th>
                <th>Email</th>
                <th>Vai trò</th>
                <th>Ngày tham gia</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filtered.map(user => (
                <motion.tr
                  key={user.id}
                  variants={fadeSlideUp}
                  className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors"
                >
                  <td>
                    <div className="flex items-center gap-3">
                      <Avatar name={user.fullName} email={user.email} />
                      <div>
                        <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                          {user.fullName || '—'}
                          {user.id === currentUser?.id && (
                            <span className="ml-2 text-xs text-slate-400">(bạn)</span>
                          )}
                        </p>
                        <p className="font-mono text-xs text-slate-400">#{user.id}</p>
                      </div>
                    </div>
                  </td>
                  <td className="text-sm text-slate-600 dark:text-slate-300">{user.email || '—'}</td>
                  <td><RoleBadge role={user.role} /></td>
                  <td className="text-xs text-slate-500 dark:text-slate-400">
                    {user.createdAt
                      ? new Date(user.createdAt).toLocaleDateString('vi-VN')
                      : '—'}
                  </td>
                  <td>
                    <UserActionsMenu
                      user={user}
                      currentUserId={currentUser?.id}
                      onRoleChange={handleRoleChange}
                      onDelete={handleDelete}
                    />
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </motion.table>
        )}
      </motion.div>

      {/* Footer count */}
      {!loading && filtered.length > 0 && (
        <motion.p
          variants={fadeSlideUp}
          initial="hidden"
          animate="show"
          className="mt-4 text-sm text-ink-muted"
        >
          Hiển thị {filtered.length} trong {users.length} người dùng
          {search && ` — Kết quả tìm kiếm cho "${search}"`}
        </motion.p>
      )}
    </AdminLayout>
  )
}
