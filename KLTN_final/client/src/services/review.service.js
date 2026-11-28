import api from './api.js'

export async function getReviews(productId) {
  const { data } = await api.get(`/products/${productId}/reviews`)
  return data
}

export async function createReview(productId, payload) {
  const { data } = await api.post(`/products/${productId}/reviews`, payload)
  return data
}

export async function deleteReview(reviewId) {
  const { data } = await api.delete(`/reviews/${reviewId}`)
  return data
}

export async function getAdminReviews() {
  const { data } = await api.get('/admin/reviews')
  return data
}

export async function deleteAdminReview(reviewId) {
  const { data } = await api.delete(`/admin/reviews/${reviewId}`)
  return data
}
