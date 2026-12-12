import React, { useState, useEffect, useRef, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ChevronLeft, ChevronRight, ArrowRight,
  Box, Laptop, Cpu, Bot, HelpCircle,
  Sparkles, CheckCircle2, Flame, Tag
} from 'lucide-react'
import laptopHeroImg from '../../assets/images/laptop_hero.png'
import pcHeroImg from '../../assets/images/pc_hero.png'
import accessoriesHeroImg from '../../assets/images/accessories_hero.png'
import aiBuildLogo from '../../assets/images/ai_build_logo.jpg'
import componentCategoryImg from '../../assets/images/home-hardware/gpu.webp'
import { fetchPublicPromotions } from '../../services/promotion.service.js'
import { useToast } from '../../context/ToastContext.jsx'
import './HeroSlider.css'

const BANNER_SLIDES = [
  {
    id: 'builder',
    badgeIcon: Box,
    badgeText: 'TÍNH NĂNG ĐỘC QUYỀN • 3D SIMULATION',
    title: 'PC Builder 3D Chuẩn Tương Thích',
    subtitle: 'Tự tay ráp case máy tính trong không gian 3 chiều 360°, hệ thống tự động kiểm tra kích thước card đồ họa & công suất nguồn chuẩn xác.',
    features: ['Mô phỏng 3D xoay 360°', 'Tự check kích thước & chân cắm', 'Báo giá & xuất cấu hình'],
    ctaText: 'Trải Nghiệm Ráp PC 3D',
    link: '/builder',
    image: pcHeroImg,
    themeClass: 'theme-builder',
    accentColor: '#38bdf8',
  },
  {
    id: 'laptop',
    badgeIcon: Laptop,
    badgeText: 'SIÊU PHẨM CÔNG NGHỆ • AI WORKSTATION',
    title: 'Laptop Gaming & Đồ Họa Đỉnh Cao',
    subtitle: 'Sở hữu vi xử lý AI mới nhất, card đồ họa NVIDIA RTX 40 Series và màn hình chuẩn màu 100% sRGB cho mọi tác vụ render & gaming.',
    features: ['Màn hình OLED 240Hz', 'Vi xử lý AI thế hệ mới', 'Hỗ trợ trả góp 0%'],
    ctaText: 'Khám Phá Laptop Hot',
    link: '/products?category=laptop',
    image: laptopHeroImg,
    themeClass: 'theme-laptop',
    accentColor: '#c084fc',
  },
  {
    id: 'linhkien',
    badgeIcon: Cpu,
    badgeText: 'CHÍNH HÃNG 100% • BẢO HÀNH ĐẾN 36 THÁNG',
    title: 'Linh Kiện PC & Card Đồ Họa RTX',
    subtitle: 'Nâng cấp dàn máy với GPU RTX 40/50 Series, vi xử lý Intel Gen 14 / AMD Ryzen 7000, RAM DDR5 và tản nhiệt nước AIO cao cấp.',
    features: ['Bảo hành 1 đổi 1 trong 30 ngày', 'Hàng chính hãng 100%', 'Giao hàng hỏa tốc 2H'],
    ctaText: 'Săn Linh Kiện Giá Tốt',
    link: '/products?category=linhkien',
    image: componentCategoryImg,
    themeClass: 'theme-linhkien',
    accentColor: '#34d399',
  },
  {
    id: 'chatbot',
    badgeIcon: Bot,
    badgeText: 'TRỢ LÝ THÔNG MINH • AI CONSULTANT',
    title: 'Tư Vấn Chọn Cấu Hình Cùng Trợ Lý AI',
    subtitle: 'Bạn chưa biết ngân sách của mình ráp được cấu hình nào mạnh nhất? Hãy trao đổi với Trợ lý AI để được tối ưu hóa từng đồng chi phí.',
    features: ['Tối ưu theo đúng mức tiền', 'Đề xuất cấu hình theo nhu cầu', 'Hỗ trợ kỹ thuật 24/7'],
    ctaText: 'Tư Vấn Cùng AI Ngay',
    link: '/chatbot',
    image: aiBuildLogo,
    themeClass: 'theme-ai',
    accentColor: '#60a5fa',
  },
  {
    id: 'quiz',
    badgeIcon: HelpCircle,
    badgeText: 'GỢI Ý THÔNG MINH • SMART SPEC QUIZ',
    title: 'Trắc Nghiệm 30 Giây Chọn Máy Hoàn Hảo',
    subtitle: 'Chỉ cần chọn ngân sách và mục đích chính (học tập, lập trình, đồ họa hay gaming), hệ thống sẽ chọn lọc thiết bị ưng ý nhất cho bạn.',
    features: ['Chỉ 4 câu hỏi đơn giản', 'Khớp 99% nhu cầu sử dụng', 'Tiết kiệm thời gian tìm kiếm'],
    ctaText: 'Làm Trắc Nghiệm Ngay',
    link: '/quiz',
    image: accessoriesHeroImg,
    themeClass: 'theme-quiz',
    accentColor: '#fbbf24',
  },
]

function resolveBannerImage(url) {
  if (!url) return laptopHeroImg
  const lower = String(url).toLowerCase()
  if (lower.includes('builder') || lower.includes('pc') || lower.includes('case')) return pcHeroImg
  if (lower.includes('gpu') || lower.includes('linhkien') || lower.includes('component')) return componentCategoryImg
  if (lower.includes('quiz') || lower.includes('accessories')) return accessoriesHeroImg
  if (lower.includes('ai') || lower.includes('bot')) return aiBuildLogo
  if (url.startsWith('http') || url.startsWith('/') || url.startsWith('data:')) return url
  return laptopHeroImg
}

export default function HeroSlider() {
  const [current, setCurrent] = useState(0)
  const [isPaused, setIsPaused] = useState(false)
  const [slides, setSlides] = useState(BANNER_SLIDES)
  const touchStartX = useRef(0)
  const touchEndX = useRef(0)
  const navigate = useNavigate()
  const { addToast } = useToast()

  const handleCopyCoupon = (e, code) => {
    e.stopPropagation()
    if (!code) return
    if (navigator.clipboard) {
      navigator.clipboard.writeText(code).catch(() => {})
    }
    addToast(`Đã sao chép mã giảm giá: ${code}`, 'success')
  }

  const handleFeatureClick = (e, feat, slide) => {
    e.stopPropagation()
    const lower = String(feat || '').toLowerCase()
    if (lower.includes('voucher') && slide.couponCode) {
      handleCopyCoupon(e, slide.couponCode)
      return
    }
    if (lower.includes('bảo hành')) {
      navigate('/policy/bao-hanh')
      return
    }
    if (lower.includes('giao hàng') || lower.includes('đổi trả') || lower.includes('1 đổi 1')) {
      navigate('/policy/doi-tra')
      return
    }
    if (lower.includes('trả góp')) {
      navigate('/policy/tra-gop')
      return
    }
  }

  useEffect(() => {
    let isMounted = true
    fetchPublicPromotions()
      .then((promos) => {
        if (!isMounted || !Array.isArray(promos) || promos.length === 0) return
        const promoSlides = promos.map((p) => ({
          id: `promo-${p.id}`,
          badgeIcon: Flame,
          badgeText: p.badgeText || 'SIÊU KHUYẾN MÃI • HOT DEAL',
          title: p.title,
          subtitle: p.subtitle || p.description,
          features: [
            p.couponCode ? `Mã Voucher: ${p.couponCode} (-${p.discountPercent}%)` : 'Ưu đãi cực sâu',
            'Chính hãng 100% • Bảo hành đến 36 tháng',
            'Giao hàng hỏa tốc 2H toàn quốc',
          ],
          ctaText: p.ctaText || 'Săn Deal Ngay',
          link: p.ctaLink || '/products',
          image: resolveBannerImage(p.imageUrl),
          themeClass: p.themeClass || 'theme-fire',
          accentColor: p.accentColor || '#f43f5e',
          couponCode: p.couponCode,
          discountPercent: p.discountPercent,
          isPromotion: true,
        }))
        setSlides([...promoSlides, ...BANNER_SLIDES])
      })
      .catch((err) => {
        console.warn('[HeroSlider] Dynamic promotions fetch failed:', err)
      })
    return () => {
      isMounted = false
    }
  }, [])

  const total = slides.length

  const nextSlide = useCallback(() => {
    setCurrent(prev => (prev === total - 1 ? 0 : prev + 1))
  }, [total])

  const prevSlide = useCallback(() => {
    setCurrent(prev => (prev === 0 ? total - 1 : prev - 1))
  }, [total])

  const goToSlide = (index) => {
    setCurrent(index)
  }

  // Tự động chạy banner mỗi 5 giây, tạm dừng khi rê chuột vào
  useEffect(() => {
    if (isPaused) return
    const interval = setInterval(() => {
      nextSlide()
    }, 5000)
    return () => clearInterval(interval)
  }, [isPaused, nextSlide])

  // Xử lý vuốt trên thiết bị di động
  const handleTouchStart = (e) => {
    touchStartX.current = e.touches[0].clientX
  }

  const handleTouchMove = (e) => {
    touchEndX.current = e.touches[0].clientX
  }

  const handleTouchEnd = () => {
    const diff = touchStartX.current - touchEndX.current
    if (Math.abs(diff) > 50) {
      if (diff > 0) {
        nextSlide()
      } else {
        prevSlide()
      }
    }
  }

  // Nhấn vào slide để điều hướng hoặc kích hoạt tính năng
  const handleSlideClick = (slide) => {
    if (slide.id === 'chatbot') {
      window.dispatchEvent(new Event('open-chat-widget'))
      return
    }
    navigate(slide.link)
  }

  const currentSlide = slides[current] || slides[0]

  return (
    <div
      className="hero-slider-wrapper"
      onMouseEnter={() => setIsPaused(true)}
      onMouseLeave={() => setIsPaused(false)}
      onTouchStart={handleTouchStart}
      onTouchMove={handleTouchMove}
      onTouchEnd={handleTouchEnd}
      role="region"
      aria-roledescription="carousel"
      aria-label="Banner nổi bật"
    >
      <div className="hero-slider-track">
        {slides.map((slide, index) => {
          const isActive = index === current
          const BadgeIcon = slide.badgeIcon

          return (
            <div
              key={slide.id}
              className={`hero-slide-item ${slide.themeClass} ${isActive ? 'is-active' : ''}`}
              onClick={() => handleSlideClick(slide)}
              role="group"
              aria-roledescription="slide"
              aria-label={`${index + 1} trên ${total}: ${slide.title}`}
              aria-hidden={!isActive}
              tabIndex={isActive ? 0 : -1}
              onKeyDown={(e) => {
                if (e.key === 'Enter') handleSlideClick(slide)
                if (e.key === 'ArrowRight') nextSlide()
                if (e.key === 'ArrowLeft') prevSlide()
              }}
            >
              {/* Nền gradient và họa tiết mạng lưới */}
              <div className="hero-slide-ambient" aria-hidden="true" />
              <div className="hero-slide-grid-overlay" aria-hidden="true" />

              <div className="hero-slide-content">
                <div className="hero-slide-text">
                  <div className="hero-slide-badge">
                    <BadgeIcon className="hero-badge-icon" aria-hidden="true" />
                    <span>{slide.badgeText}</span>
                  </div>

                  <h2 className="hero-slide-title">{slide.title}</h2>
                  <p className="hero-slide-desc">{slide.subtitle}</p>

                  {slide.couponCode && (
                    <div
                      className="hero-coupon-pill"
                      title="Nhấn để copy mã giảm giá"
                      onClick={(e) => handleCopyCoupon(e, slide.couponCode)}
                    >
                      <span>🎟️ Voucher:</span>
                      <span className="hero-coupon-code">{slide.couponCode}</span>
                      {slide.discountPercent > 0 && <span>(-{slide.discountPercent}%)</span>}
                    </div>
                  )}

                  <div className="hero-slide-features">
                    {slide.features.map((feat, fIdx) => (
                      <span
                        key={fIdx}
                        className="hero-feature-tag"
                        style={{ cursor: 'pointer' }}
                        onClick={(e) => handleFeatureClick(e, feat, slide)}
                      >
                        <CheckCircle2 className="hero-feature-icon" aria-hidden="true" />
                        {feat}
                      </span>
                    ))}
                  </div>

                  <div className="hero-slide-cta-wrap">
                    <button
                      type="button"
                      className="hero-slide-btn"
                      onClick={(e) => {
                        e.stopPropagation()
                        handleSlideClick(slide)
                      }}
                    >
                      <span>{slide.ctaText}</span>
                      <ArrowRight className="hero-btn-arrow" aria-hidden="true" />
                    </button>
                    <span className="hero-slide-hint">Nhấp để khám phá ngay</span>
                  </div>
                </div>

                <div className="hero-slide-visual">
                  <div className="hero-visual-glow" aria-hidden="true" />
                  <img
                    src={slide.image}
                    alt={slide.title}
                    className="hero-visual-img"
                    loading={index === 0 ? 'eager' : 'lazy'}
                  />
                </div>
              </div>
            </div>
          )
        })}
      </div>

      {/* Nút điều hướng trước / sau */}
      <button
        type="button"
        className="hero-slider-nav hero-nav-prev"
        onClick={(e) => {
          e.stopPropagation()
          prevSlide()
        }}
        aria-label="Chuyển về slide trước"
      >
        <ChevronLeft className="hero-nav-icon" aria-hidden="true" />
      </button>

      <button
        type="button"
        className="hero-slider-nav hero-nav-next"
        onClick={(e) => {
          e.stopPropagation()
          nextSlide()
        }}
        aria-label="Chuyển sang slide tiếp theo"
      >
        <ChevronRight className="hero-nav-icon" aria-hidden="true" />
      </button>

      {/* Thanh chỉ báo trang (Indicators) */}
      <div className="hero-slider-dots" role="tablist" aria-label="Chọn slide">
        {slides.map((slide, index) => {
          const isSelected = index === current
          return (
            <button
              key={slide.id}
              type="button"
              className={`hero-slider-dot ${isSelected ? 'is-active' : ''}`}
              onClick={(e) => {
                e.stopPropagation()
                goToSlide(index)
              }}
              role="tab"
              aria-selected={isSelected}
              aria-label={`Đi tới: ${slide.title}`}
            >
              <span className="hero-dot-fill" />
            </button>
          )
        })}
      </div>
    </div>
  )
}
