import api from './api.js'

export async function getAdminUsers() {
  const { data } = await api.get('/admin/users')
  return data
}

export async function getAdminOrders() {
  const { data } = await api.get('/admin/orders')
  return data
}

export async function updateOrderStatus(orderId, status) {
  const { data } = await api.put(`/admin/orders/${orderId}/status`, { status })
  return data
}

export async function createAdminProduct(payload) {
  const { data } = await api.post('/admin/products', payload)
  return data
}

export async function uploadProductImage(file) {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post('/admin/products/upload-image', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
  return data
}

export async function updateAdminProduct(productId, payload) {
  const { data } = await api.put(`/admin/products/${productId}`, payload)
  return data
}

export async function deleteAdminProduct(productId) {
  const { data } = await api.delete(`/admin/products/${productId}`)
  return data
}

export async function updateUserRole(userId, role) {
  const { data } = await api.put(`/admin/users/${userId}/role`, { role })
  return data
}

export async function deleteAdminUser(userId) {
  const { data } = await api.delete(`/admin/users/${userId}`)
  return data
}

export async function getAdminNotifications() {
  const { data } = await api.get('/admin/notifications')
  return data
}

export async function createAdminNotification(payload) {
  const { data } = await api.post('/admin/notifications', payload)
  return data
}

export async function updateAdminNotification(notiId, payload) {
  const { data } = await api.put(`/admin/notifications/${notiId}`, payload)
  return data
}

export async function deleteAdminNotification(notiId) {
  const { data } = await api.delete(`/admin/notifications/${notiId}`)
  return data
}
