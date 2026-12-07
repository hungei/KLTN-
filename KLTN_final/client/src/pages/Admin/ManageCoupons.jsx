import { useEffect, useState } from 'react'
import { useToast } from '../../context/ToastContext'
import {
  createCoupon,
  createSpinPrize,
  deleteCoupon,
  deleteSpinPrize,
  fetchAdminCoupons,
  fetchSpinWheelConfig,
  updateCoupon,
  updateSpinConfig,
  updateSpinPrize,
} from '../../services/coupon.service'
import { formatPrice as formatCurrency } from '../../utils/formatPrice'
import { AdminLayout } from './Dashboard.jsx'

const DEFAULT_PRIZE_FORM = {
  type: 'coupon',
  code: '',
  shortLabel: '',
  subLabel: '',
  title: '',
  description: '',
  discountPercent: 10,
  minOrder: 15000000,
  points: 0,
  quantity: 20,
  color: '#3B82F6',
  textColor: '#FFFFFF',
  isActive: true,
}

const DEFAULT_COUPON_FORM = {
  code: '',
  discountPercent: 10,
  minOrder: 5000000,
  quantity: 30,
  description: '',
  isActive: true,
}

const COLOR_PRESETS = [
  '#3B82F6',
  '#EF4444',
  '#10B981',
  '#F59E0B',
  '#8B5CF6',
  '#EC4899',
  '#06B6D4',
  '#6366F1',
]

function ManageCoupons() {
  const [activeTab, setActiveTab] = useState('spin') // 'spin' | 'coupons'
  const [coupons, setCoupons] = useState([])
  const [spinPrizes, setSpinPrizes] = useState([])
  const [spinConfig, setSpinConfig] = useState({
    maxSpinsPerUser: 3,
    isEnabled: true,
  })
  const [loading, setLoading] = useState(true)
  const [savingConfig, setSavingConfig] = useState(false)

  // Modal state for Spin Prize CRUD
  const [prizeModalOpen, setPrizeModalOpen] = useState(false)
  const [editingPrizeId, setEditingPrizeId] = useState(null)
  const [prizeForm, setPrizeForm] = useState(DEFAULT_PRIZE_FORM)

  // Modal state for Coupon Warehouse CRUD
  const [couponModalOpen, setCouponModalOpen] = useState(false)
  const [editingCouponCode, setEditingCouponCode] = useState(null)
  const [couponForm, setCouponForm] = useState(DEFAULT_COUPON_FORM)

  const toast = useToast()
  const pushNotification = ({ type = 'info', title = '', message = '' }) => {
    const text = title && message ? `${title}: ${message}` : message || title
    if (toast && typeof toast[type] === 'function') {
      toast[type](text)
    } else if (toast && typeof toast.addToast === 'function') {
      toast.addToast(text, type)
    }
  }

  const loadAll = async () => {
    setLoading(true)
    try {
      const [couponsRes, spinRes] = await Promise.all([
        fetchAdminCoupons().catch(() => []),
        fetchSpinWheelConfig().catch(() => null),
      ])
      setCoupons(Array.isArray(couponsRes) ? couponsRes : [])
      if (spinRes) {
        if (Array.isArray(spinRes.prizes)) {
          setSpinPrizes(spinRes.prizes)
        }
        if (spinRes.config) {
          setSpinConfig({
            maxSpinsPerUser: Number(spinRes.config.maxSpinsPerUser ?? 3),
            isEnabled: spinRes.config.isEnabled !== false,
          })
        }
      }
    } catch (error) {
      pushNotification({
        type: 'error',
        title: 'Lỗi tải dữ liệu',
        message: error.message,
      })
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  // --- Spin Config Handlers ---
  const handleSaveSpinConfig = async (resetAllUsers = false) => {
    setSavingConfig(true)
    try {
      const res = await updateSpinConfig({
        maxSpinsPerUser: Number(spinConfig.maxSpinsPerUser),
        isEnabled: Boolean(spinConfig.isEnabled),
        resetAllUserSpins: Boolean(resetAllUsers),
      })
      if (res?.config) {
        setSpinConfig({
          maxSpinsPerUser: Number(res.config.maxSpinsPerUser ?? 3),
          isEnabled: res.config.isEnabled !== false,
        })
      }
      pushNotification({
        type: 'success',
        title: resetAllUsers ? 'Đã làm mới lượt quay' : 'Đã lưu cấu hình vòng quay',
        message:
          res?.message ||
          `Số lượt quay tối đa mỗi tài khoản: ${spinConfig.maxSpinsPerUser} lượt.`,
      })
    } catch (error) {
      pushNotification({
        type: 'error',
        title: 'Không thể lưu cấu hình',
        message: error.message,
      })
    } finally {
      setSavingConfig(false)
    }
  }

  // --- Spin Prize CRUD Handlers ---
  const openCreatePrizeModal = () => {
    setEditingPrizeId(null)
    setPrizeForm({
      ...DEFAULT_PRIZE_FORM,
      color: COLOR_PRESETS[spinPrizes.length % COLOR_PRESETS.length],
    })
    setPrizeModalOpen(true)
  }

  const openEditPrizeModal = (prize) => {
    setEditingPrizeId(prize.id)
    setPrizeForm({
      type: prize.type || 'coupon',
      code: prize.code || '',
      shortLabel: prize.shortLabel || '',
      subLabel: prize.subLabel || '',
      title: prize.title || '',
      description: prize.description || '',
      discountPercent: Number(prize.discountPercent ?? 0),
      minOrder: Number(prize.minOrder ?? 0),
      points: Number(prize.points ?? 0),
      quantity: Number(prize.quantity ?? 0),
      color: prize.color || '#3B82F6',
      textColor: prize.textColor || '#FFFFFF',
      isActive: prize.isActive !== false,
    })
    setPrizeModalOpen(true)
  }

  const handlePrizeSubmit = async (e) => {
    e.preventDefault()
    try {
      const payload = {
        ...prizeForm,
        code: prizeForm.code.trim().toUpperCase(),
        discountPercent: Number(prizeForm.discountPercent || 0),
        minOrder: Number(prizeForm.minOrder || 0),
        points: Number(prizeForm.points || 0),
        quantity: Number(prizeForm.quantity || 0),
      }
      if (editingPrizeId) {
        await updateSpinPrize(editingPrizeId, payload)
        pushNotification({
          type: 'success',
          title: 'Đã cập nhật phần quà',
          message: `Ô quà "${payload.title}" (${payload.code}) đã được cập nhật & đồng bộ kho.`,
        })
      } else {
        await createSpinPrize(payload)
        pushNotification({
          type: 'success',
          title: 'Đã thêm phần quà vòng quay',
          message: `Ô quà "${payload.title}" (${payload.code}) đã được thêm vào Vòng quay.`,
        })
      }
      setPrizeModalOpen(false)
      await loadAll()
    } catch (error) {
      pushNotification({
        type: 'error',
        title: 'Lỗi lưu phần quà',
        message: error.message,
      })
    }
  }

  const handleDeletePrize = async (prize) => {
    if (!window.confirm(`Xác nhận xóa ô quà "${prize.title}" (${prize.code}) khỏi Vòng quay?`)) {
      return
    }
    try {
      await deleteSpinPrize(prize.id)
      pushNotification({
        type: 'info',
        title: 'Đã xóa phần quà',
        message: `Đã xóa ô quà ${prize.code} khỏi vòng quay may mắn.`,
      })
      await loadAll()
    } catch (error) {
      pushNotification({
        type: 'error',
        title: 'Không thể xóa ô quà',
        message: error.message,
      })
    }
  }

  // --- Coupon Warehouse CRUD Handlers ---
  const openCreateCouponModal = () => {
    setEditingCouponCode(null)
    setCouponForm(DEFAULT_COUPON_FORM)
    setCouponModalOpen(true)
  }

  const openEditCouponModal = (coupon) => {
    setEditingCouponCode(coupon.code)
    setCouponForm({
      code: coupon.code,
      discountPercent: Number(coupon.discountPercent ?? 10),
      minOrder: Number(coupon.minOrder ?? 0),
      quantity: Number(coupon.quantity ?? 30),
      description: coupon.description || '',
      isActive: coupon.isActive !== false,
    })
    setCouponModalOpen(true)
  }

  const handleCouponSubmit = async (e) => {
    e.preventDefault()
    try {
      const payload = {
        code: couponForm.code.trim().toUpperCase(),
        discountPercent: Number(couponForm.discountPercent),
        minOrder: Number(couponForm.minOrder || 0),
        quantity: Number(couponForm.quantity || 0),
        description: couponForm.description,
        isActive: Boolean(couponForm.isActive),
      }
      if (editingCouponCode) {
        await updateCoupon(editingCouponCode, payload)
        pushNotification({
          type: 'success',
          title: 'Đã cập nhật mã giảm giá',
          message: `Mã ${editingCouponCode} đã được cập nhật số lượng & đồng bộ vòng quay.`,
        })
      } else {
        await createCoupon(payload)
        pushNotification({
          type: 'success',
          title: 'Đã tạo mã giảm giá',
          message: `Mã ${payload.code} đã sẵn sàng trong Kho Voucher.`,
        })
      }
      setCouponModalOpen(false)
      await loadAll()
    } catch (error) {
      pushNotification({
        type: 'error',
        title: 'Lỗi lưu mã giảm giá',
        message: error.message,
      })
    }
  }

  const handleDeleteCoupon = async (code) => {
    if (!window.confirm(`Xác nhận xóa mã voucher ${code} khỏi kho?`)) return
    try {
      await deleteCoupon(code)
      pushNotification({
        type: 'info',
        title: 'Đã xóa mã giảm giá',
        message: `Mã ${code} đã bị gỡ khỏi hệ thống.`,
      })
      await loadAll()
    } catch (error) {
      pushNotification({
        type: 'error',
        title: 'Không thể xóa mã',
        message: error.message,
      })
    }
  }

  const couponContent = (
    <div className="space-y-6">
      {/* Header & Spin Limit Configuration Card */}
      <div className="rounded-3xl border border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-900/90 p-6 shadow-sm">
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4 pb-5 border-b border-slate-200 dark:border-slate-800">
          <div>
            <p className="text-xs uppercase tracking-[0.25em] text-indigo-500 font-bold">
              QUẢN TRỊ KHUYẾN MÃI & VÒNG QUAY MAY MẮN
            </p>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white mt-1">
              Cấu hình Vòng Quay Quà Tặng & Kho Voucher Đồng Bộ
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Mọi thay đổi về số lượng quà, giới hạn lượt quay và mã giảm giá đều được đồng bộ tức thì với Vòng quay và Kho Voucher của khách hàng.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setActiveTab('spin')}
              className={`px-4 py-2.5 rounded-2xl text-xs font-bold transition ${
                activeTab === 'spin'
                  ? 'bg-indigo-600 text-white shadow-md shadow-indigo-500/20'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200'
              }`}
            >
              🎡 Quản lý Quà Vòng Quay ({spinPrizes.length} ô)
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('coupons')}
              className={`px-4 py-2.5 rounded-2xl text-xs font-bold transition ${
                activeTab === 'coupons'
                  ? 'bg-indigo-600 text-white shadow-md shadow-indigo-500/20'
                  : 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 hover:bg-slate-200'
              }`}
            >
              🎟️ Kho Mã Voucher ({coupons.length} mã)
            </button>
            <a
              href="/admin/promotions"
              className="px-4 py-2.5 rounded-2xl text-xs font-bold transition bg-gradient-to-r from-rose-600 to-red-600 text-white shadow-md shadow-rose-500/20 hover:from-rose-500 hover:to-red-500 flex items-center gap-1.5"
            >
              📢 Chiến Dịch & Banner Trang Chủ
            </a>
          </div>
        </div>

        {/* Spin Limit Settings Bar */}
        <div className="mt-5 grid gap-4 md:grid-cols-3 items-center bg-slate-50 dark:bg-slate-800/50 rounded-2xl p-4 border border-slate-200/80 dark:border-slate-700/70">
          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-200">
              Số lượt quay tối đa / Tài khoản
            </label>
            <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
              Giới hạn số lần mỗi khách hàng được phép quay thưởng
            </p>
            <div className="mt-2 flex items-center gap-2">
              <input
                type="number"
                min={0}
                max={100}
                value={spinConfig.maxSpinsPerUser}
                onChange={(e) =>
                  setSpinConfig((prev) => ({
                    ...prev,
                    maxSpinsPerUser: Math.max(0, Number(e.target.value)),
                  }))
                }
                className="w-28 rounded-xl border border-slate-300 dark:border-slate-600 bg-white dark:bg-slate-900 px-3 py-2 text-sm font-bold text-slate-900 dark:text-white"
              />
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                lượt / khách hàng
              </span>
            </div>
          </div>

          <div>
            <label className="block text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-200">
              Trạng thái Vòng Quay May Mắn
            </label>
            <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
              Cho phép hoặc tạm dừng khách hàng quay vòng quay
            </p>
            <label className="mt-2.5 inline-flex items-center gap-2.5 cursor-pointer">
              <input
                type="checkbox"
                checked={spinConfig.isEnabled}
                onChange={(e) =>
                  setSpinConfig((prev) => ({ ...prev, isEnabled: e.target.checked }))
                }
                className="w-4 h-4 rounded text-indigo-600 focus:ring-indigo-500"
              />
              <span
                className={`text-xs font-bold ${
                  spinConfig.isEnabled
                    ? 'text-emerald-600 dark:text-emerald-400'
                    : 'text-rose-500'
                }`}
              >
                {spinConfig.isEnabled ? 'Đang kích hoạt mở vòng quay' : 'Đang tạm đóng vòng quay'}
              </span>
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2">
            <button
              type="button"
              disabled={savingConfig}
              onClick={() => handleSaveSpinConfig(false)}
              className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shadow-sm transition disabled:opacity-50"
            >
              {savingConfig ? 'Đang lưu...' : '💾 Lưu giới hạn lượt quay'}
            </button>
            <button
              type="button"
              disabled={savingConfig}
              onClick={() => handleSaveSpinConfig(true)}
              className="px-3.5 py-2.5 rounded-xl border border-amber-500/40 bg-amber-500/10 hover:bg-amber-500/20 text-amber-700 dark:text-amber-300 text-xs font-bold transition disabled:opacity-50"
              title="Đặt lại số lượt đã dùng của tất cả khách hàng về 0"
            >
              🔄 Reset lượt quay toàn bộ KH
            </button>
          </div>
        </div>
      </div>

      {/* TAB 1: SPIN WHEEL PRIZES CRUD */}
      {activeTab === 'spin' && (
        <div className="rounded-3xl border border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-900/90 p-6 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                Danh sách các ô quà trong Vòng Quay May Mắn ({spinPrizes.length} phần quà)
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Khi khách quay trúng, số lượng tồn của ô quà sẽ tự động trừ đi 1 và lưu vào Kho Voucher của khách hàng.
              </p>
            </div>
            <button
              type="button"
              onClick={openCreatePrizeModal}
              className="px-4 py-2.5 rounded-2xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-500 hover:to-purple-500 text-white text-xs font-bold shadow-md shadow-indigo-500/20 transition"
            >
              + Thêm phần quà vào Vòng Quay
            </button>
          </div>

          {loading ? (
            <p className="text-sm text-slate-500 py-8 text-center">Đang tải dữ liệu vòng quay...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead>
                  <tr className="text-xs uppercase text-slate-400 border-b border-slate-200 dark:border-slate-800">
                    <th className="py-3 px-2">Ô màu & Nhãn</th>
                    <th className="py-3 px-2">Mã Quà / Voucher</th>
                    <th className="py-3 px-2">Tên phần quà & Điều kiện</th>
                    <th className="py-3 px-2">Loại quà</th>
                    <th className="py-3 px-2">Giá trị ưu đãi</th>
                    <th className="py-3 px-2 text-center">Số lượng còn</th>
                    <th className="py-3 px-2 text-center">Đã trúng</th>
                    <th className="py-3 px-2 text-right">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {spinPrizes.map((prize) => (
                    <tr
                      key={prize.id}
                      className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition"
                    >
                      <td className="py-3.5 px-2">
                        <div className="flex items-center gap-2.5">
                          <span
                            className="w-7 h-7 rounded-xl border border-white/20 shadow-sm shrink-0 flex items-center justify-center text-[10px] font-black text-white"
                            style={{ backgroundColor: prize.color || '#3B82F6' }}
                          >
                            🎡
                          </span>
                          <div>
                            <p className="font-extrabold text-xs text-slate-900 dark:text-white">
                              {prize.shortLabel}
                            </p>
                            <p className="text-[11px] text-slate-500 dark:text-slate-400">
                              {prize.subLabel}
                            </p>
                          </div>
                        </div>
                      </td>
                      <td className="py-3.5 px-2">
                        <span className="font-mono font-bold text-xs px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-indigo-600 dark:text-indigo-400">
                          {prize.code}
                        </span>
                      </td>
                      <td className="py-3.5 px-2 max-w-xs">
                        <p className="font-bold text-slate-800 dark:text-slate-100 text-xs">
                          {prize.title}
                        </p>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400 line-clamp-1">
                          {prize.description}
                        </p>
                      </td>
                      <td className="py-3.5 px-2">
                        <span
                          className={`text-[11px] font-bold px-2.5 py-1 rounded-full ${
                            prize.type === 'coupon'
                              ? 'bg-indigo-500/10 text-indigo-600 dark:text-indigo-400'
                              : prize.type === 'gift'
                              ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                              : 'bg-amber-500/10 text-amber-600 dark:text-amber-400'
                          }`}
                        >
                          {prize.type === 'coupon'
                            ? 'Voucher giảm %'
                            : prize.type === 'gift'
                            ? 'Quà hiện vật / DV'
                            : 'Điểm thưởng'}
                        </span>
                      </td>
                      <td className="py-3.5 px-2 text-xs font-semibold text-slate-700 dark:text-slate-300">
                        {prize.type === 'coupon' ? (
                          <div>
                            <span className="text-indigo-600 dark:text-indigo-400 font-bold">
                              Giảm {prize.discountPercent}%
                            </span>
                            <p className="text-[11px] text-slate-400">
                              Đơn tối thiểu: {formatCurrency(prize.minOrder || 0)}
                            </p>
                          </div>
                        ) : prize.type === 'points' ? (
                          <span className="text-amber-600 dark:text-amber-400 font-bold">
                            +{prize.points || 200} điểm AI
                          </span>
                        ) : (
                          <span className="text-emerald-600 dark:text-emerald-400 font-bold">
                            Tặng kèm đơn hàng
                          </span>
                        )}
                      </td>
                      <td className="py-3.5 px-2 text-center">
                        <span
                          className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-extrabold ${
                            Number(prize.quantity) > 0
                              ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                              : 'bg-rose-500/10 text-rose-500'
                          }`}
                        >
                          {Number(prize.quantity ?? 0)} quà
                        </span>
                      </td>
                      <td className="py-3.5 px-2 text-center text-xs font-bold text-slate-500">
                        {Number(prize.wonCount ?? 0)} lượt
                      </td>
                      <td className="py-3.5 px-2 text-right whitespace-nowrap">
                        <button
                          type="button"
                          onClick={() => openEditPrizeModal(prize)}
                          className="text-xs font-bold text-indigo-600 dark:text-indigo-400 hover:underline mr-3"
                        >
                          Chỉnh sửa
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeletePrize(prize)}
                          className="text-xs font-bold text-rose-500 hover:underline"
                        >
                          Xóa
                        </button>
                      </td>
                    </tr>
                  ))}
                  {!spinPrizes.length && (
                    <tr>
                      <td colSpan="8" className="py-8 text-center text-slate-400">
                        Chưa có phần quà nào trên vòng quay. Hãy nhấn "+ Thêm phần quà vào Vòng Quay".
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: COUPON WAREHOUSE CRUD */}
      {activeTab === 'coupons' && (
        <div className="rounded-3xl border border-slate-200 dark:border-slate-800 bg-white/90 dark:bg-slate-900/90 p-6 shadow-sm space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                Kho Mã Giảm Giá & Voucher Hệ Thống ({coupons.length} mã)
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Số lượng mã voucher tại đây được đồng bộ 2 chiều với các ô quà Voucher trên Vòng Quay May Mắn.
              </p>
            </div>
            <button
              type="button"
              onClick={openCreateCouponModal}
              className="px-4 py-2.5 rounded-2xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shadow-md shadow-indigo-500/20 transition"
            >
              + Thêm mã Voucher mới
            </button>
          </div>

          {loading ? (
            <p className="text-sm text-slate-500 py-8 text-center">Đang tải kho voucher...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead>
                  <tr className="text-xs uppercase text-slate-400 border-b border-slate-200 dark:border-slate-800">
                    <th className="py-3 px-2">Mã Voucher</th>
                    <th className="py-3 px-2">% Giảm</th>
                    <th className="py-3 px-2">Đơn tối thiểu</th>
                    <th className="py-3 px-2">Mô tả chương trình</th>
                    <th className="py-3 px-2 text-center">Số lượng còn</th>
                    <th className="py-3 px-2 text-center">Đã sử dụng</th>
                    <th className="py-3 px-2 text-center">Trạng thái</th>
                    <th className="py-3 px-2 text-right">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {coupons.map((coupon) => (
                    <tr
                      key={coupon.code}
                      className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition"
                    >
                      <td className="py-3.5 px-2">
                        <span className="font-mono font-bold text-xs px-2.5 py-1 rounded-lg bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
                          {coupon.code}
                        </span>
                      </td>
                      <td className="py-3.5 px-2 font-extrabold text-indigo-600 dark:text-indigo-400">
                        -{coupon.discountPercent}%
                      </td>
                      <td className="py-3.5 px-2 text-xs font-semibold">
                        {formatCurrency(coupon.minOrder || 0)}
                      </td>
                      <td className="py-3.5 px-2 text-xs text-slate-600 dark:text-slate-300 max-w-xs">
                        {coupon.description}
                      </td>
                      <td className="py-3.5 px-2 text-center">
                        <span
                          className={`inline-flex items-center px-2.5 py-1 rounded-full text-xs font-extrabold ${
                            Number(coupon.quantity ?? 0) > 0
                              ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                              : 'bg-rose-500/10 text-rose-500'
                          }`}
                        >
                          {Number(coupon.quantity ?? 0)} mã
                        </span>
                      </td>
                      <td className="py-3.5 px-2 text-center text-xs font-bold text-slate-500">
                        {Number(coupon.usedCount ?? 0)} đơn
                      </td>
                      <td className="py-3.5 px-2 text-center">
                        <span
                          className={`text-[11px] font-bold px-2.5 py-1 rounded-full ${
                            coupon.isActive !== false && Number(coupon.quantity ?? 1) > 0
                              ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-400'
                              : 'bg-rose-500/10 text-rose-500'
                          }`}
                        >
                          {coupon.isActive !== false && Number(coupon.quantity ?? 1) > 0
                            ? 'Đang hiệu lực'
                            : 'Tạm ngưng / Hết mã'}
                        </span>
                      </td>
                      <td className="py-3.5 px-2 text-right whitespace-nowrap">
                        <button
                          type="button"
                          onClick={() => openEditCouponModal(coupon)}
                          className="text-xs font-bold text-indigo-600 dark:text-indigo-400 hover:underline mr-3"
                        >
                          Chỉnh sửa
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDeleteCoupon(coupon.code)}
                          className="text-xs font-bold text-rose-500 hover:underline"
                        >
                          Xóa
                        </button>
                      </td>
                    </tr>
                  ))}
                  {!coupons.length && (
                    <tr>
                      <td colSpan="8" className="py-8 text-center text-slate-400">
                        Kho chưa có mã giảm giá nào.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* MODAL: ADD / EDIT SPIN WHEEL PRIZE */}
      {prizeModalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-lg rounded-3xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl max-h-[92vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                {editingPrizeId ? 'Chỉnh sửa ô quà Vòng Quay' : 'Thêm ô quà Vòng Quay mới'}
              </h3>
              <button
                type="button"
                onClick={() => setPrizeModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-white text-xl font-bold"
              >
                ×
              </button>
            </div>

            <form onSubmit={handlePrizeSubmit} className="mt-4 space-y-3.5">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Phân loại quà tặng
                  </label>
                  <select
                    value={prizeForm.type}
                    onChange={(e) => setPrizeForm({ ...prizeForm, type: e.target.value })}
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                  >
                    <option value="coupon">Voucher giảm giá (%)</option>
                    <option value="gift">Quà tặng hiện vật / Dịch vụ</option>
                    <option value="points">Điểm thưởng tích lũy</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Mã định danh (Code)
                  </label>
                  <input
                    required
                    value={prizeForm.code}
                    onChange={(e) =>
                      setPrizeForm({ ...prizeForm, code: e.target.value.toUpperCase() })
                    }
                    placeholder="VD: BUILDPC10, GIFT-PAD"
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-mono font-bold uppercase"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Nhãn chính trên quạt (Ngắn gọn)
                  </label>
                  <input
                    required
                    value={prizeForm.shortLabel}
                    onChange={(e) => setPrizeForm({ ...prizeForm, shortLabel: e.target.value })}
                    placeholder="VD: GIẢM 10%, TẶNG PAD"
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Nhãn phụ trên quạt
                  </label>
                  <input
                    required
                    value={prizeForm.subLabel}
                    onChange={(e) => setPrizeForm({ ...prizeForm, subLabel: e.target.value })}
                    placeholder="VD: Build PC & Linh kiện"
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                  Tên đầy đủ phần quà (Hiển thị trong Kho Voucher)
                </label>
                <input
                  required
                  value={prizeForm.title}
                  onChange={(e) => setPrizeForm({ ...prizeForm, title: e.target.value })}
                  placeholder="VD: Voucher Giảm 10% Đơn Build PC & Linh Kiện"
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-semibold"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                  Mô tả & Điều kiện áp dụng
                </label>
                <textarea
                  rows={2}
                  required
                  value={prizeForm.description}
                  onChange={(e) => setPrizeForm({ ...prizeForm, description: e.target.value })}
                  placeholder="Mô tả chi tiết điều kiện sử dụng..."
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs"
                />
              </div>

              {prizeForm.type === 'coupon' && (
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                      Phần trăm giảm (%)
                    </label>
                    <input
                      type="number"
                      min={1}
                      max={90}
                      required
                      value={prizeForm.discountPercent}
                      onChange={(e) =>
                        setPrizeForm({ ...prizeForm, discountPercent: Number(e.target.value) })
                      }
                      className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                      Đơn hàng tối thiểu (VNĐ)
                    </label>
                    <input
                      type="number"
                      min={0}
                      step={500000}
                      value={prizeForm.minOrder}
                      onChange={(e) =>
                        setPrizeForm({ ...prizeForm, minOrder: Number(e.target.value) })
                      }
                      className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                    />
                  </div>
                </div>
              )}

              {prizeForm.type === 'points' && (
                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Số điểm thưởng cộng cho khách
                  </label>
                  <input
                    type="number"
                    min={10}
                    value={prizeForm.points}
                    onChange={(e) =>
                      setPrizeForm({ ...prizeForm, points: Number(e.target.value) })
                    }
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                  />
                </div>
              )}

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Số lượng quà phát hành (Tồn kho)
                  </label>
                  <input
                    type="number"
                    min={0}
                    required
                    value={prizeForm.quantity}
                    onChange={(e) =>
                      setPrizeForm({ ...prizeForm, quantity: Math.max(0, Number(e.target.value)) })
                    }
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Màu sắc ô quạt trên Vòng Quay
                  </label>
                  <div className="flex items-center gap-1.5 mt-1">
                    <input
                      type="color"
                      value={prizeForm.color}
                      onChange={(e) => setPrizeForm({ ...prizeForm, color: e.target.value })}
                      className="w-8 h-8 rounded-lg cursor-pointer border-0"
                    />
                    {COLOR_PRESETS.map((c) => (
                      <button
                        key={c}
                        type="button"
                        onClick={() => setPrizeForm({ ...prizeForm, color: c })}
                        className={`w-5 h-5 rounded-full border ${
                          prizeForm.color === c ? 'ring-2 ring-indigo-500 scale-110' : 'border-white/30'
                        }`}
                        style={{ backgroundColor: c }}
                      />
                    ))}
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setPrizeModalOpen(false)}
                  className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-bold text-slate-600 dark:text-slate-300"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shadow-md"
                >
                  {editingPrizeId ? 'Lưu cập nhật' : 'Thêm vào Vòng Quay'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL: ADD / EDIT COUPON IN WAREHOUSE */}
      {couponModalOpen && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
          <div className="w-full max-w-md rounded-3xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-6 shadow-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">
                {editingCouponCode
                  ? `Chỉnh sửa mã Voucher ${editingCouponCode}`
                  : 'Tạo mã Voucher mới trong Kho'}
              </h3>
              <button
                type="button"
                onClick={() => setCouponModalOpen(false)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-white text-xl font-bold"
              >
                ×
              </button>
            </div>

            <form onSubmit={handleCouponSubmit} className="mt-4 space-y-3.5">
              <div>
                <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                  Mã giảm giá (Code)
                </label>
                <input
                  required
                  disabled={Boolean(editingCouponCode)}
                  value={couponForm.code}
                  onChange={(e) =>
                    setCouponForm({ ...couponForm, code: e.target.value.toUpperCase() })
                  }
                  placeholder="VD: BUILDPC10"
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-mono font-bold uppercase disabled:opacity-60"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Phần trăm giảm (%)
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={90}
                    required
                    value={couponForm.discountPercent}
                    onChange={(e) =>
                      setCouponForm({ ...couponForm, discountPercent: Number(e.target.value) })
                    }
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                    Số lượng phát hành (Tồn kho)
                  </label>
                  <input
                    type="number"
                    min={0}
                    required
                    value={couponForm.quantity}
                    onChange={(e) =>
                      setCouponForm({
                        ...couponForm,
                        quantity: Math.max(0, Number(e.target.value)),
                      })
                    }
                    className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                  Giá trị đơn hàng tối thiểu (VNĐ)
                </label>
                <input
                  type="number"
                  min={0}
                  step={500000}
                  required
                  value={couponForm.minOrder}
                  onChange={(e) =>
                    setCouponForm({ ...couponForm, minOrder: Number(e.target.value) })
                  }
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs font-bold"
                />
              </div>

              <div>
                <label className="block text-xs font-bold text-slate-600 dark:text-slate-300 mb-1">
                  Mô tả điều kiện
                </label>
                <textarea
                  rows={2}
                  required
                  value={couponForm.description}
                  onChange={(e) => setCouponForm({ ...couponForm, description: e.target.value })}
                  placeholder="Mô tả chi tiết ưu đãi..."
                  className="w-full rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-2 text-xs"
                />
              </div>

              <label className="inline-flex items-center gap-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={couponForm.isActive}
                  onChange={(e) => setCouponForm({ ...couponForm, isActive: e.target.checked })}
                  className="w-4 h-4 rounded text-indigo-600"
                />
                <span className="text-xs font-bold text-slate-700 dark:text-slate-300">
                  Kích hoạt cho phép áp dụng mã
                </span>
              </label>

              <div className="flex items-center justify-end gap-2 pt-3 border-t border-slate-200 dark:border-slate-800">
                <button
                  type="button"
                  onClick={() => setCouponModalOpen(false)}
                  className="px-4 py-2 rounded-xl bg-slate-100 dark:bg-slate-800 text-xs font-bold text-slate-600 dark:text-slate-300"
                >
                  Hủy
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold shadow-md"
                >
                  {editingCouponCode ? 'Lưu cập nhật' : 'Tạo mã Voucher'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )

  return <AdminLayout>{couponContent}</AdminLayout>
}

export default ManageCoupons
