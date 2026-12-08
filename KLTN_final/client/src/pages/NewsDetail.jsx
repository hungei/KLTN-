import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import {
  ArrowLeft, Calendar, Clock, User, ExternalLink, Share2,
  Newspaper, Sparkles, Cpu, ArrowRight, CheckCircle2
} from 'lucide-react'
import { getNewsBySlug, getNewsList } from '../services/news.service.js'
import { GEARVN_NEWS } from '../data/gearvnNewsData.js'
import { useToast } from '../context/ToastContext.jsx'
import aiBuildLogo from '../assets/images/ai_build_logo.jpg'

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

export default function NewsDetail() {
  const { slug } = useParams()
  const [article, setArticle] = useState(null)
  const [related, setRelated] = useState([])
  const [loading, setLoading] = useState(true)
  const { addToast } = useToast()

  useEffect(() => {
    let active = true
    setLoading(true)
    window.scrollTo({ top: 0, behavior: 'smooth' })

    Promise.all([getNewsBySlug(slug), getNewsList({ limit: 30 })])
      .then(([art, list]) => {
        if (!active) return
        const fallbackArt = GEARVN_NEWS.find((x) => x.slug === slug)
        // Ưu tiên bản ghi có nhiều sections chi tiết hơn
        const found =
          art && Array.isArray(art.sections) && art.sections.length >= (fallbackArt?.sections?.length || 2)
            ? art
            : fallbackArt || art || GEARVN_NEWS[0]
        setArticle(found)
        const pool = Array.isArray(list) && list.length > 0 ? list : GEARVN_NEWS
        const seenRelated = new Set([found?.slug, found?.title])
        const uniqueRelated = []
        for (const item of pool) {
          if (
            item &&
            item.slug &&
            item.title &&
            !seenRelated.has(item.slug) &&
            !seenRelated.has(item.title) &&
            !item.title.includes('Thiết bị Gaming')
          ) {
            seenRelated.add(item.slug)
            seenRelated.add(item.title)
            uniqueRelated.push(item)
          }
          if (uniqueRelated.length >= 5) break
        }
        setRelated(uniqueRelated)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => {
      active = false
    }
  }, [slug])

  const handleShare = () => {
    navigator.clipboard?.writeText(window.location.href)
    addToast('Đã sao chép liên kết bài viết vào bộ nhớ tạm!', 'success')
  }

  if (loading && !article) {
    return (
      <div className="page-container py-16 text-center text-sm text-slate-500">
        Đang tải nội dung bài viết...
      </div>
    )
  }

  if (!article) {
    return (
      <div className="page-container py-20 text-center space-y-4">
        <Newspaper className="h-12 w-12 text-slate-400 mx-auto" />
        <h1 className="text-2xl font-black text-slate-900 dark:text-white">Không tìm thấy bài viết</h1>
        <Link to="/news" className="btn btn-primary">
          Quay lại chuyên trang Tin tức
        </Link>
      </div>
    )
  }

  return (
    <div className="page-container py-8 space-y-10">
      {/* Breadcrumb */}
      <div className="flex flex-wrap items-center justify-between gap-4 text-xs text-slate-500 dark:text-slate-400">
        <div className="flex items-center gap-2 flex-wrap">
          <Link to="/" className="hover:text-indigo-600 dark:hover:text-cyan-400 font-semibold">
            Trang chủ
          </Link>
          <span>›</span>
          <Link to="/news" className="hover:text-indigo-600 dark:hover:text-cyan-400 font-semibold">
            Tin tức công nghệ
          </Link>
          <span>›</span>
          <span className="text-indigo-600 dark:text-cyan-400 font-bold">
            {article.categoryLabel || 'Tin Công Nghệ'}
          </span>
        </div>

        <Link
          to="/news"
          className="inline-flex items-center gap-1.5 font-bold text-slate-700 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-cyan-400"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Danh sách bài viết
        </Link>
      </div>

      {/* Main Layout: Article Reader (8 cols) + Sidebar (4 cols) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        <article className="lg:col-span-8 rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm">
          {/* Hero Cover */}
          <div className="relative aspect-[16/9] w-full bg-slate-950 overflow-hidden">
            <img
              src={article.image}
              alt={article.title}
              className="h-full w-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-t from-slate-950/80 via-transparent to-transparent" />
            <span className="absolute top-4 left-4 rounded-xl bg-indigo-600 text-white text-xs font-extrabold px-3.5 py-1.5 shadow-md">
              {article.categoryLabel || 'Tin Công Nghệ'}
            </span>
          </div>

          <div className="p-6 sm:p-10 space-y-6">
            {/* Metadata bar */}
            <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-100 dark:border-slate-800 text-xs text-slate-500 dark:text-slate-400">
              <div className="flex flex-wrap items-center gap-4">
                <span className="inline-flex items-center gap-1.5 font-bold text-slate-800 dark:text-slate-200">
                  <User className="h-4 w-4 text-indigo-500" />
                  {article.author ? article.author.replace(/GEARVN/gi, 'AI BUILD') : 'Ban Biên Tập AI BUILD'}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Calendar className="h-4 w-4 text-slate-400" />
                  {formatVNDate(article.publishedAt)}
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <Clock className="h-4 w-4 text-slate-400" />
                  {article.readTime || '5 phút đọc'}
                </span>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleShare}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 px-3 py-1.5 font-semibold text-slate-700 dark:text-slate-300 hover:border-indigo-500 transition-colors cursor-pointer"
                >
                  <Share2 className="h-3.5 w-3.5" /> Chia sẻ
                </button>
              </div>
            </div>

            {/* Article Title */}
            <h1 className="text-2xl sm:text-3xl lg:text-4xl font-black text-slate-900 dark:text-white leading-tight">
              {article.title}
            </h1>

            {/* Lead Excerpt Box */}
            {article.excerpt && (
              <div className="rounded-2xl bg-slate-50 dark:bg-slate-800/70 border-l-4 border-indigo-600 dark:border-cyan-400 p-4 sm:p-5 text-sm sm:text-base font-medium text-slate-700 dark:text-slate-200 leading-relaxed">
                {article.excerpt}
              </div>
            )}

            {/* Structured Full Content Sections (Headings, Paragraphs, Lists, Tables, Inline Images) */}
            <div className="space-y-5 text-sm sm:text-base text-slate-700 dark:text-slate-300 leading-relaxed">
              {(article.sections && article.sections.length > 0
                ? article.sections
                : [{ type: 'p', text: article.excerpt }]
              ).map((sec, idx) => {
                if (sec.type === 'h2') {
                  return (
                    <h2
                      key={idx}
                      className="text-xl sm:text-2xl font-black text-slate-900 dark:text-white pt-5 pb-1 border-b border-slate-100 dark:border-slate-800"
                    >
                      {sec.text}
                    </h2>
                  )
                }
                if (sec.type === 'h3' || sec.type === 'h4') {
                  return (
                    <h3
                      key={idx}
                      className="text-lg sm:text-xl font-extrabold text-indigo-700 dark:text-cyan-300 pt-3"
                    >
                      {sec.text}
                    </h3>
                  )
                }
                if (sec.type === 'list' && Array.isArray(sec.items)) {
                  return (
                    <ul
                      key={idx}
                      className="list-disc pl-6 space-y-2 bg-slate-50/70 dark:bg-slate-800/40 rounded-2xl p-4 border border-slate-200/70 dark:border-slate-800"
                    >
                      {sec.items.map((it, liIdx) => (
                        <li key={liIdx} className="leading-relaxed text-slate-700 dark:text-slate-200">
                          {it}
                        </li>
                      ))}
                    </ul>
                  )
                }
                if (sec.type === 'table' && Array.isArray(sec.rows) && sec.rows.length > 0) {
                  const headerRow = sec.rows[0]
                  const bodyRows = sec.rows.slice(1)
                  return (
                    <div
                      key={idx}
                      className="my-4 overflow-x-auto rounded-2xl border border-slate-200 dark:border-slate-800 shadow-xs"
                    >
                      <table className="w-full text-left text-xs sm:text-sm border-collapse">
                        <thead className="bg-slate-100 dark:bg-slate-800 text-slate-900 dark:text-white font-extrabold">
                          <tr>
                            {headerRow.map((cell, cIdx) => (
                              <th key={cIdx} className="p-3 border-b border-slate-200 dark:border-slate-700">
                                {cell}
                              </th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                          {bodyRows.map((row, rIdx) => (
                            <tr
                              key={rIdx}
                              className="hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition-colors"
                            >
                              {row.map((cell, cIdx) => (
                                <td
                                  key={cIdx}
                                  className={`p-3 ${
                                    cIdx === 0
                                      ? 'font-bold text-slate-900 dark:text-white'
                                      : 'text-slate-700 dark:text-slate-300'
                                  }`}
                                >
                                  {cell}
                                </td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )
                }
                if (sec.type === 'img' && sec.src) {
                  return (
                    <figure
                      key={idx}
                      className="my-5 rounded-2xl overflow-hidden border border-slate-200 dark:border-slate-800 bg-slate-950/5 dark:bg-slate-950"
                    >
                      <img
                        src={sec.src}
                        alt={sec.caption || article.title}
                        className="w-full max-h-[480px] object-contain mx-auto"
                        loading="lazy"
                      />
                      {sec.caption && (
                        <figcaption className="px-4 py-2.5 text-center text-xs italic text-slate-500 dark:text-slate-400 bg-slate-50 dark:bg-slate-900/90 border-t border-slate-100 dark:border-slate-800">
                          {sec.caption}
                        </figcaption>
                      )}
                    </figure>
                  )
                }
                if (!sec.text) return null
                return (
                  <p key={idx} className="leading-relaxed">
                    {sec.text}
                  </p>
                )
              })}
            </div>

            {/* Inline Photo Gallery if available */}
            {Array.isArray(article.gallery) && article.gallery.length > 1 && (
              <div className="pt-4 space-y-3">
                <h4 className="text-xs font-extrabold uppercase tracking-wider text-slate-400">
                  Hình ảnh thực tế từ bài viết
                </h4>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {article.gallery.slice(1, 5).map((imgUrl, i) => (
                    <div
                      key={i}
                      className="rounded-2xl overflow-hidden border border-slate-200 dark:border-slate-800 bg-slate-950 aspect-[16/10]"
                    >
                      <img
                        src={imgUrl}
                        alt={`${article.title} - hình ${i + 2}`}
                        className="w-full h-full object-cover"
                        loading="lazy"
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Footer */}
            <div className="mt-8 pt-6 border-t border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-slate-50 dark:bg-slate-800/40 p-4 rounded-2xl">
              <div className="flex items-center gap-3">
                <CheckCircle2 className="h-5 w-5 text-emerald-500 shrink-0" />
                <div className="text-xs">
                  <p className="font-bold text-slate-900 dark:text-white">
                    Chuyên trang Tin tức & Đánh giá Công nghệ AI BUILD — AI BUILD
                  </p>
                  <p className="text-slate-500 dark:text-slate-400">
                    Nội dung được kiểm duyệt và cập nhật tự động định kỳ trên hệ thống
                  </p>
                </div>
              </div>
            </div>
          </div>
        </article>

        {/* Right Sidebar (4 cols) */}
        <aside className="lg:col-span-4 space-y-6">
          {/* AI BUILD Brand Card */}
          <div className="rounded-3xl bg-slate-950 border border-slate-800 overflow-hidden text-white shadow-xl">
            <img
              src={aiBuildLogo}
              alt="AI BUILD — Smart PC Store & AI Advisor"
              className="w-full aspect-square object-cover"
            />
            <div className="p-6 space-y-3">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-cyan-500/20 border border-cyan-400/40 px-3 py-1 text-[10px] font-extrabold text-cyan-300 uppercase">
                <Cpu className="h-3.5 w-3.5" /> AI BUILD • SMART PC STORE
              </span>
              <h3 className="text-lg font-black">
                Tự Dựng Cấu Hình PC 3D Chuẩn Như Chuyên Gia
              </h3>
              <p className="text-xs text-slate-300 leading-relaxed">
                Mô phỏng trực tiếp từng linh kiện 3D thực tế và nhận tư vấn tương thích từ AI Advisor 24/7.
              </p>
              <Link
                to="/builder"
                className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-cyan-400 hover:bg-cyan-300 text-slate-950 font-extrabold text-xs py-2.5 px-4 transition-all"
              >
                <span>Trải nghiệm PC Builder 3D</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>

          {/* Related Articles */}
          <div className="rounded-3xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-6 space-y-4">
            <h3 className="text-sm font-black uppercase tracking-wider text-slate-900 dark:text-white flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-indigo-600 dark:text-cyan-400" />
              <span>Bài Viết Liên Quan</span>
            </h3>
            <div className="space-y-4">
              {related.map((item) => (
                <Link
                  key={item.slug}
                  to={`/news/${item.slug}`}
                  className="flex items-start gap-3 group"
                >
                  <img
                    src={item.image}
                    alt={item.title}
                    className="w-20 h-14 rounded-xl object-cover shrink-0 bg-slate-900 border border-slate-200 dark:border-slate-800"
                  />
                  <div className="min-w-0">
                    <h4 className="text-xs font-bold text-slate-900 dark:text-white group-hover:text-indigo-600 dark:group-hover:text-cyan-400 line-clamp-2 leading-snug">
                      {item.title}
                    </h4>
                    <span className="text-[10px] text-slate-400 block mt-1">
                      {item.categoryLabel} • {formatVNDate(item.publishedAt)}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  )
}
