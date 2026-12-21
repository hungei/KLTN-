import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  LayoutGrid, Cpu, Bot, ShoppingCart, ClipboardList,
  Mail, Phone, Clock, MapPin, ArrowRight, Github, Send
} from 'lucide-react'
import { useToast } from '../../context/ToastContext.jsx'
import aiBuildLogo from '../../assets/images/ai_build_logo.jpg'

const footerLinks = {
  'Sản phẩm': [
    { label: 'Laptop văn phòng',  to: '/products?category=laptop&q=v%C4%83n+ph%C3%B2ng' },
    { label: 'Laptop gaming',     to: '/products?category=laptop&q=gaming' },
    { label: 'PC build theo yêu cầu', to: '/builder'               },
    { label: 'Linh kiện & phụ kiện', to: '/products?category=linhkien' },
  ],
  'Dịch vụ & Hỗ trợ': [
    { label: 'Chính sách đổi trả 30 ngày', to: '/policy/doi-tra' },
    { label: 'Chính sách bảo hành',       to: '/policy/bao-hanh' },
    { label: 'Tra cứu bảo hành điện tử',  to: '/warranty'        },
    { label: 'Gửi yêu cầu đổi trả / BH',  to: '/support'         },
    { label: 'Theo dõi đơn hàng',         to: '/orders'          },
  ],
  'Khám phá': [
    { label: 'Tin tức công nghệ',       to: '/news'    },
    { label: 'Tư vấn cấu hình AI',       to: '/chatbot' },
    { label: 'PC Builder 3D',            to: '/builder' },
    { label: 'Giới thiệu AI BUILD',      to: '/about'   },
    { label: 'Hệ thống cửa hàng',        to: '/stores'  },
    { label: 'Câu hỏi thường gặp (FAQ)', to: '/faq'     },
  ]
}

const contacts = [
  { icon: Phone,   text: '1900 1234' },
  { icon: Mail,    text: 'support@aibuild.ap.vn' },
  { icon: Clock,   text: '08:00 – 21:30 mỗi ngày' },
  { icon: MapPin,  text: '123 Lê Lợi, Q.1, TP.HCM' },
]

export default function Footer() {
  const { addToast } = useToast()
  const [email, setEmail] = useState('')

  const handleSubscribe = (e) => {
    e.preventDefault()
    if (!email) return
    addToast('Đăng ký nhận bản tin thành công!', 'success')
    setEmail('')
  }

  return (
    <footer className="bg-ink border-t border-slate-700 text-slate-200 mt-20 transition-colors duration-200">
      {/* ── Main grid ── */}
      <div className="page-container py-14 grid gap-10 lg:grid-cols-[1.6fr_1fr_1fr_1.2fr]">

        {/* Brand column */}
        <div className="space-y-5">
          <Link to="/" className="inline-flex items-center gap-3">
            <img
              src={aiBuildLogo}
              alt="AI BUILD — Smart PC Store & AI Advisor"
              className="h-12 w-12 rounded-xl object-cover border border-cyan-500/40 shadow-md"
            />
            <div className="leading-tight">
              <span className="block text-base font-black text-white tracking-tight">
                AI <span className="text-brand-300">BUILD</span>
              </span>
              <span className="block text-[10px] font-bold text-slate-400 tracking-[0.14em] uppercase">
                Smart PC Store & AI Advisor
              </span>
            </div>
          </Link>

          <p className="text-sm text-slate-300 leading-relaxed max-w-xs">
            Hệ thống phân phối laptop chính hãng, linh kiện PC và phụ kiện công nghệ cao cấp. Hỗ trợ khách hàng tận tâm, giao hàng siêu tốc toàn quốc.
          </p>

          {/* Feature badges */}
          <div className="flex flex-wrap gap-2">
            {[
              { label: 'Hàng chính hãng 100%', to: '/about' },
              { label: '1 Đổi 1 trong 30 ngày', to: '/policy/doi-tra' },
              { label: 'Bảo hành 12–36 tháng', to: '/warranty' },
              { label: 'Giao nhanh 2H', to: '/policy/dieu-khoan' },
            ].map((t) => (
              <Link key={t.label} to={t.to} className="badge badge-brand text-[11px] hover:opacity-80 transition-opacity">
                {t.label}
              </Link>
            ))}
          </div>
        </div>

        {/* Link columns */}
        {Object.entries(footerLinks).map(([title, links]) => (
          <div key={title}>
            <h4 className="text-sm font-bold text-white mb-4">{title}</h4>
            <ul className="space-y-2.5">
              {links.map(({ label, to }) => (
                <li key={label}>
                  <Link
                    to={to}
                    className="text-sm text-slate-300 hover:text-brand-300 transition-colors duration-200 flex items-center gap-1 group"
                  >
                    <ArrowRight className="h-3 w-3 opacity-0 -ml-4 group-hover:opacity-100 group-hover:ml-0 transition-all duration-200" />
                    {label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}

        {/* Contact column */}
        <div>
          <h4 className="text-sm font-bold text-white mb-4">Tổng đài Hỗ trợ</h4>
          <ul className="space-y-3">
            {contacts.map(({ icon: Icon, text }) => (
              <li key={text} className="flex items-center gap-2.5 text-sm text-slate-300">
                <div className="flex h-8 w-8 items-center justify-center rounded-xl bg-slate-800 text-brand-300 flex-shrink-0">
                  <Icon className="h-4 w-4" />
                </div>
                <span>{text}</span>
              </li>
            ))}
          </ul>
        </div>
        
        {/* Newsletter */}
        <div>
          <h4 className="text-sm font-bold text-white mb-4">Đăng ký nhận khuyến mãi</h4>
          <p className="text-xs text-slate-300 mb-3 leading-relaxed">
            Nhận mã giảm giá độc quyền và thông tin sản phẩm mới nhất hàng tuần.
          </p>
          <form onSubmit={handleSubscribe} className="flex gap-2">
            <input
              type="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              placeholder="Nhập email của bạn..."
              className="input flex-1 text-xs py-2 bg-slate-50 dark:bg-slate-800 dark:border-slate-700 dark:text-white"
              required
            />
            <button type="submit" className="btn btn-primary btn-sm px-3.5"><Send className="h-3.5 w-3.5" /></button>
          </form>
        </div>
      </div>

      {/* ── Bottom bar ── */}
      <div className="border-t border-slate-700">
        <div className="page-container py-5 flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-slate-400">
            © {new Date().getFullYear()} AI BUILD — Hệ thống bán lẻ Laptop & PC Gaming chính hãng.
          </p>
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 text-xs text-slate-300">
            <Link to="/policy/doi-tra" className="hover:text-brand-300 transition-colors font-medium">Đổi trả 30 ngày</Link>
            <Link to="/policy/bao-hanh" className="hover:text-brand-300 transition-colors font-medium">Chính sách bảo hành</Link>
            <Link to="/policy/chinh-sach-bao-mat" className="hover:text-white transition-colors">Bảo mật</Link>
            <Link to="/policy/dieu-khoan" className="hover:text-white transition-colors">Điều khoản</Link>
          </div>
        </div>
      </div>
    </footer>
  )
}
