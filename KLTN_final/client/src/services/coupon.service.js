import api from './api.js'

export async function validateCoupon(code, orderTotal) {
  const { data } = await api.post('/coupons/validate', { code, orderTotal })
  return data
}

export async function getActiveCoupons() {
  const { data } = await api.get('/coupons')
  return data
}

export async function getAdminAllCoupons() {
  const { data } = await api.get('/coupons/admin/all')
  return data
}

export async function createCoupon({ code, discountPercent, minOrder, quantity = 100, description }) {
  const { data } = await api.post('/coupons', {
    code: code.toUpperCase(),
    discountPercent: Number(discountPercent),
    minOrder: Number(minOrder || 0),
    quantity: Number(quantity ?? 100),
    description,
  })
  return data
}

export async function updateCoupon(code, payload) {
  const { data } = await api.put(`/coupons/${encodeURIComponent(code)}`, payload)
  return data
}

export async function deleteCoupon(code) {
  const { data } = await api.delete(`/coupons/${encodeURIComponent(code)}`)
  return data
}

export async function getSpinWheelState() {
  const { data } = await api.get('/coupons/spin-wheel')
  return data
}

export async function executeSpinWheel() {
  const { data } = await api.post('/coupons/spin')
  return data
}

export async function updateAdminSpinConfig(payload) {
  const { data } = await api.put('/coupons/admin/spin-config', payload)
  return data
}

export async function createAdminSpinPrize(payload) {
  const { data } = await api.post('/coupons/admin/spin-prizes', payload)
  return data
}

export async function updateAdminSpinPrize(prizeId, payload) {
  const { data } = await api.put(`/coupons/admin/spin-prizes/${encodeURIComponent(prizeId)}`, payload)
  return data
}

export async function deleteAdminSpinPrize(prizeId) {
  const { data } = await api.delete(`/coupons/admin/spin-prizes/${encodeURIComponent(prizeId)}`)
  return data
}

export const fetchCoupons = getActiveCoupons
export const fetchAdminCoupons = getAdminAllCoupons
export const fetchSpinWheelConfig = getSpinWheelState
export const spinWheel = executeSpinWheel
export const updateSpinConfig = updateAdminSpinConfig
export const createSpinPrize = createAdminSpinPrize
export const updateSpinPrize = updateAdminSpinPrize
export const deleteSpinPrize = deleteAdminSpinPrize
