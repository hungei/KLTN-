import { useState } from 'react'
import { motion } from 'framer-motion'
import { useAuth } from '../context/AuthContext.jsx'
import { useNavigate, useLocation, Link } from 'react-router-dom'
import { Mail, Lock, Eye, EyeOff, Sparkles, ShieldCheck, Zap, BrainCircuit, Loader2 } from 'lucide-react'
import { fadeSlideUp, EASE_PREMIUM } from '../utils/motion.js'
import aiBuildLogo from '../assets/images/ai_build_logo.jpg'

const BENEFITS = [
  { icon: ShieldCheck, text: 'Bảo hành minh bạch 12–36 tháng' },
  { icon: Zap,         text: 'Ưu đãi hội viên giảm đến 5%'     },
  { icon: BrainCircuit,text: 'Tư vấn AI cấu hình 24/7'          },
]

export default function Login() {
  const { login } = useAuth()
  const nav = useNavigate()
  const location = useLocation()
  const fromLoc = location.state?.from
  const redirectTo = fromLoc?.pathname
    ? `${fromLoc.pathname}${fromLoc.search || ''}${fromLoc.hash || ''}`
    : '/'

  const [email,    setEmail]    = useState('')
  const [password, setPassword] = useState('')
  const [err,      setErr]      = useState('')
  const [infoMsg,  setInfoMsg]  = useState('')
  const [loading,  setLoading]  = useState(false)
  const [showPw,   setShowPw]   = useState(false)

  const redirectNotice = fromLoc?.pathname
    ? fromLoc.pathname.startsWith('/builder')
      ? 'Vui lòng đăng nhập để sử dụng PC Builder 3D và lưu cấu hình của bạn.'
      : fromLoc.pathname.startsWith('/checkout')
        ? 'Vui lòng đăng nhập để hoàn tất đặt hàng và theo dõi đơn hàng.'
        : 'Vui lòng đăng nhập để tiếp tục truy cập trang yêu cầu.'
    : ''

  const onSubmit = async (e) => {
    e.preventDefault()
    setErr('')
    setLoading(true)
    try {
      await login(email, password)
      nav(redirectTo, { replace: true })
    } catch (e) {
      setErr(e?.response?.data?.detail || 'Đăng nhập thất bại. Vui lòng kiểm tra lại.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-[#0B0F19] text-slate-900 dark:text-slate-100 flex items-center justify-center py-12 px-4 transition-colors duration-200">
      <div className="w-full max-w-4xl">
        <div className="grid lg:grid-cols-2 rounded-3xl overflow-hidden shadow-2xl border border-slate-200/90 dark:border-slate-800">

          {/* ── Left — Brand Panel ── */}
          <div className="relative bg-gradient-to-br from-indigo-700 via-indigo-600 to-indigo-800 dark:from-slate-900 dark:via-indigo-950 dark:to-slate-900 px-8 py-12 flex flex-col justify-between overflow-hidden hidden lg:flex border-r border-transparent dark:border-slate-800">
            {/* Decorative glow */}
            <div className="absolute inset-0 opacity-20 pointer-events-none"
              style={{ background: 'radial-gradient(circle at 30% 30%, rgba(255,255,255,0.4), transparent 50%), radial-gradient(circle at 80% 80%, rgba(255,255,255,0.15), transparent 50%)' }}
            />

            <div className="relative z-10">
              {/* Logo */}
              <div className="flex items-center gap-3 mb-6">
                <img
                  src={aiBuildLogo}
                  alt="AI BUILD — Smart PC Store & AI Advisor"
                  className="h-12 w-12 rounded-xl object-cover border border-cyan-400/40 shadow-md"
                />
                <div>
                  <span className="font-black text-white text-xl tracking-tight block leading-none">
                    AI <span className="text-cyan-300">BUILD</span>
                  </span>
                  <span className="text-[10px] font-bold uppercase tracking-widest text-indigo-200 block mt-1">
                    Smart PC Store & AI Advisor
                  </span>
                </div>
              </div>

              <div className="mb-6 rounded-2xl overflow-hidden border border-white/15 shadow-xl max-w-[230px]">
                <img
                  src={aiBuildLogo}
                  alt="AI BUILD Custom Water-Cooled PC"
                  className="w-full h-40 object-cover"
                />
              </div>

              <h2 className="text-2xl font-black text-white leading-tight mb-2">
                Chào mừng bạn quay trở lại! 👋
              </h2>
              <p className="text-indigo-100 dark:text-slate-300 text-xs leading-relaxed mb-5">
                Đăng nhập tài khoản để quản lý đơn hàng, lưu cấu hình PC 3D yêu thích và nhận các đặc quyền ưu đãi dành riêng cho thành viên.
              </p>

              <div className="space-y-3">
                {BENEFITS.map(({ icon: Icon, text }) => (
                  <div key={text} className="flex items-center gap-3 bg-white/15 dark:bg-white/5 rounded-xl px-4 py-3 backdrop-blur-xs">
                    <Icon className="h-4 w-4 text-white flex-shrink-0" />
                    <span className="text-sm text-white/95">{text}</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="relative z-10 mt-8">
              <div className="flex items-center gap-2 text-white/70 dark:text-slate-400 text-xs">
                <Sparkles className="h-3.5 w-3.5 text-amber-300" />
                Hệ thống bán lẻ thiết bị công nghệ chính hãng AI BUILD
              </div>
            </div>
          </div>

          {/* ── Right — Form Panel ── */}
          <motion.div
            variants={fadeSlideUp}
            initial="hidden"
            animate="show"
            className="bg-white dark:bg-slate-900 px-8 py-12 flex flex-col justify-center"
          >
            <div className="max-w-sm mx-auto w-full">
              {/* Mobile logo */}
              <div className="flex items-center gap-2 mb-8 lg:hidden">
                <div className="h-8 w-8 bg-indigo-600 rounded-lg flex items-center justify-center font-black text-white text-sm">LA</div>
                <span className="font-black text-slate-900 dark:text-white">AI BUILD</span>
              </div>

              <h1 className="text-2xl font-black text-slate-900 dark:text-white mb-1">Đăng nhập tài khoản</h1>
              <p className="text-sm text-slate-500 dark:text-slate-400 mb-6">Nhập thông tin xác thực để tiếp tục.</p>

              {redirectNotice && !err && (
                <div className="mb-5 flex items-start gap-2.5 rounded-xl border border-indigo-200 dark:border-indigo-800/80 bg-indigo-50 dark:bg-indigo-950/50 px-3.5 py-2.5 text-xs font-medium text-indigo-800 dark:text-indigo-200">
                  <ShieldCheck className="h-4 w-4 flex-shrink-0 mt-0.5 text-indigo-600 dark:text-indigo-400" />
                  <span>{redirectNotice}</span>
                </div>
              )}

              {infoMsg && (
                <div className="mb-5 flex items-start gap-2.5 rounded-xl border border-emerald-200 dark:border-emerald-800/80 bg-emerald-50 dark:bg-emerald-950/50 px-3.5 py-2.5 text-xs font-medium text-emerald-800 dark:text-emerald-200">
                  <Mail className="h-4 w-4 flex-shrink-0 mt-0.5 text-emerald-600 dark:text-emerald-400" />
                  <span>{infoMsg}</span>
                </div>
              )}

              {err && (
                <div className="alert-warning mb-6">
                  <ShieldCheck className="h-4 w-4 flex-shrink-0" />
                  <span>{err}</span>
                </div>
              )}

              <form onSubmit={onSubmit} className="space-y-5">
                {/* Email */}
                <div>
                  <label className="input-label">Địa chỉ Email</label>
                  <div className="relative">
                    <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                    <input
                      className="input pl-10"
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="email@example.com"
                      required
                    />
                  </div>
                </div>

                {/* Password */}
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <label htmlFor="login-password" className="input-label mb-0">Mật khẩu</label>
                    <button
                      type="button"
                      onClick={() => {
                        setErr('')
                        setInfoMsg(
                          email.trim()
                            ? `Nếu email ${email.trim()} tồn tại trong hệ thống, vui lòng liên hệ Hotline 1900 1234 hoặc trang Hỗ trợ để cấp lại mật khẩu an toàn.`
                            : 'Vui lòng nhập email tài khoản của bạn hoặc liên hệ Hotline 1900 1234 để được cấp lại mật khẩu.'
                        )
                      }}
                      className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline"
                    >
                      Quên mật khẩu?
                    </button>
                  </div>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                    <input
                      id="login-password"
                      name="password"
                      className="input pl-10 pr-10"
                      type={showPw ? 'text' : 'password'}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••"
                      required
                    />
                    <button
                      type="button"
                      onClick={() => setShowPw((v) => !v)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                    >
                      {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                    </button>
                  </div>
                </div>

                {/* Submit */}
                <motion.button
                  whileHover={{ scale: 1.01 }}
                  whileTap={{ scale: 0.98 }}
                  type="submit"
                  disabled={loading}
                  className="btn btn-primary w-full py-3 disabled:opacity-60 shadow-lg shadow-indigo-500/20"
                >
                  {loading ? (
                    <><Loader2 className="h-4 w-4 animate-spin" /> Đang đăng nhập...</>
                  ) : 'Đăng nhập ngay'}
                </motion.button>

                <p className="text-center text-sm text-slate-500 dark:text-slate-400">
                  Chưa có tài khoản?{' '}
                  <Link to="/register" className="font-bold text-indigo-600 dark:text-indigo-400 hover:underline">
                    Đăng ký ngay
                  </Link>
                </p>
              </form>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  )
}
