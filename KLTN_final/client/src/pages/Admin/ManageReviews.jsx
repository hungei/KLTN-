import React, { useState, useEffect } from 'react'
import {
  Star, Trash2, Search, Filter, RefreshCw,
  MessageSquare, ThumbsUp, AlertCircle, Loader2, ArrowUpRight
} from 'lucide-react'
import { AdminLayout } from './Dashboard.jsx'
import { getAdminReviews, deleteAdminReview } from '../../services/review.service.js'
import { useToast } from '../../context/ToastContext.jsx'
import { Link } from 'react-router-dom'

export default function ManageReviews() {
  const { addToast } = useToast()
  const [reviews, setReviews] = useState([])
  const [loading, setLoading] = useState(true)
  const [starFilter, setStarFilter] = useState('all')
  const [search, setSearch] = useState('')
  const [deletingId, setDeletingId] = useState(null)

  const fetchReviews = async () => {
    setLoading(true)
    try {
      const data = await getAdminReviews()
      setReviews(Array.isArray(data) ? data : [])
    } catch (err) {
      addToast('Không thể tải danh sách đánh giá', 'error')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchReviews()
  }, [])

  const handleDelete = async (reviewId) => {
    if (!window.confirm('Bạn có chắc muốn xóa đánh giá này?')) return
    setDeletingId(reviewId)
    try {
      await deleteAdminReview(reviewId)
      addToast('Đã xóa đánh giá thành công', 'success')
      setReviews((prev) => prev.filter((r) => r.id !== reviewId))
    } catch (err) {
      addToast('Xóa đánh giá thất bại', 'error')
    } finally {
      setDeletingId(null)
    }
  }

  const filteredReviews = reviews.filter((r) => {
    const matchStar = starFilter === 'all' || String(r.rating) === starFilter
    const term = search.toLowerCase()
    const matchSearch =
      !term ||
      (r.userName || '').toLowerCase().includes(term) ||
      (r.productName || '').toLowerCase().includes(term) ||
      (r.comment || '').toLowerCase().includes(term)
    return matchStar && matchSearch
  })

  const totalReviews = reviews.length
  const avgRating = totalReviews > 0 ? (reviews.reduce((s, r) => s + r.rating, 0) / totalReviews).toFixed(1) : 5.0
  const fiveStarPercent = totalReviews > 0 ? Math.round((reviews.filter((r) => r.rating === 5).length / totalReviews) * 100) : 100

  return (
    <AdminLayout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-black text-slate-900 dark:text-white">Quản lý Đánh Giá Sản Phẩm</h1>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Kiểm duyệt ý kiến phản hồi, nhận xét và trải nghiệm của khách hàng toàn hệ thống.
            </p>
          </div>
          <button
            onClick={fetchReviews}
            className="btn btn-outline btn-sm flex items-center gap-1.5"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? 'animate-spin' : ''}`} /> Làm mới
          </button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="card p-4 bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
            <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Tổng Lượt Đánh Giá</p>
            <p className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{totalReviews}</p>
          </div>
          <div className="card p-4 bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
            <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Điểm Trung Bình Sàn</p>
            <div className="flex items-center gap-2 mt-1">
              <span className="text-2xl font-bold text-amber-500">{avgRating}</span>
              <div className="flex text-amber-400">
                {[...Array(5)].map((_, i) => (
                  <Star key={i} className={`h-4 w-4 ${i < Math.round(Number(avgRating)) ? 'fill-amber-400' : 'text-slate-300 dark:text-slate-700'}`} />
                ))}
              </div>
            </div>
          </div>
          <div className="card p-4 bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800">
            <p className="text-xs font-semibold uppercase text-slate-500 dark:text-slate-400">Tỷ Lệ Hài Lòng (5 Sao)</p>
            <p className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 mt-1">{fiveStarPercent}%</p>
          </div>
        </div>

        {/* Filters */}
        <div className="card p-4 bg-white dark:bg-[#111624] border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-4">
          <div className="relative flex-1 min-w-[240px] max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Tìm theo tên khách, sản phẩm hoặc bình luận..."
              className="input pl-9 text-xs py-2 w-full"
            />
          </div>

          <div className="flex items-center gap-2 text-xs">
            <Filter className="h-4 w-4 text-slate-400" />
            <span className="font-semibold text-slate-500 dark:text-slate-400">Xếp hạng:</span>
            <select
              value={starFilter}
              onChange={(e) => setStarFilter(e.target.value)}
              className="input py-1.5 px-3 text-xs"
            >
              <option value="all">Tất cả sao</option>
              <option value="5">5 Sao ⭐⭐⭐⭐⭐</option>
              <option value="4">4 Sao ⭐⭐⭐⭐</option>
              <option value="3">3 Sao ⭐⭐⭐</option>
              <option value="2">2 Sao ⭐⭐</option>
              <option value="1">1 Sao ⭐</option>
            </select>
          </div>
        </div>

        {/* Table */}
        <div className="card overflow-hidden border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#111624]">
          {loading ? (
            <div className="p-12 text-center text-xs text-slate-500 dark:text-slate-400 flex items-center justify-center gap-2">
              <Loader2 className="h-5 w-5 animate-spin text-brand" /> Đang tải danh sách đánh giá...
            </div>
          ) : filteredReviews.length === 0 ? (
            <div className="p-12 text-center text-xs text-slate-500 dark:text-slate-400">
              Không tìm thấy đánh giá nào phù hợp.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs md:text-sm">
                <thead className="bg-slate-50 dark:bg-slate-900/70 border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 font-semibold">
                  <tr>
                    <th className="py-3.5 px-4">Khách hàng</th>
                    <th className="py-3.5 px-4">Sản phẩm</th>
                    <th className="py-3.5 px-4">Số sao</th>
                    <th className="py-3.5 px-4 max-w-sm">Nội dung nhận xét</th>
                    <th className="py-3.5 px-4">Thời gian</th>
                    <th className="py-3.5 px-4 text-right">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {filteredReviews.map((r) => (
                    <tr key={r.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors">
                      <td className="py-3.5 px-4 font-semibold text-slate-900 dark:text-white">
                        {r.userName || 'Người dùng'}
                      </td>
                      <td className="py-3.5 px-4">
                        <Link
                          to={`/products/${r.productId}`}
                          target="_blank"
                          className="font-medium text-brand dark:text-indigo-400 hover:underline line-clamp-1 max-w-[200px]"
                        >
                          {r.productName}
                        </Link>
                      </td>
                      <td className="py-3.5 px-4">
                        <div className="flex items-center gap-1 text-amber-500 font-bold">
                          <span>{r.rating}</span>
                          <Star className="h-3.5 w-3.5 fill-amber-400" />
                        </div>
                      </td>
                      <td className="py-3.5 px-4 text-slate-600 dark:text-slate-300 text-xs max-w-sm leading-relaxed">
                        {r.comment}
                      </td>
                      <td className="py-3.5 px-4 text-slate-400 text-xs whitespace-nowrap">
                        {r.createdAt ? new Date(r.createdAt).toLocaleDateString('vi-VN') : '—'}
                      </td>
                      <td className="py-3.5 px-4 text-right">
                        <button
                          disabled={deletingId === r.id}
                          onClick={() => handleDelete(r.id)}
                          className="btn btn-outline btn-sm text-xs text-red-600 dark:text-red-400 border-red-200 dark:border-red-500/30 hover:bg-red-50 dark:hover:bg-red-500/15 transition-colors py-1 px-2.5 inline-flex items-center gap-1"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                          <span>{deletingId === r.id ? 'Đang xóa...' : 'Xóa'}</span>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </AdminLayout>
  )
}
