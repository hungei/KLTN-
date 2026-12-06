import React, { useState, useEffect } from 'react'
import { createPortal } from 'react-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  X, Gift, Tag, Sparkles, Copy, CheckCircle2, ArrowRight,
  Coins, Package, TicketPercent
} from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useToast } from '../../context/ToastContext.jsx'
import { useAuth } from '../../context/AuthContext.jsx'
import { getActiveCoupons } from '../../services/coupon.service.js'
import { formatPrice } from '../../utils/formatPrice.js'
import api from '../../services/api.js'

/**
 * 8 Ô Phần Thưởng Thực Tiễn trên Vòng Quay May Mắn:
 * Kết hợp đầy đủ 3 nhóm nghiệp vụ thương mại điện tử máy tính / công nghệ:
 * 1. Voucher giảm giá theo tầng đơn hàng (NEWUSER -5%, GEAR15 -15%, LAPTOP10 -10%, SUMMER20 -20%, PCBUILD12 -12%)
 * 2. Quà tặng hiện vật đính kèm đơn hàng (Lót chuột Gaming XXL, Bộ vệ sinh Laptop + Keo tản nhiệt MX-6)
 * 3. Điểm thưởng tích lũy cộng trực tiếp vào tài khoản khách hàng (+50 Điểm = 50.000 ₫, +100 Điểm = 100.000 ₫)
 */
const WHEEL_PRIZES = [
  {
    id: 'NEWUSER',
    type: 'coupon',
    code: 'NEWUSER',
    shortLabel: 'VOUCHER 5%',
    subLabel: 'Mọi đơn 0đ',
    title: 'Voucher Tân Thủ Giảm 5% (Mã: NEWUSER)',
    description: 'Giảm ngay 5% cho mọi đơn hàng, không yêu cầu giá trị đơn tối thiểu.',
    color: '#2563eb',
  },
  {
    id: 'GIFT_PAD_XXL',
    type: 'gift',
    code: 'GIFT-PADXXL',
    shortLabel: 'LÓT CHUỘT XXL',
    subLabel: 'Quà hiện vật',
    title: 'Quà Tặng: Lót Chuột Gaming RGB Size XXL (800×300mm)',
    description: 'Tặng kèm miễn phí 100% trong kiện hàng khi đặt mua bất kỳ đơn hàng Laptop, PC hoặc Gear.',
    color: '#059669',
  },
  {
    id: 'LAPTOP10',
    type: 'coupon',
    code: 'LAPTOP10',
    shortLabel: 'GIẢM 10%',
    subLabel: 'Đơn từ 5Tr',
    title: 'Voucher Laptop & Màn Hình Giảm 10% (Mã: LAPTOP10)',
    description: 'Giảm 10% cho đơn hàng Laptop, PC hoặc Màn hình từ 5.000.000 ₫.',
    color: '#7c3aed',
  },
  {
    id: 'POINTS_50',
    type: 'points',
    code: 'PTS50',
    points: 50,
    shortLabel: '+50 ĐIỂM',
    subLabel: 'Trị giá 50.000₫',
    title: 'Thưởng +50 Điểm Tích Lũy (Trị giá 50.000 ₫)',
    description: 'Đã cộng 50 điểm vào tài khoản — dùng để giảm trực tiếp 50.000 ₫ cho đơn hàng tiếp theo của bạn.',
    color: '#d97706',
  },
  {
    id: 'GEAR15',
    type: 'coupon',
    code: 'GEAR15',
    shortLabel: 'GEAR -15%',
    subLabel: 'Đơn từ 1Tr',
    title: 'Voucher Gaming Gear & Linh Kiện Giảm 15% (Mã: GEAR15)',
    description: 'Giảm 15% cho đơn hàng Chuột, Bàn phím, Tai nghe, RAM, SSD từ 1.000.000 ₫.',
    color: '#e11d48',
  },
  {
    id: 'GIFT_CLEAN_KIT',
    type: 'gift',
    code: 'GIFT-MX6KIT',
    shortLabel: 'KEO MX-6 + KIT',
    subLabel: 'Quà phụ kiện',
    title: 'Quà Tặng: Bộ Vệ Sinh 5-in-1 & Keo Tản Nhiệt Arctic MX-6',
    description: 'Bộ quà tặng bảo dưỡng tản nhiệt thực tế đính kèm trực tiếp vào phiếu xuất kho đơn hàng của bạn.',
    color: '#0d9488',
  },
  {
    id: 'PCBUILD12',
    type: 'coupon',
    code: 'PCBUILD12',
    shortLabel: 'BUILD PC -12%',
    subLabel: 'Đơn từ 15Tr',
    title: 'Voucher Build PC 3D Trọn Bộ Giảm 12% (Mã: PCBUILD12)',
    description: 'Giảm 12% khi đặt mua cấu hình PC lắp ráp hoặc Laptop Gaming từ 15.000.000 ₫.',
    color: '#4f46e5',
  },
  {
    id: 'SUMMER20',
    type: 'coupon',
    code: 'SUMMER20',
    shortLabel: 'SIÊU VOUCHER',
    subLabel: 'Giảm 20%',
    title: 'Siêu Voucher Flagship Giảm 20% (Mã: SUMMER20)',
    description: 'Giảm tới 20% cho đơn hàng từ 10.000.000 ₫ trên toàn hệ thống.',
    color: '#db2777',
  },
]

function polarToCartesian(cx, cy, r, angleDeg) {
  const rad = ((angleDeg - 90) * Math.PI) / 180.0
  return {
    x: cx + r * Math.cos(rad),
    y: cy + r * Math.sin(rad),
  }
}

function createSlicePath(cx, cy, r, startAngle, endAngle) {
  const start = polarToCartesian(cx, cy, r, endAngle)
  const end = polarToCartesian(cx, cy, r, startAngle)
  const largeArcFlag = endAngle - startAngle <= 180 ? '0' : '1'
  return ['M', cx, cy, 'L', start.x, start.y, 'A', r, r, 0, largeArcFlag, 0, end.x, end.y, 'Z'].join(' ')
}

export default function SpinWheelModal({ isOpen, onClose }) {
  const [spinning, setSpinning] = useState(false)
  const [rotation, setRotation] = useState(0)
  const [wonPrize, setWonPrize] = useState(null)
  const [activeTab, setActiveTab] = useState('wheel') // 'wheel' | 'catalog'
  const [prizes, setPrizes] = useState(WHEEL_PRIZES)
  const [dbCoupons, setDbCoupons] = useState([])
  const [maxSpinsPerUser, setMaxSpinsPerUser] = useState(3)
  const [userSpinsUsed, setUserSpinsUsed] = useState(0)
  const [userSpinsRemaining, setUserSpinsRemaining] = useState(3)
  const [wheelEnabled, setWheelEnabled] = useState(true)
  const [myRewards, setMyRewards] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('laptopai_my_rewards') || '[]')
    } catch {
      return []
    }
  })

  const { addToast } = useToast()
  const { user, setUser } = useAuth()
  const navigate = useNavigate()

  const loadWheelAndWallet = async () => {
    try {
      const [wheelRes, couponsRes] = await Promise.all([
        api.get('/coupons/spin-wheel').then((r) => r.data).catch(() => null),
        getActiveCoupons().catch(() => []),
      ])
      if (Array.isArray(couponsRes)) {
        setDbCoupons(couponsRes)
      }
      if (wheelRes) {
        if (Array.isArray(wheelRes.prizes) && wheelRes.prizes.length > 0) {
          setPrizes(wheelRes.prizes)
        }
        if (wheelRes.config) {
          setMaxSpinsPerUser(Number(wheelRes.config.maxSpinsPerUser ?? 3))
          setWheelEnabled(Boolean(wheelRes.config.isEnabled ?? true))
        }
        setUserSpinsUsed(Number(wheelRes.userSpinsUsed ?? 0))
        setUserSpinsRemaining(Number(wheelRes.userSpinsRemaining ?? 0))
        if (Array.isArray(wheelRes.myWallet)) {
          setMyRewards(wheelRes.myWallet)
          localStorage.setItem('laptopai_my_rewards', JSON.stringify(wheelRes.myWallet))
        }
      }
    } catch {
      // Fallback sang danh sách mặc định
    }
  }

  useEffect(() => {
    if (!isOpen) return
    loadWheelAndWallet()

    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && !spinning) onClose()
    }
    document.addEventListener('keydown', handleKeyDown)
    document.body.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = 'unset'
    }
  }, [isOpen, onClose, spinning, user])

  const saveGuestRewardToWallet = (prize) => {
    try {
      const existingIdx = myRewards.findIndex((r) => r.code === prize.code)
      let next = [...myRewards]
      if (existingIdx >= 0) {
        next[existingIdx] = {
          ...next[existingIdx],
          quantity: Number(next[existingIdx].quantity || 1) + 1,
          wonAt: new Date().toISOString(),
        }
      } else {
        next = [{ ...prize, quantity: 1, wonAt: new Date().toISOString() }, ...next]
      }
      setMyRewards(next)
      localStorage.setItem('laptopai_my_rewards', JSON.stringify(next))
      if (prize.type === 'coupon') {
        localStorage.setItem('laptopai_selected_coupon', prize.code)
      } else if (prize.type === 'gift') {
        localStorage.setItem('laptopai_selected_gift', JSON.stringify(prize))
      }
    } catch {
      // ignore storage errors
    }
  }

  const handleSpin = async () => {
    if (spinning) return
    if (!wheelEnabled) {
      addToast?.('Vòng quay may mắn hiện đang tạm đóng bởi Quản trị viên.', 'warning')
      return
    }
    if (userSpinsRemaining <= 0) {
      addToast?.(`Bạn đã sử dụng hết số lượt quay cho phép (${userSpinsUsed}/${maxSpinsPerUser} lượt).`, 'warning')
      return
    }

    const activePrizes = prizes.length > 0 ? prizes : WHEEL_PRIZES
    const count = activePrizes.length
    const sliceAngle = 360 / count

    setSpinning(true)
    setWonPrize(null)

    let targetIdx = 0
    let serverData = null

    try {
      const res = await api.post('/coupons/spin')
      serverData = res.data
      targetIdx = Number(serverData?.prizeIndex ?? 0)
    } catch (err) {
      setSpinning(false)
      const msg = err?.response?.data?.detail || 'Không thể thực hiện lượt quay. Vui lòng thử lại.'
      addToast?.(msg, 'warning')
      loadWheelAndWallet()
      return
    }

    const sliceCenter = targetIdx * sliceAngle + sliceAngle / 2
    const extraSpins = (Math.floor(Math.random() * 4) + 6) * 360
    const currentMod = ((rotation % 360) + 360) % 360
    const delta = (360 - sliceCenter - currentMod + 360) % 360
    const nextRotation = rotation + extraSpins + delta

    setRotation(nextRotation)

    setTimeout(() => {
      setSpinning(false)
      const prize = serverData?.prize || activePrizes[targetIdx]
      setWonPrize(prize)

      if (serverData) {
        if (Array.isArray(serverData.prizes)) setPrizes(serverData.prizes)
        if (Array.isArray(serverData.myWallet)) {
          setMyRewards(serverData.myWallet)
          localStorage.setItem('laptopai_my_rewards', JSON.stringify(serverData.myWallet))
        }
        setUserSpinsUsed(Number(serverData.userSpinsUsed ?? userSpinsUsed + 1))
        setUserSpinsRemaining(Number(serverData.userSpinsRemaining ?? Math.max(0, userSpinsRemaining - 1)))
        if (serverData.userPoints !== undefined && setUser) {
          setUser((prev) => (prev ? { ...prev, points: serverData.userPoints } : prev))
        }
        if (prize?.type === 'coupon') {
          localStorage.setItem('laptopai_selected_coupon', prize.code)
        } else if (prize?.type === 'gift') {
          localStorage.setItem('laptopai_selected_gift', JSON.stringify(prize))
        }
        getActiveCoupons().then((list) => Array.isArray(list) && setDbCoupons(list)).catch(() => { })
      } else {
        const nextGuestUsed = userSpinsUsed + 1
        localStorage.setItem('laptopai_guest_spins_used', String(nextGuestUsed))
        setUserSpinsUsed(nextGuestUsed)
        setUserSpinsRemaining(Math.max(0, maxSpinsPerUser - nextGuestUsed))
        saveGuestRewardToWallet(prize)
      }

      addToast?.(`Chúc mừng! Bạn trúng: ${prize.title} — Đã đồng bộ vào Kho Voucher!`, 'success')
    }, 4200)
  }

  const handleUseVoucherNow = (code, giftObj = null) => {
    if (code) {
      navigator.clipboard?.writeText(code)
      localStorage.setItem('laptopai_selected_coupon', code)
    }
    if (giftObj) {
      localStorage.setItem('laptopai_selected_gift', JSON.stringify(giftObj))
    }
    if (addToast) {
      addToast(
        giftObj
          ? `Đã đính kèm "${giftObj.title}" vào đơn hàng của bạn!`
          : `Đã sao chép & chọn mã ${code} cho đơn hàng!`,
        'success'
      )
    }
    onClose()
    navigate('/checkout')
  }

  if (!isOpen) return null

  const activePrizes = prizes.length > 0 ? prizes : WHEEL_PRIZES
  const sliceAngle = 360 / activePrizes.length
  const totalWalletQty = myRewards.reduce((acc, r) => acc + Number(r.quantity || 1), 0)

  const modalContent = (
    <AnimatePresence>
      <div className="fixed inset-0 z-[99999] flex items-center justify-center p-3 sm:p-4 overflow-y-auto">
        {/* Backdrop */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-slate-950/75 backdrop-blur-sm"
          onClick={() => !spinning && onClose()}
        />

        <motion.div
          initial={{ opacity: 0, scale: 0.94, y: 10 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.94, y: 10 }}
          className="relative w-full max-w-lg rounded-3xl bg-white dark:bg-slate-900 p-5 sm:p-6 shadow-2xl z-10 border border-slate-200 dark:border-slate-800 my-auto"
          onClick={(e) => e.stopPropagation()}
        >
          <button
            type="button"
            onClick={onClose}
            disabled={spinning}
            className="absolute right-4 top-4 rounded-full p-2 text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-700 dark:hover:text-white transition-colors disabled:opacity-30 cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>

          {/* Header & Tabs */}
          <div className="text-center mb-4">
            <h2 className="text-xl sm:text-2xl font-black text-indigo-600 dark:text-indigo-400 flex items-center justify-center gap-2">
              <Gift className="h-6 w-6" /> Săn Voucher & Quà Tặng Thực Tế
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Quay trúng tự động đồng bộ số lượng và lưu vào Kho Voucher & Quà Tặng của bạn
            </p>

            {/* Remaining Spins Counter Badge */}
            <div className="mt-2.5 flex items-center justify-center gap-2">
              <span
                className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-extrabold border ${userSpinsRemaining > 0
                  ? 'bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-300 border-amber-300 dark:border-amber-800'
                  : 'bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300 border-rose-300 dark:border-rose-800'
                  }`}
              >
                <Sparkles className="h-3.5 w-3.5" />
                <span>
                  Lượt quay còn lại: <b>{userSpinsRemaining}</b> / {maxSpinsPerUser} lượt
                </span>
              </span>
            </div>

            <div className="inline-flex rounded-xl bg-slate-100 dark:bg-slate-800 p-1 mt-3 text-xs font-bold">
              <button
                type="button"
                onClick={() => setActiveTab('wheel')}
                className={`px-3.5 py-1.5 rounded-lg transition-all cursor-pointer ${activeTab === 'wheel'
                  ? 'bg-indigo-600 text-white shadow-xs'
                  : 'text-slate-600 dark:text-slate-300'
                  }`}
              >
                🎯 Vòng Quay ({activePrizes.length} ô quà)
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('catalog')}
                className={`px-3.5 py-1.5 rounded-lg transition-all cursor-pointer ${activeTab === 'catalog'
                  ? 'bg-indigo-600 text-white shadow-xs'
                  : 'text-slate-600 dark:text-slate-300'
                  }`}
              >
                🎟️ Kho Voucher & Quà (Đã lưu: {totalWalletQty})
              </button>
            </div>
          </div>

          {activeTab === 'wheel' ? (
            <div className="space-y-5">
              {/* SVG Wheel with clear text labels & remaining quantity on every slice */}
              <div className="relative mx-auto h-72 w-72 sm:h-80 sm:w-80 flex items-center justify-center">
                {/* Top Pointer Arrow */}
                <div className="absolute -top-2 left-1/2 -translate-x-1/2 z-30 drop-shadow-md">
                  <div className="w-0 h-0 border-l-[14px] border-l-transparent border-r-[14px] border-r-transparent border-t-[24px] border-t-rose-500" />
                </div>

                {/* Rotating SVG Wheel */}
                <motion.div
                  className="h-full w-full rounded-full shadow-2xl border-4 border-indigo-500/80 overflow-hidden"
                  animate={{ rotate: rotation }}
                  transition={{ duration: 4.1, ease: [0.16, 1, 0.3, 1] }}
                >
                  <svg viewBox="0 0 320 320" className="w-full h-full">
                    {activePrizes.map((prize, idx) => {
                      const startAngle = idx * sliceAngle
                      const endAngle = startAngle + sliceAngle
                      const midAngle = startAngle + sliceAngle / 2
                      const pathData = createSlicePath(160, 160, 158, startAngle, endAngle)
                      const labelPos = polarToCartesian(160, 160, 108, midAngle)
                      const subPos = polarToCartesian(160, 160, 82, midAngle)
                      const qtyPos = polarToCartesian(160, 160, 58, midAngle)

                      return (
                        <g key={prize.id || idx}>
                          <path
                            d={pathData}
                            fill={prize.color || '#4f46e5'}
                            stroke="#0f172a"
                            strokeWidth="1.5"
                          />
                          <text
                            x={labelPos.x}
                            y={labelPos.y}
                            fill="#ffffff"
                            fontSize="10"
                            fontWeight="900"
                            textAnchor="middle"
                            dominantBaseline="middle"
                            transform={`rotate(${midAngle}, ${labelPos.x}, ${labelPos.y})`}
                            style={{ letterSpacing: '0.02em' }}
                          >
                            {prize.shortLabel}
                          </text>
                          <text
                            x={subPos.x}
                            y={subPos.y}
                            fill="#e2e8f0"
                            fontSize="8.2"
                            fontWeight="700"
                            textAnchor="middle"
                            dominantBaseline="middle"
                            transform={`rotate(${midAngle}, ${subPos.x}, ${subPos.y})`}
                          >
                            {prize.subLabel}
                          </text>
                          <text
                            x={qtyPos.x}
                            y={qtyPos.y}
                            fill="#fde68a"
                            fontSize="7.5"
                            fontWeight="800"
                            textAnchor="middle"
                            dominantBaseline="middle"
                            transform={`rotate(${midAngle}, ${qtyPos.x}, ${qtyPos.y})`}
                          >
                            SL: {prize.quantity ?? 0}
                          </text>
                        </g>
                      )
                    })}
                  </svg>
                </motion.div>

                {/* Center Spin Button */}
                <button
                  type="button"
                  onClick={handleSpin}
                  disabled={spinning || userSpinsRemaining <= 0}
                  className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 h-16 w-16 rounded-full bg-slate-950 text-white border-4 border-amber-400 shadow-xl flex flex-col items-center justify-center z-20 hover:scale-105 active:scale-95 transition-transform cursor-pointer disabled:opacity-50"
                >
                  <span className="text-xs font-black tracking-tight text-amber-300">
                    {spinning ? '...' : userSpinsRemaining > 0 ? 'QUAY' : 'HẾT'}
                  </span>
                </button>
              </div>

              {/* Won Prize Card or Spin CTA */}
              {wonPrize ? (
                <motion.div
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="rounded-2xl bg-emerald-50/90 dark:bg-emerald-950/40 border border-emerald-300 dark:border-emerald-800 p-4 space-y-3"
                >
                  <div className="flex items-start gap-3">
                    <div className="h-10 w-10 rounded-xl bg-emerald-500 text-white flex items-center justify-center shrink-0">
                      <CheckCircle2 className="h-6 w-6" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <span className="text-[11px] font-extrabold uppercase tracking-wide text-emerald-700 dark:text-emerald-300 block">
                        {wonPrize.type === 'points'
                          ? '🎉 Chúc mừng! Đã cộng điểm vào tài khoản'
                          : wonPrize.type === 'gift'
                            ? '🎉 Chúc mừng! Quà tặng đã sẵn sàng'
                            : '🎉 Chúc mừng! Đã lưu vào Kho Voucher của bạn'}
                      </span>
                      <h4 className="text-sm font-black text-slate-900 dark:text-white leading-snug">
                        {wonPrize.title}
                      </h4>
                      <p className="text-xs text-slate-600 dark:text-slate-300 mt-0.5 leading-relaxed">
                        {wonPrize.description}
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-emerald-200/70 dark:border-emerald-800/70">
                    <button
                      type="button"
                      onClick={() => setActiveTab('catalog')}
                      className="btn btn-outline btn-sm text-xs font-bold"
                    >
                      Xem trong Kho Voucher ({totalWalletQty})
                    </button>
                    {wonPrize.type === 'coupon' && (
                      <button
                        type="button"
                        onClick={() => handleUseVoucherNow(wonPrize.code)}
                        className="btn btn-primary btn-sm text-xs font-extrabold inline-flex items-center gap-1.5"
                      >
                        <Copy className="h-3.5 w-3.5" />
                        <span>Dùng ngay tại Thanh toán</span>
                      </button>
                    )}
                    {wonPrize.type === 'gift' && (
                      <button
                        type="button"
                        onClick={() => handleUseVoucherNow('', wonPrize)}
                        className="btn btn-primary btn-sm text-xs font-extrabold inline-flex items-center gap-1.5"
                      >
                        <Package className="h-3.5 w-3.5" />
                        <span>Đính kèm quà vào Đơn hàng</span>
                      </button>
                    )}
                    {wonPrize.type === 'points' && (
                      <button
                        type="button"
                        onClick={() => {
                          onClose()
                          navigate('/checkout')
                        }}
                        className="btn btn-primary btn-sm text-xs font-extrabold inline-flex items-center gap-1.5"
                      >
                        <Coins className="h-3.5 w-3.5" />
                        <span>Dùng điểm giảm tiền tại Thanh toán</span>
                      </button>
                    )}
                  </div>
                </motion.div>
              ) : (
                <button
                  type="button"
                  onClick={handleSpin}
                  disabled={spinning || userSpinsRemaining <= 0}
                  className="btn btn-primary w-full justify-center py-3 text-sm sm:text-base font-extrabold shadow-lg shadow-indigo-500/25 cursor-pointer disabled:opacity-50"
                >
                  {spinning
                    ? 'Đang quay thưởng...'
                    : userSpinsRemaining > 0
                      ? `Quay Ngay Nhận Quà & Voucher (Còn ${userSpinsRemaining} lượt)`
                      : `Đã Hết Lượt Quay (${userSpinsUsed}/${maxSpinsPerUser} lượt)`}
                </button>
              )}
            </div>
          ) : (
            /* ── TAB 2: KHO VOUCHER & QUÀ TẶNG ĐÃ TRÚNG + KHO VOUCHER HỆ THỐNG ── */
            <div className="space-y-4 max-h-[430px] overflow-y-auto pr-1">
              {/* Khu vực 1: Kho Voucher & Quà Tặng Cá Nhân Đã Quay Trúng */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-black uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                    🎁 Voucher & Quà Bạn Đã Quay Trúng ({totalWalletQty})
                  </span>
                </div>
                {myRewards.length === 0 ? (
                  <div className="rounded-2xl border border-dashed border-slate-200 dark:border-slate-800 p-4 text-center text-xs text-slate-500">
                    Bạn chưa quay trúng phần quà nào. Hãy quay Vòng Quay May Mắn để tích lũy Voucher & Quà tặng vào kho!
                  </div>
                ) : (
                  myRewards.map((item, idx) => (
                    <div
                      key={`${item.code}-${idx}`}
                      className="rounded-2xl border border-emerald-200 dark:border-emerald-800 bg-emerald-50/60 dark:bg-emerald-950/30 p-3.5 flex items-center justify-between gap-3"
                    >
                      <div className="flex items-start gap-3 min-w-0">
                        <div className="h-10 w-10 rounded-xl bg-emerald-600 text-white flex flex-col items-center justify-center shrink-0 font-black text-xs">
                          <span>x{item.quantity || 1}</span>
                        </div>
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-mono text-xs font-black text-emerald-700 dark:text-emerald-300">
                              {item.code}
                            </span>
                            <span className="rounded-md bg-emerald-600 text-white px-2 py-0.5 text-[10px] font-extrabold">
                              Số lượng lưu kho: {item.quantity || 1}
                            </span>
                          </div>
                          <p className="text-xs font-bold text-slate-900 dark:text-white mt-0.5">
                            {item.title}
                          </p>
                          <p className="text-[11px] text-slate-500 dark:text-slate-400">
                            {item.description}
                          </p>
                        </div>
                      </div>
                      {item.type === 'coupon' ? (
                        <button
                          type="button"
                          onClick={() => handleUseVoucherNow(item.code)}
                          className="btn btn-primary btn-sm text-xs font-bold shrink-0"
                        >
                          Dùng mã
                        </button>
                      ) : item.type === 'gift' ? (
                        <button
                          type="button"
                          onClick={() => handleUseVoucherNow('', item)}
                          className="btn btn-primary btn-sm text-xs font-bold shrink-0"
                        >
                          Nhận quà
                        </button>
                      ) : (
                        <span className="text-[11px] font-extrabold text-amber-600 dark:text-amber-400 shrink-0">
                          Đã cộng điểm
                        </span>
                      )}
                    </div>
                  ))
                )}
              </div>

              {/* Khu vực 2: Danh sách Voucher toàn sàn kèm số lượng tồn kho đồng bộ từ CSDL */}
              <div className="space-y-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                <span className="text-[11px] font-black uppercase tracking-wider text-indigo-600 dark:text-indigo-400 block">
                  🎟️ Kho Voucher Khuyến Mãi Hệ Thống ({dbCoupons.length})
                </span>
                {dbCoupons.map((c) => (
                  <div
                    key={c.code}
                    className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/50 p-3.5 flex items-center justify-between gap-3 hover:border-indigo-400 transition-colors"
                  >
                    <div className="flex items-start gap-3 min-w-0">
                      <div className="h-10 w-10 rounded-xl bg-indigo-600 text-white flex flex-col items-center justify-center shrink-0 leading-none">
                        <span className="text-xs font-black">-{c.discountPercent}%</span>
                      </div>
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-mono text-xs font-black text-indigo-600 dark:text-indigo-300 bg-indigo-50 dark:bg-indigo-950/80 px-2 py-0.5 rounded border border-indigo-200 dark:border-indigo-800">
                            {c.code}
                          </span>
                          <span className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">
                            {c.minOrder > 0 ? `Đơn từ ${formatPrice(c.minOrder)}` : 'Mọi đơn hàng (0 ₫)'}
                          </span>
                          <span className="rounded bg-amber-100 dark:bg-amber-950/80 text-amber-800 dark:text-amber-300 px-1.5 py-0.5 text-[10px] font-bold">
                            Còn lại: {c.quantity ?? 100} mã
                          </span>
                        </div>
                        <p className="text-xs font-semibold text-slate-700 dark:text-slate-200 mt-1 leading-snug">
                          {c.description}
                        </p>
                      </div>
                    </div>

                    <button
                      type="button"
                      onClick={() => handleUseVoucherNow(c.code)}
                      className="btn btn-outline btn-sm text-xs font-bold shrink-0 inline-flex items-center gap-1"
                    >
                      <Copy className="h-3 w-3" />
                      <span>Dùng mã</span>
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}
        </motion.div>
      </div>
    </AnimatePresence>
  )

  return createPortal(modalContent, document.body)
}
