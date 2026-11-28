import React, { useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  RotateCcw, ShieldCheck, Shield, FileText, CheckCircle2,
  AlertTriangle, Clock, ArrowRight, Phone, Mail, HelpCircle,
  Truck, CreditCard, Laptop, Cpu, Check, X, Search
} from 'lucide-react'
import { EASE_PREMIUM, fadeSlideUp } from '../utils/motion.js'

const POLICIES = {
  'doi-tra': {
    slug: 'doi-tra',
    title: 'Chính sách Đổi trả & Hoàn tiền',
    subtitle: 'Cam kết 1 đổi 1 trong 30 ngày đầu tiên. Đổi trả an tâm, hoàn tiền minh bạch.',
    badge: 'Đổi mới 30 ngày',
    badgeClass: 'bg-emerald-50 text-emerald-600 border-emerald-200',
    icon: RotateCcw,
    highlights: [
      { label: '1 Đổi 1 trong 30 ngày', desc: 'Áp dụng cho mọi lỗi phần cứng do nhà sản xuất' },
      { label: 'Đổi trả theo nhu cầu 15 ngày', desc: 'Sản phẩm không lỗi được đổi trả linh hoạt' },
      { label: 'Hoàn tiền trong 24 giờ', desc: 'Chuyển khoản hoặc nhận tiền qua MoMo/VNPay' },
      { label: 'Thu hồi tận nhà miễn phí', desc: 'Kỹ thuật viên hoặc shipper tới tận nơi lấy hàng' }
    ],
    sections: [
      {
        id: 'dieu-kien-1-doi-1',
        title: '1. Quy định 1 Đổi 1 Miễn Phí Trong 30 Ngày',
        content: `Khách hàng mua bất kỳ sản phẩm Laptop, PC Build sẵn hoặc Linh kiện máy tính tại LAPTOPAI, nếu phát sinh lỗi kỹ thuật phần cứng do nhà sản xuất trong vòng 30 ngày kể từ ngày nhận hàng, sẽ được áp dụng chính sách 1 ĐỔI 1 NGAY LẬP TỨC.`,
        bullets: [
          'Sản phẩm được đổi sang máy mới 100% nguyên seal cùng model.',
          'Trường hợp sản phẩm đã hết hàng hoặc ngừng kinh doanh, quý khách có thể chọn đổi sang sản phẩm khác tương đương (bù hoặc nhận lại phần chênh lệch) HOẶC nhận lại 100% tiền mua hàng.',
          'Áp dụng đổi mới toàn bộ thân máy và phụ kiện kèm theo bị lỗi.',
          'Thời gian thẩm định lỗi kỹ thuật tối đa từ 4 - 24 giờ làm việc.'
        ]
      },
      {
        id: 'doi-tra-theo-nhu-cau',
        title: '2. Chính sách Đổi trả theo nhu cầu (Sản phẩm không lỗi)',
        content: `Nhằm mang lại trải nghiệm mua sắm thoải mái nhất, LAPTOPAI hỗ trợ khách hàng đổi trả sản phẩm khi thay đổi nhu cầu sử dụng trong vòng 15 ngày kể từ ngày nhận hàng:`,
        bullets: [
          'Từ ngày 1 đến ngày 7: Thu phí khấu hao 10% giá trị trên hóa đơn thanh toán.',
          'Từ ngày 8 đến ngày 15: Thu phí khấu hao 15% giá trị trên hóa đơn thanh toán.',
          'Từ ngày 16 trở đi: Không áp dụng đổi trả theo nhu cầu cá nhân (hỗ trợ chương trình Thu cũ Đổi mới Trade-in).',
          'Yêu cầu ngoại quan: Máy như mới, không trầy xước, cấn móp, đầy đủ hộp, phụ kiện, sách hướng dẫn, quà tặng kèm theo.'
        ]
      },
      {
        id: 'quy-trinh-doi-tra',
        title: '3. Quy trình Đổi trả 4 Bước Tiện Lợi',
        steps: [
          {
            step: 'Bước 1',
            title: 'Đăng ký yêu cầu',
            desc: 'Quý khách gửi yêu cầu qua website mục "Hỗ trợ & Đổi trả" hoặc gọi hotline 1900 1234.'
          },
          {
            step: 'Bước 2',
            title: 'Đóng gói & Chuyển giao',
            desc: 'Nhân viên shipper đến tận nhà thu hồi miễn phí (đối với máy lỗi) hoặc quý khách mang đến Showroom.'
          },
          {
            step: 'Bước 3',
            title: 'Kiểm tra kỹ thuật',
            desc: 'Đội ngũ kỹ sư LAPTOPAI test và xác nhận tình trạng máy trong vòng 4 - 24 giờ.'
          },
          {
            step: 'Bước 4',
            title: 'Giao máy mới / Hoàn tiền',
            desc: 'Giao ngay máy mới nguyên seal tới tay khách hàng hoặc chuyển khoản hoàn tiền trong 24h.'
          }
        ]
      },
      {
        id: 'phuong-thuc-hoan-tien',
        title: '4. Phương thức và Thời gian Hoàn Tiền',
        content: `Khi yêu cầu hoàn tiền được duyệt, tiền sẽ được hoàn trả cho quý khách theo đúng phương thức thanh toán ban đầu:`,
        bullets: [
          'Chuyển khoản ngân hàng (Vietcombank, MB, BIDV, Techcombank...): Hoàn tất trong 24 giờ làm việc.',
          'Ví điện tử MoMo, VNPay, ZaloPay: Nhận tiền ngay trong ngày.',
          'Thẻ tín dụng / Thẻ ghi nợ quốc tế (Visa, Mastercard, JCB): 3 - 7 ngày làm việc tùy thuộc vào ngân hàng phát hành thẻ.',
          'Tiền mặt: Nhận trực tiếp ngay tại quầy thanh toán của chuỗi Showroom LAPTOPAI.'
        ]
      },
      {
        id: 'truong-hop-tu-choi',
        title: '5. Các trường hợp Từ chối Đổi trả',
        content: `LAPTOPAI xin phép từ chối áp dụng đổi trả đối với các trường hợp vi phạm quy định sử dụng sau:`,
        bullets: [
          'Sản phẩm bị biến dạng cơ học, rơi vỡ, nứt móp, trầy xước vỏ do va đập ngoại lực từ phía khách hàng.',
          'Sản phẩm bị dính chất lỏng, ẩm mốc rỉ sét, chập cháy điện do thiên tai hoặc sử dụng nguồn điện sai quy cách.',
          'Tem niêm phong, tem bảo hành chính hãng bị rách, chắp vá, hoặc số Serial / Service Tag bị cạo sửa, mờ mất số.',
          'Sản phẩm đã bị can thiệp phần cứng hoặc tự ý sửa chữa tại các cơ sở bên ngoài không thuộc ủy quyền của LAPTOPAI.',
          'Lỗi phát sinh do cài đặt phần mềm độc hại, virus, can thiệp BIOS/firmware không đúng hướng dẫn.'
        ]
      }
    ]
  },

  'bao-hanh': {
    slug: 'bao-hanh',
    title: 'Chính sách Bảo hành Chính hãng',
    subtitle: 'Bảo hành chính hãng 12 - 36 tháng. Hỗ trợ On-site tận nơi và máy mượn dùng tạm.',
    badge: 'Bảo hành Vàng',
    badgeClass: 'bg-blue-50 text-blue-600 border-blue-200',
    icon: ShieldCheck,
    highlights: [
      { label: 'BH 12 – 36 tháng', desc: 'Cam kết 100% linh kiện & laptop chính hãng' },
      { label: 'On-site tận nơi', desc: 'Kỹ thuật viên hỗ trợ tại nhà cho dòng VIP' },
      { label: 'Cho mượn máy dùng tạm', desc: 'Không gián đoạn công việc nếu BH quá 7 ngày' },
      { label: 'Bảo dưỡng trọn đời', desc: 'Miễn phí vệ sinh & tra keo tản nhiệt định kỳ' }
    ],
    sections: [
      {
        id: 'thoi-han-bao-hanh',
        title: '1. Thời Hạn Bảo Hành Chuẩn Từng Danh Mục',
        content: `Tất cả sản phẩm bán ra tại LAPTOPAI đều có hóa đơn VAT điện tử và được bảo hành chính hãng toàn quốc:`,
        table: [
          { category: 'Laptop Gaming & Đồ Họa (ASUS ROG, Acer Predator, Lenovo Legion, MSI)', period: '24 tháng', note: 'Bảo hành tận nơi / VIP Care theo hãng' },
          { category: 'Laptop Văn Phòng, Mỏng Nhẹ (Zenbook, Swift, ThinkBook, XPS, Inspiron)', period: '12 - 24 tháng', note: '1 đổi 1 30 ngày đầu' },
          { category: 'PC Build & Máy Trạm Workstation LAPTOPAI', period: '12 - 36 tháng', note: 'Bảo hành linh kiện rời + Vệ sinh trọn đời' },
          { category: 'CPU Intel / AMD', period: '36 tháng', note: '1 đổi 1 mới' },
          { category: 'VGA Card Đồ Họa (NVIDIA RTX, AMD Radeon)', period: '36 tháng', note: 'Cam kết không dùng hàng cày coin' },
          { category: 'Mainboard & Nguồn (PSU)', period: '36 tháng', note: 'Chuẩn 80 Plus chính hãng' },
          { category: 'RAM & Ổ Cứng SSD', period: '36 - 60 tháng', note: 'Đổi mới khi lỗi' },
          { category: 'Màn hình máy tính', period: '24 - 36 tháng', note: 'Chính sách Zero Bright Dot (Điểm sáng 0)' }
        ]
      },
      {
        id: 'cam-ket-dac-biet',
        title: '2. Đặc Quyền Bảo Hành Vàng LAPTOPAI',
        bullets: [
          'Hỗ trợ cho mượn máy thay thế: Khách hàng được cấp laptop có cấu hình tương đương sử dụng hoàn toàn miễn phí nếu sản phẩm gửi bảo hành hãng quá 7 ngày làm việc.',
          'Bảo hành tận nơi (On-site Warranty): Miễn phí dịch vụ bảo hành tại nhà trong 12 tháng đầu với các dòng Laptop Doanh nghiệp và PC Workstation tại Hà Nội & TP.HCM.',
          'Vệ sinh & Nâng cấp miễn phí: Khách hàng mua PC hoặc Laptop tại LAPTOPAI được vệ sinh bụi bẩn, tra keo tản nhiệt cao cấp (Arctic MX-4/Thermal Grizzly) miễn phí trọn đời sản phẩm.',
          'Hỗ trợ cài đặt phần mềm & tối ưu hệ điều hành trọn đời máy.'
        ]
      },
      {
        id: 'chinh-sach-man-hinh',
        title: '3. Quy Định Bảo Hành Màn Hình & Điểm Chết',
        content: `Màn hình laptop và màn hình rời được áp dụng quy định bảo hành nghiêm ngặt:`,
        bullets: [
          'Màn hình chuẩn Zero Bright Dot (ASUS Zenbook, ROG...): Đổi màn hình mới ngay khi xuất hiện dù chỉ 1 điểm sáng.',
          'Màn hình thông thường: Bảo hành khi xuất hiện từ 3 điểm chết trở lên hoặc sọc kẻ ngang/dọc, ám ố nền phản quang.',
          'Không bảo hành trường hợp nứt vỡ LCD, chảy mực do va đập, tì đè vật nặng lên mặt màn hình.'
        ]
      },
      {
        id: 'dieu-kien-bao-hanh',
        title: '4. Điều Kiện Được Bảo Hành Miễn Phí',
        bullets: [
          'Sản phẩm còn trong thời hạn bảo hành được tính từ ngày kích hoạt bảo hành điện tử hoặc xuất hóa đơn VAT.',
          'Số Serial Number / Service Tag và tem bảo hành trên thân máy, linh kiện còn nguyên vẹn, không có dấu hiệu tẩy xóa, chắp vá.',
          'Hư hỏng được xác định do lỗi chất lượng linh kiện hoặc lỗi kỹ thuật từ nhà sản xuất trong điều kiện hoạt động bình thường.'
        ]
      },
      {
        id: 'truong-hop-tu-choi-bh',
        title: '5. Các Trường Hợp Hãng Từ Chối Bảo Hành',
        bullets: [
          'Máy bị biến dạng vật lý, móp cạnh, cong vênh khung máy, gãy bản lề do va quệt hoặc làm rơi.',
          'Máy bị chất lỏng đổ vào (cà phê, nước trà, nước ngọt...), có cặn ố rỉ sét hoặc côn trùng (gián, kiến) làm tổ bên trong.',
          'Cháy nổ linh kiện do dùng bộ sạc không chính hãng, nguồn điện không ổn định hoặc sét đánh.',
          'Khách hàng tự ý tháo rời hoặc đem máy sửa chữa tại các cửa hàng không thuộc trung tâm bảo hành ủy quyền.'
        ]
      }
    ]
  },

  'chinh-sach-bao-mat': {
    slug: 'chinh-sach-bao-mat',
    title: 'Chính sách Bảo mật Thông tin',
    subtitle: 'Bảo vệ an toàn dữ liệu cá nhân của bạn là ưu tiên hàng đầu tại LAPTOPAI.',
    badge: 'Bảo mật SSL 256-bit',
    badgeClass: 'bg-purple-50 text-purple-600 border-purple-200',
    icon: Shield,
    highlights: [
      { label: 'Mã hóa chuẩn cao', desc: 'Mật khẩu & dữ liệu thẻ được mã hóa 100%' },
      { label: 'Không chia sẻ bên thứ ba', desc: 'Dữ liệu chỉ phục vụ giao nhận & chăm sóc khách hàng' },
      { label: 'Quyền xóa dữ liệu', desc: 'Hỗ trợ xóa thông tin cá nhân bất cứ khi nào' },
      { label: 'Minh bạch thông tin', desc: 'Tuân thủ nghiêm ngặt Luật An toàn thông tin mạng' }
    ],
    sections: [
      {
        id: 'thu-thap',
        title: '1. Thu thập thông tin cá nhân',
        content: `Chúng tôi thu thập các thông tin cần thiết (Họ tên, Email, Số điện thoại, Địa chỉ giao hàng) khi quý khách đăng ký tài khoản hoặc đặt đơn hàng trên website LAPTOPAI. Toàn bộ dữ liệu được lưu trữ trên máy chủ an toàn với chứng chỉ mã hóa SSL 256-bit.`
      },
      {
        id: 'su-dung',
        title: '2. Mục đích sử dụng thông tin',
        content: `Thông tin của quý khách được sử dụng để: Tiếp nhận và xử lý đơn hàng; Liên hệ giao hàng và hỗ trợ bảo hành; Gửi thông báo về tình trạng đơn hàng; Thông báo các chương trình ưu đãi tri ân nếu quý khách đăng ký nhận bản tin.`
      },
      {
        id: 'bao-ve',
        title: '3. Cam kết bảo mật dữ liệu',
        content: `LAPTOPAI cam kết không bán, không cho thuê và không chia sẻ thông tin cá nhân của quý khách cho bất kỳ bên thứ ba nào, ngoại trừ đơn vị vận chuyển (Viettel Post, GHTK, GHN) để phục vụ cho việc giao nhận hàng hóa.`
      },
      {
        id: 'quyen-khach-hang',
        title: '4. Quyền của khách hàng',
        content: `Quý khách có quyền xem lại, cập nhật hoặc yêu cầu hủy bỏ thông tin cá nhân của mình trên hệ thống bằng cách đăng nhập vào mục "Hồ sơ cá nhân" hoặc liên hệ trực tiếp với bộ phận chăm sóc khách hàng.`
      }
    ]
  },

  'dieu-khoan': {
    slug: 'dieu-khoan',
    title: 'Điều khoản Dịch vụ & Mua hàng',
    subtitle: 'Các quy định chung về giao kết hợp đồng và quyền lợi khi mua sắm tại LAPTOPAI.',
    badge: 'Điều khoản pháp lý',
    badgeClass: 'bg-amber-50 text-amber-600 border-amber-200',
    icon: FileText,
    highlights: [
      { label: 'Giá niêm yết rõ ràng', desc: 'Đã bao gồm thuế GTGT (VAT) 100%' },
      { label: 'Đồng kiểm khi nhận', desc: 'Kiểm tra máy trước khi thanh toán' },
      { label: 'Hóa đơn điện tử', desc: 'Xuất hóa đơn GTGT nhanh chóng' },
      { label: 'Hỗ trợ kỹ thuật 24/7', desc: 'Tư vấn nhiệt tình bởi kỹ sư máy tính' }
    ],
    sections: [
      {
        id: 'dieu-kien-su-dung',
        title: '1. Quy định chung khi sử dụng dịch vụ',
        content: `Khi truy cập và mua hàng trên website LAPTOPAI, khách hàng đồng ý tuân thủ các quy định được nêu tại đây. LAPTOPAI bảo lưu quyền thay đổi, chỉnh sửa các điều khoản để phù hợp với quy định pháp luật hiện hành mà không cần thông báo trước.`
      },
      {
        id: 'tai-khoan',
        title: '2. Tài khoản và trách nhiệm người dùng',
        content: `Khách hàng có trách nhiệm bảo quản mật khẩu tài khoản của mình. Mọi giao dịch phát sinh từ tài khoản của quý khách được xem là hợp lệ nếu có thông tin xác thực chính xác.`
      },
      {
        id: 'gia-ca-thanh-toan',
        title: '3. Giá cả và Thanh toán',
        content: `Tất cả giá niêm yết trên website đều là giá thanh toán cuối cùng đã bao gồm thuế GTGT (VAT). Khách hàng có thể thanh toán bằng COD khi nhận hàng, Chuyển khoản ngân hàng, hoặc Trả góp 0% qua thẻ tín dụng.`
      },
      {
        id: 'dong-kiem',
        title: '4. Chính sách đồng kiểm khi nhận hàng',
        content: `Khách hàng được quyền mở thùng carton kiểm tra ngoại quan (không rách móp, bể vỡ) và đối chiếu đúng mã sản phẩm trước khi ký nhận và thanh toán cho shipper.`
      }
    ]
  }
}

const TAB_LINKS = [
  { key: 'doi-tra', label: 'Chính sách Đổi trả', icon: RotateCcw, route: '/policy/doi-tra' },
  { key: 'bao-hanh', label: 'Chính sách Bảo hành', icon: ShieldCheck, route: '/policy/bao-hanh' },
  { key: 'chinh-sach-bao-mat', label: 'Chính sách Bảo mật', icon: Shield, route: '/policy/chinh-sach-bao-mat' },
  { key: 'dieu-khoan', label: 'Điều khoản Dịch vụ', icon: FileText, route: '/policy/dieu-khoan' },
]

export default function Policy() {
  const { type } = useParams()
  const navigate = useNavigate()
  const [searchTerm, setSearchTerm] = useState('')

  // Map legacy slugs or aliases
  const activeKey = type === 'chinh-sach-doi-tra' || type === 'doi-tra' || type === 'returns'
    ? 'doi-tra'
    : type === 'chinh-sach-bao-hanh' || type === 'bao-hanh' || type === 'warranty'
      ? 'bao-hanh'
      : type === 'dieu-khoan' || type === 'terms'
        ? 'dieu-khoan'
        : 'chinh-sach-bao-mat'

  const currentPolicy = POLICIES[activeKey] || POLICIES['doi-tra']
  const IconComponent = currentPolicy.icon

  // Filter sections by search term
  const filteredSections = (currentPolicy.sections || []).filter(s => {
    if (!searchTerm.trim()) return true
    const term = searchTerm.toLowerCase()
    const inTitle = s.title?.toLowerCase().includes(term)
    const inContent = s.content?.toLowerCase().includes(term)
    const inBullets = s.bullets?.some(b => b.toLowerCase().includes(term))
    return inTitle || inContent || inBullets
  })

  return (
    <div className="page-container py-10 max-w-5xl mx-auto space-y-8">
      {/* ── Breadcrumb & Top Badges ── */}
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-ink-muted">
        <div className="flex items-center gap-1.5">
          <Link to="/" className="hover:text-brand transition-colors">Trang chủ</Link>
          <span>/</span>
          <span className="text-ink font-semibold">Trung tâm Chính sách & Dịch vụ</span>
        </div>
        <div className="flex items-center gap-2">
          <span className={`px-2.5 py-0.5 rounded-full border text-[11px] font-semibold ${currentPolicy.badgeClass}`}>
            {currentPolicy.badge}
          </span>
          <span className="text-ink-faint">Cập nhật: {new Date().toLocaleDateString('vi-VN')}</span>
        </div>
      </div>

      {/* ── Policy Tab Navigation Bar ── */}
      <div className="flex items-center gap-2 overflow-x-auto pb-2 border-b border-surface-200 dark:border-slate-700 scrollbar-none">
        {TAB_LINKS.map(tab => {
          const TabIcon = tab.icon
          const isActive = tab.key === activeKey
          return (
            <button
              key={tab.key}
              onClick={() => navigate(tab.route)}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-semibold whitespace-nowrap transition-all duration-200 ${
                isActive
                  ? 'bg-brand text-white shadow-brand-sm'
                  : 'bg-white dark:bg-slate-800 text-ink-muted dark:text-slate-300 hover:bg-surface-100 dark:hover:bg-slate-700 hover:text-ink dark:hover:text-white border border-surface-200 dark:border-slate-700'
              }`}
            >
              <TabIcon className="h-4 w-4" />
              {tab.label}
            </button>
          )
        })}
      </div>

      {/* ── Hero Banner ── */}
      <motion.div
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: EASE_PREMIUM }}
        className="card p-8 md:p-10 relative overflow-hidden bg-gradient-to-br from-brand-50 via-white to-surface-50 dark:from-slate-800 dark:via-slate-850 dark:to-slate-900 border-brand-100 dark:border-slate-700 shadow-sm"
      >
        <div className="relative z-10 max-w-2xl space-y-3">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-lg bg-white/80 dark:bg-slate-800/80 border border-brand-200 dark:border-brand-500/30 text-brand dark:text-brand-300 text-xs font-bold uppercase tracking-wider">
            <IconComponent className="h-4 w-4" />
            LAPTOPAI TechShop
          </div>
          <h1 className="text-2xl sm:text-3xl md:text-4xl font-black text-ink dark:text-white tracking-tight">
            {currentPolicy.title}
          </h1>
          <p className="text-sm md:text-base text-ink-muted dark:text-slate-300 leading-relaxed">
            {currentPolicy.subtitle}
          </p>

          <div className="pt-2 flex flex-wrap gap-3">
            {activeKey === 'doi-tra' && (
              <Link to="/support?type=doi-tra" className="btn btn-primary btn-sm flex items-center gap-1.5 shadow-brand-sm">
                <RotateCcw className="h-4 w-4" /> Gửi yêu cầu đổi trả ngay
              </Link>
            )}
            {activeKey === 'bao-hanh' && (
              <>
                <Link to="/warranty" className="btn btn-primary btn-sm flex items-center gap-1.5 shadow-brand-sm">
                  <ShieldCheck className="h-4 w-4" /> Tra cứu bảo hành điện tử
                </Link>
                <Link to="/support?type=bao-hanh" className="btn btn-outline btn-sm dark:border-slate-700 dark:text-white">
                  Yêu cầu bảo hành tận nơi
                </Link>
              </>
            )}
            <a href="tel:19001234" className="btn btn-ghost btn-sm text-ink-light dark:text-slate-300 flex items-center gap-1.5">
              <Phone className="h-4 w-4 text-brand" /> Hotline: 1900 1234
            </a>
          </div>
        </div>

        {/* Ambient decorative icon */}
        <div className="absolute -right-6 -bottom-6 opacity-10 pointer-events-none hidden md:block">
          <IconComponent className="h-64 w-64 text-brand" />
        </div>
      </motion.div>

      {/* ── Key Highlights Cards ── */}
      {currentPolicy.highlights && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {currentPolicy.highlights.map((h, idx) => (
            <motion.div
              key={idx}
              variants={fadeSlideUp}
              initial="hidden"
              animate="show"
              className="card p-4 border border-surface-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:border-brand-200 dark:hover:border-slate-600 transition-colors"
            >
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-50 dark:bg-brand-900/40 text-brand dark:text-brand-300 mb-2">
                <Check className="h-4 w-4" />
              </div>
              <h4 className="font-bold text-sm text-ink dark:text-white">{h.label}</h4>
              <p className="text-xs text-ink-muted dark:text-slate-300 mt-1 leading-snug">{h.desc}</p>
            </motion.div>
          ))}
        </div>
      )}

      {/* ── Search Filter in Policy ── */}
      <div className="relative">
        <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-ink-faint" />
        <input
          type="text"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          placeholder={`Tìm kiếm trong ${currentPolicy.title.toLowerCase()} (VD: 30 ngày, khấu hao, màn hình, hoàn tiền...)...`}
          className="input pl-10 text-sm py-2.5 w-full bg-white dark:bg-slate-800 dark:border-slate-700 dark:text-white shadow-sm"
        />
        {searchTerm && (
          <button
            onClick={() => setSearchTerm('')}
            className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-ink-faint hover:text-ink dark:hover:text-white"
          >
            Xóa tìm kiếm
          </button>
        )}
      </div>

      {/* ── Main Policy Content Sections ── */}
      <div className="space-y-6">
        {filteredSections.length === 0 ? (
          <div className="card p-10 text-center text-ink-muted dark:text-slate-400">
            <HelpCircle className="h-10 w-10 text-ink-faint mx-auto mb-2" />
            <p className="font-semibold text-sm">Không tìm thấy nội dung phù hợp với "{searchTerm}"</p>
            <p className="text-xs text-ink-faint mt-1">Vui lòng thử từ khóa khác hoặc liên hệ hotline để được hỗ trợ.</p>
          </div>
        ) : (
          filteredSections.map((sec, i) => (
            <motion.div
              key={sec.id || i}
              initial={{ opacity: 0, y: 16 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05, duration: 0.35, ease: EASE_PREMIUM }}
              className="card p-6 md:p-8 bg-white dark:bg-slate-800 border border-surface-200 dark:border-slate-700 hover:shadow-card transition-shadow"
            >
              <h2 className="text-lg md:text-xl font-black text-ink dark:text-white mb-3 flex items-center gap-2">
                <span className="h-2 w-2 rounded-full bg-brand" />
                {sec.title}
              </h2>

              {sec.content && (
                <p className="text-sm text-ink-muted dark:text-slate-300 leading-relaxed mb-4">
                  {sec.content}
                </p>
              )}

              {/* Table rendering if exists */}
              {sec.table && (
                <div className="overflow-x-auto rounded-xl border border-surface-200 dark:border-slate-700 my-4">
                  <table className="w-full text-left text-xs md:text-sm">
                    <thead className="bg-surface-50 dark:bg-slate-900 border-b border-surface-200 dark:border-slate-700 text-ink dark:text-white font-semibold">
                      <tr>
                        <th className="py-3 px-4">Nhóm Sản Phẩm / Linh Kiện</th>
                        <th className="py-3 px-4 w-36">Thời Hạn Chuẩn</th>
                        <th className="py-3 px-4">Đặc Quyền Kèm Theo</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-surface-100 dark:divide-slate-750">
                      {sec.table.map((row, rIdx) => (
                        <tr key={rIdx} className="hover:bg-surface-50/60 dark:hover:bg-slate-750/60 transition-colors">
                          <td className="py-3 px-4 font-medium text-ink dark:text-slate-200">{row.category}</td>
                          <td className="py-3 px-4 font-bold text-brand dark:text-brand-400">{row.period}</td>
                          <td className="py-3 px-4 text-ink-muted dark:text-slate-300">{row.note}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}

              {/* Steps rendering if exists */}
              {sec.steps && (
                <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 my-4">
                  {sec.steps.map((st, sIdx) => (
                    <div key={sIdx} className="p-4 rounded-xl border border-surface-200 dark:border-slate-700 bg-surface-50/50 dark:bg-slate-850/50 space-y-2">
                      <span className="badge badge-brand text-[10px] font-bold uppercase">{st.step}</span>
                      <h4 className="font-bold text-sm text-ink dark:text-white">{st.title}</h4>
                      <p className="text-xs text-ink-muted dark:text-slate-300 leading-relaxed">{st.desc}</p>
                    </div>
                  ))}
                </div>
              )}

              {/* Bullets rendering if exists */}
              {sec.bullets && (
                <ul className="space-y-2.5 mt-3">
                  {sec.bullets.map((b, bIdx) => (
                    <li key={bIdx} className="flex items-start gap-2.5 text-sm text-ink-muted dark:text-slate-300">
                      <CheckCircle2 className="h-4 w-4 text-emerald-500 shrink-0 mt-0.5" />
                      <span className="leading-relaxed">{b}</span>
                    </li>
                  ))}
                </ul>
              )}
            </motion.div>
          ))
        )}
      </div>

      {/* ── Quick Contact & Support Banner ── */}
      <div className="card p-6 md:p-8 bg-surface-900 text-white border-0 flex flex-col md:flex-row items-center justify-between gap-6">
        <div className="space-y-2 text-center md:text-left">
          <h3 className="text-lg md:text-xl font-black text-white">Bạn cần hỗ trợ chi tiết về trường hợp của mình?</h3>
          <p className="text-xs md:text-sm text-surface-300 max-w-xl">
            Đội ngũ tư vấn viên và chuyên viên kỹ thuật của LAPTOPAI luôn sẵn sàng lắng nghe và giải quyết quyền lợi của bạn nhanh chóng.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 shrink-0">
          <Link to="/support" className="btn btn-primary btn-sm flex items-center gap-1.5">
            <Mail className="h-4 w-4" /> Gửi yêu cầu hỗ trợ
          </Link>
          <a href="tel:19001234" className="btn btn-outline btn-sm text-white border-white/20 hover:bg-white/10 flex items-center gap-1.5">
            <Phone className="h-4 w-4" /> Gọi 1900 1234
          </a>
        </div>
      </div>
    </div>
  )
}
