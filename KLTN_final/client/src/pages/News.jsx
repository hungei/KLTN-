import { useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  Newspaper, Search, RefreshCw, ExternalLink, Clock, User,
  ArrowRight, Sparkles, Cpu, Flame, Tag, ChevronRight, ChevronLeft, Zap
} from 'lucide-react'
import { getNewsList, syncGearvnNews } from '../services/news.service.js'
import { GEARVN_NEWS } from '../data/gearvnNewsData.js'
import { useToast } from '../context/ToastContext.jsx'
import aiBuildLogo from '../assets/images/ai_build_logo.jpg'

const NEWS_CATEGORIES = [
  { id: 'all',                label: 'Tất cả bài viết' },
  { id: 'cong-nghe',          label: 'Tin Công Nghệ' },
  { id: 'danh-gia-tu-van',    label: 'Đánh Giá & Tư Vấn' },
  { id: 'thu-thuat-giai-dap', label: 'Thủ Thuật & Giải Đáp' },
  { id: 'tin-tuc',            label: 'Tin Tức ICT' },
  { id: 'game-hay',           label: 'Game & Cấu Hình' },
  { id: 'tin-game',           label: 'Tin Game' },
]

function formatVNDate(isoStr) {
  if (!isoStr) return 'Hôm nay'
  try {
    return new Date(isoStr).toLocaleDateString('vi-VN', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    })
  } catch {
    return 'Hôm nay'
  }
}

export default function News() {
  const [searchParams, setSearchParams] = useSearchParams()
  const initialCat = searchParams.get('category') || 'all'
  const [activeCategory, setActiveCategory] = useState(initialCat)
  const [searchQuery, setSearchQuery] = useState('')
  const [articles, setArticles] = useState([])
  const [loading, setLoading] = useState(true)
  const [lastRefreshedAt, setLastRefreshedAt] = useState(() => new Date())
  const [currentPage, setCurrentPage] = useState(1)
  const PAGE_SIZE = 8

  // Tải tin tức đồng bộ 1 nguồn ổn định từ Backend (không khởi tạo seed local lệch số trang 1/5 -> 1/9)
  useEffect(() => {
    let mounted = true

    const deduplicateArticles = (rawList) => {
      if (!Array.isArray(rawList)) return []
      const seen = new Set()
      const clean = []
      for (const item of rawList) {
        if (!item?.slug || !item?.title || item.title.includes('Thiết bị Gaming')) continue
        if (seen.has(item.slug) || seen.has(item.title)) continue
        seen.add(item.slug)
        seen.add(item.title)
        clean.push(item)
      }
      return clean
    }

    const loadNews = async (isInitial = false) => {
      if (isInitial) setLoading(true)
      try {
        const list = await getNewsList({ category: 'all', limit: 120 })
        if (mounted && Array.isArray(list) && list.length > 0) {
          setArticles(deduplicateArticles(list))
          setLastRefreshedAt(new Date())
          return
        }
        if (mounted && isInitial) {
          setArticles(deduplicateArticles(GEARVN_NEWS))
        }
      } catch {
        if (mounted && isInitial) {
          setArticles(deduplicateArticles(GEARVN_NEWS))
        }
      } finally {
        if (mounted && isInitial) setLoading(false)
      }
    }

    loadNews(true)
    const intervalId = setInterval(() => {
      loadNews(false)
    }, 5 * 60 * 1000)

    return () => {
      mounted = false
      clearInterval(intervalId)
    }
  }, [])

  const handleCategoryChange = (catId) => {
    setActiveCategory(catId)
    setCurrentPage(1)
    if (catId === 'all') {
      searchParams.delete('category')
    } else {
      searchParams.set('category', catId)
    }
    setSearchParams(searchParams, { replace: true })
  }

  const handleSearchChange = (val) => {
    setSearchQuery(val)
    setCurrentPage(1)
  }

  const filteredArticles = useMemo(() => {
    return articles.filter((art) => {
      const matchCat = activeCategory === 'all' || art.category === activeCategory
      const q = searchQuery.trim().toLowerCase()
      const matchQuery =
        !q ||
        (art.title || '').toLowerCase().includes(q) ||
        (art.excerpt || '').toLowerCase().includes(q) ||
        (art.categoryLabel || '').toLowerCase().includes(q)
      return matchCat && matchQuery
    })
  }, [articles, activeCategory, searchQuery])

  const featuredPrimary = filteredArticles[0] || articles[0]
  const featuredSecondary = filteredArticles.slice(1, 3)
  const gridArticles = filteredArticles.slice(3)

  const feedList = gridArticles.length > 0 ? gridArticles : filteredArticles
  const totalPages = Math.max(1, Math.ceil(feedList.length / PAGE_SIZE))
  const safePage = Math.min(currentPage, totalPages)
  const paginatedArticles = feedList.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE)

  const changePage = (newPage) => {
    if (newPage < 1 || newPage > totalPages) return
    setCurrentPage(newPage)
    const el = document.getElementById('news-feed-heading')
    if (el) {
      el.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

  const getPageNumbers = () => {
    const pages = []
    for (let i = 1; i <= totalPages; i++) {
      if (i === 1 || i === totalPages || (i >= safePage - 1 && i <= safePage + 1)) {
        pages.push(i)
      } else if (pages[pages.length - 1] !== '...') {
        pages.push('...')
      }
    }
    return pages
  }

  return (
    <div className="page-container py-6 space-y-8">
      {/* ── 1. Category Tabs & Search Toolbar ── */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl p-3.5 shadow-xs">
        <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-1 md:pb-0">
          {NEWS_CATEGORIES.map((cat) => {
            const active = activeCategory === cat.id
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => handleCategoryChange(cat.id)}
                className={`px-3.5 py-2 rounded-xl text-xs font-bold whitespace-nowrap transition-all cursor-pointer ${
                  active
                    ? 'bg-indigo-600 text-white shadow-sm'
                    : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                }`}
              >
                {cat.label}
              </button>
            )
          })}
        </div>

        <div className="relative w-full md:w-72 shrink-0">
          <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => handleSearchChange(e.target.value)}
            placeholder="Tìm bài viết, RTX 5090, AI, GTA 6..."
            className="input pl-9 text-xs py-2 w-full"
          />
        </div>
      </div>

      {/* ── 3. Featured Bento Spotlight (Top 3 Stories) ── */}
      {featuredPrimary && (
        <section className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
          {/* Main Featured Article (7 cols) */}
          <Link
            to={`/news/${featuredPrimary.slug}`}
            className="lg:col-span-7 group rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm hover:shadow-xl hover:border-indigo-500/60 transition-all flex flex-col justify-between"
          >
            <div className="relative aspect-[16/9] w-full overflow-hidden bg-slate-900">
              <img
                src={featuredPrimary.image}
                alt={featuredPrimary.title}
                className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-500"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-950/85 via-slate-950/20 to-transparent" />
              <span className="absolute top-4 left-4 rounded-xl bg-indigo-600 text-white text-[11px] font-extrabold px-3 py-1 shadow-md">
                {featuredPrimary.categoryLabel || 'Tiêu Điểm Công Nghệ'}
              </span>
              <span className="absolute top-4 right-4 rounded-xl bg-slate-950/75 backdrop-blur-md text-cyan-300 border border-cyan-500/30 text-[11px] font-bold px-2.5 py-1 flex items-center gap-1">
                <Flame className="h-3.5 w-3.5 text-amber-400" /> Tin Nổi Bật
              </span>
            </div>

            <div className="p-6 sm:p-7 space-y-3 flex-1 flex flex-col justify-between">
              <div className="space-y-2.5">
                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 dark:text-slate-400">
                  <span className="inline-flex items-center gap-1 font-semibold text-slate-700 dark:text-slate-300">
                    <User className="h-3.5 w-3.5 text-indigo-500" /> {featuredPrimary.author}
                  </span>
                  <span>•</span>
                  <span className="inline-flex items-center gap-1">
                    <Clock className="h-3.5 w-3.5" /> {formatVNDate(featuredPrimary.publishedAt)}
                  </span>
                </div>

                <h2 className="text-xl sm:text-2xl font-black text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-cyan-400 transition-colors leading-snug">
                  {featuredPrimary.title}
                </h2>

                <p className="text-xs sm:text-sm text-slate-600 dark:text-slate-300 line-clamp-3 leading-relaxed">
                  {featuredPrimary.excerpt}
                </p>
              </div>

              <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs font-bold text-indigo-600 dark:text-cyan-400">
                <span>Đọc toàn bộ bài phân tích</span>
                <ArrowRight className="h-4 w-4 group-hover:translate-x-1 transition-transform" />
              </div>
            </div>
          </Link>

          {/* Right 2 Secondary Featured Cards (5 cols) */}
          <div className="lg:col-span-5 flex flex-col gap-6">
            {featuredSecondary.map((art) => (
              <Link
                key={art.slug}
                to={`/news/${art.slug}`}
                className="flex-1 group rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm hover:shadow-lg hover:border-indigo-500/60 transition-all flex flex-col sm:flex-row lg:flex-col xl:flex-row"
              >
                <div className="sm:w-48 lg:w-full xl:w-48 aspect-[16/10] sm:aspect-auto overflow-hidden bg-slate-900 shrink-0 relative">
                  <img
                    src={art.image}
                    alt={art.title}
                    className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-500"
                  />
                  <span className="absolute top-3 left-3 rounded-lg bg-slate-950/80 text-cyan-300 text-[10px] font-bold px-2.5 py-0.5 border border-cyan-500/30">
                    {art.categoryLabel}
                  </span>
                </div>
                <div className="p-5 flex flex-col justify-between flex-1 space-y-2">
                  <div className="space-y-1.5">
                    <div className="flex items-center gap-2 text-[11px] text-slate-400">
                      <span>{formatVNDate(art.publishedAt)}</span>
                    </div>
                    <h3 className="text-base font-extrabold text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-cyan-400 transition-colors line-clamp-2 leading-snug">
                      {art.title}
                    </h3>
                    <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2 leading-relaxed">
                      {art.excerpt}
                    </p>
                  </div>
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-indigo-600 dark:text-cyan-400 pt-1">
                    Xem chi tiết <ChevronRight className="h-3.5 w-3.5" />
                  </span>
                </div>
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* ── 4. Main Article Feed (8 cols) + AI BUILD Tech Sidebar (4 cols) ── */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Left 8 Cols: Article Cards Grid */}
        <div className="lg:col-span-8 space-y-5">
          <div id="news-feed-heading" className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
            <h2 className="text-lg sm:text-xl font-black text-slate-900 dark:text-white flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-indigo-600 dark:text-cyan-400" />
              <span>Bài Viết Mới Nhất ({feedList.length})</span>
            </h2>
            {totalPages > 1 && (
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">
                Trang {safePage} / {totalPages}
              </span>
            )}
          </div>

          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
              {[0, 1, 2, 3].map((i) => (
                <div
                  key={`news-skel-${i}`}
                  className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden animate-pulse"
                >
                  <div className="aspect-[16/10] bg-slate-200 dark:bg-slate-800" />
                  <div className="p-5 space-y-3">
                    <div className="h-3 w-1/3 rounded bg-slate-200 dark:bg-slate-800" />
                    <div className="h-4 w-5/6 rounded bg-slate-200 dark:bg-slate-800" />
                    <div className="h-3 w-full rounded bg-slate-200 dark:bg-slate-800" />
                    <div className="h-3 w-2/3 rounded bg-slate-200 dark:bg-slate-800" />
                  </div>
                </div>
              ))}
            </div>
          ) : filteredArticles.length === 0 ? (
            <div className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-12 text-center space-y-3">
              <Newspaper className="h-10 w-10 text-slate-400 mx-auto" />
              <h3 className="text-base font-bold text-slate-900 dark:text-white">
                {searchQuery.trim()
                  ? `Không tìm thấy bài viết nào khớp với từ khóa "${searchQuery}"`
                  : 'Chưa có bài viết nào trong danh mục này'}
              </h3>
              <button
                type="button"
                onClick={() => {
                  setSearchQuery('')
                  handleCategoryChange('all')
                }}
                className="btn btn-primary btn-sm"
              >
                Xem tất cả tin tức
              </button>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
                {paginatedArticles.map((art) => (
                  <motion.div
                    key={art.slug}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="group rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-2xs hover:shadow-lg hover:border-indigo-500/60 transition-all flex flex-col justify-between"
                  >
                    <div>
                      <Link to={`/news/${art.slug}`} className="block relative aspect-[16/10] overflow-hidden bg-slate-900">
                        <img
                          src={art.image}
                          alt={art.title}
                          className="h-full w-full object-cover group-hover:scale-105 transition-transform duration-500"
                          loading="lazy"
                        />
                        <span className="absolute top-3 left-3 rounded-lg bg-slate-950/80 backdrop-blur-xs text-white text-[10px] font-bold px-2.5 py-1 border border-white/15">
                          {art.categoryLabel}
                        </span>
                      </Link>

                      <div className="p-5 space-y-2.5">
                        <div className="flex items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                          <span className="font-semibold text-slate-700 dark:text-slate-300">{art.author}</span>
                          <span>•</span>
                          <span>{formatVNDate(art.publishedAt)}</span>
                        </div>

                        <Link
                          to={`/news/${art.slug}`}
                          className="block text-base font-extrabold text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-cyan-400 transition-colors line-clamp-2 leading-snug"
                        >
                          {art.title}
                        </Link>

                        <p className="text-xs text-slate-600 dark:text-slate-400 line-clamp-3 leading-relaxed">
                          {art.excerpt}
                        </p>
                      </div>
                    </div>

                    <div className="px-5 py-3.5 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
                      <Link
                        to={`/news/${art.slug}`}
                        className="font-bold text-indigo-600 dark:text-cyan-400 hover:underline inline-flex items-center gap-1"
                      >
                        Đọc bài viết <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                  </motion.div>
                ))}
              </div>

              {/* Pagination Controls */}
              {totalPages > 1 && (
                <nav aria-label="Phân trang tin tức" className="pt-6 flex flex-col sm:flex-row items-center justify-between gap-4 border-t border-slate-200 dark:border-slate-800">
                  <p className="text-xs font-medium text-slate-500 dark:text-slate-400">
                    Hiển thị <span className="font-bold text-slate-700 dark:text-slate-200">{(safePage - 1) * PAGE_SIZE + 1}–{Math.min(safePage * PAGE_SIZE, feedList.length)}</span> / <span className="font-bold text-slate-700 dark:text-slate-200">{feedList.length}</span> bài viết
                  </p>

                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      aria-label="Trang trước"
                      onClick={() => changePage(safePage - 1)}
                      disabled={safePage <= 1}
                      className="flex items-center gap-1 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer"
                    >
                      <ChevronLeft className="h-4 w-4" />
                      <span className="hidden sm:inline">Trước</span>
                    </button>

                    {getPageNumbers().map((p, idx) =>
                      p === '...' ? (
                        <span key={`dots-${idx}`} className="px-2 text-xs text-slate-400 font-bold">
                          ...
                        </span>
                      ) : (
                        <button
                          key={`page-${p}`}
                          type="button"
                          aria-label={`Trang ${p}`}
                          aria-current={p === safePage ? 'page' : undefined}
                          onClick={() => changePage(p)}
                          className={`min-w-9 h-9 rounded-xl text-xs font-bold transition-all cursor-pointer ${
                            p === safePage
                              ? 'bg-indigo-600 text-white shadow-md shadow-indigo-600/25'
                              : 'border border-slate-200 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800'
                          }`}
                        >
                          {p}
                        </button>
                      )
                    )}

                    <button
                      type="button"
                      aria-label="Trang sau"
                      onClick={() => changePage(safePage + 1)}
                      disabled={safePage >= totalPages}
                      className="flex items-center gap-1 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-40 disabled:cursor-not-allowed transition-colors cursor-pointer"
                    >
                      <span className="hidden sm:inline">Sau</span>
                      <ChevronRight className="h-4 w-4" />
                    </button>
                  </div>
                </nav>
              )}
            </>
          )}
        </div>

        {/* Right 4 Cols: AI BUILD Showcase Card & Trending Sidebar */}
        <aside className="lg:col-span-4 space-y-6">
          {/* AI BUILD Custom Water-Cooled PC Promo Card */}
          <div className="rounded-3xl bg-slate-950 border border-slate-800 overflow-hidden text-white shadow-xl">
            <div className="relative aspect-square w-full overflow-hidden bg-slate-950">
              <img
                src={aiBuildLogo}
                alt="AI BUILD — Smart PC Store & AI Advisor"
                className="w-full h-full object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-slate-950 via-transparent to-transparent" />
            </div>
            <div className="p-6 space-y-3 -mt-6 relative z-10">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-cyan-500/20 border border-cyan-400/40 px-3 py-1 text-[10px] font-extrabold text-cyan-300 uppercase tracking-wider">
                <Cpu className="h-3.5 w-3.5" /> AI BUILD • SMART PC STORE
              </span>
              <h3 className="text-lg font-black leading-snug">
                Trải Nghiệm Lắp Ráp PC 3D & Tư Vấn Cấu Hình AI
              </h3>
              <p className="text-xs text-slate-300 leading-relaxed">
                Áp dụng ngay các kiến thức phần cứng từ chuyên trang Tin tức vào phòng máy 3D tỉ lệ 1:1. Tự động kiểm tra tương thích Socket, RAM DDR5 và công suất nguồn PSU.
              </p>
              <div className="pt-2 flex flex-col sm:flex-row gap-2.5">
                <Link
                  to="/builder"
                  className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl bg-cyan-400 hover:bg-cyan-300 text-slate-950 font-extrabold text-xs py-2.5 px-4 transition-all"
                >
                  <Zap className="h-3.5 w-3.5" /> Mở PC Builder 3D
                </Link>
                <Link
                  to="/chatbot"
                  className="flex-1 inline-flex items-center justify-center gap-1.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/15 text-white font-bold text-xs py-2.5 px-4 transition-all"
                >
                  Hỏi Trợ Lý AI
                </Link>
              </div>
            </div>
          </div>

          {/* Trending Topics */}
          <div className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-6 space-y-4 shadow-xs">
            <h3 className="text-sm font-black uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
              <Tag className="h-4 w-4 text-indigo-600 dark:text-cyan-400" />
              <span>Chủ Đề Đang Được Quan Tâm</span>
            </h3>
            <div className="flex flex-wrap gap-2">
              {[
                'RTX 5090',
                'Build PC 2026',
                'AI Workstation',
                'GTA 6',
                'RAM DDR5',
                'MSI EdgeMesa AI+',
                'Màn hình OLED 240Hz',
                'Tản nhiệt nước AIO',
                'Laptop Gaming',
              ].map((tag) => (
                <button
                  key={tag}
                  type="button"
                  onClick={() => setSearchQuery(tag.replace('Build PC 2026', 'PC').replace('AI Workstation', 'AI'))}
                  className="rounded-xl bg-slate-100 dark:bg-slate-800 hover:bg-indigo-600 hover:text-white dark:hover:bg-cyan-500 dark:hover:text-slate-950 text-slate-700 dark:text-slate-300 text-xs font-semibold px-3 py-1.5 transition-colors cursor-pointer"
                >
                  #{tag}
                </button>
              ))}
            </div>
          </div>

          {/* Top Read List */}
          <div className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-6 space-y-4 shadow-xs">
            <h3 className="text-sm font-black uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
              <Flame className="h-4 w-4 text-amber-500" />
              <span>Bài Viết Đọc Nhiều Nhất</span>
            </h3>
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {articles.slice(0, 5).map((art, idx) => (
                <Link
                  key={`top-${art.slug}`}
                  to={`/news/${art.slug}`}
                  className="py-3 first:pt-0 last:pb-0 flex items-start gap-3 group"
                >
                  <span className="h-6 w-6 rounded-lg bg-indigo-50 dark:bg-slate-800 text-indigo-600 dark:text-cyan-400 font-mono font-black text-xs flex items-center justify-center shrink-0 mt-0.5">
                    0{idx + 1}
                  </span>
                  <div className="min-w-0">
                    <h4 className="text-xs font-bold text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-cyan-400 line-clamp-2 leading-snug">
                      {art.title}
                    </h4>
                    <span className="text-[11px] text-slate-400 block mt-1">
                      {art.categoryLabel} • {formatVNDate(art.publishedAt)}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        </aside>
      </section>
    </div>
  )
}
