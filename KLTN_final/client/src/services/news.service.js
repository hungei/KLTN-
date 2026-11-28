import api from './api.js'
import { GEARVN_NEWS } from '../data/gearvnNewsData.js'

/**
 * Lấy danh sách tin tức từ backend (/api/news) kết hợp kho dữ liệu thực tế từ https://gearvn.com/blogs
 */
export async function getNewsList({ category = 'all', q = '', limit = 30 } = {}) {
  try {
    const params = {}
    if (category && category !== 'all') params.category = category
    if (q && q.trim()) params.q = q.trim()
    if (limit) params.limit = limit
    const { data } = await api.get('/news', { params })
    if (data && Array.isArray(data.items) && data.items.length > 0) {
      return data.items
    }
  } catch {
    // Fallback sang dữ liệu đồng bộ từ GearVN Blogs nếu offline
  }

  let items = [...GEARVN_NEWS]
  if (category && category !== 'all') {
    items = items.filter((a) => a.category === category)
  }
  if (q && q.trim()) {
    const term = q.toLowerCase().trim()
    items = items.filter(
      (a) =>
        (a.title || '').toLowerCase().includes(term) ||
        (a.excerpt || '').toLowerCase().includes(term) ||
        (a.categoryLabel || '').toLowerCase().includes(term)
    )
  }
  return items.slice(0, limit)
}

export async function getNewsBySlug(slug) {
  try {
    const { data } = await api.get(`/news/${encodeURIComponent(slug)}`)
    if (data && data.slug) return data
  } catch {
    // Fallback local
  }
  return (
    GEARVN_NEWS.find((a) => a.slug === slug || String(a.id) === String(slug)) ||
    null
  )
}

export async function syncGearvnNews() {
  try {
    const { data } = await api.post('/news/sync')
    if (data && Array.isArray(data.items) && data.items.length > 0) {
      return data
    }
  } catch {
    // Fallback
  }
  return {
    source: 'https://gearvn.com/blogs',
    added: 0,
    total: GEARVN_NEWS.length,
    items: GEARVN_NEWS,
  }
}
