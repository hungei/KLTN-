import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  User, Mail, Lock, Eye, EyeOff,
  CheckCircle2, AlertCircle, Save, Shield, Award, Sparkles,
  Phone, MapPin
} from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import * as AuthService from '../services/auth.service.js'
import { fadeSlideUp, staggerContainer, EASE_PREMIUM } from '../utils/motion.js'

export default function Profile() {
  const { user, setUser } = useAuth()
  const { addToast } = useToast()
  const nav = useNavigate()

  useEffect(() => {
    AuthService.getMe()
      .then((freshUser) => {
        if (freshUser && setUser) {
          setUser((prev) => ({ ...prev, ...freshUser }))
        }
      })
      .catch(() => {})
  }, [setUser])

  const userPoints = user?.points ?? user?.loyaltyPoints ?? 0
  const tier = userPoints >= 2000 ? 'Kim Cương' : userPoints >= 500 ? 'Vàng' : 'Bạc'
  const nextTarget = tier === 'Bạc' ? 500 : tier === 'Vàng' ? 2000 : null
  const progressPct = tier === 'Kim Cương' 
    ? 100 
    : tier === 'Vàng' 
      ? Math.min(100, Math.max(0, Math.round(((userPoints - 500) / 1500) * 100))) 
      : Math.min(100, Math.max(0, Math.round((userPoints / 500) * 100)))

  // Profile form
  const [fullName, setFullName] = useState(user?.fullName || '')
  const [phone, setPhone] = useState(user?.phone || '')
  const [address, setAddress] = useState(user?.addresses?.[0] || '')
  const [profileMsg, setProfileMsg] = useState(null) // { type: 'ok' | 'err', text }
  const [profileLoading, setProfileLoading] = useState(false)

  // Change password form
  const [currentPwd, setCurrentPwd] = useState('')
  const [newPwd, setNewPwd] = useState('')
  const [confirmPwd, setConfirmPwd] = useState('')
  const [showCurrentPwd, setShowCurrentPwd] = useState(false)
  const [showNewPwd, setShowNewPwd] = useState(false)
  const [pwdMsg, setPwdMsg] = useState(null)
  const [pwdLoading, setPwdLoading] = useState(false)
  const [pwdErrors, setPwdErrors] = useState({})

  const handleProfileSave = async (e) => {
    e.preventDefault()
    if (!fullName.trim()) {
      setProfileMsg({ type: 'err', text: 'Họ tên không được để trống' })
      return
    }
    setProfileLoading(true)
    setProfileMsg(null)
    try {
      const updated = await AuthService.updateProfile({
        fullName: fullName.trim(),
        phone: phone.trim(),
        address: address.trim()
      })
      // Update in context
      if (setUser) {
        setUser(prev => ({
          ...prev,
          fullName: updated.fullName,
          phone: updated.phone,
          addresses: updated.addresses
        }))
      }
      setProfileMsg({ type: 'ok', text: 'Cập nhật thông tin khách hàng thành công!' })
      addToast('Đã lưu thông tin khách hàng vào cơ sở dữ liệu', 'success')
    } catch (e) {
      setProfileMsg({ type: 'err', text: e?.response?.data?.detail || 'Cập nhật thất bại' })
    } finally {
      setProfileLoading(false)
    }
  }

  const handleChangePwd = async (e) => {
    e.preventDefault()
    const errs = {}
    if (!currentPwd) errs.currentPwd = 'Mật khẩu hiện tại là bắt buộc'
    if (!newPwd || newPwd.length < 6) errs.newPwd = 'Mật khẩu mới phải có ít nhất 6 ký tự'
    if (newPwd !== confirmPwd) errs.confirmPwd = 'Mật khẩu xác nhận không khớp'
    if (Object.keys(errs).length > 0) { setPwdErrors(errs); return }
    setPwdErrors({})
    setPwdLoading(true)
    setPwdMsg(null)
    try {
      await AuthService.changePassword({ currentPassword: currentPwd, newPassword: newPwd })
      setPwdMsg({ type: 'ok', text: 'Đổi mật khẩu thành công!' })
      setCurrentPwd(''); setNewPwd(''); setConfirmPwd('')
    } catch (e) {
      setPwdMsg({ type: 'err', text: e?.response?.data?.detail || 'Đổi mật khẩu thất bại' })
    } finally {
      setPwdLoading(false)
    }
  }

  const createdDate = user?.createdAt
    ? new Date(user.createdAt).toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })
    : 'N/A'

  return (
    <div className="page-container py-10 max-w-3xl mx-auto">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: EASE_PREMIUM }}
        className="mb-8 flex items-center gap-4"
      >
        {/* Avatar */}
        <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl bg-brand text-white text-2xl font-black shadow-lg">
          {(user?.fullName || user?.email || '?')[0].toUpperCase()}
        </div>
        <div>
          <h1 className="text-2xl font-black text-ink dark:text-white">{user?.fullName || 'Người dùng'}</h1>
          <p className="text-sm text-ink-muted dark:text-slate-400">{user?.email}</p>
          <span className={`badge mt-1 ${user?.role === 'admin' ? 'badge-brand' : 'badge-neutral'}`}>
            {user?.role === 'admin' ? 'Quản trị viên' : 'Khách hàng'}
          </span>
        </div>
      </motion.div>

      <motion.div
        variants={staggerContainer(0.1)}
        initial="hidden"
        animate="show"
        className="space-y-6"
      >
        {/* Account info card */}
        <motion.div variants={fadeSlideUp} className="card p-5">
          <div className="flex items-center gap-2 mb-4">
            <User className="h-4 w-4 text-brand dark:text-cyan-400" />
            <h2 className="font-bold text-ink dark:text-white">Thông tin tài khoản</h2>
          </div>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div className="rounded-xl border border-surface-100 dark:border-slate-800 bg-surface-50 dark:bg-slate-800/60 px-4 py-3">
              <p className="text-xs font-semibold uppercase tracking-wide text-ink-faint dark:text-slate-400 mb-1">Email</p>
              <p className="font-medium text-ink dark:text-slate-200">{user?.email}</p>
            </div>
            <div className="rounded-xl border border-surface-100 dark:border-slate-800 bg-surface-50 dark:bg-slate-800/60 px-4 py-3">
              <p className="text-xs font-semibold uppercase tracking-wide text-ink-faint dark:text-slate-400 mb-1">Ngày tham gia</p>
              <p className="font-medium text-ink dark:text-slate-200">{createdDate}</p>
            </div>
            <div className="rounded-xl border border-brand-100 dark:border-slate-700 bg-brand-50/70 dark:bg-slate-800/80 px-4 py-3.5 col-span-2 flex flex-wrap items-center justify-between gap-3 mt-2">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-brand dark:text-cyan-400 mb-1">Số điểm thưởng tích lũy (Loyalty Points Balance)</p>
                <p className="font-medium text-ink dark:text-slate-200 flex items-center gap-2">
                   <Sparkles className="h-4 w-4 text-amber-500" />
                   <span className="text-xl font-black text-amber-600 dark:text-amber-400">{userPoints.toLocaleString('vi-VN')}</span> <span className="text-xs text-ink-muted dark:text-slate-300">điểm (~{(userPoints * 1000).toLocaleString('vi-VN')}đ • 1 điểm = 1.000đ)</span>
                </p>
                <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                  Tích lũy tự động: <strong>10.000đ = 1 điểm</strong> khi đơn hàng hoàn thành (đã thanh toán & giao hàng thành công)
                </p>
              </div>
              <button 
                type="button"
                onClick={() => {
                  addToast('Điểm thưởng được áp dụng trực tiếp tại bước Thanh toán đơn hàng (1 điểm = 1.000đ)!', 'info')
                  nav('/products')
                }}
                className="btn btn-outline btn-sm text-brand dark:text-cyan-400 border-brand dark:border-cyan-500 hover:bg-brand hover:text-white"
              >
                Mua sắm & Đổi thưởng
              </button>
            </div>
          </div>
        </motion.div>

        {/* VIP Membership Card */}
        <motion.div 
          variants={fadeSlideUp} 
          className={`card p-5 border-2 ${
            tier === 'Kim Cương' 
              ? 'border-cyan-300 dark:border-cyan-800 bg-gradient-to-br from-cyan-50/70 via-blue-50/50 to-white dark:from-cyan-950/40 dark:via-slate-900 dark:to-slate-900' 
              : tier === 'Vàng' 
                ? 'border-amber-300 dark:border-amber-800 bg-gradient-to-br from-amber-50/70 to-white dark:from-amber-950/40 dark:to-slate-900' 
                : 'border-surface-200 dark:border-slate-800 bg-gradient-to-br from-surface-50 to-white dark:from-slate-900 dark:to-slate-900'
          }`}
        >
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
               <Award className={`h-5 w-5 ${tier === 'Kim Cương' ? 'text-cyan-600 dark:text-cyan-400' : tier === 'Vàng' ? 'text-amber-500' : 'text-slate-500'}`} />
              <h2 className="font-bold text-ink dark:text-white text-lg">Hạng Thành Viên VIP</h2>
            </div>
            <span className={`badge font-bold px-3 py-1 text-xs border-none shadow-sm ${
              tier === 'Kim Cương' 
                ? 'bg-gradient-to-r from-cyan-500 to-blue-600 text-white' 
                : tier === 'Vàng' 
                  ? 'bg-gradient-to-r from-amber-400 to-amber-500 text-white' 
                  : 'bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-200'
            }`}>
              Hạng {tier}
            </span>
          </div>
          
          <div className="mb-4">
            <div className="flex justify-between text-xs font-semibold text-ink-muted dark:text-slate-400 mb-1.5">
              <span>Đã tích lũy: {userPoints.toLocaleString('vi-VN')} điểm</span>
              <span>
                {tier === 'Kim Cương' 
                  ? 'Hạng mức tối đa' 
                  : `Cần thêm ${Math.max(0, (nextTarget || 0) - userPoints).toLocaleString('vi-VN')} điểm để lên ${tier === 'Bạc' ? 'Hạng Vàng' : 'Hạng Kim Cương'}`
                }
              </span>
            </div>
            <div className="h-2.5 w-full bg-surface-200/60 dark:bg-slate-700 rounded-full overflow-hidden">
               <div 
                 className={`h-full transition-all duration-500 ${
                   tier === 'Kim Cương' 
                     ? 'bg-gradient-to-r from-cyan-500 to-blue-600' 
                     : tier === 'Vàng' 
                       ? 'bg-gradient-to-r from-amber-400 to-amber-500' 
                       : 'bg-gradient-to-r from-slate-400 to-slate-500'
                 }`} 
                 style={{ width: `${progressPct}%` }}
               ></div>
            </div>
          </div>
          
          <div className="space-y-2 mt-4 pt-4 border-t border-surface-200/60 dark:border-slate-800">
             <p className="text-xs font-bold uppercase tracking-wide text-ink-muted dark:text-slate-400 mb-2">Đặc quyền theo hạng của bạn</p>
             {tier === 'Kim Cương' ? (
               <>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-cyan-600 dark:text-cyan-400 shrink-0" /> Giảm ngay 5% trực tiếp trên mọi đơn hàng
                 </div>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-cyan-600 dark:text-cyan-400 shrink-0" /> Miễn phí giao hàng hỏa tốc trong 2h toàn quốc
                 </div>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-cyan-600 dark:text-cyan-400 shrink-0" /> Chuyên viên kỹ thuật phục vụ riêng 24/7 & Quà sinh nhật VIP
                 </div>
               </>
             ) : tier === 'Vàng' ? (
               <>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-amber-500 shrink-0" /> Giảm ngay 2% trực tiếp trên mọi đơn hàng
                 </div>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-amber-500 shrink-0" /> Miễn phí vận chuyển toàn quốc (Freeship)
                 </div>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-amber-500 shrink-0" /> Ưu tiên xử lý đơn hàng & hỗ trợ bảo hành 1 đổi 1 tận nơi
                 </div>
               </>
             ) : (
               <>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" /> Tích lũy 1 điểm cho mỗi 10.000đ khi hoàn tất đơn hàng (1 điểm = 1.000đ)
                 </div>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" /> Voucher giảm 100.000đ mừng sinh nhật
                 </div>
                 <div className="flex items-center gap-2 text-sm text-ink dark:text-slate-200">
                   <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0" /> Hỗ trợ tư vấn kỹ thuật AI và chuyên viên trực tuyến 24/7
                 </div>
               </>
             )}
          </div>
        </motion.div>

        {/* Edit profile */}
        <motion.div variants={fadeSlideUp} className="card p-6">
          <div className="flex items-center gap-2 mb-5">
            <Save className="h-4 w-4 text-brand dark:text-cyan-400" />
            <h2 className="font-bold text-ink dark:text-white">Chỉnh sửa hồ sơ</h2>
          </div>

          {profileMsg && (
            <div className={`mb-4 flex items-center gap-3 rounded-2xl border p-4 text-sm
              ${profileMsg.type === 'ok'
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                : 'border-red-200 bg-red-50 text-red-700'
              }`}>
              {profileMsg.type === 'ok'
                ? <CheckCircle2 className="h-5 w-5 shrink-0" />
                : <AlertCircle className="h-5 w-5 shrink-0" />}
              {profileMsg.text}
            </div>
          )}

          <form onSubmit={handleProfileSave} className="space-y-4">
            <div>
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                <User className="h-3.5 w-3.5" />
                Họ và tên
              </label>
              <input
                className="input"
                value={fullName}
                onChange={e => setFullName(e.target.value)}
                placeholder="Nhập họ và tên của bạn"
              />
            </div>
            <div>
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                <Mail className="h-3.5 w-3.5" />
                Email
              </label>
              <input
                className="input bg-surface-50 cursor-not-allowed"
                value={user?.email || ''}
                disabled
              />
              <p className="mt-1 text-xs text-ink-faint">Email không thể thay đổi</p>
            </div>
            <div>
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                <Phone className="h-3.5 w-3.5" />
                Số điện thoại liên hệ
              </label>
              <input
                className="input"
                value={phone}
                onChange={e => setPhone(e.target.value)}
                placeholder="VD: 0912345678"
                type="tel"
              />
            </div>
            <div>
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                <MapPin className="h-3.5 w-3.5" />
                Địa chỉ nhận hàng mặc định
              </label>
              <textarea
                className="input resize-none"
                rows="2"
                value={address}
                onChange={e => setAddress(e.target.value)}
                placeholder="Số nhà, tên đường, phường/xã, quận/huyện, tỉnh/thành phố..."
              />
            </div>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={profileLoading}
            >
              {profileLoading ? 'Đang lưu...' : 'Lưu thông tin khách hàng'}
            </button>
          </form>
        </motion.div>

        {/* Change password */}
        <motion.div variants={fadeSlideUp} className="card p-6">
          <div className="flex items-center gap-2 mb-5">
            <Shield className="h-4 w-4 text-brand dark:text-cyan-400" />
            <h2 className="font-bold text-ink dark:text-white">Đổi mật khẩu</h2>
          </div>

          {pwdMsg && (
            <div className={`mb-4 flex items-center gap-3 rounded-2xl border p-4 text-sm
              ${pwdMsg.type === 'ok'
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                : 'border-red-200 bg-red-50 text-red-700'
              }`}>
              {pwdMsg.type === 'ok'
                ? <CheckCircle2 className="h-5 w-5 shrink-0" />
                : <AlertCircle className="h-5 w-5 shrink-0" />}
              {pwdMsg.text}
            </div>
          )}

          <form onSubmit={handleChangePwd} className="space-y-4">
            {/* Current password */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                <Lock className="h-3.5 w-3.5" />
                Mật khẩu hiện tại <span className="text-red-500">*</span>
              </label>
              <div className="relative">
                <input
                  className={`input pr-10 ${pwdErrors.currentPwd ? 'border-red-400 bg-red-50' : ''}`}
                  type={showCurrentPwd ? 'text' : 'password'}
                  value={currentPwd}
                  onChange={e => { setCurrentPwd(e.target.value); setPwdErrors(p => ({...p, currentPwd: ''})) }}
                  placeholder="Nhập mật khẩu hiện tại"
                />
                <button
                  type="button"
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-ink-faint hover:text-ink"
                  onClick={() => setShowCurrentPwd(v => !v)}
                >
                  {showCurrentPwd ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {pwdErrors.currentPwd && <p className="mt-1 text-xs text-red-600">{pwdErrors.currentPwd}</p>}
            </div>

            {/* New password */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                <Lock className="h-3.5 w-3.5" />
                Mật khẩu mới <span className="text-red-500">*</span>
              </label>
              <div className="relative">
                <input
                  className={`input pr-10 ${pwdErrors.newPwd ? 'border-red-400 bg-red-50' : ''}`}
                  type={showNewPwd ? 'text' : 'password'}
                  value={newPwd}
                  onChange={e => { setNewPwd(e.target.value); setPwdErrors(p => ({...p, newPwd: ''})) }}
                  placeholder="Ít nhất 6 ký tự"
                />
                <button
                  type="button"
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-ink-faint hover:text-ink"
                  onClick={() => setShowNewPwd(v => !v)}
                >
                  {showNewPwd ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {pwdErrors.newPwd && <p className="mt-1 text-xs text-red-600">{pwdErrors.newPwd}</p>}
            </div>

            {/* Confirm password */}
            <div>
              <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">
                <Lock className="h-3.5 w-3.5" />
                Xác nhận mật khẩu mới <span className="text-red-500">*</span>
              </label>
              <input
                className={`input ${pwdErrors.confirmPwd ? 'border-red-400 bg-red-50' : ''}`}
                type="password"
                value={confirmPwd}
                onChange={e => { setConfirmPwd(e.target.value); setPwdErrors(p => ({...p, confirmPwd: ''})) }}
                placeholder="Nhập lại mật khẩu mới"
              />
              {pwdErrors.confirmPwd && <p className="mt-1 text-xs text-red-600">{pwdErrors.confirmPwd}</p>}
            </div>

            <button
              type="submit"
              className="btn btn-primary"
              disabled={pwdLoading}
            >
              {pwdLoading ? 'Đang đổi...' : 'Đổi mật khẩu'}
            </button>
          </form>
        </motion.div>
      </motion.div>
    </div>
  )
}
