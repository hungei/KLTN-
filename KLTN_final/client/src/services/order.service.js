import api from './api.js'

export async function createOrder(payload) {
  const { data } = await api.post('/orders', payload)
  return data
}

export async function getMyOrders() {
  const { data } = await api.get('/orders/my')
  return data
}

export async function cancelOrder(orderId) {
  const { data } = await api.put(`/orders/${orderId}/cancel`)
  return data
}

export async function searchWarranty(query) {
  const { data } = await api.get('/orders/warranty/search', { params: { q: query } })
  return data
}

export async function sendInvoiceEmail(orderId, email = null) {
  const payload = email ? { email } : {}
  const { data } = await api.post(`/orders/${orderId}/send-invoice-email`, payload)
  return data
}

