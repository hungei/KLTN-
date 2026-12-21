import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  BrainCircuit, ChevronRight, Check, RefreshCw, ShoppingCart,
  Eye, ArrowRight, Sparkles, Laptop, Wallet, Feather, Flame, Award
} from 'lucide-react'
import { getProducts } from '../services/product.service.js'
import { useCart } from '../context/CartContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { formatPrice } from '../utils/formatPrice.js'
import { fadeSlideUp, EASE_PREMIUM } from '../utils/motion.js'

import laptopHero from '../assets/images/laptop_hero.png'

const QUIZ_STEPS = [
  {
    id: 'purpose',
    title: 'Mục đích sử dụng chính của bạn?',
    subtitle: 'Chọn tác vụ thường xuyên nhất để AI tối ưu CPU và card đồ họa',
    icon: Laptop,
    options: [
      { id: 'office', label: 'Văn phòng, Kế toán & Học tập online', desc: 'Ưu tiên pin trâu, máy mát, gõ phím êm', badge: 'Tiết kiệm pin' },
      { id: 'code', label: 'Lập trình, CNTT & Kỹ thuật', desc: 'Cần RAM từ 16GB, CPU đa nhân tốc độ cao', badge: 'Hiệu năng cao' },
      { id: 'gaming', label: 'Chơi Game (Esport, AAA đồ họa cao)', desc: 'Cần GPU rời RTX, màn hình tần số quét 144Hz+', badge: 'Gaming đỉnh' },
      { id: 'creator', label: 'Thiết kế đồ họa, Render 3D & Video 4K', desc: 'Màn hình màu chuẩn 100% sRGB/DCI-P3, GPU mạnh', badge: 'Chuẩn màu sắc' },
    ]
  },
  {
    id: 'budget',
    title: 'Khoảng ngân sách dự kiến của bạn?',
    subtitle: 'AI sẽ lọc các model có cấu hình tốt nhất trong tầm giá',
    icon: Wallet,
    options: [
      { id: 'b_under15', label: 'Dưới 15 triệu đồng', desc: 'Phân khúc học sinh - sinh viên, tối ưu ngân sách', maxPrice: 15000000 },
      { id: 'b_15to25', label: '15 triệu — 25 triệu đồng', desc: 'Phổ biến nhất, hiệu năng vượt trội và bền bỉ', minPrice: 15000000, maxPrice: 25000000 },
      { id: 'b_25to35', label: '25 triệu — 35 triệu đồng', desc: 'Cận cao cấp, cấu hình mạnh mẽ, build kim loại', minPrice: 25000000, maxPrice: 35000000 },
      { id: 'b_above35', label: 'Trên 35 triệu đồng', desc: 'Flagship cao cấp nhất, linh kiện đỉnh nóc công nghệ', minPrice: 35000000 },
    ]
  },
  {
    id: 'mobility',
    title: 'Mức độ di chuyển & Kích thước máy?',
    subtitle: 'Cân bằng giữa trọng lượng gọn nhẹ và diện tích hiển thị',
    icon: Feather,
    options: [
      { id: 'light', label: 'Mỏng nhẹ linh hoạt (13 - 14 inch, dưới 1.4kg)', desc: 'Dễ dàng bỏ balo, mang đi học, công tác cafe cả ngày' },
      { id: 'standard', label: 'Tiêu chuẩn cân đối (15.6 inch, khoảng 1.7 - 2kg)', desc: 'Không gian làm việc rộng rãi, có bàn phím số numpad' },
      { id: 'large', label: 'Màn hình lớn tối đa (16 - 17 inch tản nhiệt khủng)', desc: 'Thay thế máy bàn, tản nhiệt buồng hơi to' },
    ]
  },
  {
    id: 'brand',
    title: 'Thương hiệu bạn yêu thích hoặc tin tưởng?',
    subtitle: 'Hỗ trợ bảo hành chính hãng toàn quốc 12 - 24 tháng',
    icon: Award,
    options: [
      { id: 'any', label: 'Thương hiệu nào cũng được (Chọn cấu hình tốt nhất)', desc: 'AI sẽ so sánh hiệu năng / giá thành tốt nhất cho bạn' },
      { id: 'asus_lenovo', label: 'ASUS (ROG / Zenbook) hoặc Lenovo (Legion / ThinkPad)', desc: 'Thiết kế hiện đại, tản nhiệt tốt, bảo hành uy tín' },
      { id: 'dell_hp', label: 'Dell (Inspiron / XPS) hoặc HP (Victus / Envy)', desc: 'Độ bền bỉ cơ học cao, thiết kế trang nhã doanh nhân' },
      { id: 'apple', label: 'Apple MacBook (M1 / M2 / M3)', desc: 'Hệ điều hành macOS, màn hình Retina, pin bền cả ngày' },
    ]
  }
]

export default function Quiz() {
  const { add } = useCart()
  const { addToast } = useToast()

  const [currentStep, setCurrentStep] = useState(0)
  const [answers, setAnswers] = useState({})
  const [isAnalyzing, setIsAnalyzing] = useState(false)
  const [recommendations, setRecommendations] = useState(null)
  const [allProducts, setAllProducts] = useState([])

  useEffect(() => {
    getProducts({ category: 'laptop' })
      .then((res) => {
        const list = Array.isArray(res) ? res : (Array.isArray(res?.items) ? res.items : [])
        setAllProducts(list)
      })
      .catch(() => {})
  }, [])

  const handleSelectOption = (stepId, optionId) => {
    const nextAnswers = { ...answers, [stepId]: optionId }
    setAnswers(nextAnswers)

    if (currentStep < QUIZ_STEPS.length - 1) {
      setCurrentStep(s => s + 1)
    } else {
      // Finished all questions -> Run AI Analysis
      computeRecommendations(nextAnswers)
    }
  }

  const extractScreenInches = (product) => {
    const attrs = product?.technicalAttributes || {}
    const screenText = [
      attrs.screen,
      attrs.display,
      attrs.screen_size,
      attrs.monitor_size,
      product?.name,
      product?.description,
    ]
      .filter(Boolean)
      .join(' ')
    const match = screenText.match(/\b(1[1-8](?:\.[0-9])?)\s*(?:"|''|″|inch|in\b)/i)
    if (match) return parseFloat(match[1])
    // Fallback for common laptop naming like "15.6 FHD" or "14 OLED"
    const fallback = screenText.match(/\b(13\.3|13\.4|13\.6|14\.0|14\.2|14\.5|15\.3|15\.6|16\.0|16\.1|17\.3)\b/)
    return fallback ? parseFloat(fallback[1]) : null
  }

  const matchesMobility = (inches, mobility) => {
    if (!inches || !mobility) return null
    if (mobility === 'light') return inches <= 14.5
    if (mobility === 'standard') return inches > 14.5 && inches <= 15.8
    if (mobility === 'large') return inches >= 15.9
    return null
  }

  const matchesBrand = (product, brandChoice) => {
    if (!brandChoice || brandChoice === 'any') return true
    const text = `${product?.brand || ''} ${product?.name || ''}`.toLowerCase()
    if (brandChoice === 'apple') return /apple|macbook/.test(text)
    if (brandChoice === 'asus_lenovo') return /asus|rog|zenbook|vivobook|tuf|lenovo|legion|thinkpad|ideapad|loq/.test(text)
    if (brandChoice === 'dell_hp') return /\bdell\b|inspiron|xps|latitude|vostro|\bhp\b|victus|envy|pavilion|omen|probook|elitebook/.test(text)
    return true
  }

  const computeRecommendations = (ans) => {
    setIsAnalyzing(true)
    setTimeout(() => {
      // Strictly filter real laptops only (never mix mice, keyboards, monitors, software, or PC parts)
      const laptops = allProducts.filter((p) => {
        const cat = String(p.category || '').toLowerCase()
        const comp = String(p.componentType || '').toLowerCase()
        const name = String(p.name || '').toLowerCase()
        const price = Number(p.price || 0)
        if (price < 3000000) return false
        if (cat === 'laptop' || comp === 'laptop') return true
        return /\b(laptop|macbook|thinkpad|zenbook|vivobook|ideapad|legion|rog|victus|inspiron|pavilion|nitro|katana|cyborg)\b/.test(name)
      })

      const budgetOpt = QUIZ_STEPS[1].options.find((o) => o.id === ans.budget)
      const minP = budgetOpt?.minPrice ?? 0
      const maxP = budgetOpt?.maxPrice ?? Infinity

      const scored = laptops.map((laptop) => {
        const price = Number(laptop.price || 0)
        const attrs = laptop.technicalAttributes || {}
        const name = (laptop.name || '').toLowerCase()
        const desc = (laptop.description || '').toLowerCase()
        const specsText = `${name} ${desc} ${JSON.stringify(attrs).toLowerCase()}`
        const inches = extractScreenInches(laptop)
        const reasons = []

        // 1. Budget (weight: 35 pts)
        let budgetScore = 0
        const inBudget = price >= minP && price <= maxP
        if (inBudget) {
          budgetScore = 35
          reasons.push('Đúng ngân sách')
        } else {
          const dist = price < minP ? (minP - price) / Math.max(minP, 1) : (price - maxP) / Math.max(maxP, 1)
          if (dist <= 0.15) {
            budgetScore = 18
            reasons.push('Sát ngân sách')
          } else if (dist <= 0.30) {
            budgetScore = 5
          } else {
            budgetScore = -25
          }
        }

        // 2. Screen size / Mobility (weight: 25 pts)
        let mobilityScore = 0
        const mobMatch = matchesMobility(inches, ans.mobility)
        if (mobMatch === true) {
          mobilityScore = 25
          reasons.push(`Màn ${inches}"`)
        } else if (mobMatch === false) {
          mobilityScore = -20
        } else {
          // Unknown screen size -> slight heuristic from keywords
          if (ans.mobility === 'light' && /ultrabook|air|slim|mỏng nhẹ|zenbook|swift/.test(specsText)) mobilityScore = 14
          else if (ans.mobility === 'large' && /16|17|rog|legion|predator|raider/.test(specsText)) mobilityScore = 14
          else mobilityScore = 6
        }

        // 3. Purpose / Hardware fit (weight: 25 pts)
        let purposeScore = 0
        const hasDiscreteGpu = /\b(rtx|gtx|rx\s*[567]\d{3}|radeon\s*rx|quadro|arc\s*a)\b/.test(specsText)
        const has16GbPlus = /\b(16\s*gb|24\s*gb|32\s*gb|64\s*gb)\b/.test(specsText)
        const hasHighCpu = /\b(i7|i9|ultra\s*[79]|ryzen\s*[79]|m[234]\s*(pro|max)?)\b/.test(specsText)
        const hasCreatorDisplay = /\b(oled|2\.8k|3k|4k|retina|100%\s*srgb|dci-p3|proart|creator|studio)\b/.test(specsText)

        if (ans.purpose === 'gaming') {
          if (hasDiscreteGpu) { purposeScore += 18; reasons.push('Có GPU rời') }
          else purposeScore -= 15
          if (/\b(gaming|144hz|165hz|240hz|rog|tuf|legion|loq|nitro|victus|katana|cyborg|msi)\b/.test(specsText)) purposeScore += 7
        } else if (ans.purpose === 'creator') {
          if (hasDiscreteGpu) purposeScore += 13
          if (hasCreatorDisplay) { purposeScore += 12; reasons.push('Màn chuẩn màu') }
          else if (has16GbPlus) purposeScore += 6
          if (!hasDiscreteGpu && !hasCreatorDisplay) purposeScore -= 10
        } else if (ans.purpose === 'code') {
          if (has16GbPlus) { purposeScore += 13; reasons.push('RAM ≥ 16GB') }
          if (hasHighCpu) purposeScore += 12
          else if (/\b(i5|ryzen\s*5|ultra\s*5|m1|m2|m3)\b/.test(specsText)) purposeScore += 7
        } else if (ans.purpose === 'office') {
          if (!hasDiscreteGpu) purposeScore += 12
          if (/\b(office|văn phòng|mỏng nhẹ|air|zenbook|vivobook|inspiron|modern|swift|thinkpad|ideapad)\b/.test(specsText)) purposeScore += 13
          else purposeScore += 8
        }

        // 4. Brand (weight: 15 pts)
        let brandScore = 0
        const brandOk = matchesBrand(laptop, ans.brand)
        if (ans.brand === 'any') {
          brandScore = 10
        } else if (brandOk) {
          brandScore = 15
          reasons.push('Đúng thương hiệu')
        } else {
          brandScore = -18
        }

        const stockBonus = (laptop.stock ?? 0) > 0 ? 4 : -10
        const rawScore = 15 + budgetScore + mobilityScore + purposeScore + brandScore + stockBonus
        const matchPercent = Math.min(99, Math.max(40, Math.round(rawScore)))

        return {
          product: laptop,
          matchPercent,
          inBudget,
          mobMatch: mobMatch === true,
          brandOk,
          inches,
          reasons: reasons.slice(0, 3),
        }
      })

      // Sort strictly: prioritize laptops matching budget & brand & screen first, then by score
      scored.sort((a, b) => {
        if (b.matchPercent !== a.matchPercent) return b.matchPercent - a.matchPercent
        if (a.inBudget !== b.inBudget) return a.inBudget ? -1 : 1
        if (a.mobMatch !== b.mobMatch) return a.mobMatch ? -1 : 1
        return (b.product.stock ?? 0) - (a.product.stock ?? 0)
      })

      setRecommendations(scored.slice(0, 3))
      setIsAnalyzing(false)
    }, 600)
  }

  const handleReset = () => {
    setCurrentStep(0)
    setAnswers({})
    setRecommendations(null)
  }

  const handleAddToCart = (product) => {
    add(product, 1)
    addToast(`Đã thêm "${product.name}" vào giỏ hàng`, 'success')
  }

  const stepData = QUIZ_STEPS[currentStep]
  const StepIcon = stepData?.icon || Sparkles

  return (
    <div className="page-container py-10 max-w-4xl mx-auto space-y-8">
      {/* Top Banner */}
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: EASE_PREMIUM }}
        className="text-center space-y-3"
      >
        <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200 dark:border-indigo-800/80 bg-indigo-50 dark:bg-indigo-950/60 px-3.5 py-1 text-xs font-bold text-indigo-700 dark:text-indigo-300 shadow-xs">
          <BrainCircuit className="h-3.5 w-3.5" /> Khảo sát Cấu hình Thông minh
        </div>
        <h1 className="text-3xl sm:text-4xl font-black text-slate-900 dark:text-white tracking-tight">
          Gợi Ý Laptop Chuẩn Nhu Cầu
        </h1>
        <p className="text-slate-600 dark:text-slate-300 text-sm sm:text-base max-w-xl mx-auto leading-relaxed">
          Trả lời 4 câu hỏi nhanh trong 30 giây để tìm ra các mẫu laptop phù hợp nhất với ngân sách, công việc và mục đích sử dụng của bạn.
        </p>
      </motion.div>

      {/* Analyzing Animation State */}
      {isAnalyzing && (
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          className="card p-12 text-center bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 shadow-sm space-y-6"
        >
          <div className="relative mx-auto flex h-20 w-20 items-center justify-center rounded-3xl bg-indigo-600 text-white shadow-lg shadow-indigo-500/20">
            <BrainCircuit className="h-10 w-10 animate-pulse" />
          </div>
          <div className="space-y-2">
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">Đang phân tích và đối chiếu cấu hình...</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md mx-auto">
              Đang đối chiếu mức ngân sách, hiệu năng CPU/GPU, màn hình và chính sách bảo hành chính hãng tại AI BUILD
            </p>
          </div>
          <div className="flex justify-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full bg-indigo-600 animate-bounce" style={{ animationDelay: '0ms' }} />
            <span className="h-2.5 w-2.5 rounded-full bg-indigo-600 animate-bounce" style={{ animationDelay: '150ms' }} />
            <span className="h-2.5 w-2.5 rounded-full bg-indigo-600 animate-bounce" style={{ animationDelay: '300ms' }} />
          </div>
        </motion.div>
      )}

      {/* Questionnaire Form */}
      {!isAnalyzing && !recommendations && (
        <div className="card p-6 sm:p-8 bg-white dark:bg-slate-900 border border-slate-200/90 dark:border-slate-800 shadow-sm space-y-6">
          {/* Progress bar */}
          <div className="space-y-2">
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500 dark:text-slate-400">
              <span>Bước {currentStep + 1} / {QUIZ_STEPS.length}</span>
              <span className="text-indigo-600 dark:text-indigo-400 font-bold">{Math.round(((currentStep + 1) / QUIZ_STEPS.length) * 100)}% Hoàn thành</span>
            </div>
            <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div
                className="h-full bg-indigo-600 transition-all duration-300 rounded-full"
                style={{ width: `${((currentStep + 1) / QUIZ_STEPS.length) * 100}%` }}
              />
            </div>
          </div>

          {/* Current Question */}
          <div className="border-b border-slate-100 dark:border-slate-800 pb-4">
            <div className="flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-100 dark:border-indigo-800/60 text-indigo-600 dark:text-indigo-400">
                <StepIcon className="h-6 w-6" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-slate-900 dark:text-white tracking-tight">{stepData.title}</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">{stepData.subtitle}</p>
              </div>
            </div>
          </div>

          {/* Options Grid */}
          <div className="grid gap-3 sm:grid-cols-2">
            {stepData.options.map(opt => {
              const isSelected = answers[stepData.id] === opt.id
              return (
                <button
                  key={opt.id}
                  onClick={() => handleSelectOption(stepData.id, opt.id)}
                  className={`flex flex-col text-left p-4 rounded-2xl border transition-all cursor-pointer relative group ${
                    isSelected
                      ? 'border-indigo-600 bg-indigo-50/50 dark:bg-indigo-950/40 ring-2 ring-indigo-200 dark:ring-indigo-900 shadow-sm'
                      : 'border-slate-200 dark:border-slate-700/80 bg-white dark:bg-slate-800/80 hover:border-indigo-300 dark:hover:border-indigo-500 hover:bg-slate-50/70 dark:hover:bg-slate-800'
                  }`}
                >
                  {opt.badge && (
                    <span className="badge badge-brand text-[10px] w-fit mb-2">{opt.badge}</span>
                  )}
                  <div className="flex items-start justify-between gap-2 mb-1">
                    <span className="text-sm font-bold text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
                      {opt.label}
                    </span>
                    <div className={`h-5 w-5 rounded-full border flex items-center justify-center shrink-0 mt-0.5 ${
                      isSelected ? 'border-indigo-600 bg-indigo-600 text-white' : 'border-slate-300 dark:border-slate-600'
                    }`}>
                      {isSelected && <Check className="h-3 w-3 stroke-[3]" />}
                    </div>
                  </div>
                  <span className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">{opt.desc}</span>
                </button>
              )
            })}
          </div>

          {/* Previous step button */}
          {currentStep > 0 && (
            <div className="pt-2">
              <button
                onClick={() => setCurrentStep(s => s - 1)}
                className="btn btn-ghost text-xs text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white"
              >
                ← Quay lại câu trước
              </button>
            </div>
          )}
        </div>
      )}

      {/* Results View */}
      {!isAnalyzing && recommendations && (
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: EASE_PREMIUM }}
          className="space-y-8"
        >
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-2xl bg-indigo-50/80 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-800/80 p-6">
            <div className="flex items-center gap-3.5">
              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-600 text-white shadow-md shadow-indigo-500/20">
                <Sparkles className="h-6 w-6" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">Kết quả Phân Tích Cấu Hình Phù Hợp</h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">Đã chọn ra 3 dòng máy tối ưu nhất dựa trên câu trả lời của bạn</p>
              </div>
            </div>

            <button
              onClick={handleReset}
              className="btn btn-outline text-xs self-start sm:self-auto bg-white dark:bg-slate-900"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Làm lại khảo sát
            </button>
          </div>

          {/* Recommended Cards */}
          <div className="grid gap-6 md:grid-cols-3">
            {recommendations.map(({ product, matchPercent, inches, reasons = [] }, idx) => {
              const inStock = (product.stock ?? 0) > 0
              const isBest = idx === 0
              const screenDisplay = product.technicalAttributes?.screen || product.technicalAttributes?.display || (inches ? `${inches} inch` : null)
              return (
                <div
                  key={product.id}
                  className={`rounded-2xl border bg-white dark:bg-slate-900 p-5 shadow-sm flex flex-col relative transition-all hover:shadow-md ${
                    isBest ? 'border-indigo-500 ring-2 ring-indigo-200 dark:ring-indigo-900/60' : 'border-slate-200/90 dark:border-slate-800'
                  }`}
                >
                  {/* Match pill */}
                  <div className="flex items-center justify-between gap-2 mb-3">
                    <span className={`badge ${isBest ? 'badge-brand font-bold text-xs' : 'badge-neutral text-[11px]'}`}>
                      <Flame className="h-3 w-3 text-amber-500" />
                      {matchPercent}% Phù hợp
                    </span>
                    {isBest && (
                      <span className="badge badge-success text-[10px]">Lựa chọn #1</span>
                    )}
                  </div>

                  {reasons.length > 0 && (
                    <div className="flex flex-wrap gap-1 mb-3">
                      {reasons.map((r) => (
                        <span
                          key={r}
                          className="inline-flex items-center rounded-md bg-emerald-50 dark:bg-emerald-950/50 border border-emerald-200/80 dark:border-emerald-800/60 px-2 py-0.5 text-[10px] font-semibold text-emerald-700 dark:text-emerald-300"
                        >
                          ✓ {r}
                        </span>
                      ))}
                    </div>
                  )}

                  {/* Image */}
                  <div className="h-40 w-full flex items-center justify-center bg-slate-50 dark:bg-slate-800/50 rounded-xl p-3 mb-4">
                    <img
                      src={product.imageUrls?.[0] || laptopHero}
                      alt={product.name}
                      className="max-h-full max-w-full object-contain"
                    />
                  </div>

                  {/* Name & specs */}
                  <h3 className="font-bold text-sm text-slate-900 dark:text-white line-clamp-2 leading-snug mb-2 flex-1">
                    {product.name}
                  </h3>

                  <div className="mb-4">
                    <div className="text-xl font-black text-indigo-600 dark:text-indigo-400 tracking-tight">
                      {formatPrice(product.price)}
                    </div>
                    {product.original_price && product.original_price > product.price && (
                      <div className="text-xs text-slate-400 dark:text-slate-500 line-through">
                        {formatPrice(product.original_price)}
                      </div>
                    )}
                  </div>

                  <div className="space-y-1.5 text-xs text-slate-500 dark:text-slate-400 mb-4 border-t border-slate-100 dark:border-slate-800 pt-3">
                    {screenDisplay && (
                      <p className="truncate"><strong>Màn hình:</strong> {screenDisplay}</p>
                    )}
                    {product.technicalAttributes?.cpu && (
                      <p className="truncate"><strong>CPU:</strong> {product.technicalAttributes.cpu}</p>
                    )}
                    {product.technicalAttributes?.ram && (
                      <p className="truncate"><strong>RAM:</strong> {product.technicalAttributes.ram}</p>
                    )}
                    {product.technicalAttributes?.gpu && (
                      <p className="truncate"><strong>VGA:</strong> {product.technicalAttributes.gpu}</p>
                    )}
                  </div>

                  {/* Actions */}
                  <div className="space-y-2 mt-auto">
                    <button
                      onClick={() => handleAddToCart(product)}
                      disabled={!inStock}
                      className="btn btn-primary w-full text-xs py-2.5 justify-center shadow-md disabled:opacity-40"
                    >
                      <ShoppingCart className="h-3.5 w-3.5" />
                      {inStock ? 'Thêm vào giỏ' : 'Tạm hết hàng'}
                    </button>
                    <Link
                      to={`/products/${product.id}`}
                      className="btn btn-outline w-full text-xs py-2 justify-center"
                    >
                      <Eye className="h-3.5 w-3.5" /> Xem chi tiết
                    </Link>
                  </div>
                </div>
              )
            })}
          </div>

          <div className="text-center pt-4">
            <Link to="/products" className="btn btn-outline text-xs">
              Xem tất cả laptop khác trong kho <ArrowRight className="h-3.5 w-3.5 ml-1" />
            </Link>
          </div>
        </motion.div>
      )}
    </div>
  )
}
