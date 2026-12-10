import { useEffect, useMemo, useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import AdminModal from '../../components/Admin/AdminModal.jsx'
import {
  Package, Search, Plus, Pencil, Trash2, AlertTriangle,
  ChevronLeft, ChevronRight, X, CheckCircle2, AlertCircle,
  Save, Upload, Image as ImageIcon, Loader2
} from 'lucide-react'
import { getProducts } from '../../services/product.service.js'
import {
  createAdminProduct,
  updateAdminProduct,
  deleteAdminProduct,
  uploadProductImage
} from '../../services/admin.service.js'
import { formatPrice } from '../../utils/formatPrice.js'
import { AdminLayout } from './Dashboard.jsx'
import { fadeSlideUp, staggerContainer, EASE_PREMIUM } from '../../utils/motion.js'

const PAGE_SIZE = 10

const CATEGORIES = [
  { value: '',          label: 'Tất cả' },
  { value: 'laptop',    label: 'Laptop' },
  { value: 'pc',        label: 'PC' },
  { value: 'linhkien',  label: 'Linh kiện PC' },
  { value: 'monitor',   label: 'Màn hình' },
  { value: 'accessory', label: 'Gear & Phụ kiện' },
]

const CATEGORY_OPTIONS = [
  { value: 'laptop',    label: 'Laptop' },
  { value: 'pc',        label: 'PC' },
  { value: 'linhkien',  label: 'Linh kiện PC' },
  { value: 'monitor',   label: 'Màn hình' },
  { value: 'accessory', label: 'Gear & Phụ kiện' },
]

const PRODUCT_TYPES = [
  { value: 'laptop',    label: 'Laptop' },
  { value: 'pc',        label: 'PC' },
  { value: 'component', label: 'Linh kiện / Thiết bị' },
]

function CategoryBadge({ category }) {
  const map = {
    laptop:    'badge badge-brand',
    linhkien:  'badge badge-neutral',
    pc:        'badge badge-warning',
    monitor:   'badge badge-brand',
    accessory: 'badge badge-neutral',
  }
  const labels = {
    laptop: 'Laptop',
    linhkien: 'Linh kiện PC',
    pc: 'PC',
    monitor: 'Màn hình',
    accessory: 'Gear & Phụ kiện',
  }
  return <span className={map[category] || 'badge badge-neutral'}>{labels[category] || category}</span>
}

function StockCell({ stock, onQuickChange }) {
  const num = Math.max(0, Number(stock ?? 0))
  const isOut = num <= 0
  const isLow = num > 0 && num <= 5
  return (
    <div className="flex items-center gap-2">
      <div className="inline-flex items-center border border-slate-200 dark:border-slate-700 rounded-lg overflow-hidden bg-white dark:bg-slate-800">
        <button
          type="button"
          disabled={isOut}
          onClick={() => onQuickChange?.(Math.max(0, num - 1))}
          className="px-2 py-0.5 text-xs font-bold text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-700 disabled:opacity-30"
          title="Giảm 1 tồn kho"
        >
          -
        </button>
        <span className="px-2.5 py-0.5 text-xs font-mono font-bold text-slate-900 dark:text-white min-w-[32px] text-center">
          {num}
        </span>
        <button
          type="button"
          onClick={() => onQuickChange?.(num + 1)}
          className="px-2 py-0.5 text-xs font-bold text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-700"
          title="Tăng 1 tồn kho"
        >
          +
        </button>
      </div>
      {isOut ? (
        <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 dark:bg-rose-950/70 border border-rose-200 dark:border-rose-800 px-2.5 py-0.5 text-[11px] font-bold text-rose-600 dark:text-rose-400">
          Hết hàng
        </span>
      ) : isLow ? (
        <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 dark:bg-amber-950/70 border border-amber-200 dark:border-amber-800 px-2.5 py-0.5 text-[11px] font-bold text-amber-600 dark:text-amber-400">
          <AlertTriangle className="h-3 w-3" /> Sắp hết
        </span>
      ) : (
        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 dark:bg-emerald-950/70 border border-emerald-200 dark:border-emerald-800 px-2.5 py-0.5 text-[11px] font-bold text-emerald-600 dark:text-emerald-400">
          Còn hàng
        </span>
      )}
    </div>
  )
}

// ─── Confirm delete dialog ───
function DeleteConfirmDialog({ product, onConfirm, onCancel, loading }) {
  return (
    <AdminModal open onClose={onCancel} backdropClassName="bg-black/40 backdrop-blur-sm">
      <motion.div
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0, scale: 0.9 }}
        transition={{ duration: 0.2, ease: EASE_PREMIUM }}
        className="w-full max-w-sm card p-6"
      >
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-red-50 mb-4">
          <Trash2 className="h-6 w-6 text-red-600" />
        </div>
        <h3 className="text-lg font-bold text-ink">Xác nhận xóa sản phẩm</h3>
        <p className="mt-2 text-sm text-ink-muted">
          Bạn có chắc muốn xóa <strong className="text-ink">"{product.name}"</strong>?
          Hành động này không thể hoàn tác.
        </p>
        <div className="mt-5 flex gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="btn btn-ghost flex-1 justify-center"
            disabled={loading}
          >
            Hủy
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className="flex-1 flex items-center justify-center gap-2 rounded-xl bg-red-600 px-4 py-2 text-sm font-semibold text-white hover:bg-red-700 transition-colors disabled:opacity-60"
            disabled={loading}
          >
            {loading ? 'Đang xóa...' : 'Xóa sản phẩm'}
          </button>
        </div>
      </motion.div>
    </AdminModal>
  )
}

const COMPONENT_TYPE_OPTIONS = [
  { value: '',            label: 'Tự động nhận diện (hoặc Laptop/PC)' },
  { value: 'cpu',         label: 'CPU - Vi xử lý' },
  { value: 'gpu',         label: 'VGA - Card đồ họa' },
  { value: 'motherboard', label: 'Mainboard - Bo mạch chủ' },
  { value: 'ram',         label: 'RAM - Bộ nhớ trong' },
  { value: 'storage',     label: 'SSD / HDD - Ổ cứng' },
  { value: 'psu',         label: 'PSU - Nguồn máy tính' },
  { value: 'case',        label: 'Case - Vỏ thùng máy' },
  { value: 'cooler',      label: 'Cooler - Tản nhiệt' },
  { value: 'monitor',     label: 'Monitor - Màn hình' },
  { value: 'accessory',   label: 'Gear & Phụ kiện (Chuột/Phím/Tai nghe)' },
]

const SPEC_FIELDS_BY_TYPE = {
  cpu: [
    { key: 'socket', label: 'Socket', placeholder: 'VD: LGA1700, AM4, AM5' },
    { key: 'ram_type', label: 'Hỗ trợ RAM', placeholder: 'VD: DDR4, DDR5' },
    { key: 'cores', label: 'Số nhân (Cores)', placeholder: 'VD: 10', type: 'number' },
    { key: 'threads', label: 'Số luồng (Threads)', placeholder: 'VD: 16', type: 'number' },
    { key: 'max_tdp', label: 'TDP tối đa (W)', placeholder: 'VD: 148', type: 'number' },
  ],
  motherboard: [
    { key: 'socket', label: 'Socket CPU', placeholder: 'VD: LGA1700, AM5' },
    { key: 'chipset', label: 'Chipset', placeholder: 'VD: B760, B650, Z790' },
    { key: 'ram_type', label: 'Chuẩn RAM', placeholder: 'VD: DDR4 hoặc DDR5' },
    { key: 'form_factor', label: 'Kích thước (Form Factor)', placeholder: 'VD: Micro-ATX, ATX, Mini-ITX' },
  ],
  gpu: [
    { key: 'gpu_manufacturer', label: 'Hãng Chipset GPU', placeholder: 'VD: NVIDIA, AMD, Intel' },
    { key: 'vram_gb', label: 'Dung lượng VRAM (GB)', placeholder: 'VD: 8, 12, 16', type: 'number' },
    { key: 'recommended_psu_w', label: 'Nguồn khuyến nghị (W)', placeholder: 'VD: 550, 650, 750', type: 'number' },
    { key: 'pcie_ver', label: 'Chuẩn PCIe', placeholder: 'VD: PCIe 4.0, PCIe 5.0' },
  ],
  ram: [
    { key: 'ram_type', label: 'Chuẩn DDR', placeholder: 'VD: DDR4, DDR5' },
    { key: 'capacity_gb', label: 'Dung lượng (GB)', placeholder: 'VD: 16, 32', type: 'number' },
    { key: 'bus_mhz', label: 'Tốc độ Bus (MHz)', placeholder: 'VD: 3200, 5600, 6000', type: 'number' },
    { key: 'form_factor', label: 'Form Factor', placeholder: 'VD: DIMM, SO-DIMM' },
  ],
  storage: [
    { key: 'interface', label: 'Chuẩn giao tiếp', placeholder: 'VD: NVMe PCIe 4.0, SATA III' },
    { key: 'capacity_gb', label: 'Dung lượng (GB)', placeholder: 'VD: 512, 1000, 2000', type: 'number' },
    { key: 'form_factor', label: 'Kích thước', placeholder: 'VD: M.2 2280, 2.5 inch, 3.5 inch' },
  ],
  psu: [
    { key: 'wattage_w', label: 'Công suất thực (W)', placeholder: 'VD: 650, 750, 850', type: 'number' },
    { key: 'efficiency_rating', label: 'Chuẩn hiệu suất', placeholder: 'VD: 80 Plus Bronze, 80 Plus Gold' },
    { key: 'form_factor', label: 'Form Factor', placeholder: 'VD: ATX, SFX' },
  ],
  case: [
    { key: 'form_factor', label: 'Hỗ trợ Mainboard', placeholder: 'VD: ATX, Micro-ATX, Mini-ITX' },
    { key: 'max_cpu_cooler_height_mm', label: 'Chiều cao tản khí tối đa (mm)', placeholder: 'VD: 160, 165', type: 'number' },
    { key: 'max_radiator_mm', label: 'Radiator AIO tối đa (mm)', placeholder: 'VD: 240, 360', type: 'number' },
  ],
  cooler: [
    { key: 'cooler_type', label: 'Loại tản nhiệt', placeholder: 'VD: AIR_COOLING hoặc LIQUID_COOLING' },
    { key: 'cooling_capacity_w', label: 'Công suất tản (W)', placeholder: 'VD: 180, 250', type: 'number' },
    { key: 'height_mm', label: 'Chiều cao / Radiator (mm)', placeholder: 'VD: 154 (khí) hoặc 240/360 (AIO)', type: 'number' },
    { key: 'supported_sockets', label: 'Socket hỗ trợ', placeholder: 'VD: LGA1700, AM4, AM5' },
  ],
}

// ─── Add/Edit product modal ───
function ProductModal({ product, onClose, onSaved }) {
  const isEdit = !!product
  const existingAttrs = product?.technicalAttributes || product?.technical_attributes || {}
  const [form, setForm] = useState({
    name: product?.name || '',
    sku: product?.sku || '',
    price: product?.price || '',
    category: product?.category || 'laptop',
    stock: product?.stock ?? '',
    description: product?.description || '',
    productType: product?.productType || product?.product_type || (product?.category === 'linhkien' ? 'component' : product?.category || 'laptop'),
    componentType: product?.componentType || product?.component_type || '',
    estimatedWattage: product?.estimatedWattage ?? product?.estimated_wattage ?? 0,
    brand: product?.brand || existingAttrs?.brand || '',
    imageUrl: product?.imageUrls?.[0] || product?.image_urls?.[0] || '',
  })
  const [specs, setSpecs] = useState(() => ({ ...existingAttrs }))
  const [errors, setErrors] = useState({})
  const [loading, setLoading] = useState(false)
  const [msg, setMsg] = useState(null)
  const [uploadingImage, setUploadingImage] = useState(false)
  const fileInputRef = useRef(null)

  const activeSpecFields = SPEC_FIELDS_BY_TYPE[(form.componentType || '').toLowerCase()] || []
  const setSpec = (key, val) => setSpecs(prev => ({ ...prev, [key]: val }))

  const handleFileChange = async (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    setUploadingImage(true)
    setMsg(null)
    try {
      const res = await uploadProductImage(file)
      if (res?.imageUrl) {
        set('imageUrl', res.imageUrl)
      }
    } catch (err) {
      setMsg(err?.response?.data?.detail || 'Không thể tải lên hình ảnh từ máy tính')
    } finally {
      setUploadingImage(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  const set = (key, val) => {
    setForm(prev => {
      const next = { ...prev, [key]: val }
      if (key === 'category') {
        next.productType = val === 'linhkien' ? 'component' : val
      }
      return next
    })
    setErrors(prev => ({ ...prev, [key]: '' }))
  }

  const validate = () => {
    const errs = {}
    if (!form.name.trim()) errs.name = 'Tên sản phẩm là bắt buộc'
    if (!isEdit && !form.sku.trim()) errs.sku = 'SKU là bắt buộc'
    if (!form.price || isNaN(Number(form.price)) || Number(form.price) <= 0) errs.price = 'Giá không hợp lệ'
    if (form.stock === '' || isNaN(Number(form.stock)) || Number(form.stock) < 0) errs.stock = 'Tồn kho không hợp lệ'
    if (!form.description.trim()) errs.description = 'Mô tả là bắt buộc'
    return errs
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    const errs = validate()
    if (Object.keys(errs).length > 0) { setErrors(errs); return }
    setLoading(true)
    setMsg(null)
    try {
      const cleanSpecs = {}
      for (const f of activeSpecFields) {
        const rawV = specs[f.key]
        if (rawV !== undefined && rawV !== null && String(rawV).trim() !== '') {
          cleanSpecs[f.key] = f.type === 'number' ? Number(rawV) : String(rawV).trim()
        }
      }
      const payload = {
        name: form.name.trim(),
        sku: form.sku.trim(),
        price: Number(form.price),
        category: form.category,
        stock: Number(form.stock),
        description: form.description.trim(),
        productType: form.productType,
        componentType: form.componentType || null,
        estimatedWattage: Number(form.estimatedWattage || 0),
        brand: form.brand.trim() || null,
        imageUrl: form.imageUrl.trim() || null,
        technicalAttributes: Object.keys(cleanSpecs).length > 0 ? cleanSpecs : null,
      }
      if (isEdit) {
        await updateAdminProduct(product.id, payload)
      } else {
        await createAdminProduct(payload)
      }
      onSaved()
    } catch (e) {
      const detail = e?.response?.data?.detail
      if (Array.isArray(detail)) {
        const text = detail.map(d => {
          const field = Array.isArray(d?.loc) ? d.loc[d.loc.length - 1] : ''
          return field ? `${field}: ${d?.msg || 'không hợp lệ'}` : (d?.msg || 'Dữ liệu không hợp lệ')
        }).join(' • ')
        setMsg(text || 'Dữ liệu không hợp lệ')
      } else if (typeof detail === 'string' && detail.trim()) {
        setMsg(detail)
      } else {
        setMsg(e?.message || 'Có lỗi xảy ra khi lưu sản phẩm')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <AdminModal open onClose={onClose} backdropClassName="bg-black/50 backdrop-blur-sm">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: 20 }}
        transition={{ duration: 0.22, ease: EASE_PREMIUM }}
        className="w-full max-w-2xl max-h-[88dvh] card flex flex-col overflow-hidden shadow-2xl"
      >
        {/* Fixed Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-surface-200 dark:border-slate-800 shrink-0">
          <h3 className="text-lg font-bold text-ink">
            {isEdit ? 'Sửa sản phẩm' : 'Thêm sản phẩm mới'}
          </h3>
          <button type="button" onClick={onClose} className="rounded-lg p-1.5 text-ink-faint hover:bg-surface-100 hover:text-ink transition-colors">
            <X className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="flex flex-col flex-1 min-h-0">
          {/* Scrollable Body — tương thích mọi tỷ lệ màn hình 16:10, 16:9, mobile */}
          <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
            {msg && (
              <div className="flex items-center gap-3 rounded-2xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
                <AlertCircle className="h-4 w-4 shrink-0" />
                {msg}
              </div>
            )}
          {/* Name */}
          <div>
            <label className="label-xs">Tên sản phẩm *</label>
            <input className={`input mt-1 ${errors.name ? 'border-red-400 bg-red-50' : ''}`}
              value={form.name} onChange={e => set('name', e.target.value)} placeholder="Tên sản phẩm" />
            {errors.name && <p className="mt-1 text-xs text-red-600">{errors.name}</p>}
          </div>

          <div className="grid grid-cols-2 gap-4">
            {/* SKU */}
            <div>
              <label className="label-xs">SKU *</label>
              <input
                className={`input mt-1 font-mono ${errors.sku ? 'border-red-400 bg-red-50' : ''} ${isEdit ? 'bg-surface-50 cursor-not-allowed' : ''}`}
                value={form.sku} onChange={e => set('sku', e.target.value.toUpperCase())}
                placeholder="LP-001" disabled={isEdit}
              />
              {errors.sku && <p className="mt-1 text-xs text-red-600">{errors.sku}</p>}
            </div>
            {/* Category */}
            <div>
              <label className="label-xs">Danh mục *</label>
              <select className="input mt-1" value={form.category} onChange={e => set('category', e.target.value)}>
                {CATEGORY_OPTIONS.map(c => <option key={c.value} value={c.value}>{c.label}</option>)}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            {/* Price */}
            <div>
              <label className="label-xs">Giá (₫) *</label>
              <input className={`input mt-1 ${errors.price ? 'border-red-400 bg-red-50' : ''}`}
                type="number" min="0" value={form.price}
                onChange={e => set('price', e.target.value)} placeholder="21990000" />
              {errors.price && <p className="mt-1 text-xs text-red-600">{errors.price}</p>}
            </div>
            {/* Stock */}
            <div>
              <label className="label-xs">Tồn kho *</label>
              <input className={`input mt-1 ${errors.stock ? 'border-red-400 bg-red-50' : ''}`}
                type="number" min="0" value={form.stock}
                onChange={e => set('stock', e.target.value)} placeholder="10" />
              {errors.stock && <p className="mt-1 text-xs text-red-600">{errors.stock}</p>}
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            {/* Component Type */}
            <div className="col-span-2">
              <label className="label-xs">Phân loại linh kiện / Thiết bị</label>
              <select className="input mt-1 text-xs" value={form.componentType} onChange={e => set('componentType', e.target.value)}>
                {COMPONENT_TYPE_OPTIONS.map(c => <option key={c.value} value={c.value}>{c.label}</option>)}
              </select>
            </div>
            {/* Estimated Wattage */}
            <div>
              <label className="label-xs">Công suất (W)</label>
              <input className="input mt-1 text-xs font-mono"
                type="number" min="0" value={form.estimatedWattage}
                onChange={e => set('estimatedWattage', e.target.value)} placeholder="65" />
            </div>
          </div>

          <div className="grid grid-cols-1 gap-3">
            {/* Brand */}
            <div>
              <label className="label-xs">Thương hiệu (Hãng)</label>
              <input className="input mt-1 text-xs"
                value={form.brand} onChange={e => set('brand', e.target.value)} placeholder="VD: ASUS, MSI, INTEL..." />
            </div>

            {/* Image Upload & URL */}
            <div>
              <label className="label-xs flex items-center justify-between">
                <span>Hình ảnh sản phẩm</span>
                <span className="text-[10px] text-ink-muted">Tải ảnh từ máy tính hoặc dán URL</span>
              </label>
              <div className="mt-1 flex items-center gap-2">
                <input
                  ref={fileInputRef}
                  type="file"
                  accept="image/*"
                  className="hidden"
                  onChange={handleFileChange}
                />
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={uploadingImage}
                  className="btn btn-secondary text-xs h-9 px-3 shrink-0 flex items-center gap-1.5 cursor-pointer"
                  title="Chọn tệp ảnh từ máy tính"
                >
                  {uploadingImage ? (
                    <>
                      <Loader2 className="h-3.5 w-3.5 animate-spin text-brand" />
                      <span>Đang tải...</span>
                    </>
                  ) : (
                    <>
                      <Upload className="h-3.5 w-3.5" />
                      <span>Tải ảnh từ máy</span>
                    </>
                  )}
                </button>
                <input
                  className="input text-xs flex-1"
                  value={form.imageUrl}
                  onChange={e => set('imageUrl', e.target.value)}
                  placeholder="https://... hoặc đường dẫn ảnh"
                />
                {form.imageUrl && (
                  <button
                    type="button"
                    onClick={() => set('imageUrl', '')}
                    className="p-1.5 text-ink-faint hover:text-red-600 rounded-lg transition-colors"
                    title="Xóa ảnh"
                  >
                    <X className="h-4 w-4" />
                  </button>
                )}
              </div>
              {form.imageUrl && (
                <div className="mt-2 flex items-center gap-3 p-2 rounded-xl bg-surface-50 border border-surface-200">
                  <img
                    src={form.imageUrl}
                    alt="Preview"
                    className="h-12 w-12 object-contain rounded-lg border border-surface-200 bg-white"
                    onError={(e) => { e.target.style.display = 'none' }}
                  />
                  <div className="text-xs min-w-0 flex-1">
                    <p className="font-medium text-ink truncate">{form.imageUrl}</p>
                    <p className="text-[10px] text-emerald-600">Đã chọn ảnh sản phẩm</p>
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Dynamic Technical Specs for Neo4j Knowledge Graph Sync */}
          {activeSpecFields.length > 0 && (
            <div className="rounded-2xl border border-indigo-200/80 dark:border-indigo-900/60 bg-indigo-50/50 dark:bg-indigo-950/20 p-3.5 space-y-3">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-extrabold uppercase tracking-wider text-indigo-700 dark:text-indigo-300">
                  Thông số kỹ thuật (Đồng bộ Neo4j Knowledge Graph)
                </span>
                <span className="text-[10px] font-semibold text-indigo-500 dark:text-indigo-400">
                  Tự tạo cạnh tương thích
                </span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {activeSpecFields.map((f) => (
                  <div key={f.key}>
                    <label className="label-xs">{f.label}</label>
                    <input
                      type={f.type || 'text'}
                      className="input mt-1 text-xs"
                      value={specs[f.key] ?? ''}
                      onChange={(e) => setSpec(f.key, e.target.value)}
                      placeholder={f.placeholder}
                    />
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Description */}
          <div>
            <label className="label-xs">Mô tả *</label>
            <textarea className={`input mt-1 ${errors.description ? 'border-red-400 bg-red-50' : ''}`}
              rows="3" value={form.description}
              onChange={e => set('description', e.target.value)} placeholder="Mô tả sản phẩm..." />
            {errors.description && <p className="mt-1 text-xs text-red-600">{errors.description}</p>}
          </div>
          </div>

          {/* Fixed Footer — luôn nhìn thấy nút Lưu/Hủy trên mọi màn hình */}
          <div className="flex gap-3 px-5 py-3.5 border-t border-surface-200 dark:border-slate-800 bg-surface-50/70 dark:bg-slate-900/60 shrink-0">
            <button type="button" onClick={onClose} className="btn btn-ghost flex-1 justify-center" disabled={loading}>
              Hủy
            </button>
            <button type="submit" className="btn btn-primary flex-1 justify-center gap-2" disabled={loading}>
              <Save className="h-4 w-4" />
              {loading ? 'Đang lưu...' : (isEdit ? 'Cập nhật' : 'Thêm sản phẩm')}
            </button>
          </div>
        </form>
      </motion.div>
    </AdminModal>
  )
}

export default function ManageProduct() {
  const [products, setProducts] = useState([])
  const [loading,  setLoading]  = useState(true)
  const [search,   setSearch]   = useState('')
  const [category, setCategory] = useState('')
  const [page,     setPage]     = useState(1)
  const [toast,    setToast]    = useState(null) // { type: 'ok'|'err', text }

  // Modal states
  const [showModal,   setShowModal]   = useState(false)
  const [editProduct, setEditProduct] = useState(null) // null = add mode
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [deleteLoading, setDeleteLoading] = useState(false)

  const fetchProducts = () => {
    setLoading(true)
    getProducts()
      .then(setProducts)
      .finally(() => setLoading(false))
  }

  useEffect(() => { fetchProducts() }, [])

  const showToast = (type, text) => {
    setToast({ type, text })
    setTimeout(() => setToast(null), 3500)
  }

  const filtered = useMemo(() => {
    return products.filter(p => {
      const matchSearch = !search ||
        p.name?.toLowerCase().includes(search.toLowerCase()) ||
        p.sku?.toLowerCase().includes(search.toLowerCase())
      const matchCat = !category || p.category === category
      return matchSearch && matchCat
    })
  }, [products, search, category])

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE))
  const paginated  = filtered.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE)

  const handleSearch = (e) => { setSearch(e.target.value); setPage(1) }
  const handleCat    = (v) => { setCategory(v); setPage(1) }

  const handleOpenAdd = () => { setEditProduct(null); setShowModal(true) }
  const handleOpenEdit = (p) => { setEditProduct(p); setShowModal(true) }
  const handleCloseModal = () => { setShowModal(false); setEditProduct(null) }

  const handleModalSaved = () => {
    handleCloseModal()
    fetchProducts()
    window.dispatchEvent(new Event('productStockUpdated'))
    showToast('ok', editProduct ? 'Cập nhật sản phẩm & đồng bộ tồn kho thành công!' : 'Thêm sản phẩm thành công!')
  }

  const handleQuickStockChange = async (product, nextStock) => {
    const cleanStock = Math.max(0, Number(nextStock || 0))
    setProducts(prev => prev.map(p => p.id === product.id ? { ...p, stock: cleanStock } : p))
    try {
      await updateAdminProduct(product.id, { stock: cleanStock })
      window.dispatchEvent(new Event('productStockUpdated'))
      showToast(
        'ok',
        cleanStock > 0
          ? `Đã cập nhật tồn kho "${product.name.slice(0, 28)}" -> Còn hàng (${cleanStock})`
          : `Đã cập nhật "${product.name.slice(0, 28)}" -> Hết hàng (0)`
      )
    } catch (e) {
      fetchProducts()
      showToast('err', e?.response?.data?.detail || 'Không thể cập nhật tồn kho')
    }
  }

  const handleDelete = async () => {
    if (!deleteTarget) return
    setDeleteLoading(true)
    try {
      await deleteAdminProduct(deleteTarget.id)
      setDeleteTarget(null)
      fetchProducts()
      showToast('ok', `Đã xóa sản phẩm "${deleteTarget.name}"`)
    } catch (e) {
      showToast('err', e?.response?.data?.detail || 'Xóa thất bại')
      setDeleteTarget(null)
    } finally {
      setDeleteLoading(false)
    }
  }

  return (
    <AdminLayout>
      {/* Toast */}
      <AnimatePresence>
        {toast && (
          <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            className={`fixed top-20 right-6 z-50 flex items-center gap-3 rounded-2xl border px-5 py-3 shadow-lg text-sm font-medium
              ${toast.type === 'ok'
                ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                : 'border-red-200 bg-red-50 text-red-700'
              }`}
          >
            {toast.type === 'ok'
              ? <CheckCircle2 className="h-4 w-4 shrink-0" />
              : <AlertCircle className="h-4 w-4 shrink-0" />}
            {toast.text}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Modals */}
      <AnimatePresence>
        {showModal && (
          <ProductModal
            product={editProduct}
            onClose={handleCloseModal}
            onSaved={handleModalSaved}
          />
        )}
        {deleteTarget && (
          <DeleteConfirmDialog
            product={deleteTarget}
            onConfirm={handleDelete}
            onCancel={() => setDeleteTarget(null)}
            loading={deleteLoading}
          />
        )}
      </AnimatePresence>

      {/* Header */}
      <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="mb-6 flex items-center justify-between">
        <div>
          <p className="section-eyebrow">Quản trị</p>
          <h1 className="section-title mt-0">Quản lý sản phẩm</h1>
          <p className="text-ink-muted">{products.length} sản phẩm trong hệ thống</p>
        </div>
        <button type="button" className="btn btn-primary" onClick={handleOpenAdd}>
          <Plus className="h-4 w-4" /> Thêm sản phẩm
        </button>
      </motion.div>

      {/* Filters */}
      <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="mb-5 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-56">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-faint" />
          <input
            type="text"
            value={search}
            onChange={handleSearch}
            placeholder="Tìm theo tên hoặc SKU..."
            className="input pl-9 w-full"
          />
        </div>
        <div className="flex items-center gap-1.5 flex-wrap">
          {CATEGORIES.map(c => (
            <button
              key={c.value}
              type="button"
              onClick={() => handleCat(c.value)}
              className={`rounded-full px-4 py-1.5 text-sm font-medium transition-all duration-150
                ${category === c.value
                  ? 'bg-brand text-white shadow-sm'
                  : 'bg-surface-100 dark:bg-slate-800 text-ink-muted dark:text-slate-300 hover:bg-surface-200 dark:hover:bg-slate-700'
                }`}
            >
              {c.label}
            </button>
          ))}
        </div>
      </motion.div>

      {/* Table */}
      <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="card p-0 overflow-hidden">
        {loading ? (
          <div className="space-y-3 p-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="skeleton shimmer h-12 rounded-lg" />
            ))}
          </div>
        ) : paginated.length === 0 ? (
          <div className="flex flex-col items-center gap-3 py-16 text-ink-muted">
            <Package className="h-10 w-10 opacity-30" />
            <p className="text-sm">Không tìm thấy sản phẩm nào.</p>
          </div>
        ) : (
          <motion.table
            variants={staggerContainer(0.04)}
            initial="hidden"
            animate="show"
            className="data-table w-full"
          >
            <thead>
              <tr>
                <th>Sản phẩm</th>
                <th>Danh mục</th>
                <th>Giá</th>
                <th>Tồn kho</th>
                <th>Hành động</th>
              </tr>
            </thead>
            <tbody>
              {paginated.map(product => (
                <motion.tr
                  key={product.id}
                  variants={fadeSlideUp}
                  className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors"
                >
                  <td>
                    <div>
                      <p className="text-sm font-semibold text-slate-900 dark:text-slate-100">{product.name}</p>
                      <p className="mt-0.5 font-mono text-xs text-slate-500 dark:text-slate-400">{product.sku}</p>
                    </div>
                  </td>
                  <td><CategoryBadge category={product.category} /></td>
                  <td className="text-sm font-mono font-bold text-slate-900 dark:text-slate-100">{formatPrice(product.price)}</td>
                  <td>
                    <StockCell
                      stock={product.stock}
                      onQuickChange={(nextVal) => handleQuickStockChange(product, nextVal)}
                    />
                  </td>
                  <td>
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        className="btn btn-outline btn-sm gap-1.5"
                        onClick={() => handleOpenEdit(product)}
                      >
                        <Pencil className="h-3.5 w-3.5" /> Sửa
                      </button>
                      <button
                        type="button"
                        className="flex items-center gap-1.5 rounded-lg border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs font-medium text-danger-700 hover:bg-red-100 transition-colors"
                        onClick={() => setDeleteTarget(product)}
                      >
                        <Trash2 className="h-3.5 w-3.5" /> Xóa
                      </button>
                    </div>
                  </td>
                </motion.tr>
              ))}
            </tbody>
          </motion.table>
        )}
      </motion.div>

      {/* Pagination */}
      {!loading && filtered.length > PAGE_SIZE && (
        <motion.div
          variants={fadeSlideUp}
          initial="hidden"
          animate="show"
          className="mt-5 flex items-center justify-between"
        >
          <p className="text-sm text-ink-muted">
            Hiển thị {(page - 1) * PAGE_SIZE + 1}–{Math.min(page * PAGE_SIZE, filtered.length)} trong {filtered.length} sản phẩm
          </p>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setPage(p => Math.max(1, p - 1))}
              disabled={page === 1}
              className="btn btn-ghost btn-sm disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            {Array.from({ length: Math.min(totalPages, 5) }, (_, i) => {
              const pg = i + 1
              return (
                <button
                  key={pg}
                  type="button"
                  onClick={() => setPage(pg)}
                  className={`h-8 w-8 rounded-lg text-sm font-medium transition-colors
                    ${page === pg ? 'bg-brand text-white' : 'text-ink-muted hover:bg-surface-100'}`}
                >
                  {pg}
                </button>
              )
            })}
            {totalPages > 5 && <span className="px-1 text-ink-faint">…</span>}
            <button
              type="button"
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="btn btn-ghost btn-sm disabled:opacity-40"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </motion.div>
      )}
    </AdminLayout>
  )
}
