import { NavLink } from 'react-router-dom'
import { LayoutDashboard, Package, ClipboardList, Users, Activity, ChevronRight, Bell } from 'lucide-react'

const ADMIN_NAV = [
  { to: '/admin',                label: 'Tổng quan',           icon: LayoutDashboard, end: true },
  { to: '/admin/ai-observatory', label: 'AI Observatory (Giám sát)', icon: Activity },
  { to: '/admin/products',       label: 'Sản phẩm',             icon: Package         },
  { to: '/admin/orders',         label: 'Đơn hàng',             icon: ClipboardList   },
  { to: '/admin/users',          label: 'Người dùng',           icon: Users           },
  { to: '/admin/notifications',  label: 'Thông báo KH',         icon: Bell            },
]

/**
 * AdminLayout — shared sidebar layout wrapper for all admin pages.
 * Usage: <AdminLayout title="Page Title"><content /></AdminLayout>
 */
export default function AdminLayout({ title, subtitle, children }) {
  return (
    <div className="page-container py-10">
      <div className="flex gap-8">
        {/* ── Sidebar ── */}
        <aside className="hidden lg:block w-56 flex-shrink-0">
          <div className="sticky top-24 card p-3 space-y-1">
            <div className="px-3 py-2 mb-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-ink-faint">Admin Panel</p>
            </div>
            {ADMIN_NAV.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors duration-150
                  ${isActive
                    ? 'bg-brand-50 text-brand'
                    : 'text-ink-muted hover:bg-surface-100 hover:text-ink'
                  }`
                }
              >
                <Icon className="h-4 w-4 flex-shrink-0" />
                {label}
              </NavLink>
            ))}
          </div>
        </aside>

        {/* ── Main content ── */}
        <main className="flex-1 min-w-0 space-y-6">
          {/* Page header */}
          {title && (
            <div className="flex items-center justify-between gap-4 flex-wrap">
              <div>
                <nav className="flex items-center gap-1.5 text-xs text-ink-faint mb-1.5">
                  <span>Admin</span>
                  <ChevronRight className="h-3 w-3" />
                  <span className="text-ink-light font-medium">{title}</span>
                </nav>
                <h1 className="text-2xl font-bold text-ink">{title}</h1>
                {subtitle && <p className="mt-1 text-sm text-ink-muted">{subtitle}</p>}
              </div>
            </div>
          )}

          {/* Mobile sidebar as horizontal tabs */}
          <div className="lg:hidden flex gap-2 overflow-x-auto pb-1">
            {ADMIN_NAV.map(({ to, label, icon: Icon, end }) => (
              <NavLink
                key={to}
                to={to}
                end={end}
                className={({ isActive }) =>
                  `flex items-center gap-1.5 flex-shrink-0 rounded-lg px-3 py-2 text-xs font-medium border transition-colors
                  ${isActive
                    ? 'bg-brand border-brand-200 text-white'
                    : 'bg-white border-surface-200 text-ink-muted hover:text-ink'
                  }`
                }
              >
                <Icon className="h-3.5 w-3.5" /> {label}
              </NavLink>
            ))}
          </div>

          {children}
        </main>
      </div>
    </div>
  )
}
