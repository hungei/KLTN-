export function formatPrice(v) {
  const num = Number(v || 0)
  const rounded = Number.isFinite(num) ? Math.round(num) : 0
  return rounded.toLocaleString('vi-VN', { maximumFractionDigits: 0 }) + ' ₫'
}
