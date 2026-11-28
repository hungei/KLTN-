import React, { useState, useMemo } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Link } from 'react-router-dom'
import {
  HelpCircle, Search, ChevronDown, ChevronUp,
  CreditCard, Truck, ShieldCheck, Cpu, MessageSquare,
  Sparkles, Phone, Mail, ArrowRight, X
} from 'lucide-react'
import { fadeSlideUp, EASE_PREMIUM } from '../utils/motion.js'

const CATEGORIES = [
  { id: 'all', label: 'Tất cả câu hỏi', icon: HelpCircle },
  { id: 'payment', label: 'Mua hàng & Thanh toán', icon: CreditCard },
  { id: 'shipping', label: 'Vận chuyển & Nhận hàng', icon: Truck },
  { id: 'warranty', label: 'Bảo hành & Đổi trả', icon: ShieldCheck },
  { id: 'tech', label: 'Kỹ thuật & Trợ lý AI', icon: Cpu },
]

const FAQS_DATA = [
  {
    id: 1,
    cat: 'payment',
    question: 'LaptopAI hỗ trợ những phương thức thanh toán nào?',
    answer: 'LaptopAI hỗ trợ đa dạng phương thức thanh toán linh hoạt và an toàn: 1) Thanh toán tiền mặt khi nhận hàng (COD) toàn quốc; 2) Thanh toán qua cổng VNPAY-QR (quét mã qua app ngân hàng hoặc ví điện tử); 3) Chuyển khoản ngân hàng trực tiếp; 4) Thanh toán bằng thẻ ATM, Visa, MasterCard qua cổng bảo mật.'
  },
  {
    id: 2,
    cat: 'payment',
    question: 'Tôi có thể mua trả góp 0% lãi suất không?',
    answer: 'Có! LaptopAI liên kết với hơn 25 ngân hàng lớn (Vietcombank, Techcombank, MB, VPBank,...) hỗ trợ trả góp 0% lãi suất qua thẻ tín dụng với kỳ hạn linh hoạt 3, 6, 9, 12 tháng. Ngoài ra, bạn cũng có thể chọn hình thức trả góp qua công ty tài chính với thủ tục duyệt hồ sơ trực tuyến chỉ trong 15 phút.'
  },
  {
    id: 3,
    cat: 'payment',
    question: 'Điểm tích lũy thành viên VIP và mã giảm giá sử dụng như thế nào?',
    answer: 'Khi mua sắm thành công, bạn sẽ được tích lũy điểm thưởng tương ứng hạng thành viên (1 điểm = 1.000đ). Tại trang Giỏ hàng và Thanh toán, bạn có thể nhập mã coupon khuyến mãi và tích chọn "Sử dụng điểm tích lũy" để được giảm trừ trực tiếp vào số tiền cần thanh toán.'
  },
  {
    id: 4,
    cat: 'shipping',
    question: 'Thời gian và chi phí giao hàng tại LaptopAI là bao lâu?',
    answer: '1) Giao hàng hỏa tốc trong 2 giờ tại khu vực nội thành TP.HCM và Hà Nội. 2) Giao tiêu chuẩn từ 2 - 3 ngày làm việc đối với các tỉnh thành khác. Toàn bộ đơn hàng từ 5.000.000đ hoặc khách hàng thành viên VIP đều được MIỄN PHÍ vận chuyển toàn quốc.'
  },
  {
    id: 5,
    cat: 'shipping',
    question: 'Tôi có được kiểm tra máy trước khi thanh toán không?',
    answer: 'Hoàn toàn ĐƯỢC! LaptopAI áp dụng chính sách đồng kiểm: quý khách được mở thùng hàng kiểm tra đúng model, màu sắc, nguyên vẹn tem seal của hãng sản xuất và đầy đủ phụ kiện đi kèm trước khi thanh toán tiền cho nhân viên giao vận.'
  },
  {
    id: 6,
    cat: 'warranty',
    question: 'Chính sách "1 đổi 1 trong 30 ngày" quy định thế nào?',
    answer: 'Trong vòng 30 ngày kể từ ngày nhận hàng, nếu sản phẩm gặp lỗi phần cứng do nhà sản xuất (như lỗi mainboard, màn hình sọc, chết nguồn, bàn phím lỗi...), LaptopAI sẽ đổi ngay một sản phẩm mới 100% nguyên hộp cho quý khách mà không mất thêm bất kỳ chi phí nào.'
  },
  {
    id: 7,
    cat: 'warranty',
    question: 'Thời hạn bảo hành chính hãng là bao lâu và tra cứu ở đâu?',
    answer: 'Mọi laptop phân phối tại LaptopAI đều có thời gian bảo hành từ 12 đến 24 tháng theo đúng tiêu chuẩn của Asus, Dell, Apple, Lenovo, MSI, Acer. Quý khách có thể tra cứu hạn bảo hành điện tử 24/7 tại mục "Tra Cứu Bảo Hành" bằng Số điện thoại hoặc Mã đơn hàng.'
  },
  {
    id: 8,
    cat: 'warranty',
    question: 'Nếu ở tỉnh xa thì thủ tục bảo hành thực hiện thế nào?',
    answer: 'Quý khách chỉ cần tạo phiếu tại trang "Trung Tâm Hỗ Trợ" hoặc gọi hotline 1900 1234. LaptopAI sẽ điều phối bưu tá đến tận nhà lấy máy gửi về trung tâm bảo hành, đồng thời hỗ trợ 100% chi phí vận chuyển 2 chiều cho quý khách.'
  },
  {
    id: 9,
    cat: 'tech',
    question: 'Trợ lý LaptopAI thông minh giúp ích gì cho tôi khi chọn máy?',
    answer: 'Trợ lý AI của LaptopAI được huấn luyện chuyên sâu trên dữ liệu thông số kỹ thuật hàng trăm dòng laptop và linh kiện phần cứng. AI có khả năng lắng nghe nhu cầu học tập, đồ họa, lập trình hay chiến game cùng mức ngân sách của bạn để đề xuất 3 cấu hình chuẩn xác nhất, phân tích ưu nhược điểm khách quan.'
  },
  {
    id: 10,
    cat: 'tech',
    question: 'Cửa hàng có hỗ trợ cài đặt hệ điều hành và vệ sinh máy không?',
    answer: 'Khách hàng mua laptop tại LaptopAI được miễn phí 100% dịch vụ cài đặt Windows/macOS bản quyền, bộ ứng dụng văn phòng cơ bản, cài đặt driver tối ưu và dịch vụ vệ sinh máy tra keo tản nhiệt định kỳ trọn đời máy.'
  }
]

export default function FAQ() {
  const [selectedCategory, setSelectedCategory] = useState('all')
  const [searchQuery, setSearchQuery] = useState('')
  const [openIds, setOpenIds] = useState([1, 6]) // Default first and warranty opened

  const toggle = (id) => {
    setOpenIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    )
  }

  const filteredFaqs = useMemo(() => {
    return FAQS_DATA.filter((item) => {
      const matchCat = selectedCategory === 'all' || item.cat === selectedCategory
      const query = searchQuery.trim().toLowerCase()
      const matchQuery =
        !query ||
        item.question.toLowerCase().includes(query) ||
        item.answer.toLowerCase().includes(query)
      return matchCat && matchQuery
    })
  }, [selectedCategory, searchQuery])

  return (
    <div className="page-container py-12 max-w-4xl mx-auto space-y-10">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: EASE_PREMIUM }}
        className="text-center space-y-3"
      >
        <div className="inline-flex items-center justify-center h-14 w-14 rounded-2xl bg-brand-50 dark:bg-brand-900/30 text-brand dark:text-brand-300 mb-1 shadow-sm">
          <HelpCircle className="h-7 w-7" />
        </div>
        <h1 className="text-3xl md:text-4xl font-black text-ink dark:text-white tracking-tight">
          Câu Hỏi Thường Gặp (FAQ)
        </h1>
        <p className="text-sm md:text-base text-ink-muted dark:text-slate-300 max-w-xl mx-auto leading-relaxed">
          Tìm kiếm câu trả lời nhanh chóng cho các thắc mắc về đơn hàng, chính sách đổi trả, bảo hành và công nghệ AI tại LaptopAI.
        </p>

        {/* Search bar */}
        <div className="relative max-w-lg mx-auto pt-4">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-ink-faint" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Tìm câu hỏi, từ khóa: bảo hành, trả góp, đổi trả..."
            className="input pl-12 pr-10 py-3 text-sm rounded-2xl w-full shadow-sm bg-white dark:bg-slate-800 dark:border-slate-700 dark:text-white"
          />
          {searchQuery && (
            <button
              onClick={() => setSearchQuery('')}
              className="absolute right-3.5 top-1/2 -translate-y-1/2 text-ink-faint hover:text-ink dark:hover:text-white p-1"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </motion.div>

      {/* Category Pills */}
      <div className="flex flex-wrap items-center justify-center gap-2">
        {CATEGORIES.map((cat) => {
          const Icon = cat.icon
          const isActive = selectedCategory === cat.id
          return (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.id)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs md:text-sm font-semibold transition-all ${
                isActive
                  ? 'bg-brand text-white shadow-md shadow-brand/20'
                  : 'bg-white dark:bg-slate-800 border border-surface-200 dark:border-slate-700 text-ink-muted dark:text-slate-300 hover:text-ink dark:hover:text-white hover:border-brand/40'
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{cat.label}</span>
            </button>
          )
        })}
      </div>

      {/* FAQ Accordion List */}
      <div className="space-y-3">
        {filteredFaqs.length === 0 ? (
          <div className="card p-12 text-center border border-dashed border-surface-200 dark:border-slate-700 dark:bg-slate-850 rounded-3xl">
            <HelpCircle className="h-10 w-10 text-ink-faint mx-auto mb-3 opacity-40" />
            <h3 className="font-bold text-ink dark:text-white text-base">Không tìm thấy câu hỏi phù hợp</h3>
            <p className="text-xs text-ink-muted dark:text-slate-400 mt-1 max-w-sm mx-auto">
              Thử tìm kiếm với từ khóa khác hoặc liên hệ trực tiếp với chuyên viên tư vấn để được giải đáp ngay.
            </p>
            <button
              onClick={() => { setSelectedCategory('all'); setSearchQuery('') }}
              className="btn btn-outline btn-sm mt-4 text-xs dark:border-slate-700 dark:text-white"
            >
              Xem tất cả câu hỏi
            </button>
          </div>
        ) : (
          filteredFaqs.map((faq) => {
            const isOpen = openIds.includes(faq.id)
            return (
              <motion.div
                key={faq.id}
                variants={fadeSlideUp}
                initial="hidden"
                animate="show"
                className="card border border-surface-200 dark:border-slate-700 dark:bg-slate-800/80 overflow-hidden transition-colors hover:border-surface-300 dark:hover:border-slate-600"
              >
                <button
                  type="button"
                  onClick={() => toggle(faq.id)}
                  className="w-full p-5 text-left flex items-start justify-between gap-4 font-bold text-ink dark:text-white text-sm md:text-base hover:text-brand dark:hover:text-brand-400 transition-colors"
                >
                  <span className="leading-snug">{faq.question}</span>
                  <span className={`h-6 w-6 rounded-full flex items-center justify-center shrink-0 transition-transform ${
                    isOpen ? 'bg-brand text-white rotate-180' : 'bg-surface-100 dark:bg-slate-700 text-ink-muted dark:text-slate-300'
                  }`}>
                    <ChevronDown className="h-4 w-4" />
                  </span>
                </button>

                <AnimatePresence>
                  {isOpen && (
                    <motion.div
                      initial={{ height: 0, opacity: 0 }}
                      animate={{ height: 'auto', opacity: 1 }}
                      exit={{ height: 0, opacity: 0 }}
                      transition={{ duration: 0.25, ease: 'easeInOut' }}
                      className="overflow-hidden"
                    >
                      <div className="px-5 pb-5 pt-1 text-xs md:text-sm text-ink-muted dark:text-slate-300 leading-relaxed border-t border-surface-100 dark:border-slate-700/60">
                        {faq.answer}
                      </div>
                    </motion.div>
                  )}
                </AnimatePresence>
              </motion.div>
            )
          })
        )}
      </div>

      {/* Still Have Questions Box */}
      <motion.div
        variants={fadeSlideUp}
        initial="hidden"
        whileInView="show"
        viewport={{ once: true }}
        className="card p-6 md:p-8 bg-gradient-to-br from-brand-50/80 via-white to-surface-50 dark:from-slate-800 dark:via-slate-850 dark:to-slate-900 border border-brand-100 dark:border-slate-700 rounded-3xl flex flex-col md:flex-row items-center justify-between gap-6"
      >
        <div className="space-y-1.5 text-center md:text-left">
          <div className="inline-flex items-center gap-1.5 text-xs font-bold text-brand dark:text-brand-300 uppercase tracking-wider">
            <Sparkles className="h-3.5 w-3.5" /> Hỗ trợ 24/7
          </div>
          <h3 className="text-xl font-bold text-ink dark:text-white">Bạn vẫn chưa tìm được câu trả lời?</h3>
          <p className="text-xs md:text-sm text-ink-muted dark:text-slate-300 max-w-md">
            Đội ngũ tư vấn viên cùng Trợ lý AI LaptopAI luôn túc trực để hỗ trợ giải đáp mọi thắc mắc của bạn nhanh nhất.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <Link to="/chatbot" className="btn btn-primary gap-2 text-xs md:text-sm shadow-md shadow-brand/20">
            <MessageSquare className="h-4 w-4" /> Hỏi AI Chatbot
          </Link>
          <Link to="/support" className="btn btn-outline gap-2 text-xs md:text-sm bg-white dark:bg-slate-800 dark:border-slate-700 dark:text-white">
            <Phone className="h-4 w-4" /> Gửi yêu cầu hỗ trợ
          </Link>
        </div>
      </motion.div>
    </div>
  )
}
