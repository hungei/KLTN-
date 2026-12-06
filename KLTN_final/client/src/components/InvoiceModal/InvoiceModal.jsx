import React, { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { X, Printer, ShieldCheck, CheckCircle2, Phone, MapPin, Building2, Download, Mail, Send, Loader2 } from 'lucide-react'
import './InvoiceModal.css'
import { formatPrice } from '../../utils/formatPrice.js'
import { numberToVietnameseWords } from '../../utils/numberToVietnameseWords.js'
import { sendInvoiceEmail } from '../../services/order.service.js'
import { useToast } from '../../context/ToastContext.jsx'

const PAYMENT_LABELS = {
  cod: 'COD - Thanh toán tiền mặt khi nhận hàng',
  bank: 'Chuyển khoản Ngân hàng (SePay VietQR MB Bank)',
  momo: 'Ví điện tử MoMo',
  vnpay: 'Cổng thanh toán VNPay',
}

const STATUS_LABELS = {
  pending: 'Chờ xử lý / Đã tiếp nhận đơn',
  processing: 'Đang xử lý & Đóng gói xuất kho',
  shipped: 'Đang vận chuyển giao hàng',
  delivered: 'Giao hàng thành công & Hoàn tất thanh toán',
  cancelled: 'Đã hủy đơn hàng',
}

export default function InvoiceModal({ isOpen, onClose, order, currentUser }) {
  const toast = useToast()
  const addToast = toast?.addToast

  const defaultEmail = order?.customerEmail || currentUser?.email || ''
  const [recipientEmail, setRecipientEmail] = useState(defaultEmail)
  const [isSending, setIsSending] = useState(false)
  const [sentSuccess, setSentSuccess] = useState(false)

  useEffect(() => {
    if (order?.customerEmail || currentUser?.email) {
      setRecipientEmail(order?.customerEmail || currentUser?.email || '')
    }
  }, [order, currentUser])

  useEffect(() => {
    if (!isOpen) return
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', handleKeyDown)
    document.body.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = 'unset'
    }
  }, [isOpen, onClose])

  if (!isOpen || !order) return null

  const handleSendEmail = async (showFeedback = true) => {
    const target = recipientEmail?.trim() || order?.customerEmail || currentUser?.email
    if (!target || !target.includes('@')) {
      if (showFeedback && addToast) {
        addToast('Vui lòng nhập địa chỉ email hợp lệ để nhận hóa đơn.', 'warning')
      }
      return
    }

    setIsSending(true)
    try {
      await sendInvoiceEmail(order.id, target)
      setSentSuccess(true)
      if (showFeedback && addToast) {
        addToast(`Hóa đơn điện tử VAT đã được gửi thành công đến ${target}!`, 'success')
      }
    } catch (err) {
      console.error('Lỗi khi gửi email hóa đơn:', err)
      if (showFeedback && addToast) {
        const msg = err?.response?.data?.detail || 'Không thể gửi email hóa đơn. Vui lòng thử lại sau.'
        addToast(msg, 'error')
      }
    } finally {
      setIsSending(false)
    }
  }

  const handlePrint = () => {
    // Tự động kích hoạt gửi bản sao hóa đơn điện tử về email của khách hàng khi in/xuất hóa đơn
    const target = recipientEmail?.trim() || order?.customerEmail || currentUser?.email
    if (target && target.includes('@') && !sentSuccess && !isSending) {
      handleSendEmail(false)
      if (addToast) {
        addToast(`Đang in hóa đơn và tự động gửi bản sao điện tử về email ${target}!`, 'info')
      }
    }
    window.print()
  }

  // Format order date
  const orderDate = order.createdAt ? new Date(order.createdAt) : new Date()
  const formattedDate = `Ngày ${String(orderDate.getDate()).padStart(2, '0')} tháng ${String(orderDate.getMonth() + 1).padStart(2, '0')} năm ${orderDate.getFullYear()}`
  const formattedTime = `${String(orderDate.getHours()).padStart(2, '0')}:${String(orderDate.getMinutes()).padStart(2, '0')}`

  const invoiceNumber = `HD-${orderDate.getFullYear()}-${String(order.id || 1).padStart(6, '0')}`
  const customerName = order.customerName || currentUser?.fullName || currentUser?.username || 'Khách hàng LAPTOPAI'
  const items = order.items || order.orderItems || []
  const totalPrice = Number(order.totalPrice || order.total_price || 0)
  const itemsSubtotal = items.reduce((acc, it) => {
    const price = Number(it.unitPrice || it.price || 0)
    const qty = Number(it.qty || 1)
    return acc + (it.subtotal ? Number(it.subtotal) : price * qty)
  }, 0)
  const effectiveSubtotal = itemsSubtotal > 0 ? itemsSubtotal : totalPrice
  const pointsUsed = Number(order.pointsUsed || order.points_used || 0)
  const pointsEarned = Number(order.pointsEarned || order.points_earned || 0)
  const pointsDiscountVnd = pointsUsed * 100
  const discountAmount = Number(order.discountAmount || order.discount_amount || 0) || Math.max(0, effectiveSubtotal - totalPrice - pointsDiscountVnd)

  const modalContent = (
    <div className="invoice-modal-overlay" onClick={onClose}>
      <div className="invoice-modal-container" onClick={(e) => e.stopPropagation()}>
        {/* Top Control Bar (Hidden when printing) */}
        <div className="invoice-action-bar no-print">
          <div className="flex items-center gap-2">
            <span className="h-3 w-3 rounded-full bg-emerald-500 animate-pulse inline-block" />
            <span className="font-bold text-sm text-slate-800">Hóa đơn Bán hàng #{order.id}</span>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            {/* Ô nhập/xem email nhận hóa đơn */}
            <div className="invoice-email-input-box flex items-center gap-1.5 bg-slate-100 hover:bg-slate-200/70 transition-colors px-2.5 py-1.5 rounded-lg border border-slate-300">
              <Mail className="h-3.5 w-3.5 text-slate-500 shrink-0" />
              <span className="text-xs text-slate-500 font-medium whitespace-nowrap">Email:</span>
              <input
                type="email"
                value={recipientEmail}
                onChange={(e) => {
                  setRecipientEmail(e.target.value)
                  setSentSuccess(false)
                }}
                placeholder="Nhập email nhận hóa đơn..."
                className="bg-transparent border-none outline-none text-xs text-slate-800 font-medium w-44 placeholder-slate-400"
              />
            </div>

            {/* Nút gửi email hóa đơn */}
            <button
              onClick={() => handleSendEmail(true)}
              disabled={isSending}
              className={`btn-email-action flex items-center gap-1.5 ${sentSuccess ? 'btn-email-sent' : ''}`}
              title="Gửi bản thể hiện hóa đơn VAT điện tử về email"
            >
              {isSending ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Đang gửi...
                </>
              ) : sentSuccess ? (
                <>
                  <CheckCircle2 className="h-4 w-4" /> Đã gửi về Email
                </>
              ) : (
                <>
                  <Mail className="h-4 w-4" /> Gửi hóa đơn về Email
                </>
              )}
            </button>

            {/* Nút In hóa đơn / Lưu PDF */}
            <button
              onClick={handlePrint}
              className="btn-print-action flex items-center gap-1.5"
              title="In hóa đơn hoặc lưu dạng PDF (Tự động gửi bản sao điện tử qua email)"
            >
              <Printer className="h-4 w-4" /> In hóa đơn / Lưu PDF
            </button>
            <button
              onClick={onClose}
              className="btn-close-action"
              aria-label="Đóng"
            >
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>

        {/* ── PRINT AREA: Khổ A4 chuẩn hóa đơn thực tế ── */}
        <div id="invoice-print-area" className="invoice-paper">
          {/* Header công ty */}
          <div className="invoice-header">
            <div className="invoice-company-info">
              <div className="invoice-brand">
                <span className="brand-logo-text">AI BUILD</span>
                <span className="brand-sub">SMART PC &amp; AI ADVISOR</span>
              </div>
              <h2 className="company-name">CÔNG TY TNHH CÔNG NGHỆ AI BUILD VIỆT NAM</h2>
              <p className="company-text"><strong>Trụ sở chính:</strong> 123 Lê Lợi, Phường Bến Thành, Quận 1, TP. Hồ Chí Minh</p>
              <p className="company-text"><strong>Hotline bán hàng:</strong> 1900 1234 — <strong>Kỹ thuật & Hỗ trợ:</strong> (028) 7777 1234</p>
              <p className="company-text"><strong>Website:</strong> aibuild.ap.vn — <strong>Email:</strong> support@aibuild.ap.vn</p>
              <p className="company-text"><strong>Mã số thuế (MST):</strong> 0316889999</p>
            </div>

            <div className="invoice-meta-box">
              <div className="meta-row">
                <span className="meta-label">Mẫu số:</span>
                <span className="meta-val font-mono">01GTKT0/001</span>
              </div>
              <div className="meta-row">
                <span className="meta-label">Ký hiệu:</span>
                <span className="meta-val font-mono font-bold">LA/26E</span>
              </div>
              <div className="meta-row">
                <span className="meta-label">Số HĐ:</span>
                <span className="meta-val font-mono font-black text-brand text-sm">{invoiceNumber}</span>
              </div>
              <div className="meta-row">
                <span className="meta-label">Mã đơn:</span>
                <span className="meta-val font-mono font-bold">#{order.id}</span>
              </div>
              <div className="meta-row text-xs text-slate-500 mt-1">
                <span>{formattedTime} - {orderDate.toLocaleDateString('vi-VN')}</span>
              </div>
              <div className="meta-qr-box mt-2 flex items-center gap-2 pt-2 border-t border-slate-200">
                <img
                  src={`https://api.qrserver.com/v1/create-qr-code/?size=80x80&data=https://aibuild.ap.vn/warranty?orderId=${order.id}`}
                  alt="QR Hóa đơn"
                  className="w-12 h-12 border border-slate-300 p-0.5 rounded bg-white shrink-0"
                />
                <div className="text-[10px] text-slate-500 leading-tight">
                  <span className="font-bold text-slate-700 block">QR Hóa đơn điện tử</span>
                  Quét tra cứu hóa đơn & bảo hành
                </div>
              </div>
            </div>
          </div>

          <div className="invoice-divider" />

          {/* Tiêu đề Hóa Đơn Bán Hàng */}
          <div className="invoice-title-block">
            <h1 className="invoice-main-title">HÓA ĐƠN BÁN HÀNG KIÊM PHIẾU XUẤT KHO</h1>
            <p className="invoice-subtitle">
              (Bản thể hiện điện tử phục vụ giao hàng, lưu kho và bảo hành chính hãng)
            </p>
            <p className="invoice-date-text">{formattedDate}</p>
          </div>

          {/* Thông tin khách hàng & giao hàng */}
          <div className="invoice-customer-box">
            <div className="customer-col">
              <div className="info-row">
                <span className="info-label">Khách hàng:</span>
                <span className="info-value font-bold text-slate-900">{customerName}</span>
              </div>
              <div className="info-row">
                <span className="info-label">Số điện thoại:</span>
                <span className="info-value font-mono font-bold text-slate-900">{order.phone || 'Chưa cung cấp'}</span>
              </div>
              <div className="info-row">
                <span className="info-label">Địa chỉ nhận hàng:</span>
                <span className="info-value text-slate-800">{order.shippingAddress || 'Nhận tại showroom AI Build'}</span>
              </div>
              <div className="info-row">
                <span className="info-label">Email nhận HĐ:</span>
                <span className="info-value font-mono text-blue-700 font-semibold">{recipientEmail || order.customerEmail || currentUser?.email || 'Chưa cung cấp'}</span>
              </div>
            </div>

            <div className="customer-col">
              <div className="info-row">
                <span className="info-label">Hình thức thanh toán:</span>
                <span className="info-value font-medium text-slate-900">{PAYMENT_LABELS[order.paymentMethod] || order.paymentMethod || 'COD'}</span>
              </div>
              <div className="info-row">
                <span className="info-label">Trạng thái thanh toán:</span>
                <span className={`info-value font-bold ${order.paymentStatus === 'paid' ? 'text-emerald-700' : 'text-amber-700'}`}>
                  {order.paymentStatus === 'paid'
                    ? `ĐÃ THANH TOÁN ĐỦ QUA SEPAY (${order.paymentCode || `DH${String(order.id).padStart(6, '0')}`})`
                    : 'Chờ thanh toán / Thanh toán khi nhận hàng'}
                </span>
              </div>
              <div className="info-row">
                <span className="info-label">Trạng thái đơn:</span>
                <span className="info-value font-semibold text-slate-800">{STATUS_LABELS[order.status] || order.status}</span>
              </div>
              <div className="info-row">
                <span className="info-label">Ghi chú giao hàng:</span>
                <span className="info-value text-slate-600 italic">{order.notes || order.note || 'Cho kiểm tra hàng trước khi thanh toán.'}</span>
              </div>
            </div>
          </div>

          {/* Bảng chi tiết sản phẩm chuẩn hóa đơn */}
          <div className="invoice-table-wrapper">
            <table className="invoice-table-grid">
              <thead>
                <tr>
                  <th style={{ width: '40px' }} className="text-center">STT</th>
                  <th>Tên Sản Phẩm / Linh Kiện & Thông Số</th>
                  <th style={{ width: '65px' }} className="text-center">ĐVT</th>
                  <th style={{ width: '60px' }} className="text-center">SL</th>
                  <th style={{ width: '130px' }} className="text-right">Đơn Giá</th>
                  <th style={{ width: '140px' }} className="text-right">Thành Tiền</th>
                </tr>
              </thead>
              <tbody>
                {items.length === 0 ? (
                  <tr>
                    <td colSpan="6" className="text-center py-4 text-slate-400">Không có dữ liệu mặt hàng</td>
                  </tr>
                ) : (
                  items.map((item, idx) => {
                    const lineSubtotal = item.subtotal || ((item.unitPrice || item.price || 0) * (item.qty || 1))
                    return (
                      <tr key={idx}>
                        <td className="text-center font-mono text-xs">{idx + 1}</td>
                        <td>
                          <div className="font-bold text-slate-900 leading-snug">{item.productName || item.name || `Sản phẩm #${item.productId}`}</div>
                          <div className="text-[11px] text-slate-500 font-mono">Bảo hành chính hãng: 12 - 24 Tháng</div>
                        </td>
                        <td className="text-center text-xs">Chiếc</td>
                        <td className="text-center font-bold font-mono">{item.qty}</td>
                        <td className="text-right font-mono">{formatPrice(item.unitPrice || item.price || 0)}</td>
                        <td className="text-right font-bold font-mono text-slate-900">{formatPrice(lineSubtotal)}</td>
                      </tr>
                    )
                  })
                )}
              </tbody>
            </table>
          </div>

          {/* Tổng tiền và số tiền bằng chữ */}
          <div className="invoice-summary-section">
            <div className="summary-left">
              <div className="warranty-notice-box">
                <div className="font-bold text-slate-800 text-xs flex items-center gap-1.5 mb-1">
                  <ShieldCheck className="h-4 w-4 text-emerald-600" />
                  CAM KẾT CHẤT LƯỢNG & BẢO HÀNH ĐIỆN TỬ:
                </div>
                <ul className="text-[11px] text-slate-600 space-y-1 list-disc list-inside">
                  <li>Sản phẩm phân phối chính hãng 100%, bảo hành theo SĐT: <strong>{order.phone}</strong>.</li>
                  <li>Chính sách đặc quyền: <strong>1 ĐỔI 1 TRONG 30 NGÀY ĐẦU</strong> nếu lỗi phần cứng do NSX.</li>
                  <li>Miễn phí tra keo tản nhiệt và vệ sinh định kỳ trọn đời máy tại toàn bộ Showroom.</li>
                  <li>Tra cứu tình trạng bảo hành trực tuyến tại website: <strong>aibuild.ap.vn/warranty</strong>.</li>
                </ul>
              </div>
            </div>

            <div className="summary-right">
              <div className="summary-row">
                <span className="sum-label">Cộng tiền hàng (Tạm tính):</span>
                <span className="sum-val font-mono">{formatPrice(effectiveSubtotal)}</span>
              </div>
              <div className="summary-row">
                <span className="sum-label">Thuế VAT (10%):</span>
                <span className="sum-val font-mono">Đã bao gồm trong giá niêm yết</span>
              </div>
              <div className="summary-row">
                <span className="sum-label">Phí vận chuyển:</span>
                <span className="sum-val font-mono text-emerald-600 font-bold">Miễn phí toàn quốc (0 đ)</span>
              </div>
              {discountAmount > 0 && (
                <div className="summary-row text-rose-600">
                  <span className="sum-label">Chiết khấu {order.couponCode ? `(Mã ${order.couponCode})` : ''}:</span>
                  <span className="sum-val font-mono font-bold">-{formatPrice(discountAmount)}</span>
                </div>
              )}
              {pointsUsed > 0 && (
                <div className="summary-row text-indigo-600">
                  <span className="sum-label">Điểm thưởng đã dùng ({pointsUsed} điểm × 100đ):</span>
                  <span className="sum-val font-mono font-bold">-{formatPrice(pointsDiscountVnd)}</span>
                </div>
              )}
              {pointsEarned > 0 && (
                <div className="summary-row text-emerald-700">
                  <span className="sum-label">Điểm thưởng tích lũy (+1đ/10.000đ):</span>
                  <span className="sum-val font-mono font-bold">+{pointsEarned} điểm</span>
                </div>
              )}
              <div className="summary-row total-row">
                <span className="sum-label font-bold text-slate-900">TỔNG CỘNG THANH TOÁN:</span>
                <span className="sum-val font-black font-mono text-base text-blue-700">{formatPrice(totalPrice)}</span>
              </div>
            </div>
          </div>

          {/* Dòng số tiền bằng chữ chuẩn hóa đơn */}
          <div className="invoice-words-box">
            <span className="font-bold text-slate-800">Số tiền viết bằng chữ: </span>
            <span className="italic font-bold text-slate-900">{numberToVietnameseWords(totalPrice)}</span>
          </div>

          {/* Phần chữ ký 3 bên và con dấu đỏ */}
          <div className="invoice-signatures">
            <div className="signature-col">
              <div className="sig-title">Người Mua Hàng</div>
              <div className="sig-sub">(Ký, ghi rõ họ tên)</div>
              <div className="sig-space" />
              <div className="sig-name">{customerName}</div>
            </div>

            <div className="signature-col">
              <div className="sig-title">Thủ Kho Xuất Hàng</div>
              <div className="sig-sub">(Ký, ghi rõ họ tên)</div>
              <div className="sig-space" />
              <div className="sig-name">Nguyễn Văn Khoa</div>
            </div>

            <div className="signature-col relative">
              <div className="sig-title">Đại Diện AI Build</div>
              <div className="sig-sub">(Ký, đóng dấu điện tử)</div>
              
              {/* Mô phỏng con dấu mộc đỏ điện tử của LAPTOPAI */}
              <div className="stamp-wrapper">
                <div className="company-stamp">
                  <div className="stamp-circle-outer">
                    <div className="stamp-circle-inner">
                      <div className="stamp-top-text">CÔNG TY TNHH CÔNG NGHỆ AI BUILD</div>
                      <div className="stamp-star">★</div>
                      <div className="stamp-center-text">ĐÃ XÁC NHẬN<br/>& XUẤT KHO</div>
                      <div className="stamp-bottom-text">MST: 0316889999</div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="sig-space" />
              <div className="sig-name">Trần Bảo Ngọc (Kế toán trưởng)</div>
            </div>
          </div>

          {/* Chân trang in hóa đơn */}
          <div className="invoice-footer-note">
            <p>Cảm ơn quý khách đã tin tưởng và đồng hành cùng Hệ thống Công nghệ AI Build!</p>
            <p className="text-[10px] text-slate-400 mt-0.5">Hóa đơn điện tử được khởi tạo và lưu trữ an toàn theo Nghị định 123/2020/NĐ-CP của Chính phủ.</p>
          </div>
        </div>
      </div>
    </div>
  )

  return createPortal(modalContent, document.body)
}
