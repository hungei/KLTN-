import { requestJson } from './api.js'

const CACHE_TTL_MS = 10_000
const _productsCache = new Map()
const _inflightRequests = new Map()

if (typeof window !== 'undefined') {
  window.addEventListener('productStockUpdated', () => {
    _productsCache.clear()
  })
}

function _buildCacheKey(prefix, params = {}) {
  const entries = Object.entries(params || {})
    .filter(([, v]) => v !== undefined && v !== null && v !== '')
    .sort(([a], [b]) => a.localeCompare(b))
  return `${prefix}:${JSON.stringify(entries)}`
}

export function invalidateProductsCache() {
  _productsCache.clear()
}

export async function getProducts(params = {}) {
  const key = _buildCacheKey('products', params)
  const now = Date.now()
  const cached = _productsCache.get(key)
  if (cached && now - cached.ts < CACHE_TTL_MS) {
    return cached.data
  }
  if (_inflightRequests.has(key)) {
    return _inflightRequests.get(key)
  }
  const promise = requestJson('get', '/products', { params })
    .then(({ data }) => {
      _productsCache.set(key, { ts: Date.now(), data })
      return data
    })
    .finally(() => {
      _inflightRequests.delete(key)
    })
  _inflightRequests.set(key, promise)
  return promise
}

export async function getFeaturedProducts(limit = 4) {
  const key = _buildCacheKey('featured', { limit })
  const now = Date.now()
  const cached = _productsCache.get(key)
  if (cached && now - cached.ts < CACHE_TTL_MS) {
    return cached.data
  }
  if (_inflightRequests.has(key)) {
    return _inflightRequests.get(key)
  }
  const promise = requestJson('get', '/products/featured', { params: { limit } })
    .then(({ data }) => {
      _productsCache.set(key, { ts: Date.now(), data })
      return data
    })
    .finally(() => {
      _inflightRequests.delete(key)
    })
  _inflightRequests.set(key, promise)
  return promise
}

export async function getProduct(id) {
  const { data } = await requestJson('get', `/products/${id}`)
  return data
}

export async function getProductCategories() {
  const { data } = await requestJson('get', '/products/categories')
  return data
}

export async function getTechnicalAttributes() {
  const { data } = await requestJson('get', '/products/technical-attributes')
  return data
}

export async function checkCompatibility(selectedProductIds) {
  const { data } = await requestJson('post', '/products/check-compatibility', {
    data: { selectedProductIds }
  })
  return data
}
