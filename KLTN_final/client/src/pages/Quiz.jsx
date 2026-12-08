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
    getProducts().then(res => setAllProducts(Array.isArray(res) ? res : [])).catch(() => {})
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

  const computeRecommendations = (ans) => {
    setIsAnalyzing(true)
    setTimeout(() => {
      const laptops = allProducts.filter(p => p.category === 'laptop' || !p.componentType)
      const budgetOpt = QUIZ_STEPS[1].options.find(o => o.id === ans.budget)

      // Score each laptop based on user's choices
      const scored = laptops.map(laptop => {
        let score = 70 // Base score

        // Budget scoring
        if (budgetOpt?.minPrice && laptop.price >= budgetOpt.minPrice) score += 15
        if (budgetOpt?.maxPrice && laptop.price <= budgetOpt.maxPrice) score += 15
        if (budgetOpt?.maxPrice && laptop.price > budgetOpt.maxPrice * 1.25) score -= 25

        // Purpose scoring
        const name = (laptop.name || '').toLowerCase()
        const desc = (laptop.description || '').toLowerCase()
        if (ans.purpose === 'gaming') {
          if (name.includes('gaming') || name.includes('rtx') || name.includes('tuf') || name.includes('rog') || name.includes('legion')) {
            score += 20
          }
        } else if (ans.purpose === 'creator') {
          if (name.includes('pro') || name.includes('oled') || name.includes('creator') || name.includes('rtx')) {
            score += 20
          }
        } else if (ans.purpose === 'code') {
          if (desc.includes('16gb') || name.includes('i7') || name.includes('ryzen 7') || name.includes('m2') || name.includes('m3')) {
            score += 15
          }
        } else if (ans.purpose === 'office') {
          if (laptop.price <= 20000000) score += 15
        }

        // Brand scoring
        if (ans.brand === 'apple' && name.includes('macbook')) score += 30
        if (ans.brand === 'asus_lenovo' && (name.includes('asus') || name.includes('lenovo'))) score += 15
        if (ans.brand === 'dell_hp' && (name.includes('dell') || name.includes('hp'))) score += 15

        // Stock bonus
        if ((laptop.stock ?? 0) > 0) score += 5

        // Cap match percentage at 99%
        const matchPercent = Math.min(99, Math.max(68, score))
        return { product: laptop, matchPercent }
      })

      scored.sort((a, b) => b.matchPercent - a.matchPercent)
      setRecommendations(scored.slice(0, 3))
      setIsAnalyzing(false)
    }, 1200)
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
                      : 'border-slate-200 dark:border-slate-700/80 bg-white dark:bg-slate-850 hover:border-indigo-300 dark:hover:border-indigo-700 hover:bg-slate-50/70 dark:hover:bg-slate-800/60'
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
            {recommendations.map(({ product, matchPercent }, idx) => {
              const inStock = (product.stock ?? 0) > 0
              const isBest = idx === 0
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
