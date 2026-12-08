import { useState } from 'react'
import { motion } from 'framer-motion'
import { useAuth } from '../context/AuthContext.jsx'
import { useNavigate, Link } from 'react-router-dom'
import { Mail, Lock, Eye, EyeOff, User, Sparkles, Gift, Headphones, TrendingUp, Loader2, ShieldCheck } from 'lucide-react'
import { fadeSlideUp } from '../utils/motion.js'
import aiBuildLogo from '../assets/images/ai_build_logo.jpg'

const BENEFITS = [
  { icon: Gift,        text: 'Khuyến mãi độc quyền hàng tuần' },
  { icon: Headphones,  text: 'Hỗ trợ kỹ thuật tận tình 24/7'  },
  { icon: TrendingUp,  text: 'Lưu cấu hình & theo dõi giá'    },
]

export default function Register() {
  const { register } = useAuth()
  const nav = useNavigate()

  const [fullName,  setFullName]  = useState('')
  const [email,     setEmail]     = useState('')
  const [password,  setPassword]  = useState('')
  const [err,       setErr]       = useState('')
  const [loading,   setLoading]   = useState(false)
  const [showPw,    setShowPw]    = useState(false)

  const onSubmit = async (e) => {
    e.preventDefault()
    setErr('')
    setLoading(true)
    try {
      await register({ email, password, fullName })
      nav('/')
    } catch (e) {
      setErr(e?.response?.data?.detail || 'Đăng ký thất bại. Vui lòng thử lại.')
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
            <div className="absolute inset-0 opacity-20 pointer-events-none"
              style={{ background: 'radial-gradient(circle at 70% 20%, rgba(255,255,255,0.4), transparent 50%), radial-gradient(circle at 20% 80%, rgba(255,255,255,0.15), transparent 50%)' }}
            />

            <div className="relative z-10">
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
                Tạo tài khoản thành viên mới ✨
              </h2>
              <p className="text-indigo-100 dark:text-slate-300 text-xs leading-relaxed mb-5">
                Lưu cấu hình PC 3D yêu thích, theo dõi trạng thái đơn hàng và tích điểm đổi quà sau mỗi lần mua sắm.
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
                Đăng ký dễ dàng, nhận ngay quyền lợi thành viên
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
              <div className="flex items-center gap-2 mb-8 lg:hidden">
                <div className="h-8 w-8 bg-indigo-600 rounded-lg flex items-center justify-center font-black text-white text-sm">LA</div>
                <span className="font-black text-slate-900 dark:text-white">AI BUILD</span>
              </div>

              <h1 className="text-2xl font-black text-slate-900 dark:text-white mb-1">Đăng ký tài khoản</h1>
              <p className="text-sm text-slate-500 dark:text-slate-400 mb-8">Tạo tài khoản để trải nghiệm dịch vụ tốt nhất.</p>

              {err && (
                <div className="alert-warning mb-6">
                  <ShieldCheck className="h-4 w-4 flex-shrink-0" />
                  <span>{err}</span>
                </div>
              )}

              <form onSubmit={onSubmit} className="space-y-4">
                {/* Full name */}
                <div>
                  <label className="input-label">Họ và tên</label>
                  <div className="relative">
                    <User className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                    <input
                      className="input pl-10"
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      placeholder="Nguyễn Văn A"
                      required
                    />
                  </div>
                </div>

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
                  <label className="input-label">Mật khẩu</label>
                  <div className="relative">
                    <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
                    <input
                      className="input pl-10 pr-10"
                      type={showPw ? 'text' : 'password'}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="Tối thiểu 6 ký tự"
                      required
                      minLength={6}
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

                <motion.button
                  whileHover={{ scale: 1.01 }}
                  whileTap={{ scale: 0.98 }}
                  type="submit"
                  disabled={loading}
                  className="btn btn-primary w-full py-3 disabled:opacity-60 mt-3 shadow-lg shadow-indigo-500/20"
                >
                  {loading ? (
                    <><Loader2 className="h-4 w-4 animate-spin" /> Đang tạo tài khoản...</>
                  ) : 'Đăng ký tài khoản'}
                </motion.button>

                <p className="text-center text-sm text-slate-500 dark:text-slate-400 pt-2">
                  Đã có tài khoản?{' '}
                  <Link to="/login" className="font-bold text-indigo-600 dark:text-indigo-400 hover:underline">
                    Đăng nhập ngay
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
