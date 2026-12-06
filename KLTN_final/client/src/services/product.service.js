import { requestJson } from './api.js'

export async function getProducts(params = {}) {
  const { data } = await requestJson('get', '/products', { params })
  return data
}

export async function getFeaturedProducts(limit = 4) {
  const { data } = await requestJson('get', '/products/featured', { params: { limit } })
  return data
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
