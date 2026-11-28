import { useEffect, useState, useMemo } from 'react'
import { motion } from 'framer-motion'
import { AdminLayout } from './Dashboard.jsx'
import { getAdminOrders, getAdminUsers } from '../../services/admin.service.js'
import { getProducts } from '../../services/product.service.js'
import { fadeSlideUp, staggerContainer } from '../../utils/motion.js'
import { formatPrice } from '../../utils/formatPrice.js'
import { PieChart, DollarSign, Users, Target, Activity } from 'lucide-react'

export default function Analytics() {
  const [orders, setOrders] = useState([])
  const [users, setUsers] = useState([])
  const [products, setProducts] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([getAdminOrders(), getAdminUsers(), getProducts()])
      .then(([o, u, p]) => {
        setOrders(Array.isArray(o) ? o : [])
        setUsers(Array.isArray(u) ? u : [])
        setProducts(Array.isArray(p) ? p : (p?.items || []))
      })
      .catch(() => { setOrders([]); setUsers([]); setProducts([]) })
      .finally(() => setLoading(false))
  }, [])

  const categoryRevenue = useMemo(() => {
    const rev = {}
    orders.forEach(o => {
      if (o.status === 'cancelled') return
      ;(o.items || []).forEach(item => {
        const p = products.find(prod => prod.id === item.productId)
        const cat = p?.category === 'laptop' ? 'Laptop Gaming & AI' : p?.category === 'pc' ? 'Máy tính bộ PC' : 'Linh kiện phần cứng'
        const sub = Number(item.subtotal || (item.unitPrice * (item.qty || 1)) || 0)
        rev[cat] = (rev[cat] || 0) + sub
      })
    })
    return Object.entries(rev).map(([name, value]) => ({ name, value })).sort((a, b) => b.value - a.value)
  }, [orders, products])

  const COLORS = ['#6366f1', '#10b981', '#f59e0b', '#8b5cf6', '#ec4899', '#06b6d4']

  const totalCategoryRev = useMemo(
    () => categoryRevenue.reduce((s, c) => s + c.value, 0),
    [categoryRevenue]
  )

  const donutGradient = useMemo(() => {
    if (!totalCategoryRev || categoryRevenue.length === 0) return '#334155'
    let currentPct = 0
    const stops = categoryRevenue.map((c, idx) => {
      const pct = (c.value / totalCategoryRev) * 100
      const start = currentPct
      const end = currentPct + pct
      currentPct = end
      const color = COLORS[idx % COLORS.length]
      return `${color} ${start.toFixed(1)}% ${end.toFixed(1)}%`
    })
    return `conic-gradient(${stops.join(', ')})`
  }, [categoryRevenue, totalCategoryRev])

  const topCustomers = useMemo(() => {
    const userSpend = {}
    orders.forEach(o => {
      if (o.status === 'cancelled') return
      userSpend[o.userId] = (userSpend[o.userId] || 0) + Number(o.totalPrice || 0)
    })
    return Object.entries(userSpend)
      .map(([userId, totalSpend]) => {
        const u = users.find(user => String(user.id) === String(userId))
        return {
          userId,
          name: u?.fullName || u?.email || `Khách hàng #${userId}`,
          email: u?.email || 'Khách hàng thành viên',
          totalSpend,
        }
      })
      .sort((a, b) => b.totalSpend - a.totalSpend)
      .slice(0, 5)
  }, [orders, users])

  const orderStats = useMemo(() => {
    const total = orders.length
    if (total === 0) return { completed: 0, cancelled: 0, completedPct: 0, cancelledPct: 0 }
    const cancelled = orders.filter(o => o.status === 'cancelled').length
    const completed = orders.filter(o => o.status !== 'cancelled').length
    return {
      total,
      completed,
      cancelled,
      completedPct: Math.round((completed / total) * 100),
      cancelledPct: Math.round((cancelled / total) * 100),
    }
  }, [orders])

  return (
    <AdminLayout>
      <motion.div variants={fadeSlideUp} initial="hidden" animate="show" className="mb-6">
        <p className="text-xs font-extrabold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
          Báo cáo chuyên sâu
        </p>
        <h1 className="text-2xl font-black text-slate-900 dark:text-white mt-0.5">
          Phân Tích Doanh Thu & Hiệu Suất Kinh Doanh
        </h1>
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
          Thống kê cơ cấu doanh thu theo ngành hàng, tỷ lệ xử lý đơn và nhóm khách hàng thân thiết.
        </p>
      </motion.div>

      {loading ? (
        <div className="flex justify-center p-20 text-sm text-slate-500">Đang tổng hợp dữ liệu phân tích...</div>
      ) : (
        <motion.div
          variants={staggerContainer(0.08)}
          initial="hidden"
          animate="show"
          className="space-y-6"
        >
          {/* Top Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            <motion.div variants={fadeSlideUp} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-5 flex items-center gap-4">
              <div className="h-12 w-12 rounded-2xl bg-emerald-500/10 text-emerald-500 flex items-center justify-center">
                <Target className="h-6 w-6" />
              </div>
              <div>
                <p className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase">Tỷ lệ đơn hợp lệ</p>
                <p className="text-2xl font-black font-mono text-emerald-500">{orderStats.completedPct}%</p>
              </div>
            </motion.div>

            <motion.div variants={fadeSlideUp} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-5 flex items-center gap-4">
              <div className="h-12 w-12 rounded-2xl bg-rose-500/10 text-rose-500 flex items-center justify-center">
                <Activity className="h-6 w-6" />
              </div>
              <div>
                <p className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase">Tỷ lệ hủy đơn</p>
                <p className="text-2xl font-black font-mono text-rose-500">{orderStats.cancelledPct}%</p>
              </div>
            </motion.div>

            <motion.div variants={fadeSlideUp} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-5 flex items-center gap-4">
              <div className="h-12 w-12 rounded-2xl bg-amber-500/10 text-amber-500 flex items-center justify-center">
                <Users className="h-6 w-6" />
              </div>
              <div>
                <p className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase">Tổng tài khoản KH</p>
                <p className="text-2xl font-black font-mono text-amber-500">{users.length}</p>
              </div>
            </motion.div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Revenue by Category Donut */}
            <motion.div variants={fadeSlideUp} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-6">
              <h3 className="font-bold text-slate-900 dark:text-white mb-6 flex items-center gap-2 text-sm sm:text-base">
                <PieChart className="h-5 w-5 text-indigo-500" /> Cơ cấu doanh thu theo danh mục
              </h3>

              <div className="flex flex-col sm:flex-row items-center justify-between gap-8">
                {categoryRevenue.length > 0 ? (
                  <>
                    <div
                      className="relative h-40 w-40 rounded-full shrink-0 shadow-inner"
                      style={{ background: donutGradient }}
                    >
                      <div className="absolute inset-5 rounded-full bg-white dark:bg-[#111624] flex items-center justify-center flex-col shadow-sm text-center px-2">
                        <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Tổng cộng</span>
                        <span className="text-[11px] font-mono font-black text-slate-900 dark:text-white leading-tight truncate max-w-full mt-0.5">
                          {formatPrice(totalCategoryRev)}
                        </span>
                      </div>
                    </div>
                    <div className="flex-1 w-full space-y-4">
                      {categoryRevenue.map((c, idx) => {
                        const pct = totalCategoryRev > 0 ? Math.round((c.value / totalCategoryRev) * 100) : 0
                        const color = COLORS[idx % COLORS.length]
                        return (
                          <div key={c.name}>
                            <div className="flex justify-between text-xs mb-1.5">
                              <span className="font-bold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                                <span className="h-3 w-3 rounded-full shrink-0" style={{ backgroundColor: color }} />
                                <span>{c.name}</span>
                              </span>
                              <div className="flex items-center gap-2 font-mono">
                                <span className="text-slate-400">({pct}%)</span>
                                <span className="font-bold text-slate-900 dark:text-white">{formatPrice(c.value)}</span>
                              </div>
                            </div>
                            <div className="h-2 w-full bg-slate-100 dark:bg-slate-800 rounded-full overflow-hidden">
                              <div className="h-full rounded-full transition-all duration-500" style={{ backgroundColor: color, width: `${pct}%` }} />
                            </div>
                          </div>
                        )
                      })}
                    </div>
                  </>
                ) : (
                  <p className="text-slate-500 text-sm text-center w-full py-10">Chưa có dữ liệu doanh thu</p>
                )}
              </div>
            </motion.div>

            {/* Top 5 VIP Customers */}
            <motion.div variants={fadeSlideUp} className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624] p-6">
              <h3 className="font-bold text-slate-900 dark:text-white mb-6 flex items-center gap-2 text-sm sm:text-base">
                <DollarSign className="h-5 w-5 text-emerald-500" /> Top 5 Khách hàng doanh số cao nhất
              </h3>

              {topCustomers.length > 0 ? (
                <div className="space-y-3">
                  {topCustomers.map((c, i) => (
                    <div key={c.userId} className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-900/70 border border-slate-200/70 dark:border-slate-800">
                      <div className="flex items-center gap-3">
                        <div className="h-9 w-9 rounded-xl bg-indigo-600 text-white flex items-center justify-center font-mono font-bold text-xs shadow-xs">
                          #{i + 1}
                        </div>
                        <div>
                          <p className="font-bold text-slate-900 dark:text-white text-xs sm:text-sm">{c.name}</p>
                          <p className="text-[11px] text-slate-500 dark:text-slate-400">{c.email}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-mono font-black text-emerald-600 dark:text-emerald-400 text-xs sm:text-sm">
                          {formatPrice(c.totalSpend)}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-slate-500 text-sm text-center py-10">Chưa có dữ liệu khách hàng</p>
              )}
            </motion.div>
          </div>
        </motion.div>
      )}
    </AdminLayout>
  )
}
