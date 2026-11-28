import React from 'react'
import { motion } from 'framer-motion'
import { Link } from 'react-router-dom'
import {
  Cpu, Sparkles, ShieldCheck, Award, Zap, Users,
  CheckCircle2, ArrowRight, Laptop, HeartHandshake,
  Headphones, RefreshCw
} from 'lucide-react'
import { fadeSlideUp, staggerContainer, EASE_PREMIUM } from '../utils/motion.js'
import aiBuildLogo from '../assets/images/ai_build_logo.jpg'

const STATS = [
  { value: '50,000+', label: 'Khách hàng tin tưởng' },
  { value: '100%', label: 'Sản phẩm chính hãng' },
  { value: '2 Giờ', label: 'Giao nhanh nội thành' },
  { value: '30 Ngày', label: '1 đổi 1 tận nơi miễn phí' }
]

const CORE_VALUES = [
  {
    icon: Sparkles,
    title: 'Tiên phong Công nghệ AI',
    desc: 'Tích hợp trợ lý tư vấn RAG AI thế hệ mới, phân tích nhu cầu và ngân sách để đề xuất cấu hình chính xác tuyệt đối trong vài giây.'
  },
  {
    icon: ShieldCheck,
    title: 'Cam kết 100% Chính hãng',
    desc: 'Tất cả máy tính, linh kiện phân phối đều nguyên seal, nguồn gốc rõ ràng, bảo hành điện tử chính hãng từ Asus, Dell, Apple, Lenovo, MSI, Acer.'
  },
  {
    icon: HeartHandshake,
    title: 'Tận tâm vì Khách hàng',
    desc: 'Đặt quyền lợi khách hàng lên hàng đầu với chính sách đổi trả minh bạch, tích điểm thành viên VIP và chương trình ưu đãi độc quyền.'
  },
  {
    icon: Zap,
    title: 'Tốc độ & Tiện lợi',
    desc: 'Hệ thống xử lý đơn hàng tự động, giao hàng hỏa tốc trong 2 giờ tại các thành phố lớn và hỗ trợ kỹ thuật trực tuyến 24/7.'
  }
]

const MILESTONES = [
  {
    year: '2023',
    title: 'Khởi đầu Đam mê',
    desc: 'Thành lập với sứ mệnh mang đến địa chỉ mua sắm thiết bị công nghệ minh bạch, tin cậy cho học sinh, sinh viên và lập trình viên.'
  },
  {
    year: '2024',
    title: 'Mở rộng Hệ sinh thái',
    desc: 'Hợp tác chính thức với các hãng công nghệ lớn, mở rộng mạng lưới phân phối và trung tâm bảo hành kỹ thuật chuyên sâu.'
  },
  {
    year: '2025',
    title: 'Đột phá AI Assistant',
    desc: 'Ra mắt công cụ AI Matching & PC Builder thông minh, giúp người dùng tự cấu hình laptop và tối ưu ngân sách nhanh gấp 10 lần.'
  },
  {
    year: '2026',
    title: 'Vươn tầm Dẫn đầu',
    desc: 'Phục vụ hơn 50.000 khách hàng toàn quốc, đạt chỉ số hài lòng khách hàng CSAT 99.4% và liên tục đổi mới trải nghiệm mua sắm.'
  }
]

export default function About() {
  return (
    <div className="page-container py-12 space-y-16">
      {/* Hero Section */}
      <motion.section
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: EASE_PREMIUM }}
        className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-ink via-slate-900 to-brand-950 p-8 md:p-14 text-white shadow-2xl"
      >
        <div className="absolute -right-20 -top-20 h-96 w-96 rounded-full bg-brand/20 blur-3xl pointer-events-none" />
        <div className="absolute -left-20 -bottom-20 h-96 w-96 rounded-full bg-cyan-500/15 blur-3xl pointer-events-none" />

        <div className="relative z-10 grid lg:grid-cols-[1.25fr_0.75fr] gap-8 items-center">
          <div className="space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-4 py-1.5 text-xs font-semibold text-cyan-300 backdrop-blur-md">
              <Sparkles className="h-4 w-4 text-cyan-300" />
              <span>AI BUILD — SMART PC STORE & AI ADVISOR</span>
            </div>

            <h1 className="text-3xl md:text-5xl font-black tracking-tight leading-tight">
              Đột phá trải nghiệm mua sắm Laptop & Build PC với Trí tuệ nhân tạo
            </h1>

            <p className="text-slate-300 text-sm md:text-base leading-relaxed max-w-2xl">
              Tại AI BUILD (LAPTOPAI), chúng tôi không chỉ bán máy tính. Chúng tôi kiến tạo cầu nối thông minh nhất giữa nhu cầu của bạn và dàn máy tính lý tưởng — hỗ trợ bởi phòng máy mô phỏng 3D tỉ lệ 1:1, chuyên trang tin tức công nghệ GearVN và trợ lý tư vấn AI chính xác.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link to="/products" className="btn btn-primary gap-2 shadow-lg shadow-brand/30">
                <Laptop className="h-4 w-4" /> Khám phá sản phẩm
              </Link>
              <Link to="/builder" className="btn bg-cyan-400 hover:bg-cyan-300 text-slate-950 font-extrabold gap-2">
                <Cpu className="h-4 w-4" /> Mở PC Builder 3D
              </Link>
              <Link to="/news" className="btn btn-outline text-white border-white/20 hover:bg-white/10 gap-2">
                Tin tức công nghệ
              </Link>
            </div>
          </div>

          <div className="flex justify-center">
            <img
              src={aiBuildLogo}
              alt="AI BUILD — Smart PC Store & AI Advisor"
              className="w-full max-w-[320px] rounded-3xl border border-cyan-400/30 shadow-2xl shadow-cyan-500/20 object-cover"
            />
          </div>
        </div>

        {/* Stats Grid */}
        <div className="relative z-10 mt-12 grid grid-cols-2 sm:grid-cols-4 gap-4 border-t border-white/10 pt-8">
          {STATS.map((stat, i) => (
            <div key={i} className="text-center sm:text-left">
              <p className="text-2xl sm:text-3xl font-black text-transparent bg-clip-text bg-gradient-to-r from-brand-300 to-cyan-300">
                {stat.value}
              </p>
              <p className="text-xs text-slate-300 mt-1 font-medium">{stat.label}</p>
            </div>
          ))}
        </div>
      </motion.section>

      {/* Vision & Mission Cards */}
      <section className="grid md:grid-cols-2 gap-6">
        <motion.div
          variants={fadeSlideUp}
          initial="hidden"
          whileInView="show"
          viewport={{ once: true }}
          className="card p-8 bg-gradient-to-br from-surface-50 to-white dark:from-slate-800 dark:to-slate-850 border border-surface-200 dark:border-slate-700"
        >
          <div className="h-12 w-12 rounded-2xl bg-brand-50 dark:bg-brand-900/30 text-brand dark:text-brand-300 flex items-center justify-center mb-5">
            <Cpu className="h-6 w-6" />
          </div>
          <h2 className="text-xl font-bold text-ink dark:text-white mb-3">Tầm nhìn chiến lược</h2>
          <p className="text-sm text-ink-muted dark:text-slate-300 leading-relaxed">
            Trở thành nền tảng công nghệ bán lẻ số 1 tại Việt Nam và khu vực, nơi mọi người dùng từ sinh viên, chuyên viên sáng tạo tới doanh nghiệp đều tìm thấy công cụ làm việc hoàn hảo nhất thông qua công nghệ đề xuất AI tự động.
          </p>
        </motion.div>

        <motion.div
          variants={fadeSlideUp}
          initial="hidden"
          whileInView="show"
          viewport={{ once: true }}
          className="card p-8 bg-gradient-to-br from-surface-50 to-white dark:from-slate-800 dark:to-slate-850 border border-surface-200 dark:border-slate-700"
        >
          <div className="h-12 w-12 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400 flex items-center justify-center mb-5">
            <Award className="h-6 w-6" />
          </div>
          <h2 className="text-xl font-bold text-ink dark:text-white mb-3">Sứ mệnh đồng hành</h2>
          <p className="text-sm text-ink-muted dark:text-slate-300 leading-relaxed">
            Loại bỏ mọi rào cản thông số kỹ thuật phức tạp, minh bạch hóa giá cả và chất lượng. Chúng tôi bảo đảm từng đồng chi phí khách hàng đầu tư đều mang lại hiệu quả công việc và giải trí cao nhất.
          </p>
        </motion.div>
      </section>

      {/* Core Values */}
      <section className="space-y-8">
        <div className="text-center max-w-2xl mx-auto space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-brand dark:text-brand-300">Giá trị cốt lõi</p>
          <h2 className="text-2xl md:text-3xl font-black text-ink dark:text-white">Vì sao bạn nên chọn LaptopAI?</h2>
          <p className="text-sm text-ink-muted dark:text-slate-300">
            Những nguyên tắc vận hành bền bỉ định hình chất lượng dịch vụ của chúng tôi mỗi ngày.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {CORE_VALUES.map((val, i) => {
            const Icon = val.icon
            return (
              <motion.div
                key={i}
                variants={fadeSlideUp}
                initial="hidden"
                whileInView="show"
                viewport={{ once: true }}
                className="card p-6 border border-surface-200 dark:border-slate-700 dark:bg-slate-800 hover:border-brand/40 dark:hover:border-brand-500/50 transition-all hover:-translate-y-1 hover:shadow-lg"
              >
                <div className="h-11 w-11 rounded-xl bg-brand-50 dark:bg-brand-900/30 text-brand dark:text-brand-300 flex items-center justify-center mb-4">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-base font-bold text-ink dark:text-white mb-2">{val.title}</h3>
                <p className="text-xs text-ink-muted dark:text-slate-300 leading-relaxed">{val.desc}</p>
              </motion.div>
            )
          })}
        </div>
      </section>

      {/* Timeline Journey */}
      <section className="space-y-8 bg-surface-50/70 dark:bg-slate-850/70 p-8 md:p-12 rounded-3xl border border-surface-200 dark:border-slate-700">
        <div className="text-center max-w-xl mx-auto space-y-2">
          <p className="text-xs font-bold uppercase tracking-wider text-brand dark:text-brand-300">Hành trình phát triển</p>
          <h2 className="text-2xl font-black text-ink dark:text-white">Các cột mốc đáng nhớ</h2>
        </div>

        <div className="grid md:grid-cols-4 gap-6">
          {MILESTONES.map((m, idx) => (
            <div key={idx} className="relative bg-white dark:bg-slate-800 p-6 rounded-2xl border border-surface-200 dark:border-slate-700 shadow-sm space-y-2">
              <span className="inline-block px-3 py-1 rounded-full text-xs font-black bg-brand-100 dark:bg-brand-900/50 text-brand dark:text-brand-300">
                {m.year}
              </span>
              <h3 className="font-bold text-ink dark:text-white text-base">{m.title}</h3>
              <p className="text-xs text-ink-muted dark:text-slate-300 leading-relaxed">{m.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* CTA Banner */}
      <section className="card p-8 md:p-12 text-center bg-gradient-to-r from-brand to-brand-700 text-white rounded-3xl space-y-6 shadow-xl">
        <h2 className="text-2xl md:text-3xl font-black">Sẵn sàng tìm kiếm chiếc Laptop hoàn hảo?</h2>
        <p className="text-brand-100 text-sm max-w-xl mx-auto">
          Hãy để AI Assistant hỗ trợ bạn phân tích cấu hình, so sánh giá cả và lựa chọn máy tính chuẩn xác trong 60 giây.
        </p>
        <div className="flex flex-wrap justify-center gap-4">
          <Link to="/quiz" className="btn bg-white text-brand hover:bg-brand-50 font-bold px-6 py-3 shadow-md gap-2">
            <Sparkles className="h-4 w-4 text-brand" /> Làm bài Quiz trắc nghiệm tìm máy
          </Link>
          <Link to="/support" className="btn border border-white/30 text-white hover:bg-white/10 px-6 py-3">
            Trung tâm hỗ trợ khách hàng
          </Link>
        </div>
      </section>
    </div>
  )
}
