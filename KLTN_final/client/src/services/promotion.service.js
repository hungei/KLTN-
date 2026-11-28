import api from './api.js'

/**
 * Lấy danh sách các chương trình khuyến mãi đang hoạt động để chạy banner trang chủ.
 */
export async function fetchPublicPromotions() {
  const { data } = await api.get('/promotions')
  return Array.isArray(data) ? data : []
}

/**
 * Admin lấy toàn bộ danh sách chương trình khuyến mãi (kể cả đã tắt/tạm dừng) & thống kê.
 */
export async function fetchAdminPromotions() {
  const { data } = await api.get('/promotions/admin/all')
  return data
}

/**
 * Admin tạo chương trình khuyến mãi mới:
 * - Kích hoạt banner trang chủ
 * - Tự động tạo mã coupon (nếu có)
 * - Tự động gửi email quảng cáo tới toàn bộ khách hàng có email
 */
export async function createPromotion(payload) {
  const { data } = await api.post('/promotions', payload)
  return data
}

/**
 * Admin cập nhật chương trình (sửa tiêu đề, ảnh banner, bật/tắt banner isActive,...)
 */
export async function updatePromotion(id, payload) {
  const { data } = await api.put(`/promotions/${id}`, payload)
  return data
}

/**
 * Admin xóa chương trình khuyến mãi
 */
export async function deletePromotion(id) {
  const { data } = await api.delete(`/promotions/${id}`)
  return data
}

/**
 * Admin phát / gửi lại email quảng cáo chương trình này cho khách hàng
 */
export async function broadcastPromotionEmail(id) {
  const { data } = await api.post(`/promotions/${id}/broadcast`)
  return data
}

/**
 * Admin xem trước mẫu email HTML của chiến dịch
 */
export async function fetchPromotionEmailPreview(id) {
  const { data } = await api.get(`/promotions/${id}/email-preview`)
  return data
}

/**
 * Admin tải lên hình ảnh banner tùy chỉnh từ máy tính cá nhân.
 */
export async function uploadBannerImage(file) {
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await api.post('/promotions/upload-banner', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  })
  return data
}
