import api from './api.js'

export async function getPaymentConfig() {
  const { data } = await api.get('/payments/config')
  return data
}

export async function getOrderPaymentInfo(orderId) {
  const { data } = await api.get(`/payments/orders/${orderId}/info`)
  return data
}

export async function pollOrderPaymentStatus(orderId, params = {}) {
  const { data } = await api.get(`/payments/orders/${orderId}/status`, { params })
  return data
}

export async function getAdminSepayTransactions(params = {}) {
  const { data } = await api.get('/payments/admin/transactions', { params })
  return data
}

export async function getAdminPaymentAuditLogs() {
  const { data } = await api.get('/payments/admin/audit-logs')
  return data
}

export async function resolveSepayTransaction(txId, payload) {
  const { data } = await api.post(`/payments/admin/transactions/${txId}/resolve`, payload)
  return data
}

export async function runSepayReconciliation(payload = {}) {
  const { data } = await api.post('/payments/admin/reconcile', payload)
  return data
}

export async function getSepayConnectionStatus() {
  const { data } = await api.get('/payments/admin/connection-status')
  return data
}

export async function simulateSepayWebhookForOrder(payload) {
  const { data } = await api.post('/payments/admin/simulate-webhook', payload)
  return data
}
