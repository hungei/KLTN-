import React, { useMemo, useState, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Link, useNavigate } from 'react-router-dom'
import {
  Laptop, Cpu, ShoppingCart, ExternalLink, HardDrive, Monitor,
  CheckCircle2, Loader2, Zap, Fan, Box, Layers, CheckCheck, Eye
} from 'lucide-react'
import { formatPrice } from '../../utils/formatPrice.js'
import { useCart } from '../../context/CartContext.jsx'
import { useToast } from '../../context/ToastContext.jsx'
import { getProducts } from '../../services/product.service.js'

/**
 * Chuẩn hóa chuỗi an toàn tuyệt đối, triệt tiêu mọi lone surrogate / ký tự UTF-16 lỗi
 * để ngăn chặn 100% lỗi URIError: URI malformed khi encodeURIComponent hoặc Axios serialize
 */
export function safeCleanString(str) {
  if (!str || typeof str !== 'string') return ''
  try {
    const s = typeof str.toWellFormed === 'function' ? str.toWellFormed() : str
    return s.replace(/[\uD800-\uDFFF]/g, '').trim()
  } catch {
    return String(str || '').replace(/[\uD800-\uDFFF]/g, '').trim()
  }
}

export function safeEncodeURIComponent(str) {
  if (!str) return ''
  try {
    const s = safeCleanString(str)
    return encodeURIComponent(s)
  } catch {
    try {
      const clean = String(str).replace(/[\uD800-\uDFFF]/g, '')
      return encodeURIComponent(clean)
    } catch {
      return ''
    }
  }
}

/**
 * Error boundary cục bộ bảo vệ trình hiển thị Markdown
 * Nếu có bất kỳ lỗi cú pháp hoặc URI malformed nào, ứng dụng TechShop vẫn hoạt động trơn tru
 */
export class MarkdownContentErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  componentDidCatch(error) {
    console.warn('MarkdownContentErrorBoundary handled render error safely:', error)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="whitespace-pre-wrap select-text text-sm leading-relaxed text-ink/90">
          {safeCleanString(this.props.fallbackText)}
        </div>
      )
    }
    return this.props.children
  }
}

const BLACKLIST_KEYWORDS = [
  'nhận xét', 'đánh giá', 'đề xuất', 'lưu ý', 'phân tích', 'phương án',
  'kết luận', 'khuyến nghị', 'tổng quan', 'bảng so sánh', 'cấu hình đề xuất',
  'tổng chi phí', 'tiêu chí', 'chuyên môn', 'bảo hành', 'trả góp', 'vận chuyển',
  'chính sách', 'hướng dẫn', 'tối ưu', 'nâng cấp', 'cân nhắc', 'kinh nghiệm',
  'lời khuyên', 'thông số kỹ thuật', 'thảo luận', 'chi tiết cấu hình',
  'cảnh báo', 'cảnh báo minh bạch', 'minh bạch', 'thông báo', 'quan trọng',
  'chú ý', 'giải pháp', 'điều', 'kết quả', 'mục tiêu'
]

export function inferProductType(name = '', rawCat = '') {
  const lowN = (name || '').toLowerCase()
  const lowC = (rawCat || '').toLowerCase()

  // 1. Nhận diện ưu tiên theo tên cụ thể của thiết bị ngoại vi & linh kiện
  if (lowN.includes('chuột') || lowN.includes('mouse')) return 'Chuột'
  if (lowN.includes('bàn phím') || lowN.includes('keyboard')) return 'Bàn phím'
  if (lowN.includes('tai nghe') || lowN.includes('headphone') || lowN.includes('loa') || lowN.includes('soundbar')) return 'Âm thanh'
  if (lowN.includes('phần mềm') || lowN.includes('windows') || lowN.includes('office') || lowN.includes('antivirus')) return 'Phần mềm'
  if ((lowN.includes('màn hình') && !lowN.includes('card màn hình')) || lowN.includes('monitor')) return 'Màn hình'

  // 2. Linh kiện PC cốt lõi:
  // Lưu ý: Kiểm tra Nguồn (PSU) và Vỏ máy (Case) TRƯỚC Tản nhiệt để tránh "PSU Cooler Master..." hoặc "Case Cooler Master..." bị gắn nhầm thành "Tản nhiệt"!
  if (lowC.includes('psu') || lowC.includes('nguồn') || lowN.includes('nguồn') || lowN.includes('psu ') || lowN.startsWith('psu') || lowN.includes('power supply')) return 'Nguồn'
  if (lowC.includes('case') || lowN.includes('vỏ case') || lowN.includes('thùng máy') || lowN.startsWith('case ')) return 'Case'
  if (lowC.includes('cooler') || lowC.includes('tản') || lowN.includes('tản nhiệt') || lowN.includes('cooler') || lowN.includes('aio')) return 'Tản nhiệt'
  if (lowC.includes('gpu') || lowC.includes('vga') || lowN.includes('card màn hình') || lowN.includes('vga') || lowN.includes('geforce') || lowN.includes('radeon') || lowN.includes('rtx') || lowN.includes('gtx')) return 'VGA / GPU'
  if (lowC.includes('mainboard') || lowN.includes('mainboard') || lowN.includes('bo mạch')) return 'Mainboard'
  if (lowC.includes('ram') || lowN.includes(' ram') || lowN.startsWith('ram') || lowN.includes('bộ nhớ/ ram') || lowN.includes('bộ nhớ')) return 'RAM'
  if (lowC.includes('storage') || lowC.includes('ssd') || lowN.includes('ssd') || lowN.includes('ổ cứng') || lowN.includes('nvme')) return 'Ổ cứng'
  if (lowN.includes('case')) return 'Case'
  if (lowC.includes('cpu') || lowN.includes('cpu ') || lowN.includes('core i') || lowN.includes('ryzen')) return 'CPU'

  // 3. Máy tính để bàn & Laptop
  if (lowN.includes('máy tính để bàn') || lowN.includes('pc đồng bộ') || lowN.includes('pc lắp sẵn')) return 'Desktop PC'
  if (lowN.includes('laptop') || lowN.includes('macbook') || lowN.includes('thinkpad') || lowN.includes('zenbook') || lowC.includes('laptop')) return 'Laptop'

  if (rawCat && rawCat !== 'Product' && rawCat !== 'Linh kiện' && rawCat !== 'linhkien') return rawCat
  return 'Linh kiện'
}

/**
 * Trích xuất toàn bộ danh sách sản phẩm được AI đề xuất trong văn bản trả lời:
 * - Hỗ trợ định dạng Laptop (Lựa chọn #1, #2, #3 kèm SKU và Giá)
 * - Hỗ trợ định dạng Bảng ráp PC 8 món chuẩn (CPU, Mainboard, RAM, GPU, Storage, PSU, Case, Cooler)
 * - Hỗ trợ định dạng Danh mục liệt kê có số thứ tự (1. **Tên** - Giá...)
 * - Hỗ trợ định dạng Bảng danh mục sản phẩm (| STT | Tên | ... | Giá |)
 * - Hỗ trợ định dạng Bảng so sánh linh kiện đối đầu
 * - Hỗ trợ định dạng Phương án tư vấn (Phương án 1: Tên sản phẩm ... Giá bán: ...)
 */
export function extractProductsFromMarkdown(text) {
  if (!text || typeof text !== 'string') return []

  try {
    const safeText = safeCleanString(text)
    const products = []
    const seenNames = new Set()

    const addProd = (name, rawName, sku, price, catType) => {
      // Strip cú pháp Markdown hyperlink [Tên sản phẩm](/products/...) để không bao giờ hiển thị thô ngoặc vuông/URL trong bảng
      let unwrappedName = String(name || '')
      let unwrappedRaw = String(rawName || '')
      const mdLinkRe = /\[([^\]]+)\]\(([^)]+)\)/g
      if (mdLinkRe.test(unwrappedName)) {
        unwrappedName = unwrappedName.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '$1')
      }
      if (/\[([^\]]+)\]\(([^)]+)\)/.test(unwrappedRaw)) {
        unwrappedRaw = unwrappedRaw.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '$1')
      }
      let cleanN = safeCleanString(unwrappedName.replace(/\*\*/g, '').replace(/`/g, ''))
      cleanN = cleanN.replace(/^(?:phương án|lựa chọn|mẫu|option)\s*#?\d*[:.–\s]*/i, '').trim()
      cleanN = cleanN.replace(/^[\d.\s–—#-]+/, '').trim()
      if (!cleanN || cleanN.length < 3) return
      // Loại bỏ nếu tên kết thúc bằng dấu hai chấm hoặc dấu câu (tiêu đề đoạn/mục)
      if (/[:?.!]$/.test(cleanN)) return
      const lowN = cleanN.toLowerCase()
      if (seenNames.has(lowN)) return

      // Loại bỏ tuyệt đối các mục không phải sản phẩm vật lý
      if (
        lowN === 'n/a' || lowN === 'none' || lowN === 'liên hệ' ||
        lowN.includes('đồ họa tích hợp') || lowN.includes('tổng cộng') ||
        lowN.includes('đạt chuẩn ngân sách') || lowN.includes('thành tiền') ||
        lowN.includes('chi phí') || lowN.startsWith('lưu ý') ||
        lowN.startsWith('cảnh báo') || lowN.startsWith('chú ý') ||
        lowN.includes('minh bạch')
      ) return

      if (BLACKLIST_KEYWORDS.some(kw => lowN === kw || lowN.startsWith(kw + ' ') || lowN.endsWith(' ' + kw))) return

      seenNames.add(lowN)
      const isLap = catType.toLowerCase().includes('laptop') || lowN.includes('laptop')
      
      // Bóc tách số lượng từ rawName (Ví dụ: "2 x Bộ nhớ/ Ram Desktop Apacer..." -> quantity = 2)
      let quantity = 1
      const safeRaw = safeCleanString(unwrappedRaw) || cleanN
      const mQty = safeRaw.match(/^(?:(\d+)\s*[xX*]|\((\d+)\s*[xX*]\))/)
      if (mQty) {
        quantity = parseInt(mQty[1] || mQty[2], 10) || 1
      }

      products.push({
        id: sku || `prod_${Date.now()}_${products.length}`,
        name: cleanN,
        rawName: safeRaw,
        quantity: quantity,
        sku: sku || 'Chính hãng',
        price: price || 0,
        category: isLap ? 'laptop' : 'linhkien',
        type: catType || (isLap ? 'Laptop' : 'Linh kiện')
      })
    }

    // 1. Quét định dạng Laptop hoặc Linh kiện đơn lẻ (Khối Markdown: ### ...)
    const sections = safeText.split(/\n(?=###)/)
    for (const s of sections) {
      const firstLineMatch = s.match(/^###\s*([^\n]+)/)
      if (!firstLineMatch) continue
      const heading = firstLineMatch[1].trim()
      const lowHeading = heading.toLowerCase()

      // Bỏ qua mọi tiêu đề mục nhận xét, đánh giá, đề xuất
      if (BLACKLIST_KEYWORDS.some(kw => lowHeading.includes(kw))) continue

      // 1.1 Khối tra cứu linh kiện đơn lẻ:
      // ### 📋 THÔNG TIN CHI TIẾT LINH KIỆN: Card màn hình ASUS Dual...
      // hoặc ### 🏆 SẢN PHẨM RẺ NHẤT: ...
      const mInquiry = heading.match(/(?:THÔNG TIN CHI TIẾT LINH KIỆN|CHI TIẾT LINH KIỆN|CHI TIẾT SẢN PHẨM|TRA CỨU SẢN PHẨM|SẢN PHẨM GỢI Ý|LỰA CHỌN KHUYÊN DÙNG|SẢN PHẨM RẺ NHẤT|SẢN PHẨM ĐẮT NHẤT|SẢN PHẨM MẮC NHẤT|TOP SẢN PHẨM)(?:[^\n:]*?)?[:\s-]+([^\n]+)/i)
      if (mInquiry) {
        const rawTitle = mInquiry[1].replace(/^[📋⚙️🔍💻💡🏆\s#\d:–-]+/, '').trim()
        if (rawTitle && !BLACKLIST_KEYWORDS.some(kw => rawTitle.toLowerCase().includes(kw))) {
          const mSku = s.match(/(?:Mã\s*(?:sản phẩm|SKU)|SKU)[^\n`]*`([^`]+)`/i)
          const mPrice = s.match(/(?:Giá(?:\s*niêm yết(?:\s*tham chiếu)?)?|Đơn giá)[^\d\n]*([\d]{1,3}(?:[.,]\d{3})+)/i)
          const mCat = s.match(/(?:Loại linh kiện|Phân loại)[^\n`]*`([^`]+)`/i)
          const sku = mSku ? mSku[1].trim() : ''
          const pNum = mPrice ? parseInt(mPrice[1].replace(/[.,]/g, ''), 10) : 0
          const cat = inferProductType(rawTitle, mCat ? mCat[1].trim() : '')
          addProd(rawTitle, rawTitle, sku, pNum, cat)
          continue
        }
      }

      const mSku = s.match(/(?:Mã\s*SKU|SKU)[^\n`]*`([^`]+)`/i)
      const mPrice = s.match(/Giá.*?([\d]{1,3}(?:[.,]\d{3})+)/i)
      const hasSku = Boolean(mSku && mSku[1].trim().length >= 3)
      const hasPrice = Boolean(mPrice)
      const isLaptopHeading = lowHeading.includes('laptop') || lowHeading.includes('macbook') || /^(?:💻\s*)?(?:lựa chọn\s*#?\d*[:\s-]*)?laptop/i.test(heading)

      if (isLaptopHeading && (hasSku || hasPrice)) {
        const cleanTitle = heading.replace(/^[💻\s#\d:–-]+/, '').replace(/^Lựa chọn\s*#?\d*[:.–\s]*/i, '').trim()
        if (cleanTitle && !BLACKLIST_KEYWORDS.some(kw => cleanTitle.toLowerCase().includes(kw))) {
          const sku = mSku ? mSku[1].trim() : ''
          const pNum = mPrice ? parseInt(mPrice[1].replace(/[.,]/g, ''), 10) : 0
          addProd(cleanTitle, cleanTitle, sku, pNum, 'Laptop')
        }
      } else if (hasSku && hasPrice) {
        const cleanTitle = heading.replace(/^[📋⚙️🔍💻💡🏆\s#\d:–-]+/, '').replace(/^Lựa chọn\s*#?\d*[:.–\s]*/i, '').trim()
        if (cleanTitle && !BLACKLIST_KEYWORDS.some(kw => cleanTitle.toLowerCase().includes(kw))) {
          const sku = mSku ? mSku[1].trim() : ''
          const pNum = mPrice ? parseInt(mPrice[1].replace(/[.,]/g, ''), 10) : 0
          const mCat = s.match(/(?:Loại linh kiện|Phân loại)[^\n`]*`([^`]+)`/i)
          const cat = inferProductType(cleanTitle, mCat ? mCat[1].trim() : '')
          addProd(cleanTitle, cleanTitle, sku, pNum, cat)
        }
      }
    }

    // 2. Quét bảng sản phẩm chuẩn dạng | STT | Loại | Tên sản phẩm | Đơn giá | (áp dụng cho cả Build PC 8 món, Laptop, Desktop PC, Màn hình, Phụ kiện...)
    const structuredTableRowRegex = /\|\s*\d+\s*\|\s*(?:\*{1,2})?([^|\n]+?)(?:\*{1,2})?\s*\|\s*([^|\n]+?)\s*\|\s*([\d.,]+)\s*(?:VND|VNĐ|đ|₫)/gi
    let tblMatch
    const VALID_TABLE_CATS = new Set([
      'cpu', 'mainboard', 'main', 'ram', 'gpu', 'vga', 'vga / gpu', 'storage', 'ssd', 'hdd', 'ổ cứng',
      'psu', 'nguồn', 'case', 'cooler', 'tản', 'tản nhiệt',
      'laptop', 'desktop', 'desktop pc', 'pc', 'màn hình', 'monitor',
      'chuột', 'mouse', 'bàn phím', 'keyboard', 'tai nghe', 'âm thanh',
      'phần mềm', 'linh kiện', 'phụ kiện'
    ])
    while ((tblMatch = structuredTableRowRegex.exec(safeText)) !== null) {
      const cat = tblMatch[1].replace(/^[^\p{L}\p{N}]+/u, '').trim()
      if (!VALID_TABLE_CATS.has(cat.toLowerCase())) continue
      const rawName = tblMatch[2].replace(/\*\*/g, '').trim()
      const cleanName = rawName.replace(/^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))/, '').trim()
      const priceNum = parseInt(tblMatch[3].replace(/[.,]/g, ''), 10) || 0
      addProd(cleanName, rawName, '', priceNum, cat)
    }

    // Nếu đã trích xuất được bảng sản phẩm chuẩn | STT | Loại | Tên sản phẩm | Đơn giá | -> dừng ngay
    // để tránh các regex bảng 3-4 cột cũ đọc nhầm cột Loại thành Tên sản phẩm hoặc quét trùng lặp!
    if (products.length > 0) {
      return products
    }

    // 3. Quét bảng so sánh trực diện (Comparison Table)
    const compareHeaderRegex = /\|\s*Tiêu chí so sánh\s*\|\s*\*\*([^*]+)\*\*\s*\|\s*\*\*([^*]+)\*\*\s*\|/i
    const compHeaderMatch = safeText.match(compareHeaderRegex)
    if (compHeaderMatch) {
      const name1 = compHeaderMatch[1].trim()
      const name2 = compHeaderMatch[2].trim()

      const priceRowRegex = /\|\s*Giá bán tham chiếu\s*\|\s*\*\*([\d.,]+)\s*(?:VND|VNĐ|đ|₫)\*\*\s*\|\s*\*\*([\d.,]+)\s*(?:VND|VNĐ|đ|₫)\*\*\s*\|/i
      const priceMatch = safeText.match(priceRowRegex)

      const p1 = priceMatch ? parseInt(priceMatch[1].replace(/[.,]/g, ''), 10) : 0
      const p2 = priceMatch ? parseInt(priceMatch[2].replace(/[.,]/g, ''), 10) : 0

      addProd(name1, name1, '', p1, 'Linh kiện')
      addProd(name2, name2, '', p2, 'Linh kiện')
    }

    // 4. Quét danh mục liệt kê theo số thứ tự (chặn quét xuyên đoạn, tối đa 4 dòng giữa tên và giá)
    const catListRegex = /(?:^|\n)\s*\d+\.\s*\*\*([^*\n]+)\*\*(?:[^\n]*\n){0,4}?[^\n]*?Giá[^\d\n]*([\d]{1,3}(?:[.,]\d{3})+)\s*(?:VND|VNĐ|đ|₫)/gi
    let catListMatch
    while ((catListMatch = catListRegex.exec(safeText)) !== null) {
      const name = catListMatch[1].trim()
      const priceNum = parseInt(catListMatch[2].replace(/[.,]/g, ''), 10) || 0
      addProd(name, name, '', priceNum, 'Linh kiện')
    }

    // 5. Quét bảng danh mục sản phẩm (Hỗ trợ cả bảng 3 cột | 1 | Tên | Giá | và bảng 4 cột | 1 | Tên | Thông số/SKU | Giá |)
    const catTableRegex = /\|\s*(?:\*\*)?(?:(?:\d+|Phương án\s*#?\d+|Lựa chọn\s*#?\d+))(?:\*\*)?\s*\|\s*(?:\*\*)?([^*|]+?)(?:\*\*)?\s*\|\s*(?:\*\*)?([\d.,]{5,12})\s*(?:VND|VNĐ|đ|₫|Vnd)?(?:\*\*)?\s*\|/gi
    let catTableMatch
    while ((catTableMatch = catTableRegex.exec(safeText)) !== null) {
      const name = catTableMatch[1].trim()
      const priceNum = parseInt(catTableMatch[2].replace(/[.,]/g, ''), 10) || 0
      addProd(name, name, '', priceNum, 'Linh kiện')
    }

    const catTable4ColRegex = /\|\s*(?:\*\*)?\d+(?:\*\*)?\s*\|\s*(?:\*\*)?([^|\n]+?)(?:\*\*)?\s*\|\s*([^|\n]*?)\s*\|\s*(?:\*\*)?([\d.,]{5,12})\s*(?:VND|VNĐ|đ|₫|Vnd)(?:\*\*)?\s*\|/gi
    let cat4Match
    while ((cat4Match = catTable4ColRegex.exec(safeText)) !== null) {
      const name = cat4Match[1].replace(/\*\*/g, '').trim()
      const col3 = cat4Match[2].replace(/[`*]/g, '').trim()
      const skuGuess = /^[A-Z0-9\-_]{5,}$/i.test(col3) ? col3 : ''
      const priceNum = parseInt(cat4Match[3].replace(/[.,]/g, ''), 10) || 0
      addProd(name, name, skuGuess, priceNum, 'Linh kiện')
    }

    const catTableCombinedRegex = /\|\s*\**\s*(?:Phương án|Lựa chọn|Mẫu)\s*#?\d+\s*:\s*([^*|]+?)\**\s*\|\s*(?:\*\*)?([\d.,]{5,12})\s*(?:VND|VNĐ|đ|₫|Vnd)?/gi
    let combMatch
    while ((combMatch = catTableCombinedRegex.exec(safeText)) !== null) {
      const name = combMatch[1].trim()
      const priceNum = parseInt(combMatch[2].replace(/[.,]/g, ''), 10) || 0
      addProd(name, name, '', priceNum, 'Linh kiện')
    }

    // 6. Quét bảng linh kiện cơ bản theo từng loại
    const basicTableRowRegex = /\|\s*(?:⚙️\s*)?(CPU|GPU|Card|Mainboard|RAM|SSD|Ổ cứng|PSU|Nguồn|Case|Cooler|Tản|Màn hình|Monitor|Chuột|Mouse|Phím|Keyboard)\s*\|\s*([^|]+)\|\s*(?:[^|]*?)(?:[\d.,]{6,10})\s*(?:VND|VNĐ|đ|₫)/gi
    let bMatch
    while ((bMatch = basicTableRowRegex.exec(safeText)) !== null) {
      const catName = bMatch[1].trim()
      const compName = bMatch[2].replace(/\*\*/g, '').trim()
      addProd(compName, compName, '', 0, catName)
    }

    // 7. Quét định dạng Phương án tư vấn (Phương án 1: Tên sản phẩm ... Giá bán: ...)
    const optionRegex = /(?:^|\n)\s*(?:Phương án|Lựa chọn|Mẫu)\s*#?\d+\s*:\s*\**([^*\n]+?)\**\s*\n(?:[^\n]*\n){0,4}?[^\n]*?Giá[^\d\n]*([\d]{1,3}(?:[.,]\d{3})+)\s*(?:VND|VNĐ|đ|₫)/gi
    let optMatch
    while ((optMatch = optionRegex.exec(safeText)) !== null) {
      const name = optMatch[1].trim()
      const priceNum = parseInt(optMatch[2].replace(/[.,]/g, ''), 10) || 0
      addProd(name, name, '', priceNum, 'Linh kiện')
    }

    // 8. Quét bullet points dạng: - **#{id} {name}** — Giá: `{price} ₫` (từ inventory summary)
    const bulletProdRegex = /-\s*\*\*(?:#([^\s*]+)\s+)?([^*]+)\*\*\s*[—–-]\s*Giá:\s*[`*]?([\d.,]+)\s*[₫đVND]*[`*]?/gi
    let bProdMatch
    while ((bProdMatch = bulletProdRegex.exec(safeText)) !== null) {
      const sku = bProdMatch[1] || ''
      const name = bProdMatch[2].trim()
      const priceNum = parseInt(bProdMatch[3].replace(/[.,]/g, ''), 10) || 0
      addProd(name, name, sku, priceNum, 'Linh kiện')
    }

    // 10. Quét định dạng bullet tự nhiên từ Conversational RAG Agent:
    // VD: "- **Tên sản phẩm:** **VGA ...**" + "- **Giá niêm yết:** **8,290,000 VNĐ**"
    const kvNameMatch = safeText.match(/-\s*\*\*Tên\s*sản\s*phẩm:?\*\*\s*\*{0,2}([^*\n]+?)\*{0,2}(?:\n|$)/i)
    if (kvNameMatch) {
      const pName = kvNameMatch[1].trim()
      const kvPriceMatch = safeText.match(/Giá(?:\s*niêm\s*yết|\s*bán)?[^\d\n]*([\d]{1,3}(?:[.,]\d{3})+)\s*(?:VND|VNĐ|đ|₫)/i)
      const kvSkuMatch = safeText.match(/SKU:?\s*\*{0,2}`?([A-Za-z0-9\-_]{4,})`?\*{0,2}/i)
      const pPrice = kvPriceMatch ? (parseInt(kvPriceMatch[1].replace(/[.,]/g, ''), 10) || 0) : 0
      const pSku = kvSkuMatch ? kvSkuMatch[1].trim() : ''
      addProd(pName, pName, pSku, pPrice, 'Linh kiện')
    }

    // 11. Quét danh sách số thứ tự 1 dòng dạng: "1. **Tên sản phẩm** ... — **8,290,000 VNĐ**"
    const numberedOneLineRegex = /(?:^|\n)\s*\d+\.\s*\*\*([^*\n]+?)\*\*[^\n]*?(?:—|-|\|)\s*\*{0,2}([\d]{1,3}(?:[.,]\d{3})+)\s*(?:VND|VNĐ|đ|₫)\*{0,2}/gi
    let num1Match
    while ((num1Match = numberedOneLineRegex.exec(safeText)) !== null) {
      const pName = num1Match[1].trim()
      const pPrice = parseInt(num1Match[2].replace(/[.,]/g, ''), 10) || 0
      addProd(pName, pName, '', pPrice, 'Linh kiện')
    }

    // 9. Quét liên kết trực tiếp sản phẩm [Xem chi tiết & Đặt mua Tên sản phẩm](/products/id)
    const directLinkRegex = /\[(?:👉\s*|🛒\s*)?(?:Xem chi tiết|Đặt mua|Mua ngay)[^\]]*\s+([^*\]]+)\]\(\/products\/([^)]+)\)/gi
    let dirMatch
    while ((dirMatch = directLinkRegex.exec(safeText)) !== null) {
      const name = dirMatch[1].trim()
      const linkId = dirMatch[2].trim()
      addProd(name, name, linkId, 0, 'Linh kiện')
    }

    return products.slice(0, 12)
  } catch (err) {
    console.warn('extractProductsFromMarkdown safe catch:', err)
    return []
  }
}

function getIconForType(type, name) {
  const t = (type || '').toLowerCase()
  const n = (name || '').toLowerCase()
  if (t.includes('cooler') || t.includes('tản') || n.includes('tản nhiệt') || n.includes('cooler') || n.includes('aio')) return Fan
  if (t.includes('laptop') || n.includes('laptop')) return Laptop
  if (t.includes('gpu') || t.includes('vga') || t.includes('card') || n.includes('rtx') || n.includes('gtx') || n.includes('radeon')) return Monitor
  if (t.includes('cpu') || n.includes('core i') || n.includes('ryzen')) return Cpu
  if (t.includes('ram') || t.includes('memory') || n.includes('ddr4') || n.includes('ddr5')) return HardDrive
  if (t.includes('storage') || t.includes('ssd') || t.includes('nvme') || n.includes('ssd')) return HardDrive
  if (t.includes('psu') || t.includes('nguồn') || t.includes('power')) return Zap
  return Box
}

/**
 * Tìm sản phẩm khớp nhất từ danh sách kết quả API dựa trên SKU, mã model và loại sản phẩm
 */
function findBestStoreMatch(items, product) {
  if (!Array.isArray(items) || items.length === 0) return null

  // 1. Khớp chính xác SKU
  if (product.sku && product.sku !== 'Chính hãng') {
    const skuMatch = items.find(it => String(it.sku).trim() === String(product.sku).trim())
    if (skuMatch) return skuMatch
  }

  const pName = (product.name || '').toLowerCase()
  const pType = (product.type || product.category || '').toLowerCase()

  // 2. Chấm điểm theo độ khớp model và token kèm phạt phân loại sai
  const cleanQ = pName.replace(/[\/().,-]/g, ' ')
  const tokens = cleanQ.split(/\s+/).filter(t => t.length >= 2)
  const modelTokens = tokens.filter(t => /\d/.test(t))

  let best = null
  let maxScore = -999999

  for (const it of items) {
    const itName = (it.name || '').toLowerCase()
    const itCat = (it.category_slug || it.category || '').toLowerCase()

    // Phạt cực nặng nếu sản phẩm thuộc loại linh kiện khác hẳn (ví dụ đang tìm Mainboard mà kết quả là RAM)
    if (anyMatches(pType, ['mainboard', 'motherboard', 'main']) && (itName.includes('ram') || itCat.includes('ram') || itCat.includes('laptop'))) {
      continue
    }
    if (anyMatches(pType, ['ram']) && (itName.includes('mainboard') || itName.includes('vga') || itCat.includes('laptop'))) {
      continue
    }
    if (anyMatches(pType, ['cpu']) && (itName.includes('tản') || itName.includes('cooler') || itName.includes('fan'))) {
      continue
    }
    if (anyMatches(pType, ['gpu', 'vga']) && (!itName.includes('vga') && !itName.includes('geforce') && !itName.includes('radeon') && !itName.includes('rtx') && !itName.includes('gtx'))) {
      continue
    }

    const targetFull = (product.name || '').trim().toLowerCase()
    const targetSku = (product.sku || '').trim().toLowerCase()
    const itSku = (it.sku || '').trim().toLowerCase()
    let score = 0

    // 1. Khớp SKU chính xác tuyệt đối
    if (targetSku && targetSku !== 'chính hãng' && itSku && itSku === targetSku) {
      score += 100000
    }

    // 2. Khớp tên chính xác tuyệt đối
    if (targetFull && itName === targetFull) {
      score += 50000
    }

    // 3. Khớp model tokens theo NGUYÊN TỪ (\b5600\b không bị nhầm với 5600g / 5600x / 5600gt)
    if (modelTokens.length > 0) {
      for (const m of modelTokens) {
        const escaped = m.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
        const exactWordRe = new RegExp(`(^|[^a-z0-9])${escaped}([^a-z0-9]|$)`, 'i')
        if (exactWordRe.test(itName)) {
          score += 5000
        } else if (itName.includes(m)) {
          // Chỉ khớp substring (VD: tìm '5600' nhưng gặp '5600g') -> cộng rất ít để luôn thua exact match
          score += 500
        } else {
          score -= 2000
        }
      }
    }

    // 4. Phạt biến thể hậu tố khác (VD: tìm RTX 4060 nhưng ứng viên là RTX 4060 Ti / Super, hoặc tìm 5600 nhưng ứng viên là 5600G/X)
    const variantSuffixes = ['ti', 'super', 'xt', 'xtx', 'pro', 'ultra', 'max', 'kf', 'ks']
    for (const suf of variantSuffixes) {
      const sufRe = new RegExp(`(^|[^a-z0-9])${suf}([^a-z0-9]|$)`, 'i')
      const inTarget = sufRe.test(targetFull)
      const inCand = sufRe.test(itName)
      if (inTarget !== inCand) {
        score -= 3500
      }
    }

    // 5. Khớp các từ bình thường (ưu tiên khớp nguyên từ)
    for (const t of tokens) {
      const escaped = t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
      const wordRe = new RegExp(`(^|[^a-z0-9])${escaped}([^a-z0-9]|$)`, 'i')
      if (wordRe.test(itName)) {
        score += 200
      } else if (itName.includes(t)) {
        score += 50
      }
    }

    // 6. Khớp giá niêm yết (tie-breaker cực chính xác giữa các biến thể gần giống tên)
    const targetPrice = Number(product.price || 0)
    const candPrice = Number(it.price || 0)
    if (targetPrice > 0 && candPrice > 0) {
      const diffRatio = Math.abs(candPrice - targetPrice) / targetPrice
      if (diffRatio < 0.005) {
        score += 8000
      } else if (diffRatio < 0.05) {
        score += 2000
      } else {
        score -= Math.min(3000, Math.round(diffRatio * 2000))
      }
    }

    // 7. Ưu tiên độ dài tên gần nhất với tên AI tư vấn (tránh chọn bản có thêm hậu tố dài)
    if (targetFull) {
      score -= Math.abs(itName.length - targetFull.length) * 5
    }

    if (score > maxScore) {
      maxScore = score
      best = it
    }
  }

  return best || items[0]
}

function anyMatches(str, keywords) {
  if (!str) return false
  const s = str.toLowerCase()
  return keywords.some(k => s.includes(k))
}

/**
 * Bộ nhớ đệm danh mục sản phẩm (TTL 2 phút) + cache khớp từng sản phẩm
 * Giúp đồng bộ 8 linh kiện sang phòng Lab 3D và hiển thị ProductMiniCard tức thì (< 50ms)
 * thay vì bắn 24–48 request HTTP lặp lại mỗi lần bấm "Mở xem 3D".
 */
const _CATALOG_CACHE_TTL_MS = 2 * 60 * 1000
let _cachedCatalog = null
let _cachedCatalogAt = 0
let _inflightCatalogPromise = null
const _productMatchCache = new Map()

async function getCachedCatalog() {
  const now = Date.now()
  if (_cachedCatalog && (now - _cachedCatalogAt) < _CATALOG_CACHE_TTL_MS) {
    return _cachedCatalog
  }
  if (_inflightCatalogPromise) {
    return _inflightCatalogPromise
  }
  _inflightCatalogPromise = getProducts({ limit: 1500 })
    .then((res) => {
      const items = Array.isArray(res) ? res : (Array.isArray(res?.items) ? res.items : [])
      if (items.length > 0) {
        _cachedCatalog = items
        _cachedCatalogAt = Date.now()
      }
      return items
    })
    .catch(() => _cachedCatalog || [])
    .finally(() => {
      _inflightCatalogPromise = null
    })
  return _inflightCatalogPromise
}

/**
 * Tìm sản phẩm thông minh siêu tốc: ưu tiên khớp trên danh mục đã cache trong RAM (< 2ms),
 * chỉ fallback gọi API tìm kiếm nếu không khớp trên cache.
 */
export async function searchProductSmart(product) {
  const rawQuery = product.sku && product.sku !== 'Chính hãng' ? product.sku : product.name?.replace(/\(.*?\)/g, '').trim()
  let query = safeCleanString(rawQuery)
  if (!query) return null

  const cacheKey = `${(product.type || '').toLowerCase()}::${query.toLowerCase()}::${Number(product.price || 0)}`
  if (_productMatchCache.has(cacheKey)) {
    return _productMatchCache.get(cacheKey)
  }

  // Làm sạch tiền tố tiếng Việt dài và ký tự gây phân tách sai
  const cleanQ = query
    .replace(/^(?:Bộ nhớ\/ Ram Desktop|Bộ nhớ\/ Ram|Bộ nhớ trong\/ RAM|Ổ cứng gắn trong\/ SSD|Ổ cứng SSD|Thùng máy\/ Case|Thùng máy|Vỏ máy tính|Nguồn máy tính|Bộ vi xử lý\/ CPU|Tản nhiệt nước AIO|Tản nhiệt khí|VGA|Card đồ họa)\s+/i, '')
    .replace(/[\/(),]/g, ' ')
    .trim()

  const modelTokens = cleanQ.split(/\s+/).filter(t => /\d/.test(t) && t.length >= 3)

  // 0. Tầng siêu tốc: Khớp trực tiếp trên toàn bộ danh mục đã cache (1 request duy nhất cho cả phiên)
  try {
    const catalog = await getCachedCatalog()
    if (Array.isArray(catalog) && catalog.length > 0) {
      const lowClean = cleanQ.toLowerCase()
      const lowSku = (product.sku || '').toLowerCase()
      // Lọc ứng viên sơ bộ theo SKU hoặc model token để findBestStoreMatch chạy trong < 1ms
      const candidates = catalog.filter((it) => {
        const n = (it.name || '').toLowerCase()
        const s = (it.sku || '').toLowerCase()
        if (lowSku && lowSku !== 'chính hãng' && s && s === lowSku) return true
        if (lowClean && n.includes(lowClean)) return true
        if (modelTokens.length > 0 && modelTokens.some(mt => n.includes(mt.toLowerCase()))) return true
        return false
      })
      if (candidates.length > 0) {
        const match = findBestStoreMatch(candidates, product)
        if (match) {
          _productMatchCache.set(cacheKey, match)
          return match
        }
      }
    }
  } catch {}

  // 1. Fallback gọi API theo modelTokens nếu cache chưa khớp
  if (modelTokens.length > 0) {
    try {
      const modelQuery = modelTokens.slice(0, 2).join(' ')
      const items = await getProducts({ q: modelQuery })
      if (Array.isArray(items) && items.length > 0) {
        const match = findBestStoreMatch(items, product)
        if (match) {
          _productMatchCache.set(cacheKey, match)
          return match
        }
      }
    } catch {}
  }

  // 2. Fallback tìm với cleanQ
  try {
    const items = await getProducts({ q: cleanQ || query })
    if (Array.isArray(items) && items.length > 0) {
      const match = findBestStoreMatch(items, product)
      if (match) {
        _productMatchCache.set(cacheKey, match)
        return match
      }
    }
  } catch {}

  _productMatchCache.set(cacheKey, null)
  return null
}

/**
 * Thẻ hiển thị sản phẩm được tư vấn trực tiếp (Product Recommendation Card)
 */
function closeChatPopup() {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('close-chat-widget'))
  }
}

export function ProductTableRow({ product, index, mobile = false }) {
  const { add } = useCart()
  const { addToast } = useToast()
  const [adding, setAdding] = useState(false)
  const [realProduct, setRealProduct] = useState(null)

  useEffect(() => {
    let active = true
    searchProductSmart(product)
      .then((found) => {
        if (active && found) setRealProduct(found)
      })
      .catch(() => {})
    return () => { active = false }
  }, [product.sku, product.name, product.category])

  const handleAddToCart = async (e) => {
    e.preventDefault()
    e.stopPropagation()
    setAdding(true)
    try {
      let targetProduct = realProduct || (await searchProductSmart(product))
      const rawN = (product.rawName || product.name || '').toLowerCase()
      const mQty = rawN.match(/^(?:(\d+)\s*[xX*]|\((\d+)\s*[xX*]\))/)
      const qty = product.quantity || (mQty ? (parseInt(mQty[1] || mQty[2], 10) || 1) : 1)

      if (targetProduct && targetProduct.id) {
        add(targetProduct, qty)
        addToast(`Đã thêm ${qty > 1 ? qty + 'x ' : ''}"${targetProduct.name.slice(0, 32)}..." vào giỏ hàng`, 'success')
      } else {
        add({
          id: product.sku && product.sku !== 'Chính hãng' ? product.sku : product.id,
          name: product.name,
          sku: product.sku,
          price: product.price || 0,
          category: product.category || 'linhkien',
          imageUrls: []
        }, qty)
        addToast(`Đã thêm ${qty > 1 ? qty + 'x ' : ''}"${product.name.slice(0, 32)}..." vào giỏ hàng`, 'success')
      }
    } catch (err) {
      console.warn('handleAddToCart error:', err)
      addToast('Không thể thêm sản phẩm vào giỏ hàng lúc này', 'error')
    } finally {
      setAdding(false)
    }
  }

  const displayName = product.name
  const isOwned = /đã có sẵn|tận dụng/i.test(`${product.name || ''} ${product.rawName || ''}`)
  const itemQty = Number(product.quantity) > 1 ? Number(product.quantity) : 1
  const displayPrice = isOwned
    ? 0
    : (product.price > 0 ? product.price : (realProduct?.price ? realProduct.price * itemQty : 0))
  const unitPrice = itemQty > 1 && displayPrice > 0 ? Math.round(displayPrice / itemQty) : displayPrice
  const typeLabel = inferProductType(displayName, realProduct?.component_type || realProduct?.category || product.type)
  const detailPath = realProduct?.id
    ? `/products/${encodeURIComponent(String(realProduct.id))}`
    : `/products?q=${safeEncodeURIComponent(product.sku && product.sku !== 'Chính hãng' ? product.sku : (product.name || '').replace(/\(.*?\)/g, '').trim())}`

  if (mobile) {
    return (
      <div className="px-3 py-2.5 space-y-1.5 hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition-colors">
        <div className="flex items-start gap-1.5 text-xs">
          <span className="text-slate-400 font-semibold shrink-0">{index + 1}.</span>
          <span className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-[10px] font-semibold uppercase shrink-0">
            {typeLabel}
          </span>
          <Link
            to={detailPath}
            onClick={closeChatPopup}
            className="font-medium text-blue-600 dark:text-cyan-400 hover:underline leading-snug break-words"
            title="Nhấn để xem chi tiết sản phẩm"
          >
            {displayName}
          </Link>
          {itemQty > 1 && (
            <span className="px-1.5 py-0.5 rounded bg-indigo-100 dark:bg-indigo-900/50 text-indigo-700 dark:text-indigo-300 text-[10px] font-bold shrink-0">
              ×{itemQty}
            </span>
          )}
        </div>
        <div className="flex items-center justify-between gap-2 pl-4">
          <div className="flex flex-col">
            <span className="text-xs font-bold text-slate-900 dark:text-slate-100">
              {isOwned ? '0 ₫' : (displayPrice > 0 ? formatPrice(displayPrice) : 'Liên hệ')}
            </span>
            {itemQty > 1 && unitPrice > 0 && !isOwned && (
              <span className="text-[10px] text-slate-500 dark:text-slate-400">
                ({itemQty} × {formatPrice(unitPrice)})
              </span>
            )}
          </div>
          {isOwned ? (
            <span className="inline-flex items-center px-2 py-0.5 rounded-md bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 text-[10px] font-semibold border border-emerald-200 dark:border-emerald-800">
              Đã có sẵn
            </span>
          ) : (
            <button
              onClick={handleAddToCart}
              disabled={adding}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-brand hover:text-white text-slate-800 dark:text-slate-100 text-[11px] font-medium border border-slate-200 dark:border-slate-700 transition-colors cursor-pointer disabled:opacity-50"
              title="Thêm vào giỏ hàng"
            >
              {adding ? <Loader2 className="h-3 w-3 animate-spin" /> : <ShoppingCart className="h-3 w-3" />}
              <span>Thêm giỏ</span>
            </button>
          )}
        </div>
      </div>
    )
  }

  return (
    <tr className="hover:bg-slate-50/90 dark:hover:bg-slate-800/60 transition-colors">
      <td className="px-2.5 py-2 text-center text-slate-500 dark:text-slate-400 font-medium whitespace-nowrap">
        {index + 1}
      </td>
      <td className="px-2.5 py-2 whitespace-nowrap">
        <span className="font-semibold text-slate-800 dark:text-slate-100">{typeLabel}</span>
      </td>
      <td className="px-2.5 py-2">
        <div className="inline-flex items-center gap-1.5 flex-wrap">
          <Link
            to={detailPath}
            onClick={closeChatPopup}
            className="font-medium text-blue-600 dark:text-cyan-400 hover:underline decoration-blue-400/70 underline-offset-2 transition-colors"
            title="Nhấn để xem chi tiết sản phẩm"
          >
            {displayName}
          </Link>
          {itemQty > 1 && (
            <span className="px-1.5 py-0.5 rounded bg-indigo-100 dark:bg-indigo-900/50 text-indigo-700 dark:text-indigo-300 text-[10px] font-bold whitespace-nowrap">
              SL: {itemQty}
            </span>
          )}
        </div>
      </td>
      <td className="px-2.5 py-2 text-right font-semibold text-slate-900 dark:text-slate-100 whitespace-nowrap">
        <div>{isOwned ? '0 ₫' : (displayPrice > 0 ? formatPrice(displayPrice) : 'Liên hệ')}</div>
        {itemQty > 1 && unitPrice > 0 && !isOwned && (
          <div className="text-[10px] font-normal text-slate-500 dark:text-slate-400">
            {itemQty} × {formatPrice(unitPrice)}
          </div>
        )}
      </td>
      <td className="px-2.5 py-2 text-center whitespace-nowrap">
        {isOwned ? (
          <span className="inline-flex items-center px-2 py-0.5 rounded-md bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 text-[10px] font-semibold border border-emerald-200 dark:border-emerald-800">
            Đã có sẵn
          </span>
        ) : (
          <button
            onClick={handleAddToCart}
            disabled={adding}
            className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-brand hover:text-white text-slate-800 dark:text-slate-100 text-[11px] font-medium border border-slate-200 dark:border-slate-700 transition-colors cursor-pointer disabled:opacity-50"
            title="Thêm vào giỏ hàng"
          >
            {adding ? <Loader2 className="h-3 w-3 animate-spin" /> : <ShoppingCart className="h-3 w-3" />}
            <span>Thêm giỏ</span>
          </button>
        )}
      </td>
    </tr>
  )
}

export function ProductMiniCard({ product }) {
  const { add } = useCart()
  const { addToast } = useToast()
  const navigate = useNavigate()
  const [realProduct, setRealProduct] = useState(null)
  const [adding, setAdding] = useState(false)

  useEffect(() => {
    let active = true

    searchProductSmart(product)
      .then(match => {
        if (active && match) {
          setRealProduct(match)
        }
      })
      .catch(() => {})

    return () => { active = false }
  }, [product.sku, product.name, product.category])

  const handleAddToCart = async (e) => {
    e.preventDefault()
    e.stopPropagation()
    setAdding(true)

    try {
      let targetProduct = realProduct
      if (!targetProduct) {
        targetProduct = await searchProductSmart(product)
      }

      const rawN = (product.rawName || product.name || '').toLowerCase()
      const mQty = rawN.match(/^(?:(\d+)\s*[xX*]|\((\d+)\s*[xX*]\))/)
      const qty = product.quantity || (mQty ? (parseInt(mQty[1] || mQty[2], 10) || 1) : 1)

      if (targetProduct && targetProduct.id) {
        add(targetProduct, qty)
        addToast(`Đã thêm ${qty > 1 ? qty + 'x ' : ''}"${targetProduct.name.slice(0, 32)}..." vào giỏ hàng`, 'success')
      } else {
        add({
          id: product.sku && product.sku !== 'Chính hãng' ? product.sku : product.id,
          name: product.name,
          sku: product.sku,
          price: product.price || 0,
          category: product.category || 'linhkien',
          imageUrls: []
        }, qty)
        addToast(`Đã thêm ${qty > 1 ? qty + 'x ' : ''}"${product.name.slice(0, 32)}..." vào giỏ hàng`, 'success')
      }
    } catch (err) {
      console.warn('handleAddToCart error:', err)
      addToast('Không thể thêm sản phẩm vào giỏ hàng lúc này', 'error')
    } finally {
      setAdding(false)
    }
  }

  const IconComponent = getIconForType(product.type, product.name)
  const displayImage = realProduct?.imageUrls?.[0] || realProduct?.image || (realProduct?.images && realProduct.images[0])
  const displayName = product.name
  const displayPrice = product.price > 0 ? product.price : (realProduct?.price ?? 0)

  return (
    <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3 rounded-xl border border-surface-200 dark:border-slate-700 bg-white dark:bg-slate-900/90 shadow-xs hover:border-brand/40 hover:shadow-sm transition-all duration-200">
      <div className="flex items-center gap-3 min-w-0 flex-1">
        <div className="h-11 w-11 flex-shrink-0 flex items-center justify-center rounded-lg bg-surface-50 dark:bg-slate-800 border border-surface-200 dark:border-slate-700 overflow-hidden text-brand p-1">
          {displayImage ? (
            <img
              src={displayImage}
              alt={displayName}
              className="h-full w-full object-contain"
              onError={(e) => {
                e.currentTarget.style.display = 'none'
                if (e.currentTarget.nextSibling) {
                  e.currentTarget.nextSibling.style.display = 'flex'
                }
              }}
            />
          ) : null}
          <div
            style={{ display: displayImage ? 'none' : 'flex' }}
            className="items-center justify-center w-full h-full text-brand"
          >
            <IconComponent className="h-5 w-5" />
          </div>
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="text-[10px] uppercase tracking-wider font-semibold px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200">
              {inferProductType(displayName, realProduct?.component_type || realProduct?.category || product.type)}
            </span>
            <span className="text-[10px] text-emerald-600 dark:text-emerald-400 font-medium flex items-center gap-0.5">
              <CheckCircle2 className="h-3 w-3 inline" /> Sẵn hàng
            </span>
          </div>
          <p className="text-xs font-semibold text-slate-900 dark:text-slate-100 line-clamp-1 mt-0.5" title={displayName}>
            {displayName}
          </p>
          {displayPrice > 0 && (
            <p className="text-xs font-bold text-blue-600 dark:text-cyan-400 mt-0.5 whitespace-nowrap">
              {formatPrice(displayPrice)}
            </p>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-1.5 w-full sm:w-auto justify-end border-t sm:border-t-0 pt-2 sm:pt-0 border-surface-100 dark:border-slate-800 shrink-0">
        <Link
          to={realProduct?.id ? `/products/${encodeURIComponent(String(realProduct.id))}` : `/products?q=${safeEncodeURIComponent(product.sku && product.sku !== 'Chính hãng' ? product.sku : (product.name || '').replace(/\(.*?\)/g, '').trim())}`}
          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-800 dark:text-slate-100 hover:text-blue-600 dark:hover:text-cyan-400 hover:border-blue-400/50 transition-colors bg-slate-50 dark:bg-slate-800 hover:bg-white dark:hover:bg-slate-700 shrink-0"
          title="Xem chi tiết sản phẩm"
        >
          <ExternalLink className="h-3 w-3" />
          <span>Chi tiết</span>
        </Link>
        <button
          onClick={handleAddToCart}
          disabled={adding}
          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-100 text-xs font-medium border border-slate-200 dark:border-slate-700 shadow-2xs transition-colors cursor-pointer disabled:opacity-50 shrink-0"
          title="Thêm sản phẩm này vào giỏ hàng"
        >
          {adding ? (
            <Loader2 className="h-3 w-3 animate-spin" />
          ) : (
            <ShoppingCart className="h-3 w-3 text-brand" />
          )}
          <span>Thêm giỏ</span>
        </button>
      </div>
    </div>
  )
}

/**
 * Trình render Markdown chuyên nghiệp hỗ trợ đầy đủ Table, Headings, Lists và Product Cards
 */
export default function MarkdownMessage({ content, isBot = true }) {
  const { add } = useCart()
  const { addToast } = useToast()
  const navigate = useNavigate()
  const [addingAll, setAddingAll] = useState(false)
  const [opening3D, setOpening3D] = useState(false)

  const cleanContent = useMemo(() => safeCleanString(content), [content])

  const products = useMemo(() => {
    if (!isBot) return []
    return extractProductsFromMarkdown(cleanContent)
  }, [cleanContent, isBot])

  // Tách phần chữ trước/sau bảng Markdown sản phẩm để thay thế bảng chữ tĩnh bằng 1 bảng tương tác duy nhất
  const { beforeTable, afterTable, replacedMarkdownTable } = useMemo(() => {
    if (!products || products.length === 0) {
      return { beforeTable: cleanContent, afterTable: '', replacedMarkdownTable: false }
    }
    const lines = cleanContent.split('\n')
    let startIdx = -1
    let endIdx = -1
    for (let i = 0; i < lines.length; i++) {
      const t = lines[i].trim()
      if (t.startsWith('|') && t.endsWith('|')) {
        if (startIdx === -1) startIdx = i
        endIdx = i
      } else if (startIdx !== -1 && t !== '') {
        break
      }
    }
    if (startIdx !== -1 && endIdx > startIdx) {
      return {
        beforeTable: lines.slice(0, startIdx).join('\n').trim(),
        afterTable: lines.slice(endIdx + 1).join('\n').trim(),
        replacedMarkdownTable: true,
      }
    }
    return { beforeTable: cleanContent, afterTable: '', replacedMarkdownTable: false }
  }, [cleanContent, products])

  const totalProductsPrice = useMemo(() => {
    if (!products || products.length === 0) return 0
    return products.reduce((sum, p) => sum + (Number(p.price) || 0), 0)
  }, [products])

  // Nhận diện cấu hình PC thực thụ: phải có ÍT NHẤT 3 loại linh kiện KHÁC NHAU (tránh dính khi chỉ liệt kê 12 bộ nguồn PSU hoặc 10 thanh RAM)
  // và có tối thiểu 1 linh kiện cốt lõi (CPU / Mainboard / VGA)
  const isPcBuild = useMemo(() => {
    if (!products || products.length < 3) return false
    const distinctSlots = new Set()
    let hasCoreSlot = false
    for (const p of products) {
      const inferred = inferProductType(p.name || '', p.type || p.category || '').toLowerCase()
      if (inferred === 'cpu') { distinctSlots.add('cpu'); hasCoreSlot = true }
      else if (inferred === 'mainboard') { distinctSlots.add('mainboard'); hasCoreSlot = true }
      else if (inferred.includes('vga') || inferred.includes('gpu')) { distinctSlots.add('gpu'); hasCoreSlot = true }
      else if (inferred === 'ram') distinctSlots.add('ram')
      else if (inferred.includes('ổ cứng') || inferred.includes('ssd') || inferred.includes('storage')) distinctSlots.add('storage')
      else if (inferred.includes('nguồn') || inferred.includes('psu')) distinctSlots.add('psu')
      else if (inferred === 'case') distinctSlots.add('case')
      else if (inferred.includes('tản') || inferred.includes('cooler')) distinctSlots.add('cooler')
    }
    return distinctSlots.size >= 3 && hasCoreSlot
  }, [products])

  // Làm nóng cache danh mục ngay khi có cấu hình PC để bấm "Mở xem 3D" chuyển trang tức thì (< 50ms)
  useEffect(() => {
    if (isPcBuild) {
      getCachedCatalog()
    }
  }, [isPcBuild])

  const handleOpen3DBuilder = async () => {
    if (opening3D) return
    setOpening3D(true)
    try {
      addToast('Đang kết nối và đồng bộ linh kiện sang phòng lab 3D...', 'info')

      // Đóng gói mảng linh kiện AI và làm giàu bằng dữ liệu thật từ kho hàng (ảnh, ID, specs)
      const aiItems = await Promise.all(
        products.map(async (prod) => {
          let storeProd = null
          try {
            storeProd = await searchProductSmart(prod)
          } catch {}

          const rawN = (prod.rawName || prod.name || '').toLowerCase()
          const mQty = rawN.match(/^(?:(\d+)\s*[xX*]|\((\d+)\s*[xX*]\))/)
          const qty = prod.quantity || (mQty ? (parseInt(mQty[1] || mQty[2], 10) || 1) : 1)

          const finalPrice = prod.price > 0
            ? prod.price
            : ((storeProd?.price || 0) * qty)

          return {
            ...prod,
            id: storeProd?.id || prod.id,
            name: storeProd?.name || prod.name,
            rawName: prod.rawName || prod.name,
            sku: storeProd?.sku || prod.sku,
            price: finalPrice,
            unitPrice: storeProd?.price || (qty > 1 ? Math.round(finalPrice / qty) : finalPrice),
            quantity: qty,
            imageUrls: storeProd?.image_urls || storeProd?.imageUrls || (storeProd?.image ? [storeProd.image] : null),
            specs: {
              ...(storeProd?.technical_attributes || storeProd?.technicalAttributes || {}),
              ...(storeProd?.specs || {}),
              ...(prod.specs || {}),
            },
            technicalAttributes: {
              ...(storeProd?.technical_attributes || storeProd?.technicalAttributes || {}),
              ...(storeProd?.specs || {}),
              ...(prod.specs || {}),
            },
            componentType: prod.type || prod.category,
            aiType: prod.type,
            requestedQty: qty,
          }
        })
      )

      // Trích xuất tổng giá chính xác từ bài tư vấn AI nếu có
      let consultedTotal = 0
      const mTotal = cleanContent.match(/(?:Tổng\s*(?:chi\s*phí|tiền|giá|cộng)|TỔNG\s*CỘNG)[^\d\n]*?([\d]{1,3}(?:[.,]\d{3})+)\s*(?:VND|VNĐ|đ|₫)/i)
      if (mTotal) {
        consultedTotal = parseInt(mTotal[1].replace(/[.,]/g, ''), 10) || 0
      }
      const sumItems = aiItems.reduce((acc, p) => acc + (Number(p.price) || 0), 0)
      const finalTotalPrice = consultedTotal > 0 ? consultedTotal : sumItems

      localStorage.setItem('techshop_ai_build_3d', JSON.stringify({
        timestamp: Date.now(),
        products: aiItems,
        totalPrice: finalTotalPrice,
      }))

      // Đóng khung chat nổi (nếu đang mở) và chuyển sang phòng lab 3D với timestamp mới
      if (typeof closeChatPopup === 'function') closeChatPopup()
      navigate(`/builder?source=ai_advisor&t=${Date.now()}`)
    } catch (e) {
      console.warn('Cannot save AI build to localStorage:', e)
      closeChatPopup()
      navigate('/builder')
    } finally {
      setOpening3D(false)
    }
  }

  const handleAddAllToCart = async () => {
    const buyableProducts = products.filter(p => !/đã có sẵn|tận dụng/i.test(`${p.name || ''} ${p.rawName || ''}`))
    if (!buyableProducts.length || addingAll) return
    setAddingAll(true)
    let count = 0
    try {
      for (const prod of buyableProducts) {
        let target = await searchProductSmart(prod)

        const rawN = (prod.rawName || prod.name || '').toLowerCase()
        const mQty = rawN.match(/^(?:(\d+)\s*[xX*]|\((\d+)\s*[xX*]\))/)
        const qty = prod.quantity || (mQty ? (parseInt(mQty[1] || mQty[2], 10) || 1) : 1)

        if (target && target.id) {
          add(target, qty)
        } else {
          add({
            id: prod.sku && prod.sku !== 'Chính hãng' ? prod.sku : prod.id,
            name: prod.name,
            sku: prod.sku,
            price: prod.price || 0,
            category: prod.category || 'linhkien',
            imageUrls: []
          }, qty)
        }
        count += qty
      }
      addToast(`Đã thêm toàn bộ ${count} món linh kiện được tư vấn vào giỏ hàng!`, 'success')
    } catch {
      addToast('Có lỗi xảy ra khi thêm sản phẩm vào giỏ', 'error')
    } finally {
      setAddingAll(false)
    }
  }

  const markdownComponents = {
            // Bảng biểu Markdown với thanh cuộn ngang khi bảng dài (tương thích đầy đủ Light & Dark Mode)
            table: ({ children }) => (
              <div className="my-3 overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-700 shadow-xs bg-white dark:bg-slate-900/95">
                <table className="min-w-full text-xs text-left divide-y divide-slate-200 dark:divide-slate-700/80">
                  {children}
                </table>
              </div>
            ),
            thead: ({ children }) => (
              <thead className="bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-slate-100 font-semibold border-b border-slate-200 dark:border-slate-700">
                {children}
              </thead>
            ),
            tbody: ({ children }) => (
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800 bg-white dark:bg-slate-900/95">
                {children}
              </tbody>
            ),
            tr: ({ children }) => (
              <tr className="hover:bg-slate-50/80 dark:hover:bg-slate-800/60 transition-colors">
                {children}
              </tr>
            ),
            th: ({ children }) => (
              <th className="px-3 py-2.5 text-slate-900 dark:text-slate-100 font-bold whitespace-nowrap">
                {children}
              </th>
            ),
            td: ({ children }) => (
              <td className="px-3 py-2 text-slate-800 dark:text-slate-200 border-t border-slate-100 dark:border-slate-800/80">
                {children}
              </td>
            ),
            // Tiêu đề các cấp
            h1: ({ children }) => (
              <h1 className="text-base font-bold text-slate-900 dark:text-white mt-3 mb-1.5 border-b border-slate-200 dark:border-slate-700 pb-1">
                {children}
              </h1>
            ),
            h2: ({ children }) => (
              <h2 className="text-sm font-bold text-slate-900 dark:text-white mt-3 mb-1">
                {children}
              </h2>
            ),
            h3: ({ children }) => (
              <h3 className="text-xs font-bold text-blue-700 dark:text-cyan-400 uppercase tracking-wider mt-2.5 mb-1">
                {children}
              </h3>
            ),
            h4: ({ children }) => (
              <h4 className="text-xs font-semibold text-slate-900 dark:text-white mt-2 mb-0.5">
                {children}
              </h4>
            ),
            // Danh sách
            ul: ({ children }) => (
              <ul className="list-disc pl-4 space-y-1 my-1.5 text-slate-800 dark:text-slate-100">
                {children}
              </ul>
            ),
            ol: ({ children }) => (
              <ol className="list-decimal pl-4 space-y-1 my-1.5 text-slate-800 dark:text-slate-100">
                {children}
              </ol>
            ),
            li: ({ children }) => (
              <li className="leading-relaxed text-slate-800 dark:text-slate-100">
                {children}
              </li>
            ),
            // Đường phân cách
            hr: () => <hr className="my-2.5 border-slate-200 dark:border-slate-700" />,
            // In đậm
            strong: ({ children }) => (
              <strong className="font-semibold text-slate-900 dark:text-white">
                {children}
              </strong>
            ),
            // Inline code (hỗ trợ bôi đen copy mượt + click copy nhanh cho câu hỏi gợi ý dài)
            code: ({ children }) => {
              const textVal = typeof children === 'string' ? children : Array.isArray(children) ? children.join('') : ''
              const isCopyablePrompt = textVal.length >= 16 && /\s/.test(textVal)
              if (isCopyablePrompt) {
                return (
                  <code
                    onClick={() => {
                      try {
                        navigator.clipboard?.writeText(textVal)
                        addToast('Đã sao chép câu hỏi gợi ý!', 'success')
                      } catch {}
                    }}
                    title="Bấm để sao chép nhanh câu hỏi này"
                    className="select-text cursor-pointer rounded bg-slate-100 dark:bg-slate-800 hover:bg-blue-50 dark:hover:bg-slate-700 border border-slate-200/80 dark:border-slate-600 px-1.5 py-0.5 text-xs font-mono text-blue-700 dark:text-cyan-300 font-medium transition-colors"
                  >
                    {children}
                  </code>
                )
              }
              return (
                <code className="select-text rounded bg-slate-100 dark:bg-slate-800 border border-slate-200/80 dark:border-slate-700 px-1.5 py-0.5 text-xs font-mono text-blue-700 dark:text-cyan-300 font-medium">
                  {children}
                </code>
              )
            },
            // Blockquote
            blockquote: ({ children }) => (
              <blockquote className="select-text cursor-text border-l-4 border-blue-500 dark:border-cyan-400 pl-3 pr-2 my-2 text-slate-700 dark:text-slate-200 not-italic text-xs bg-blue-50/70 dark:bg-slate-800/80 py-1.5 rounded-r">
                {children}
              </blockquote>
            ),
            // Đoạn văn
            p: ({ children }) => (
              <p className="leading-relaxed mb-1.5 last:mb-0 text-slate-800 dark:text-slate-100">
                {children}
              </p>
            ),
            // Liên kết thông minh (Smart Links & Direct Order Links)
            a: ({ href, children }) => {
              if (href && (href.startsWith('/') || href.startsWith('http://localhost') || href.startsWith('https://'))) {
                const isInternal = href.startsWith('/') || (typeof window !== 'undefined' && href.includes(window.location.host))
                if (isInternal) {
                  const path = href.startsWith('/') ? href : new URL(href).pathname + new URL(href).search
                  const isActionLink = path.includes('/products') || path.includes('/cart') || path.includes('/checkout')
                  return (
                    <Link
                      to={path}
                      onClick={closeChatPopup}
                      className={
                        isActionLink
                          ? "inline-flex items-center gap-1 px-2.5 py-0.5 my-0.5 rounded-lg bg-brand/10 hover:bg-brand/20 text-brand font-semibold text-xs border border-brand/30 transition-all shadow-2xs hover:shadow-xs no-underline cursor-pointer"
                          : "text-brand hover:underline font-medium inline-flex items-center gap-0.5"
                      }
                    >
                      <span>{children}</span>
                      <ExternalLink className="h-3 w-3 inline opacity-70" />
                    </Link>
                  )
                }
              }
              return (
                <a href={href} target="_blank" rel="noopener noreferrer" className="text-brand hover:underline font-medium inline-flex items-center gap-0.5">
                  <span>{children}</span>
                  <ExternalLink className="h-3 w-3 inline opacity-70" />
                </a>
              )
            },
          }

  return (
    <MarkdownContentErrorBoundary fallbackText={cleanContent}>
      <div className="space-y-2.5">
        {beforeTable && (
          <div className="markdown-content text-sm leading-relaxed select-text space-y-2 text-slate-800 dark:text-slate-100">
            <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
              {beforeTable}
            </ReactMarkdown>
          </div>
        )}

        {/* Bảng sản phẩm tương tác hợp nhất (Tên là hyperlink tới chi tiết, bỏ nút Chi tiết, kèm nút Thêm giỏ + 3D) */}
        {products.length > 0 && (
          <div className="my-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-900/95 shadow-xs overflow-hidden">
            {products.length >= 2 && (
              <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 bg-slate-50 dark:bg-slate-800/80 border-b border-slate-200 dark:border-slate-700">
                <span className="text-[11px] font-bold text-slate-600 dark:text-slate-300 uppercase tracking-wider">
                  Danh sách sản phẩm ({products.length})
                </span>
                <div className="flex flex-wrap items-center gap-1.5">
                  {isPcBuild && (
                    <button
                      onClick={handleOpen3DBuilder}
                      disabled={opening3D}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 text-white text-[11px] font-semibold shadow-xs transition-all cursor-pointer disabled:opacity-60"
                      title="Mở cấu hình này trong mô hình 3D xoay 360 độ"
                    >
                      {opening3D ? <Loader2 className="h-3 w-3 animate-spin" /> : <Eye className="h-3 w-3" />}
                      <span>{opening3D ? 'Đang mở 3D...' : 'Xem mô hình 3D'}</span>
                    </button>
                  )}
                  <button
                    onClick={handleAddAllToCart}
                    disabled={addingAll}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-[11px] font-semibold shadow-xs transition-colors cursor-pointer disabled:opacity-50"
                    title="Thêm toàn bộ danh sách sản phẩm này vào giỏ hàng"
                  >
                    {addingAll ? <Loader2 className="h-3 w-3 animate-spin" /> : <ShoppingCart className="h-3 w-3" />}
                    <span>{addingAll ? 'Đang thêm...' : `Thêm tất cả (${products.length} món)`}</span>
                  </button>
                </div>
              </div>
            )}
            {/* Mobile view: hiển thị gọn 2 dòng mỗi món, không cần kéo ngang */}
            <div className="sm:hidden divide-y divide-slate-100 dark:divide-slate-800">
              {products.map((prod, idx) => (
                <ProductTableRow key={`m_${prod.id || prod.name}_${idx}`} product={prod} index={idx} mobile />
              ))}
              {isPcBuild && totalProductsPrice > 0 && (
                <div className="flex items-center justify-between px-3 py-2.5 bg-slate-50 dark:bg-slate-800/80 text-xs font-bold text-slate-900 dark:text-white">
                  <span>TỔNG CỘNG ({products.length} linh kiện)</span>
                  <span className="text-blue-600 dark:text-cyan-400">{formatPrice(totalProductsPrice)}</span>
                </div>
              )}
            </div>

            {/* Desktop view: bảng 5 cột gọn đẹp */}
            <div className="hidden sm:block overflow-x-auto">
              <table className="min-w-full text-xs text-left divide-y divide-slate-200 dark:divide-slate-700/80">
                <thead className="bg-slate-100/90 dark:bg-slate-800 text-slate-900 dark:text-slate-100 font-semibold">
                  <tr>
                    <th className="px-2.5 py-2 text-center whitespace-nowrap">STT</th>
                    <th className="px-2.5 py-2 whitespace-nowrap">Loại</th>
                    <th className="px-2.5 py-2">Tên sản phẩm</th>
                    <th className="px-2.5 py-2 text-right whitespace-nowrap">Đơn giá</th>
                    <th className="px-2.5 py-2 text-center whitespace-nowrap">Giỏ hàng</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {products.map((prod, idx) => (
                    <ProductTableRow key={`${prod.id || prod.name}_${idx}`} product={prod} index={idx} />
                  ))}
                  {isPcBuild && totalProductsPrice > 0 && (
                    <tr className="bg-slate-50/90 dark:bg-slate-800/70 font-bold text-slate-900 dark:text-white">
                      <td className="px-2.5 py-2 text-center">-</td>
                      <td className="px-2.5 py-2 whitespace-nowrap">TỔNG CỘNG</td>
                      <td className="px-2.5 py-2">{products.length} linh kiện</td>
                      <td className="px-2.5 py-2 text-right whitespace-nowrap text-blue-600 dark:text-cyan-400">
                        {formatPrice(totalProductsPrice)}
                      </td>
                      <td className="px-2.5 py-2 text-center text-[11px] font-medium text-emerald-600 dark:text-emerald-400 whitespace-nowrap">
                        Chính hãng
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {replacedMarkdownTable && afterTable && (
          <div className="markdown-content text-sm leading-relaxed select-text space-y-2 text-slate-800 dark:text-slate-100">
            <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
              {afterTable}
            </ReactMarkdown>
          </div>
        )}
      </div>
    </MarkdownContentErrorBoundary>
  )
}
