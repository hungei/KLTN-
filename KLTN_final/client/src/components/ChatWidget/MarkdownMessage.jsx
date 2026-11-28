import React, { useMemo, useState, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Link, useNavigate } from 'react-router-dom'
import {
  Laptop, Cpu, ShoppingCart, ExternalLink, HardDrive, Monitor,
  CheckCircle2, Loader2, Zap, Fan, Box, Layers, CheckCheck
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

/**
 * Trích xuất toàn bộ danh sách sản phẩm được AI đề xuất trong văn bản trả lời:
 * - Hỗ trợ định dạng Laptop (Lựa chọn #1, #2, #3 kèm SKU và Giá)
 * - Hỗ trợ định dạng Bảng ráp PC 8 món chuẩn (CPU, Mainboard, RAM, GPU, Storage, PSU, Case, Cooler)
 * - Hỗ trợ định dạng Danh mục liệt kê có số thứ tự (1. **Tên** - Giá...)
 * - Hỗ trợ định dạng Bảng danh mục sản phẩm (| STT | Tên | ... | Giá |)
 * - Hỗ trợ định dạng Bảng so sánh linh kiện đối đầu
 * - Hỗ trợ định dạng Phương án tư vấn (Phương án 1: Tên sản phẩm ... Giá bán: ...)
 */
function extractProductsFromMarkdown(text) {
  if (!text || typeof text !== 'string') return []

  try {
    const safeText = safeCleanString(text)
    const products = []
    const seenNames = new Set()

    const addProd = (name, rawName, sku, price, catType) => {
      let cleanN = safeCleanString(name.replace(/\*\*/g, '').replace(/`/g, ''))
      cleanN = cleanN.replace(/^(?:phương án|lựa chọn|mẫu|option)\s*#?\d*[:.–\s]*/i, '').trim()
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
      products.push({
        id: sku || `prod_${Date.now()}_${products.length}`,
        name: cleanN,
        rawName: safeCleanString(rawName) || cleanN,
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
      // hoặc ### 📋 THÔNG TIN CHI TIẾT LINH KIỆN #1: ...
      const mInquiry = heading.match(/(?:THÔNG TIN CHI TIẾT LINH KIỆN|CHI TIẾT LINH KIỆN|CHI TIẾT SẢN PHẨM|TRA CỨU SẢN PHẨM|SẢN PHẨM GỢI Ý|LỰA CHỌN KHUYÊN DÙNG)(?:\s*#\d+)?[:\s-]+([^\n]+)/i)
      if (mInquiry) {
        const rawTitle = mInquiry[1].replace(/^[📋⚙️🔍💻💡🏆\s#\d:–-]+/, '').trim()
        if (rawTitle && !BLACKLIST_KEYWORDS.some(kw => rawTitle.toLowerCase().includes(kw))) {
          const mSku = s.match(/(?:Mã\s*(?:sản phẩm|SKU)|SKU)[^\n`]*`([^`]+)`/i)
          const mPrice = s.match(/(?:Giá(?:\s*niêm yết(?:\s*tham chiếu)?)?|Đơn giá)[^\d\n]*([\d]{1,3}(?:[.,]\d{3})+)/i)
          const mCat = s.match(/(?:Loại linh kiện|Phân loại)[^\n`]*`([^`]+)`/i)
          const sku = mSku ? mSku[1].trim() : ''
          const pNum = mPrice ? parseInt(mPrice[1].replace(/[.,]/g, ''), 10) : 0
          const cat = mCat ? mCat[1].trim() : 'Linh kiện'
          addProd(rawTitle, rawTitle, sku, pNum, cat)
          continue
        }
      }

      const mSku = s.match(/(?:Mã\s*SKU|SKU)[^\n`]*`([^`]+)`/i)
      const mPrice = s.match(/Giá.*?([\d]{1,3}(?:[.,]\d{3})+)/i)
      const hasSku = Boolean(mSku && mSku[1].trim().length >= 3)
      const hasPrice = Boolean(mPrice)
      const isLaptopHeading = lowHeading.includes('laptop') || /acer|asus|dell|hp|lenovo|msi|macbook|thinkpad|legion|tuf|rog|vivobook|zenbook|loq|victus|pavilion|ideapad/i.test(lowHeading)

      if ((isLaptopHeading || hasSku) && (hasSku || hasPrice)) {
        const cleanTitle = heading.replace(/^[💻\s#\d:–-]+/, '').replace(/^Lựa chọn\s*#?\d*[:.–\s]*/i, '').trim()
        if (cleanTitle && !BLACKLIST_KEYWORDS.some(kw => cleanTitle.toLowerCase().includes(kw))) {
          const sku = mSku ? mSku[1].trim() : ''
          const pNum = mPrice ? parseInt(mPrice[1].replace(/[.,]/g, ''), 10) : 0
          addProd(cleanTitle, cleanTitle, sku, pNum, 'Laptop')
        }
      }
    }

    // 2. Quét bảng ráp PC 8 món chuẩn (Deterministic PC Build Table)
    const pcBuildRowRegex = /\|\s*\d+\s*\|\s*(?:[^\w\s]*\s*)?\*\*?([A-Za-z0-9\s/]+?)\*\*?\s*\|\s*([^|]+?)\s*\|\s*([\d.,]+)\s*(?:VND|VNĐ|đ|₫)\s*\|/gi
    let pcMatch
    const VALID_PC_CATS = new Set(['cpu', 'mainboard', 'main', 'ram', 'gpu', 'vga', 'storage', 'ssd', 'hdd', 'psu', 'nguồn', 'case', 'cooler', 'tản'])
    while ((pcMatch = pcBuildRowRegex.exec(safeText)) !== null) {
      const cat = pcMatch[1].trim()
      if (!VALID_PC_CATS.has(cat.toLowerCase())) continue
      const rawName = pcMatch[2].replace(/\*\*/g, '').trim()
      const cleanName = rawName.replace(/^(?:2\s*[xX*]\s*|\(2\s*[xX*]\s*\))/, '').trim()
      const priceNum = parseInt(pcMatch[3].replace(/[.,]/g, ''), 10) || 0
      addProd(cleanName, rawName, '', priceNum, cat)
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

    // 5. Quét bảng danh mục sản phẩm (Hỗ trợ cả | 1 | Tên | Giá |, | Phương án 1 | Tên | Giá | và | Phương án 1: Tên | Giá |)
    const catTableRegex = /\|\s*(?:\*\*)?(?:(?:\d+|Phương án\s*#?\d+|Lựa chọn\s*#?\d+))(?:\*\*)?\s*\|\s*(?:\*\*)?([^*|]+?)(?:\*\*)?\s*\|\s*(?:\*\*)?([\d.,]{5,12})\s*(?:VND|VNĐ|đ|₫|Vnd)?(?:\*\*)?\s*\|/gi
    let catTableMatch
    while ((catTableMatch = catTableRegex.exec(safeText)) !== null) {
      const name = catTableMatch[1].trim()
      const priceNum = parseInt(catTableMatch[2].replace(/[.,]/g, ''), 10) || 0
      addProd(name, name, '', priceNum, 'Linh kiện')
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
  if (t.includes('laptop') || n.includes('laptop')) return Laptop
  if (t.includes('cpu') || n.includes('core i') || n.includes('ryzen')) return Cpu
  if (t.includes('gpu') || t.includes('vga') || t.includes('card') || n.includes('rtx') || n.includes('gtx') || n.includes('radeon')) return Monitor
  if (t.includes('ram') || t.includes('memory') || n.includes('ddr4') || n.includes('ddr5')) return HardDrive
  if (t.includes('storage') || t.includes('ssd') || t.includes('nvme') || n.includes('ssd')) return HardDrive
  if (t.includes('psu') || t.includes('nguồn') || t.includes('power')) return Zap
  if (t.includes('cooler') || t.includes('tản')) return Fan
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
  const isLinhKien = (product.category || '').toLowerCase() === 'linhkien'

  // 2. Lọc loại trừ sản phẩm không đúng phân loại
  const filtered = items.filter(it => {
    const itName = (it.name || '').toLowerCase()
    const itCat = (it.category_slug || it.category || '').toLowerCase()
    if (product.category === 'laptop' && !itCat.includes('laptop')) return false
    if (isLinhKien) {
      if (itCat.includes('laptop')) return false
      // Không gán bộ PC dựng sẵn vào linh kiện lẻ
      if (itName.includes('bộ linh kiện lắp ráp') || itName.includes('pc gaming apollo') || itName.includes('pc phong vũ')) {
        return false
      }
    }
    return true
  })

  const candidates = filtered.length > 0 ? filtered : items

  // 3. Chấm điểm theo độ khớp model và token
  const cleanQ = pName.replace(/[^\w\s-]/g, ' ')
  const tokens = cleanQ.split(/\s+/).filter(t => t.length >= 2)
  const modelTokens = tokens.filter(t => /\d/.test(t))

  let best = null
  let maxScore = -9999

  for (const it of candidates) {
    const itName = (it.name || '').toLowerCase()
    let score = 0

    if (modelTokens.length > 0) {
      const modelMatches = modelTokens.filter(m => itName.includes(m)).length
      if (modelMatches === modelTokens.length) score += 1500
      else if (modelMatches > 0) score += modelMatches * 400
      else score -= 1000
    }

    const tokenMatches = tokens.filter(t => itName.includes(t)).length
    score += tokenMatches * 50

    if (score > maxScore) {
      maxScore = score
      best = it
    }
  }

  return best || candidates[0]
}

/**
 * Tìm sản phẩm thông minh qua nhiều tầng truy vấn (nguyên văn, lọc tiền tố, mã model)
 */
async function searchProductSmart(product) {
  const rawQuery = product.sku && product.sku !== 'Chính hãng' ? product.sku : product.name?.replace(/\(.*?\)/g, '').trim()
  const query = safeCleanString(rawQuery)
  if (!query) return null

  const params = { q: query }
  if (product.category) params.category = product.category

  try {
    const items = await getProducts(params)
    if (Array.isArray(items) && items.length > 0) {
      const match = findBestStoreMatch(items, product)
      if (match) return match
    }
  } catch {}

  // Fallback 1: Lọc bỏ tiền tố danh mục tiếng Việt dài ("Nguồn máy tính", "Thùng máy", v.v.)
  const stripped = query.replace(/^(?:Ngu[oồ]n(?: m[aá]y t[ií]nh)?|Th[uù]ng m[aá]y|V[oỏ] m[aá]y t[ií]nh|T[aả]n nhi[eệ]t(?: kh[ií] CPU)?|Bo m[aạ]ch ch[uủ]|B[oộ] nh[oớ] RAM|B[oộ] nh[oớ]|Card [đd][oồ] h[oọ]a|[OỔ] c[uứ]ng SSD|[OỔ] c[uứ]ng HDD)\s+/i, '').trim()
  if (stripped && stripped !== query) {
    try {
      const items = await getProducts({ q: stripped, category: product.category })
      if (Array.isArray(items) && items.length > 0) {
        const match = findBestStoreMatch(items, product)
        if (match) return match
      }
    } catch {}
  }

  // Fallback 2: Trích xuất các mã model chứa số (ví dụ C650B, M100A, A410, RTX 4060)
  const modelTokens = query.split(/\s+/).filter(t => /\d/.test(t) && t.length >= 3)
  if (modelTokens.length > 0) {
    try {
      const modelQuery = modelTokens.slice(0, 2).join(' ')
      const items = await getProducts({ q: modelQuery })
      if (Array.isArray(items) && items.length > 0) {
        const match = findBestStoreMatch(items, product)
        if (match) return match
      }
    } catch {}
  }

  return null
}

/**
 * Thẻ hiển thị sản phẩm được tư vấn trực tiếp (Product Recommendation Card)
 */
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

      if (targetProduct && targetProduct.id) {
        // Kiểm tra nếu là cặp RAM 2 thanh (2x), tự động thêm 2 sản phẩm vào giỏ
        const rawN = (product.rawName || product.name || '').toLowerCase()
        const qty = /^(?:2\s*[x*]|\(2\s*[x*]\))/.test(rawN) ? 2 : 1

        add(targetProduct, qty)
        addToast(`Đã thêm ${qty > 1 ? qty + 'x ' : ''}"${targetProduct.name.slice(0, 32)}..." vào giỏ hàng`, 'success')
      } else {
        const rawN = (product.rawName || product.name || '').toLowerCase()
        const qty = /^(?:2\s*[x*]|\(2\s*[x*]\))/.test(rawN) ? 2 : 1
        add({
          id: product.sku && product.sku !== 'Chính hãng' ? product.sku : product.id,
          name: product.name,
          sku: product.sku,
          price: product.price || 0,
          category: product.category || 'linhkien',
          imageUrls: []
        }, qty)
        addToast(`Đã thêm "${product.name.slice(0, 32)}..." vào giỏ hàng`, 'success')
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
    <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 p-3 rounded-xl border border-surface-200 bg-white shadow-xs hover:border-brand/40 hover:shadow-sm transition-all duration-200">
      <div className="flex items-center gap-3 min-w-0 flex-1">
        <div className="h-11 w-11 flex-shrink-0 flex items-center justify-center rounded-lg bg-surface-50 border border-surface-200 overflow-hidden text-brand p-1">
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
            <span className="text-[10px] uppercase tracking-wider font-semibold px-1.5 py-0.5 rounded bg-surface-100 text-ink-muted">
              {product.type || (realProduct?.category === 'laptop' ? 'Laptop' : 'Linh kiện')}
            </span>
            <span className="text-[10px] text-positive-600 font-medium flex items-center gap-0.5">
              <CheckCircle2 className="h-3 w-3 inline" /> Sẵn hàng
            </span>
          </div>
          <p className="text-xs font-semibold text-ink line-clamp-1 mt-0.5" title={displayName}>
            {displayName}
          </p>
          {displayPrice > 0 && (
            <p className="text-xs font-bold text-brand mt-0.5 whitespace-nowrap">
              {formatPrice(displayPrice)}
            </p>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-1.5 w-full sm:w-auto justify-end border-t sm:border-t-0 pt-2 sm:pt-0 border-surface-100 shrink-0">
        <Link
          to={realProduct?.id ? `/products/${encodeURIComponent(String(realProduct.id))}` : `/products?q=${safeEncodeURIComponent(product.sku && product.sku !== 'Chính hãng' ? product.sku : (product.name || '').replace(/\(.*?\)/g, '').trim())}`}
          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-surface-200 text-xs font-medium text-ink hover:text-brand hover:border-brand/40 transition-colors bg-surface-50 hover:bg-white shrink-0"
          title="Xem chi tiết sản phẩm"
        >
          <ExternalLink className="h-3 w-3" />
          <span>Chi tiết</span>
        </Link>
        <button
          onClick={handleAddToCart}
          disabled={adding}
          className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-surface-100 hover:bg-surface-200 text-ink text-xs font-medium border border-surface-200 shadow-2xs transition-colors cursor-pointer disabled:opacity-50 shrink-0"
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
  const [addingAll, setAddingAll] = useState(false)

  const cleanContent = useMemo(() => safeCleanString(content), [content])

  const products = useMemo(() => {
    if (!isBot) return []
    return extractProductsFromMarkdown(cleanContent)
  }, [cleanContent, isBot])

  const handleAddAllToCart = async () => {
    if (!products.length || addingAll) return
    setAddingAll(true)
    let count = 0
    try {
      for (const prod of products) {
        let target = null
        const rawQuery = prod.sku && prod.sku !== 'Chính hãng' ? prod.sku : prod.name?.replace(/\(.*?\)/g, '').trim()
        const query = safeCleanString(rawQuery)
        if (query) {
          try {
            const items = await getProducts({ q: query })
            if (Array.isArray(items) && items.length > 0) {
              target = items.find(it => prod.sku && String(it.sku).trim() === String(prod.sku).trim()) || items[0]
            }
          } catch {}
        }

        if (target) {
          add(target, 1)
        } else {
          add({
            id: prod.sku && prod.sku !== 'Chính hãng' ? prod.sku : prod.id,
            name: prod.name,
            sku: prod.sku,
            price: prod.price || 0,
            category: prod.category || 'linhkien',
            imageUrls: []
          }, 1)
        }
        count++
      }
      addToast(`Đã thêm toàn bộ ${count} sản phẩm được tư vấn vào giỏ hàng!`, 'success')
    } catch {
      addToast('Có lỗi xảy ra khi thêm sản phẩm vào giỏ', 'error')
    } finally {
      setAddingAll(false)
    }
  }

  return (
    <MarkdownContentErrorBoundary fallbackText={cleanContent}>
      <div className="space-y-3">
      {/* Nội dung tin nhắn parse Markdown */}
      <div className="markdown-content text-sm leading-relaxed select-text space-y-2">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            // Bảng biểu Markdown với thanh cuộn ngang khi bảng dài
            table: ({ children }) => (
              <div className="my-3 overflow-x-auto rounded-xl border border-surface-200 shadow-xs bg-white">
                <table className="min-w-full text-xs text-left divide-y divide-surface-200">
                  {children}
                </table>
              </div>
            ),
            thead: ({ children }) => (
              <thead className="bg-surface-100/80 text-ink font-semibold border-b border-surface-200">
                {children}
              </thead>
            ),
            th: ({ children }) => (
              <th className="px-3 py-2 text-ink font-bold whitespace-nowrap">
                {children}
              </th>
            ),
            td: ({ children }) => (
              <td className="px-3 py-2 text-ink-muted border-t border-surface-100/80">
                {children}
              </td>
            ),
            // Tiêu đề các cấp
            h1: ({ children }) => (
              <h1 className="text-base font-bold text-ink mt-3 mb-1.5 border-b border-surface-200 pb-1">
                {children}
              </h1>
            ),
            h2: ({ children }) => (
              <h2 className="text-sm font-bold text-ink mt-3 mb-1">
                {children}
              </h2>
            ),
            h3: ({ children }) => (
              <h3 className="text-xs font-bold text-brand uppercase tracking-wider mt-2.5 mb-1">
                {children}
              </h3>
            ),
            h4: ({ children }) => (
              <h4 className="text-xs font-semibold text-ink mt-2 mb-0.5">
                {children}
              </h4>
            ),
            // Danh sách
            ul: ({ children }) => (
              <ul className="list-disc pl-4 space-y-1 my-1.5">
                {children}
              </ul>
            ),
            ol: ({ children }) => (
              <ol className="list-decimal pl-4 space-y-1 my-1.5">
                {children}
              </ol>
            ),
            li: ({ children }) => (
              <li className="leading-relaxed text-ink/90">
                {children}
              </li>
            ),
            // Đường phân cách
            hr: () => <hr className="my-2.5 border-surface-200" />,
            // In đậm
            strong: ({ children }) => (
              <strong className="font-semibold text-ink">
                {children}
              </strong>
            ),
            // Inline code
            code: ({ children }) => (
              <code className="rounded bg-surface-200/60 px-1 py-0.5 text-xs font-mono text-brand font-medium">
                {children}
              </code>
            ),
            // Blockquote
            blockquote: ({ children }) => (
              <blockquote className="border-l-2 border-brand/60 pl-3 my-2 text-ink-muted italic text-xs bg-brand-50/20 py-1 rounded-r">
                {children}
              </blockquote>
            ),
            // Đoạn văn
            p: ({ children }) => (
              <p className="leading-relaxed mb-1.5 last:mb-0">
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
          }}
        >
          {cleanContent}
        </ReactMarkdown>
      </div>

      {/* Danh sách thẻ sản phẩm được đưa trực tiếp vào câu trả lời */}
      {products.length > 0 && (
        <div className="mt-3 pt-3 border-t border-surface-200 space-y-2.5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <p className="text-[11px] font-bold text-ink-muted uppercase tracking-wider flex items-center gap-1.5">
              <span>📦</span> Sản phẩm đề xuất sẵn có ({products.length}):
            </p>
            {products.length >= 2 && (
              <button
                onClick={handleAddAllToCart}
                disabled={addingAll}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-semibold shadow-xs transition-colors cursor-pointer disabled:opacity-50"
                title="Thêm toàn bộ danh sách sản phẩm này vào giỏ hàng"
              >
                {addingAll ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <ShoppingCart className="h-3.5 w-3.5" />
                )}
                <span>{addingAll ? 'Đang thêm toàn bộ...' : `Thêm tất cả vào giỏ (${products.length} món)`}</span>
              </button>
            )}
          </div>
          <div className="grid gap-2">
            {products.map((prod, idx) => (
              <ProductMiniCard key={idx} product={prod} />
            ))}
          </div>
        </div>
      )}
    </div>
    </MarkdownContentErrorBoundary>
  )
}
