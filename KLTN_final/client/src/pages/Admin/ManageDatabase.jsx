import { useEffect, useState, useMemo } from 'react'
import { useLocation, Link } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import AdminModal from '../../components/Admin/AdminModal.jsx'
import {
  Database, Users, Package, ShoppingBag, Tag,
  Search, RefreshCw, Download, Code,
  CheckCircle2, ChevronLeft, ChevronRight, X,
  Star, Headphones, Layers, Server, ArrowLeft, Shield, Bell
} from 'lucide-react'
import api from '../../services/api.js'
import { getAdminUsers, getAdminOrders } from '../../services/admin.service.js'
import { getProducts } from '../../services/product.service.js'
import { getActiveCoupons } from '../../services/coupon.service.js'
import { formatPrice } from '../../utils/formatPrice.js'
import { AdminLayout } from './Dashboard.jsx'
import { EASE_PREMIUM } from '../../utils/motion.js'

const TABLES = [
  { key: 'products', label: 'Bảng products (Sản phẩm)', icon: Package, color: 'text-purple-500' },
  { key: 'categories', label: 'Bảng categories (Danh mục)', icon: Layers, color: 'text-emerald-600' },
  { key: 'product_images', label: 'Bảng product_images (Ảnh SP)', icon: Package, color: 'text-fuchsia-500' },
  { key: 'orders', label: 'Bảng orders (Đơn hàng)', icon: ShoppingBag, color: 'text-emerald-500' },
  { key: 'order_items', label: 'Bảng order_items (CT Đơn hàng)', icon: Layers, color: 'text-teal-500' },
  { key: 'sepay_transactions', label: 'Bảng sepay_transactions (GD SePay)', icon: Server, color: 'text-indigo-500' },
  { key: 'payment_audit_logs', label: 'Bảng payment_audit_logs (Đối soát)', icon: Shield, color: 'text-sky-500' },
  { key: 'users', label: 'Bảng users (Người dùng)', icon: Users, color: 'text-blue-500' },
  { key: 'roles', label: 'Bảng roles (Phân quyền)', icon: Shield, color: 'text-orange-500' },
  { key: 'coupons', label: 'Bảng coupons (Kho Voucher)', icon: Tag, color: 'text-amber-500' },
  { key: 'spin_prizes', label: 'Bảng spin_prizes (Quà Vòng Quay)', icon: Tag, color: 'text-pink-500' },
  { key: 'user_vouchers', label: 'Bảng user_vouchers (Ví Voucher KH)', icon: Tag, color: 'text-violet-500' },
  { key: 'knowledge_base', label: 'Bảng knowledge_base (Tri thức AI)', icon: Database, color: 'text-rose-500' },
  { key: 'reviews', label: 'Bảng reviews (Đánh giá)', icon: Star, color: 'text-yellow-500' },
  { key: 'support_tickets', label: 'Bảng support_tickets (Hỗ trợ)', icon: Headphones, color: 'text-cyan-500' },
  { key: 'notifications', label: 'Bảng notifications (Thông báo KH)', icon: Bell, color: 'text-indigo-500' },
]

export default function ManageDatabase() {
  const location = useLocation()
  const isAdminPath = location.pathname.startsWith('/admin')

  const [activeTable, setActiveTable] = useState('products')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const pageSize = 15

  const [loading, setLoading] = useState(true)
  const [roles, setRoles] = useState([])
  const [categories, setCategories] = useState([])
  const [productImages, setProductImages] = useState([])
  const [users, setUsers] = useState([])
  const [orders, setOrders] = useState([])
  const [orderItems, setOrderItems] = useState([])
  const [products, setProducts] = useState([])
  const [coupons, setCoupons] = useState([])
  const [reviews, setReviews] = useState([])
  const [supportTickets, setSupportTickets] = useState([])
  const [sepayTransactions, setSepayTransactions] = useState([])
  const [paymentAuditLogs, setPaymentAuditLogs] = useState([])
  const [spinPrizes, setSpinPrizes] = useState([])
  const [userVouchers, setUserVouchers] = useState([])
  const [knowledgeBase, setKnowledgeBase] = useState([])
  const [notifications, setNotifications] = useState([])
  const [selectedRow, setSelectedRow] = useState(null)

  const fetchData = async () => {
    setLoading(true)
    try {
      // 1. Try unified public inspection endpoint first
      try {
        const res = await api.get('/database/all')
        if (res.data) {
          if (Array.isArray(res.data.roles)) setRoles(res.data.roles)
          if (Array.isArray(res.data.categories)) setCategories(res.data.categories)
          if (Array.isArray(res.data.product_images)) setProductImages(res.data.product_images)
          if (Array.isArray(res.data.users)) setUsers(res.data.users)
          if (Array.isArray(res.data.orders)) setOrders(res.data.orders)
          if (Array.isArray(res.data.order_items)) setOrderItems(res.data.order_items)
          if (Array.isArray(res.data.products)) setProducts(res.data.products)
          if (Array.isArray(res.data.coupons)) setCoupons(res.data.coupons)
          if (Array.isArray(res.data.reviews)) setReviews(res.data.reviews)
          if (Array.isArray(res.data.support_tickets)) setSupportTickets(res.data.support_tickets)
          if (Array.isArray(res.data.sepay_transactions)) setSepayTransactions(res.data.sepay_transactions)
          if (Array.isArray(res.data.payment_audit_logs)) setPaymentAuditLogs(res.data.payment_audit_logs)
          if (Array.isArray(res.data.spin_prizes)) setSpinPrizes(res.data.spin_prizes)
          if (Array.isArray(res.data.user_vouchers)) setUserVouchers(res.data.user_vouchers)
          if (Array.isArray(res.data.knowledge_base)) setKnowledgeBase(res.data.knowledge_base)
          if (Array.isArray(res.data.notifications)) setNotifications(res.data.notifications)
          return
        }
      } catch (err) {
        console.warn('Unified database endpoint unavailable, falling back to individual calls:', err)
      }

      // 2. Fallback to individual service calls
      const [uRes, oRes, pRes, cRes] = await Promise.allSettled([
        getAdminUsers(),
        getAdminOrders(),
        getProducts({ limit: 1000 }),
        getActiveCoupons()
      ])
      if (uRes.status === 'fulfilled') setUsers(uRes.value || [])
      if (oRes.status === 'fulfilled') setOrders(oRes.value || [])
      if (pRes.status === 'fulfilled') setProducts(pRes.value?.items || pRes.value || [])
      if (cRes.status === 'fulfilled') setCoupons(cRes.value || [])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
  }, [])

  // Filtered rows for current active table
  const currentData = useMemo(() => {
    let list = []
    if (activeTable === 'roles') list = roles
    else if (activeTable === 'categories') list = categories
    else if (activeTable === 'product_images') list = productImages
    else if (activeTable === 'users') list = users
    else if (activeTable === 'orders') list = orders
    else if (activeTable === 'order_items') list = orderItems
    else if (activeTable === 'products') list = products
    else if (activeTable === 'coupons') list = coupons
    else if (activeTable === 'reviews') list = reviews
    else if (activeTable === 'support_tickets') list = supportTickets
    else if (activeTable === 'sepay_transactions') list = sepayTransactions
    else if (activeTable === 'payment_audit_logs') list = paymentAuditLogs
    else if (activeTable === 'spin_prizes') list = spinPrizes
    else if (activeTable === 'user_vouchers') list = userVouchers
    else if (activeTable === 'knowledge_base') list = knowledgeBase
    else if (activeTable === 'notifications') list = notifications

    if (!search.trim()) return list
    const q = search.toLowerCase().trim()

    return list.filter(item => {
      return Object.values(item).some(val => {
        if (val === null || val === undefined) return false
        if (typeof val === 'object') return JSON.stringify(val).toLowerCase().includes(q)
        return String(val).toLowerCase().includes(q)
      })
    })
  }, [activeTable, roles, categories, productImages, users, orders, orderItems, products, coupons, reviews, supportTickets, sepayTransactions, paymentAuditLogs, spinPrizes, userVouchers, knowledgeBase, notifications, search])

  const totalPages = Math.max(1, Math.ceil(currentData.length / pageSize))
  const paginatedData = useMemo(() => {
    const start = (page - 1) * pageSize
    return currentData.slice(start, start + pageSize)
  }, [currentData, page, pageSize])

  const handleExportJSON = () => {
    const jsonStr = JSON.stringify(currentData, null, 2)
    const blob = new Blob([jsonStr], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${activeTable}_export.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  const databaseContent = (
    <div className="space-y-6">
      {/* Header bar */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35, ease: EASE_PREMIUM }}
        className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-surface-200 dark:border-slate-800 pb-5"
      >
        <div className="flex items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 dark:bg-indigo-950/80 border border-indigo-100 dark:border-indigo-900 text-indigo-600 dark:text-indigo-400 shadow-sm">
            <Database className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-2xl font-black text-ink dark:text-white tracking-tight">Chi tiết Bảng CSDL (Live Database)</h1>
            <p className="text-xs text-ink-muted dark:text-slate-400">
              Kiểm tra trực tiếp các bản ghi thực tế, cấu trúc trường và dữ liệu đang lưu trong hệ thống
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleExportJSON}
            className="btn btn-outline btn-sm text-xs gap-1.5 font-bold"
            title="Xuất bảng hiện tại ra file JSON"
          >
            <Download className="h-3.5 w-3.5" /> Xuất JSON
          </button>
          <button
            onClick={fetchData}
            disabled={loading}
            className="btn btn-primary btn-sm text-xs gap-1.5 font-bold shadow-sm"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} /> Làm mới
          </button>
        </div>
      </motion.div>

      {/* Database Overview Metric Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
        <div className="card p-4 bg-white dark:bg-slate-900 border border-surface-200 dark:border-slate-800 rounded-2xl shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
            <span>Bảng users</span>
            <Users className="h-4 w-4 text-blue-500" />
          </div>
          <div className="text-2xl font-black text-slate-900 dark:text-white">{users.length}</div>
          <p className="text-[11px] text-slate-400 mt-0.5">Khách hàng & Quản trị viên</p>
        </div>

        <div className="card p-4 bg-white dark:bg-slate-900 border border-surface-200 dark:border-slate-800 rounded-2xl shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
            <span>Bảng orders</span>
            <ShoppingBag className="h-4 w-4 text-emerald-500" />
          </div>
          <div className="text-2xl font-black text-slate-900 dark:text-white">{orders.length}</div>
          <p className="text-[11px] text-slate-400 mt-0.5">Đơn hàng hoàn tất</p>
        </div>

        <div className="card p-4 bg-white dark:bg-slate-900 border border-surface-200 dark:border-slate-800 rounded-2xl shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
            <span>Bảng products</span>
            <Package className="h-4 w-4 text-purple-500" />
          </div>
          <div className="text-2xl font-black text-slate-900 dark:text-white">{products.length}</div>
          <p className="text-[11px] text-slate-400 mt-0.5">Sản phẩm trong kho</p>
        </div>

        <div className="card p-4 bg-white dark:bg-slate-900 border border-surface-200 dark:border-slate-800 rounded-2xl shadow-sm">
          <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
            <span>Trạng thái CSDL</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-500" />
          </div>
          <div className="text-sm font-black text-emerald-600 dark:text-emerald-400">PostgreSQL & Mongo OK</div>
          <p className="text-[11px] text-slate-400 mt-0.5">15 Bảng quan hệ & FK đồng bộ</p>
        </div>
      </div>

      {/* Table Selector Tabs & Search */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 bg-white dark:bg-slate-900 p-3.5 rounded-2xl border border-surface-200 dark:border-slate-800 shadow-sm">
        {/* Table Tab Buttons */}
        <div className="flex flex-wrap items-center gap-1.5">
          {TABLES.map(tab => {
            const Icon = tab.icon
            const isSelected = activeTable === tab.key
            return (
              <button
                key={tab.key}
                onClick={() => { setActiveTable(tab.key); setPage(1); setSearch(''); }}
                className={`flex items-center gap-2 px-3.5 py-2 rounded-xl text-xs font-bold transition-all ${
                  isSelected
                    ? 'bg-brand text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                <Icon className={`h-4 w-4 ${isSelected ? 'text-white' : tab.color}`} />
                <span>{tab.label}</span>
              </button>
            )
          })}
        </div>

        {/* Search in current table */}
        <div className="relative w-full md:w-64">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-3.5 w-3.5 text-slate-400" />
          <input
            type="text"
            placeholder={`Tìm kiếm trong ${activeTable}...`}
            value={search}
            onChange={e => { setSearch(e.target.value); setPage(1); }}
            className="w-full pl-9 pr-3 py-1.5 text-xs rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:border-brand"
          />
        </div>
      </div>

      {/* Table Display */}
      <div className="card overflow-hidden bg-white dark:bg-slate-900 border border-surface-200 dark:border-slate-800 rounded-3xl shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-slate-800/80 border-b border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-400 uppercase tracking-wider font-bold text-[10px]">
              {activeTable === 'roles' && (
                <tr>
                  <th className="p-3.5">Role ID (PK)</th>
                  <th className="p-3.5">Tên phân quyền</th>
                  <th className="p-3.5">Mô tả quyền hạn</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'categories' && (
                <tr>
                  <th className="p-3.5">Category ID (PK)</th>
                  <th className="p-3.5">Mã danh mục</th>
                  <th className="p-3.5">Tên danh mục</th>
                  <th className="p-3.5">Parent ID (FK tự tham chiếu)</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'product_images' && (
                <tr>
                  <th className="p-3.5">ID (PK)</th>
                  <th className="p-3.5">Product ID (FK)</th>
                  <th className="p-3.5">Tên sản phẩm</th>
                  <th className="p-3.5">Đường dẫn ảnh (image_url)</th>
                  <th className="p-3.5">Thứ tự</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'users' && (
                <tr>
                  <th className="p-3.5">ID</th>
                  <th className="p-3.5">Họ và tên</th>
                  <th className="p-3.5">Email</th>
                  <th className="p-3.5">Số điện thoại</th>
                  <th className="p-3.5">Vai trò (Role)</th>
                  <th className="p-3.5">Điểm thưởng</th>
                  <th className="p-3.5">Địa chỉ lưu</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'orders' && (
                <tr>
                  <th className="p-3.5">Mã đơn</th>
                  <th className="p-3.5">SĐT người nhận</th>
                  <th className="p-3.5">Địa chỉ giao hàng</th>
                  <th className="p-3.5">PT Thanh toán</th>
                  <th className="p-3.5">Trạng thái</th>
                  <th className="p-3.5">Tổng tiền</th>
                  <th className="p-3.5">Coupon</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'products' && (
                <tr>
                  <th className="p-3.5">ID</th>
                  <th className="p-3.5">Mã SKU</th>
                  <th className="p-3.5">Tên sản phẩm</th>
                  <th className="p-3.5">Danh mục</th>
                  <th className="p-3.5">Giá niêm yết</th>
                  <th className="p-3.5">Tồn kho</th>
                  <th className="p-3.5">Công suất (W)</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'coupons' && (
                <tr>
                  <th className="p-3.5">Mã Code</th>
                  <th className="p-3.5">Mức giảm (%)</th>
                  <th className="p-3.5">Đơn tối thiểu</th>
                  <th className="p-3.5">Tồn kho</th>
                  <th className="p-3.5">Đã dùng</th>
                  <th className="p-3.5">Mô tả</th>
                  <th className="p-3.5">Trạng thái</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'payment_audit_logs' && (
                <tr>
                  <th className="p-3.5">ID</th>
                  <th className="p-3.5">Loại sự kiện</th>
                  <th className="p-3.5">SePay ID (FK)</th>
                  <th className="p-3.5">Order ID (FK)</th>
                  <th className="p-3.5">Hành động</th>
                  <th className="p-3.5">Lý do / Ghi chú</th>
                  <th className="p-3.5">Thời gian</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'spin_prizes' && (
                <tr>
                  <th className="p-3.5">Prize ID</th>
                  <th className="p-3.5">Mã Quà / FK Coupon</th>
                  <th className="p-3.5">Loại quà</th>
                  <th className="p-3.5">Tên phần quà</th>
                  <th className="p-3.5">Tồn kho</th>
                  <th className="p-3.5">Trạng thái</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'user_vouchers' && (
                <tr>
                  <th className="p-3.5">ID</th>
                  <th className="p-3.5">User ID (FK)</th>
                  <th className="p-3.5">Mã Voucher (FK)</th>
                  <th className="p-3.5">Tên phần quà</th>
                  <th className="p-3.5">Số lượng</th>
                  <th className="p-3.5">Trạng thái</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'reviews' && (
                <tr>
                  <th className="p-3.5">ID</th>
                  <th className="p-3.5">Product ID</th>
                  <th className="p-3.5">Người đánh giá</th>
                  <th className="p-3.5">Đánh giá (Sao)</th>
                  <th className="p-3.5">Bình luận</th>
                  <th className="p-3.5">Thời gian</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'support_tickets' && (
                <tr>
                  <th className="p-3.5">Mã Ticket</th>
                  <th className="p-3.5">Khách hàng</th>
                  <th className="p-3.5">Mã đơn</th>
                  <th className="p-3.5">Chủ đề</th>
                  <th className="p-3.5">Trạng thái</th>
                  <th className="p-3.5">Thời gian</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'sepay_transactions' && (
                <tr>
                  <th className="p-3.5">SePay ID</th>
                  <th className="p-3.5">Ngân hàng</th>
                  <th className="p-3.5">Mã TT / Đơn</th>
                  <th className="p-3.5">Số tiền</th>
                  <th className="p-3.5">Nội dung CK</th>
                  <th className="p-3.5">Trạng thái đối soát</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'order_items' && (
                <tr>
                  <th className="p-3.5">Mã đơn (FK)</th>
                  <th className="p-3.5">User ID (FK)</th>
                  <th className="p-3.5">Product ID (FK)</th>
                  <th className="p-3.5">Tên sản phẩm</th>
                  <th className="p-3.5">Đơn giá</th>
                  <th className="p-3.5">SL</th>
                  <th className="p-3.5">Thành tiền</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'knowledge_base' && (
                <tr>
                  <th className="p-3.5">Mã Tri thức</th>
                  <th className="p-3.5">Nguồn dữ liệu</th>
                  <th className="p-3.5">Phân loại</th>
                  <th className="p-3.5">Tiêu đề / Câu hỏi</th>
                  <th className="p-3.5">Nội dung tóm tắt</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
              {activeTable === 'notifications' && (
                <tr>
                  <th className="p-3.5">ID (PK)</th>
                  <th className="p-3.5">User ID (FK)</th>
                  <th className="p-3.5">Phân loại</th>
                  <th className="p-3.5">Tiêu đề thông báo</th>
                  <th className="p-3.5">Nội dung chi tiết</th>
                  <th className="p-3.5">Thời gian</th>
                  <th className="p-3.5 text-right">Chi tiết</th>
                </tr>
              )}
            </thead>

            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-slate-700 dark:text-slate-200">
              {paginatedData.length === 0 ? (
                <tr>
                  <td colSpan="8" className="p-8 text-center text-slate-400">
                    {loading ? 'Đang tải dữ liệu từ CSDL...' : 'Không tìm thấy bản ghi nào phù hợp'}
                  </td>
                </tr>
              ) : (
                paginatedData.map((row, idx) => {
                  return (
                    <tr key={idx} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors">
                      {/* Roles Columns */}
                      {activeTable === 'roles' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-orange-600 dark:text-orange-400">#{row.id}</td>
                          <td className="p-3.5 font-mono font-bold uppercase">{row.name}</td>
                          <td className="p-3.5 text-slate-500">{row.description || 'Phân quyền hệ thống'}</td>
                        </>
                      )}

                      {/* Categories Columns */}
                      {activeTable === 'categories' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-emerald-600 dark:text-emerald-400">#{row.id}</td>
                          <td className="p-3.5 font-mono text-xs font-bold">{row.code}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white">{row.name}</td>
                          <td className="p-3.5 font-mono text-indigo-600 dark:text-indigo-400">
                            {row.parent_id ? `Parent #${row.parent_id}` : 'ROOT (Danh mục gốc)'}
                          </td>
                        </>
                      )}

                      {/* Product Images Columns */}
                      {activeTable === 'product_images' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-fuchsia-600 dark:text-fuchsia-400">#{row.id}</td>
                          <td className="p-3.5 font-mono font-bold text-purple-600 dark:text-cyan-400">Prod #{row.product_id}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white max-w-[240px] truncate" title={row.product_name}>
                            {row.product_name}
                          </td>
                          <td className="p-3.5 font-mono text-[11px] text-slate-500 max-w-[260px] truncate" title={row.image_url}>
                            {row.image_url}
                          </td>
                          <td className="p-3.5 font-mono">{row.sort_order}</td>
                        </>
                      )}

                      {/* Users Columns */}
                      {activeTable === 'users' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-indigo-600 dark:text-indigo-400">#{row.id}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white">{row.fullName || row.full_name}</td>
                          <td className="p-3.5 font-mono text-slate-500">{row.email}</td>
                          <td className="p-3.5">{row.phone || '—'}</td>
                          <td className="p-3.5">
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                              row.role === 'admin'
                                ? 'bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300'
                                : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                            }`}>
                              {row.role}
                            </span>
                          </td>
                          <td className="p-3.5 font-bold text-amber-500">{row.points || 0} pts</td>
                          <td className="p-3.5 max-w-[200px] truncate" title={(row.addresses || []).join(', ')}>
                            {(row.addresses || [])[0] || '—'}
                          </td>
                        </>
                      )}

                      {/* Orders Columns */}
                      {activeTable === 'orders' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-indigo-600 dark:text-indigo-400">
                            <div>#{row.id}</div>
                            <div className="text-[10px] text-slate-400">{row.payment_code || row.paymentCode || `DH${String(row.id).padStart(6, '0')}`}</div>
                          </td>
                          <td className="p-3.5 font-mono">{row.phone || '—'}</td>
                          <td className="p-3.5 max-w-[220px] truncate" title={row.shippingAddress || row.shipping_address}>
                            {row.shippingAddress || row.shipping_address}
                          </td>
                          <td className="p-3.5 uppercase font-mono text-[11px] font-bold text-slate-600 dark:text-slate-300">
                            <div>{row.paymentMethod || row.payment_method}</div>
                            <span className={`inline-block mt-0.5 px-1.5 py-0.5 rounded text-[9px] font-bold ${
                              (row.payment_status || row.paymentStatus) === 'paid'
                                ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                                : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400'
                            }`}>
                              {(row.payment_status || row.paymentStatus || 'unpaid').toUpperCase()}
                            </span>
                          </td>
                          <td className="p-3.5">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-50 dark:bg-amber-950 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                              {row.status}
                            </span>
                          </td>
                          <td className="p-3.5 font-bold text-emerald-600 dark:text-emerald-400">
                            <div>{formatPrice(row.totalPrice || row.total_price || 0)}</div>
                            {(row.paid_amount > 0 || row.paidAmount > 0) && (
                              <div className="text-[10px] font-mono text-sky-600 dark:text-sky-400">
                                Đã thu: {formatPrice(row.paid_amount || row.paidAmount)}
                              </div>
                            )}
                          </td>
                          <td className="p-3.5 font-mono text-[11px]">{row.couponCode || row.coupon_code || '—'}</td>
                        </>
                      )}

                      {/* Products Columns */}
                      {activeTable === 'products' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-indigo-600 dark:text-indigo-400">#{row.id}</td>
                          <td className="p-3.5 font-mono text-[11px] text-slate-500">{row.sku}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white max-w-[250px] truncate" title={row.name}>
                            {row.name}
                          </td>
                          <td className="p-3.5 capitalize">{row.category}</td>
                          <td className="p-3.5 font-bold text-purple-600 dark:text-cyan-400">{formatPrice(row.price)}</td>
                          <td className="p-3.5 font-bold">{row.stock}</td>
                          <td className="p-3.5">{row.estimated_wattage || 0}W</td>
                        </>
                      )}

                      {/* Coupons Columns */}
                      {activeTable === 'coupons' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-amber-600 dark:text-amber-400">{row.code}</td>
                          <td className="p-3.5 font-bold text-emerald-600">{row.discountPercent || row.discount_percent}%</td>
                          <td className="p-3.5">{formatPrice(row.minOrder || row.min_order || 0)}</td>
                          <td className="p-3.5 font-bold text-indigo-600 dark:text-indigo-400">{row.quantity ?? 100}</td>
                          <td className="p-3.5 font-mono text-slate-500">{row.used_count ?? row.usedCount ?? 0}</td>
                          <td className="p-3.5 text-slate-500 max-w-[240px] truncate" title={row.description}>{row.description}</td>
                          <td className="p-3.5">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700">
                              {row.is_active !== false ? 'Đang bật' : 'Tạm ngưng'}
                            </span>
                          </td>
                        </>
                      )}

                      {/* Payment Audit Logs Columns */}
                      {activeTable === 'payment_audit_logs' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-sky-600 dark:text-sky-400">#{row.id}</td>
                          <td className="p-3.5 font-mono text-xs font-bold">{row.event_type}</td>
                          <td className="p-3.5 font-mono text-indigo-600 dark:text-indigo-400">{row.sepay_id ? `#${row.sepay_id}` : '—'}</td>
                          <td className="p-3.5 font-mono text-emerald-600 dark:text-emerald-400">{row.order_id ? `Đơn #${row.order_id}` : '—'}</td>
                          <td className="p-3.5 font-mono text-[11px]">{row.action}</td>
                          <td className="p-3.5 max-w-[240px] truncate text-slate-500" title={row.reason}>{row.reason}</td>
                          <td className="p-3.5 text-slate-400 text-[11px] font-mono">{String(row.created_at || '').slice(0, 19)}</td>
                        </>
                      )}

                      {/* Spin Prizes Columns */}
                      {activeTable === 'spin_prizes' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-pink-600 dark:text-pink-400">{row.id}</td>
                          <td className="p-3.5 font-mono font-bold text-amber-600 dark:text-amber-400">{row.code}</td>
                          <td className="p-3.5 uppercase font-bold text-[10px]">{row.type}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white max-w-[240px] truncate" title={row.title}>{row.title}</td>
                          <td className="p-3.5 font-bold text-emerald-600">{row.quantity ?? 0}</td>
                          <td className="p-3.5">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700">
                              {row.isActive !== false ? 'Đang mở' : 'Tạm khóa'}
                            </span>
                          </td>
                        </>
                      )}

                      {/* User Vouchers Columns */}
                      {activeTable === 'user_vouchers' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-violet-600 dark:text-violet-400">#{row.id}</td>
                          <td className="p-3.5 font-mono font-bold">User #{row.user_id}</td>
                          <td className="p-3.5 font-mono font-bold text-amber-600 dark:text-amber-400">{row.code}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white max-w-[240px] truncate" title={row.title}>{row.title}</td>
                          <td className="p-3.5 font-bold text-indigo-600 dark:text-indigo-400">x{row.quantity ?? 1}</td>
                          <td className="p-3.5">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700">
                              {row.is_used ? 'Đã dùng' : 'Còn hiệu lực'}
                            </span>
                          </td>
                        </>
                      )}

                      {/* Reviews Columns */}
                      {activeTable === 'reviews' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-indigo-600 dark:text-indigo-400">#{row.id}</td>
                          <td className="p-3.5 font-mono text-slate-500">#{row.product_id}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white">{row.user_name}</td>
                          <td className="p-3.5 font-bold text-amber-500 flex items-center gap-1">
                            {row.rating} <Star className="h-3.5 w-3.5 fill-amber-500" />
                          </td>
                          <td className="p-3.5 max-w-[250px] truncate" title={row.comment}>{row.comment}</td>
                          <td className="p-3.5 text-slate-400 text-[11px] font-mono">{String(row.created_at).slice(0, 10)}</td>
                        </>
                      )}

                      {/* Support Tickets Columns */}
                      {activeTable === 'support_tickets' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-cyan-600 dark:text-cyan-400">#{row.id}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white">{row.user_name}</td>
                          <td className="p-3.5 font-mono text-slate-500">#{row.order_id}</td>
                          <td className="p-3.5 font-semibold max-w-[200px] truncate" title={row.subject}>{row.subject}</td>
                          <td className="p-3.5">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-cyan-50 text-cyan-700">
                              {row.status}
                            </span>
                          </td>
                          <td className="p-3.5 text-slate-400 text-[11px] font-mono">{String(row.created_at).slice(0, 10)}</td>
                        </>
                      )}

                      {/* SePay Transactions Columns */}
                      {activeTable === 'sepay_transactions' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-indigo-600 dark:text-indigo-400">#{row.sepay_id}</td>
                          <td className="p-3.5 font-bold">{row.gateway}</td>
                          <td className="p-3.5 font-mono text-xs">{row.payment_code || (row.order_id ? `Đơn #${row.order_id}` : '—')}</td>
                          <td className="p-3.5 font-mono font-bold text-emerald-600 dark:text-emerald-400">{formatPrice(row.transfer_amount || 0)}</td>
                          <td className="p-3.5 max-w-[220px] truncate font-mono text-[11px]" title={row.content}>{row.content}</td>
                          <td className="p-3.5">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300">
                              {row.verification_status}
                            </span>
                          </td>
                        </>
                      )}

                      {/* Order Items Relational Columns */}
                      {activeTable === 'order_items' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-indigo-600 dark:text-indigo-400">
                            #{row.order_id} ({row.payment_code})
                          </td>
                          <td className="p-3.5 font-mono text-slate-500">User #{row.user_id}</td>
                          <td className="p-3.5 font-mono font-bold text-purple-600 dark:text-cyan-400">Prod #{row.product_id}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white max-w-[240px] truncate" title={row.product_name}>
                            {row.product_name}
                          </td>
                          <td className="p-3.5 font-mono">{formatPrice(row.unit_price || 0)}</td>
                          <td className="p-3.5 font-bold">{row.qty}</td>
                          <td className="p-3.5 font-mono font-bold text-emerald-600 dark:text-emerald-400">{formatPrice(row.subtotal || 0)}</td>
                        </>
                      )}

                      {/* Knowledge Base Columns */}
                      {activeTable === 'knowledge_base' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-rose-600 dark:text-rose-400">{row.id}</td>
                          <td className="p-3.5 font-mono text-[11px] text-slate-500">{row.source}</td>
                          <td className="p-3.5">
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-rose-50 dark:bg-rose-950 text-rose-700 dark:text-rose-300">
                              {row.category}
                            </span>
                          </td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white max-w-[220px] truncate" title={row.title}>
                            {row.title}
                          </td>
                          <td className="p-3.5 max-w-[280px] truncate text-slate-500" title={row.content}>
                            {row.content}
                          </td>
                        </>
                      )}

                      {/* Notifications Columns */}
                      {activeTable === 'notifications' && (
                        <>
                          <td className="p-3.5 font-mono font-bold text-indigo-600 dark:text-indigo-400">#{row.id}</td>
                          <td className="p-3.5 font-mono text-xs">{row.user_id ? `User #${row.user_id}` : 'ALL (Toàn bộ KH)'}</td>
                          <td className="p-3.5 uppercase font-bold text-[10px] text-indigo-600 dark:text-cyan-400">{row.type || 'system'}</td>
                          <td className="p-3.5 font-bold text-slate-900 dark:text-white max-w-[200px] truncate" title={row.title}>{row.title}</td>
                          <td className="p-3.5 max-w-[260px] truncate text-slate-500" title={row.message}>{row.message}</td>
                          <td className="p-3.5 font-mono text-[11px] text-slate-400">{String(row.created_at || '').slice(0, 19)}</td>
                        </>
                      )}

                      {/* Action Column */}
                      <td className="p-3.5 text-right">
                        <button
                          type="button"
                          onClick={() => setSelectedRow(row)}
                          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-[11px] font-semibold text-slate-600 dark:text-slate-300 transition-colors"
                        >
                          <Code className="h-3.5 w-3.5 text-indigo-500" />
                          <span>JSON</span>
                        </button>
                      </td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Controls */}
        <div className="flex items-center justify-between p-4 border-t border-slate-100 dark:border-slate-800 text-xs text-slate-500">
          <span>Hiển thị {paginatedData.length} trên tổng {currentData.length} bản ghi</span>
          <div className="flex items-center gap-1.5">
            <button
              disabled={page <= 1}
              onClick={() => setPage(p => Math.max(1, p - 1))}
              className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 disabled:opacity-40"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            <span className="font-bold px-2">Trang {page} / {totalPages}</span>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage(p => Math.min(totalPages, p + 1))}
              className="p-1.5 rounded-lg border border-slate-200 dark:border-slate-700 disabled:opacity-40"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Raw JSON Record Inspector Modal */}
      <AnimatePresence>
        {selectedRow && (
          <AdminModal open onClose={() => setSelectedRow(null)} backdropClassName="bg-black/70 backdrop-blur-sm">
            <motion.div
              initial={{ opacity: 0, scale: 0.94 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 0.94 }}
              className="relative w-full max-w-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-2xl max-h-[88dvh] flex flex-col"
              onClick={e => e.stopPropagation()}
            >
              <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3 mb-4">
                <div className="flex items-center gap-2">
                  <Code className="h-5 w-5 text-indigo-500" />
                  <h3 className="font-bold text-slate-900 dark:text-white text-sm">
                    Chi tiết bản ghi JSON: Bảng <span className="font-mono text-indigo-600 dark:text-indigo-400">{activeTable}</span> (#{selectedRow.id || selectedRow.code})
                  </h3>
                </div>
                <button onClick={() => setSelectedRow(null)} className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800">
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="flex-1 overflow-auto rounded-xl bg-slate-950 p-4 font-mono text-xs text-emerald-400">
                <pre>{JSON.stringify(selectedRow, null, 2)}</pre>
              </div>

              <div className="mt-4 flex justify-end">
                <button onClick={() => setSelectedRow(null)} className="btn btn-outline btn-sm text-xs">
                  Đóng cửa sổ
                </button>
              </div>
            </motion.div>
          </AdminModal>
        )}
      </AnimatePresence>
    </div>
  )

  if (isAdminPath) {
    return <AdminLayout>{databaseContent}</AdminLayout>
  }

  return (
    <div className="page-container py-8 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
      {/* Dev / Public Top Banner */}
      <div className="mb-6 p-4 rounded-2xl bg-gradient-to-r from-indigo-500/10 via-purple-500/10 to-brand/10 border border-indigo-200/50 dark:border-indigo-900/50 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand text-white font-black shadow-md">
            DB
          </div>
          <div>
            <h2 className="text-base font-black text-ink dark:text-white flex items-center gap-2">
              Trình Xem Trực Tiếp CSDL Hệ Thống (Database Explorer)
              <span className="text-[10px] bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 font-bold px-2 py-0.5 rounded-full">
                Live Data
              </span>
            </h2>
            <p className="text-xs text-ink-muted dark:text-slate-400">
              Bạn đang xem dữ liệu thực tế được lưu đồng bộ giữa PostgreSQL, MongoDB và File Store.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Link to="/" className="btn btn-outline btn-sm text-xs gap-1">
            <ArrowLeft className="h-3.5 w-3.5" /> Về Trang Chủ
          </Link>
          <Link to="/admin" className="btn btn-primary btn-sm text-xs gap-1">
            <Shield className="h-3.5 w-3.5" /> Quản Trị Admin
          </Link>
        </div>
      </div>

      {databaseContent}
    </div>
  )
}
