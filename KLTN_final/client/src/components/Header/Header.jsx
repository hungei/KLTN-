import { useEffect, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence, useReducedMotion } from 'framer-motion'
import {
  ArrowLeftRight, BrainCircuit, Cpu, LayoutGrid, ShieldCheck, ShoppingCart,
  User, LogOut, ClipboardList, Shield, Menu, X, ChevronDown, UserCircle, Bell, Search, Sun, Moon, Package, Gift, Zap, Loader2,
  Newspaper, Sparkles
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext.jsx'
import { useCart } from '../../context/CartContext.jsx'
import { useNotification } from '../../context/NotificationContext.jsx'
import { useTheme } from '../../context/ThemeContext.jsx'
import { getProducts } from '../../services/product.service.js'
import { formatPrice } from '../../utils/formatPrice.js'
import aiBuildLogo from '../../assets/images/ai_build_logo.jpg'

const NAV_LINKS = [
  { to: '/products', label: 'Sản phẩm',  icon: LayoutGrid },
  { to: '/builder',  label: 'PC 3D',     icon: Cpu        },
  { to: '/chatbot',  label: 'AI Chat',   icon: Sparkles   },
  { to: '/quiz',     label: 'Chọn máy',  icon: BrainCircuit },
  { to: '/compare',  label: 'So sánh',   icon: ArrowLeftRight },
  { to: '/warranty', label: 'Bảo hành',  icon: ShieldCheck },
  { to: '/news',     label: 'Tin tức',   icon: Newspaper   },
]

export default function Header() {
  const { user, loading: authLoading, logout } = useAuth()
  const { count } = useCart()
  const { notifications, unreadCount, markAllAsRead, markOneAsRead, refreshNotifications } = useNotification()
  const { setTheme, resolvedTheme } = useTheme()
  const reduceMotion = useReducedMotion()
  const navigate = useNavigate()
  const location = useLocation()

  const [scrolled,    setScrolled]    = useState(false)
  const [mobileOpen,  setMobileOpen]  = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const [notiOpen,    setNotiOpen]    = useState(false)
  const [activeLink,  setActiveLink]  = useState(location.pathname)
  const [searchOpen, setSearchOpen] = useState(false)
  const [suggestionsOpen, setSuggestionsOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState([])
  const [searchLoading, setSearchLoading] = useState(false)

  const userMenuRef = useRef(null)
  const searchRef = useRef(null)
  const searchInputRef = useRef(null)
  const searchToggleRef = useRef(null)
  const themeTransitionRef = useRef(null)

  function handleThemeToggle(event) {
    const nextTheme = resolvedTheme === 'dark' ? 'light' : 'dark'
    if (themeTransitionRef.current) return
    if (!document.startViewTransition || window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      setTheme(nextTheme)
      return
    }

    const button = event.currentTarget.getBoundingClientRect()
    const x = button.left + button.width / 2
    const y = button.top + button.height / 2
    const radius = Math.hypot(Math.max(x, window.innerWidth - x), Math.max(y, window.innerHeight - y))
    const root = document.documentElement
    root.classList.add('theme-ripple')

    const transition = document.startViewTransition(() => {
      flushSync(() => setTheme(nextTheme))
    })
    themeTransitionRef.current = transition
    transition.ready.then(() => {
      root.animate({
        clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`],
      }, {
        duration: 1000,
        easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
        fill: 'both',
        pseudoElement: '::view-transition-new(root)',
      })
    }).catch(() => {})

    const cleanup = () => {
      themeTransitionRef.current = null
      root.classList.remove('theme-ripple')
    }
    transition.finished.then(cleanup, cleanup)
  }

  useEffect(() => {
    if (searchOpen) searchInputRef.current?.focus()
  }, [searchOpen])

  /* ── Live Product Search Debounce ── */
  useEffect(() => {
    const query = searchQuery.trim()
    if (!query) {
      setSearchResults([])
      setSearchLoading(false)
      return
    }

    let cancelled = false
    setSearchLoading(true)
    const timer = setTimeout(() => {
      getProducts({ q: query })
        .then((items) => {
          if (!cancelled) {
            setSearchResults(Array.isArray(items) ? items.slice(0, 6) : [])
          }
        })
        .catch(() => {
          if (!cancelled) setSearchResults([])
        })
        .finally(() => {
          if (!cancelled) setSearchLoading(false)
        })
    }, 200)

    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [searchQuery])

  const handleSearchSubmit = (e) => {
    if (e) e.preventDefault()
    const query = searchQuery.trim()
    if (!query) return
    setSuggestionsOpen(false)
    setSearchOpen(false)
    try {
      const cleanQ = typeof query.toWellFormed === 'function' ? query.toWellFormed() : query.replace(/[\uD800-\uDFFF]/g, '')
      navigate(`/products?q=${encodeURIComponent(cleanQ)}`)
    } catch {
      navigate(`/products?q=${encodeURI(query)}`)
    }
  }

  const handleSelectProduct = (product) => {
    setSuggestionsOpen(false)
    navigate(`/products/${product.id}`)
    setSearchOpen(false)
    setSearchQuery('')
  }

  /* ── Scroll-based glassmorphic transition ── */
  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 12)
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  /* ── Track active nav link ── */
  useEffect(() => {
    setActiveLink(location.pathname)
    setMobileOpen(false)
    setSearchOpen(false)
    setNotiOpen(false)
  }, [location.pathname])

  /* ── Close user menu and search on outside click ── */
  useEffect(() => {
    const handler = (e) => {
      if (userMenuRef.current && !userMenuRef.current.contains(e.target)) {
        setUserMenuOpen(false)
      }
      if (searchRef.current && !searchRef.current.contains(e.target)) {
        setSuggestionsOpen(false)
        if (!searchInputRef.current?.value.trim()) setSearchOpen(false)
      }
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [])

  const isActive = (path) => {
    if (path === '/products') return activeLink.startsWith('/products')
    return activeLink === path
  }

  return (
    <>
      <header
        className={`navbar ${scrolled ? 'navbar-scrolled' : 'navbar-top'}`}
      >
        <div className="page-container relative">
          <div className="flex min-h-16 items-center gap-x-1.5 xl:gap-x-2 2xl:gap-x-3">

            {/* ── Logo (AI BUILD — Smart PC Store & AI Advisor) ── */}
            <Link to="/" className="group flex shrink-0 items-center gap-1.5 xl:gap-2">
              <div className="relative h-9 w-9 rounded-xl 2xl:h-10 2xl:w-10 overflow-hidden border border-cyan-500/40 shadow-sm bg-slate-950 shrink-0 group-hover:scale-105 transition-transform">
                <img
                  src={aiBuildLogo}
                  alt="AI BUILD — Smart PC Store & AI Advisor"
                  className="h-full w-full object-cover"
                />
              </div>
              <div className="leading-tight hidden sm:block">
                <span className="block text-sm xl:text-base 2xl:text-lg font-extrabold text-white tracking-tight whitespace-nowrap">
                  AI <span className="text-brand-300">BUILD</span>
                </span>
              </div>
            </Link>

            {/* ── 2. Capsule Navigation Links ── */}
            <nav aria-label="Điều hướng chính" className="hidden min-[1240px]:flex shrink-0">
              <ul className="flex items-center gap-0.5 2xl:gap-1 rounded-2xl bg-slate-800 p-1 border border-slate-700/60 shadow-inner">
                {NAV_LINKS.map(({ to, label, icon: Icon }) => {
                  const active = isActive(to)
                  return (
                    <li key={to}>
                      <Link
                        to={to}
                        aria-current={active ? 'page' : undefined}
                        className={`inline-flex min-h-9 2xl:min-h-10 items-center gap-1 2xl:gap-1.5 whitespace-nowrap rounded-xl px-2 xl:px-2.5 2xl:px-3 text-xs xl:text-[13px] 2xl:text-sm font-semibold transition-all ${
                          active
                            ? 'bg-[#dbeafe] text-slate-900 dark:bg-blue-600 dark:text-white shadow-xs font-bold'
                            : 'text-slate-100 hover:bg-slate-700/70 hover:text-white'
                        }`}
                      >
                        <Icon aria-hidden="true" className="hidden min-[1420px]:inline-block h-4 w-4 2xl:h-[18px] 2xl:w-[18px] shrink-0" />
                        {label}
                      </Link>
                    </li>
                  )
                })}
              </ul>
            </nav>

            {/* ── 3. Nút Quà (Gift Button) đặt bên TRÁI thanh tìm kiếm ── */}
            <button
              type="button"
              aria-label="Vòng quay Voucher & Quà tặng"
              title="Vòng quay Voucher & Quà tặng"
              onClick={() => window.dispatchEvent(new Event('openSpinWheel'))}
              className="hidden sm:inline-flex h-9 w-9 2xl:h-10 2xl:w-10 shrink-0 items-center justify-center rounded-xl bg-[#F59E0B] text-slate-950 hover:bg-amber-400 shadow-sm transition-all hover:scale-105 active:scale-95"
            >
              <Gift aria-hidden="true" className="h-[18px] w-[18px] 2xl:h-5 2xl:w-5" />
            </button>

            {/* ── 4. Thanh tìm kiếm (Search Bar) đặt bên PHẢI nút Quà ── */}
            <div
              ref={searchRef}
              className="relative hidden sm:flex flex-1 min-w-[140px] max-w-[200px] xl:max-w-[240px] 2xl:max-w-[340px]"
            >
              <form onSubmit={handleSearchSubmit} className="relative flex items-center w-full">
                <input
                  id="header-search-input"
                  name="q"
                  type="text"
                  ref={searchInputRef}
                  aria-label="Tìm sản phẩm"
                  placeholder="Tìm sản phẩm..."
                  className="w-full h-9 2xl:h-10 rounded-xl bg-white text-slate-900 placeholder:text-slate-400 pl-3 pr-8 text-xs xl:text-sm font-medium border border-indigo-200/90 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-400/30 shadow-xs outline-none transition-all"
                  value={searchQuery}
                  onFocus={() => setSuggestionsOpen(true)}
                  onClick={() => setSuggestionsOpen(true)}
                  onChange={e => {
                    setSearchQuery(e.target.value)
                    setSuggestionsOpen(true)
                  }}
                />
                {searchQuery && !searchLoading && (
                  <button
                    type="button"
                    aria-label="Xóa từ khóa"
                    onClick={() => { setSearchQuery(''); setSearchResults([]); }}
                    className="absolute right-9 text-slate-400 hover:text-slate-700 transition-colors p-1"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                )}
                {searchLoading && (
                  <span className="absolute right-9 text-indigo-500">
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  </span>
                )}
                <button
                  type="submit"
                  aria-label="Tìm kiếm"
                  className="absolute right-1.5 h-7 w-7 rounded-lg flex items-center justify-center text-slate-500 hover:text-indigo-600 hover:bg-slate-100 transition-colors"
                >
                  <Search className="h-4 w-4" />
                </button>
              </form>

              {/* Live Search Suggestions Dropdown */}
              <AnimatePresence>
                {suggestionsOpen && searchQuery.trim().length > 0 && (
                  <motion.div
                    initial={{ opacity: 0, y: 8, scale: 0.98 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: 8, scale: 0.98 }}
                    transition={{ duration: 0.18 }}
                    className="absolute top-full left-0 sm:left-auto sm:right-0 mt-2 w-[340px] sm:w-[420px] max-w-[92vw] bg-white dark:bg-slate-900 rounded-2xl shadow-2xl border border-slate-200 dark:border-slate-800 overflow-hidden overflow-x-hidden z-50 p-2"
                  >
                    <div className="flex items-center justify-between px-2 py-1 mb-1 border-b border-slate-100 dark:border-slate-800">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">Sản phẩm gợi ý</span>
                      {searchLoading && <span className="text-[10px] text-indigo-600 dark:text-indigo-400">Đang tìm...</span>}
                    </div>

                    {searchLoading && searchResults.length === 0 ? (
                      <div className="py-4 text-center text-xs text-slate-500 dark:text-slate-400 flex items-center justify-center gap-2">
                        <Loader2 className="h-4 w-4 animate-spin text-indigo-500" /> Đang tải kết quả...
                      </div>
                    ) : searchResults.length === 0 ? (
                      <div className="py-4 px-2 text-center text-xs text-slate-500 dark:text-slate-400">
                        Không tìm thấy sản phẩm nào khớp với "{searchQuery}"
                      </div>
                    ) : (
                      <div className="max-h-[300px] overflow-y-auto space-y-1">
                        {searchResults.map((p) => (
                          <button
                            key={p.id}
                            type="button"
                            onClick={() => handleSelectProduct(p)}
                            className="flex w-full items-center gap-3 p-2 text-left hover:bg-slate-50 dark:hover:bg-slate-800/70 rounded-xl cursor-pointer transition-colors group"
                          >
                            <div className="w-11 h-11 bg-slate-100 dark:bg-slate-800 rounded-lg flex items-center justify-center shrink-0 overflow-hidden p-1 border border-slate-200 dark:border-slate-700 group-hover:border-indigo-300 dark:group-hover:border-indigo-600">
                              {p.imageUrls?.[0] ? (
                                <img src={p.imageUrls[0]} alt={p.name} className="w-full h-full object-contain" />
                              ) : (
                                <Package className="h-5 w-5 text-indigo-500" />
                              )}
                            </div>
                            <div className="flex-1 min-w-0">
                              <p className="text-sm font-semibold text-slate-900 dark:text-slate-100 truncate group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
                                {p.name}
                              </p>
                              <div className="flex items-center gap-2 mt-0.5">
                                <span className="text-xs text-indigo-600 dark:text-indigo-400 font-black font-mono">
                                  {formatPrice(p.price)}
                                </span>
                                <span className="badge badge-neutral text-[10px] py-0 px-1.5 uppercase">
                                  {p.category}
                                </span>
                              </div>
                            </div>
                          </button>
                        ))}
                      </div>
                    )}

                    <div className="pt-2 mt-1 border-t border-slate-100 dark:border-slate-800">
                      <button
                        type="button"
                        onClick={handleSearchSubmit}
                        className="w-full py-2 px-3 text-xs font-bold text-center text-indigo-600 dark:text-indigo-400 hover:bg-indigo-50 dark:hover:bg-indigo-950/60 rounded-xl transition-colors flex items-center justify-center gap-1.5"
                      >
                        <Search className="h-3.5 w-3.5" /> Xem tất cả kết quả cho "{searchQuery}"
                      </button>
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>

            {/* ── 5. Right Controls ── */}
            <div className="ml-auto flex min-w-0 items-center gap-1 sm:gap-2">

              {/* Search toggle for mobile (< sm) */}
              <button
                type="button"
                className="sm:hidden nav-icon-btn"
                aria-label="Tìm kiếm"
                onClick={() => setSearchOpen(v => !v)}
              >
                <Search className="h-5 w-5" />
              </button>

              <button
                type="button"
                className="nav-icon-btn"
                onClick={handleThemeToggle}
                aria-label={resolvedTheme === 'dark' ? 'Chuyển sang giao diện sáng' : 'Chuyển sang giao diện tối'}
                title={resolvedTheme === 'dark' ? 'Giao diện sáng' : 'Giao diện tối'}
              >
                <span className="theme-toggle-icon grid place-items-center">
                  {resolvedTheme === 'dark' ? <Sun aria-hidden="true" className="h-5 w-5" /> : <Moon aria-hidden="true" className="h-5 w-5" />}
                </span>
              </button>

              {/* Notifications */}
              {user && (
                <div className="relative flex-shrink-0">
                  <button
                    onClick={() => {
                      const nextOpen = !notiOpen
                      setNotiOpen(nextOpen)
                      if (nextOpen) refreshNotifications?.()
                    }}
                    className="nav-icon-btn relative"
                    title="Thông báo"
                    aria-label="Thông báo"
                  >
                    <Bell className="h-4 w-4" />
                    {unreadCount > 0 && (
                      <span className="absolute -top-0.5 -right-0.5 flex h-4 min-w-[16px] px-1 items-center justify-center rounded-full bg-rose-500 text-[9px] font-black text-white ring-2 ring-slate-900">
                        {unreadCount > 9 ? '9+' : unreadCount}
                      </span>
                    )}
                  </button>
                  <AnimatePresence>
                    {notiOpen && (
                      <motion.div
                        initial={{ opacity: 0, scale: 0.95, y: 10 }}
                        animate={{ opacity: 1, scale: 1, y: 0 }}
                        exit={{ opacity: 0, scale: 0.95, y: 10 }}
                        className="absolute right-0 top-full mt-2 w-80 sm:w-96 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl p-3.5 z-50"
                      >
                        <div className="flex items-center justify-between pb-2.5 mb-2.5 border-b border-slate-100 dark:border-slate-800">
                          <div className="flex items-center gap-2">
                            <h4 className="text-sm font-black text-slate-900 dark:text-white">Thông báo của bạn</h4>
                            {unreadCount > 0 && (
                              <span className="px-2 py-0.5 rounded-full text-[10px] font-extrabold bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300">
                                {unreadCount} mới
                              </span>
                            )}
                          </div>
                          {unreadCount > 0 && (
                            <button
                              type="button"
                              onClick={() => markAllAsRead?.()}
                              className="text-[11px] font-bold text-indigo-600 dark:text-cyan-400 hover:underline cursor-pointer"
                            >
                              Đánh dấu đã đọc
                            </button>
                          )}
                        </div>
                        {(notifications || []).length === 0 ? (
                          <p className="text-xs text-slate-500 dark:text-slate-400 py-6 text-center">Chưa có thông báo nào</p>
                        ) : (
                          <div className="space-y-2 max-h-[340px] overflow-y-auto pr-1">
                            {(notifications || []).map(n => {
                              const isUnread = n.unread || !n.isRead
                              const typeBadge = {
                                promo: { label: 'Khuyến mãi', cls: 'bg-rose-100 text-rose-700 dark:bg-rose-950/70 dark:text-rose-300' },
                                reward: { label: 'Điểm thưởng', cls: 'bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300' },
                                order: { label: 'Đơn hàng', cls: 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-300' },
                                system: { label: 'Hệ thống', cls: 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300' },
                              }[n.type || 'system'] || { label: 'Thông báo', cls: 'bg-slate-100 text-slate-700' }

                              return (
                                <div
                                  key={n.id}
                                  onClick={() => {
                                    if (isUnread) markOneAsRead?.(n.id)
                                    if (n.link) {
                                      setNotiOpen(false)
                                      navigate(n.link)
                                    }
                                  }}
                                  className={`p-2.5 rounded-xl border transition-all cursor-pointer ${
                                    isUnread
                                      ? 'bg-indigo-50/70 dark:bg-indigo-950/40 border-indigo-200 dark:border-indigo-800/70'
                                      : 'bg-slate-50 dark:bg-slate-800/60 border-slate-100 dark:border-slate-800'
                                  } hover:border-indigo-300 dark:hover:border-indigo-700`}
                                >
                                  <div className="flex items-center justify-between gap-2 mb-1">
                                    <span className={`px-1.5 py-0.5 rounded text-[9px] font-extrabold uppercase ${typeBadge.cls}`}>
                                      {typeBadge.label}
                                    </span>
                                    <div className="flex items-center gap-1.5">
                                      {n.created_at && (
                                        <span className="text-[10px] text-slate-400 font-mono">
                                          {new Date(n.created_at).toLocaleDateString('vi-VN')}
                                        </span>
                                      )}
                                      {isUnread && <span className="h-2 w-2 rounded-full bg-rose-500 inline-block" />}
                                    </div>
                                  </div>
                                  {n.title && (
                                    <p className="text-xs font-bold text-slate-900 dark:text-white leading-snug mb-0.5">
                                      {n.title}
                                    </p>
                                  )}
                                  <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
                                    {n.text || n.message}
                                  </p>
                                </div>
                              )
                            })}
                          </div>
                        )}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              )}

              {/* Cart */}
              <Link
                to="/cart"
                className="nav-icon-btn relative"
                title="Giỏ hàng"
                aria-label="Giỏ hàng"
              >
                <ShoppingCart className="h-5 w-5" />
                {count > 0 && (
                  <motion.span
                    key={count}
                    initial={{ scale: 0.6, opacity: 0 }}
                    animate={{ scale: 1,   opacity: 1 }}
                    className="absolute -top-1 -right-1 flex h-4 min-w-[16px] px-1 items-center justify-center rounded-full bg-blue-600 text-[10px] font-bold text-white shadow-sm pointer-events-none"
                  >
                    {count > 9 ? '9+' : count}
                  </motion.span>
                )}
              </Link>

              {/* User Menu or Auth buttons */}
              {user ? (
                <div className="relative flex-shrink-0" ref={userMenuRef}>
                  <button
                    id="user-menu-btn"
                    onClick={() => setUserMenuOpen((v) => !v)}
                    className="btn btn-outline btn-sm flex items-center gap-1.5 min-h-9 xl:min-h-10 whitespace-nowrap text-xs xl:text-sm font-semibold px-2.5 xl:px-3"
                  >
                    <User className="h-3.5 w-3.5 text-brand shrink-0" />
                    <span className="hidden xl:inline max-w-[84px] 2xl:max-w-[120px] truncate">
                      {user.fullName || user.email}
                    </span>
                    <ChevronDown className={`h-3 w-3 transition-transform shrink-0 ${userMenuOpen ? 'rotate-180' : ''}`} />
                  </button>

                  <AnimatePresence>
                    {userMenuOpen && (
                      <motion.div
                        initial={{ opacity: 0, scale: 0.95, y: -8 }}
                        animate={{ opacity: 1, scale: 1,    y: 0  }}
                        exit={{    opacity: 0, scale: 0.95, y: -8 }}
                        transition={{ duration: 0.18, ease: [0.4, 0, 0.2, 1] }}
                        className="absolute right-0 top-full mt-2 w-52 rounded-2xl bg-white dark:bg-slate-900
                                   border border-slate-200 dark:border-slate-800 shadow-card-hover p-1.5 z-50"
                      >
                        <div className="px-3 py-2 border-b border-slate-100 dark:border-slate-800 mb-1">
                          <p className="text-xs font-semibold text-slate-900 dark:text-white truncate">{user.email}</p>
                          <p className="text-[10px] text-slate-400 uppercase tracking-wide">{user.role}</p>
                        </div>
                        <Link to="/profile"
                          className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
                          onClick={() => setUserMenuOpen(false)}>
                          <UserCircle className="h-4 w-4" /> Hồ sơ cá nhân
                        </Link>
                        <Link to="/orders"
                          className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
                          onClick={() => setUserMenuOpen(false)}>
                          <ClipboardList className="h-4 w-4" /> Đơn hàng của tôi
                        </Link>
                        {user.role === 'admin' && (
                          <Link to="/admin"
                            className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors"
                            onClick={() => setUserMenuOpen(false)}>
                            <Shield className="h-4 w-4" /> Quản trị Admin
                          </Link>
                        )}
                        <button
                          onClick={() => { logout(); setUserMenuOpen(false); navigate('/') }}
                          className="w-full flex items-center gap-2 rounded-xl px-3 py-2 text-sm
                                     text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition-colors mt-1 border-t border-slate-100 dark:border-slate-800 pt-2"
                        >
                          <LogOut className="h-4 w-4" /> Đăng xuất
                        </button>
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              ) : authLoading ? (
                <div className="hidden sm:inline-flex h-10 w-28 rounded-xl bg-slate-200/70 dark:bg-slate-800 animate-pulse" />
              ) : (
                <Link to="/login" className="hidden sm:inline-flex min-h-10 shrink-0 items-center gap-2 whitespace-nowrap rounded-xl bg-blue-600 hover:bg-blue-700 px-4 text-sm font-semibold text-white shadow-sm transition-colors">
                  <User aria-hidden="true" className="h-[18px] w-[18px]" /> Đăng nhập
                </Link>
              )}

              {/* Mobile toggle */}
              <button
                className="min-[1240px]:hidden nav-icon-btn"
                onClick={() => { setMobileOpen(v => !v); setSearchOpen(false) }}
                aria-label="Menu"
                aria-expanded={mobileOpen}
              >
                {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
              </button>
            </div>
          </div>
        </div>

        {/* ── Mobile Search Dropdown (sm:hidden) ── */}
        <AnimatePresence>
          {searchOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.2 }}
              className="sm:hidden border-t border-slate-700 bg-slate-900 px-4 py-2.5"
            >
              <form onSubmit={handleSearchSubmit} className="flex items-center bg-white rounded-xl px-3 h-10 shadow-sm">
                <input
                  type="text"
                  placeholder="Tìm sản phẩm..."
                  className="w-full text-sm text-slate-900 outline-none"
                  value={searchQuery}
                  onChange={e => setSearchQuery(e.target.value)}
                />
                <button type="submit" className="text-slate-500 p-1" aria-label="Tìm kiếm">
                  <Search className="h-4 w-4" />
                </button>
              </form>
            </motion.div>
          )}
        </AnimatePresence>

        {/* ── Mobile Menu ── */}
        <AnimatePresence>
          {mobileOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{    opacity: 0, height: 0      }}
              transition={{ duration: 0.25, ease: [0.4, 0, 0.2, 1] }}
              className="min-[1240px]:hidden overflow-hidden border-t border-slate-700 bg-ink"
            >
              <nav aria-label="Điều hướng di động" className="page-container space-y-3 py-4">
                {/* Quick actions for mobile */}
                <button
                  type="button"
                  onClick={() => { setMobileOpen(false); window.dispatchEvent(new Event('openSpinWheel')); }}
                  className="flex w-full min-h-11 items-center justify-between rounded-xl bg-amber-500/15 border border-amber-400/40 px-3.5 py-2.5 text-sm font-bold text-amber-300 hover:bg-amber-500/25 transition-colors"
                >
                  <span className="flex items-center gap-3">
                    <Gift aria-hidden="true" className="h-[18px] w-[18px] text-amber-400" />
                    Vòng quay Voucher & Quà tặng
                  </span>
                  <span className="rounded-md bg-amber-400/20 px-2 py-0.5 text-[11px] font-extrabold text-amber-200">
                    Quay ngay
                  </span>
                </button>

                {NAV_LINKS.map(({ to, label, icon: Icon }) => (
                  <Link
                    key={to}
                    to={to}
                    onClick={() => setMobileOpen(false)}
                    aria-current={isActive(to) ? 'page' : undefined}
                    className={`flex min-h-11 items-center gap-3 rounded-xl px-3 py-2.5 text-base font-semibold transition-colors
                      ${isActive(to) ? 'bg-brand-100 text-ink dark:bg-brand-800 dark:text-white' : 'text-slate-200 hover:bg-slate-800'}`}
                  >
                    <Icon aria-hidden="true" className="h-[18px] w-[18px]" /> {label}
                  </Link>
                ))}
                <div className="divider !my-2" />
                {user ? (
                  <>
                    <Link to="/profile" onClick={() => setMobileOpen(false)} className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-800">
                      <UserCircle className="h-4 w-4" /> Hồ sơ cá nhân
                    </Link>
                    <Link to="/orders" onClick={() => setMobileOpen(false)} className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-800">
                      <ClipboardList className="h-4 w-4" /> Đơn hàng
                    </Link>
                    {user.role === 'admin' && (
                      <Link to="/admin" onClick={() => setMobileOpen(false)} className="flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-200 hover:bg-slate-800">
                        <Shield className="h-4 w-4" /> Quản trị Admin
                      </Link>
                    )}
                    <button onClick={() => { logout(); setMobileOpen(false); navigate('/') }} className="w-full flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-rose-300 hover:bg-rose-950/40">
                      <LogOut className="h-4 w-4" /> Đăng xuất
                    </button>
                  </>
                ) : (
                  <Link to="/login" onClick={() => setMobileOpen(false)} className="flex min-h-11 items-center justify-center gap-2 rounded-xl bg-brand px-4 text-base font-semibold text-white hover:bg-brand-700 sm:hidden">
                    <User aria-hidden="true" className="h-[18px] w-[18px]" /> Đăng nhập
                  </Link>
                )}
              </nav>
            </motion.div>
          )}
        </AnimatePresence>
      </header>

      {/* Spacer so content doesn't hide under sticky navbar */}
      <div className="h-16" />
    </>
  )
}
