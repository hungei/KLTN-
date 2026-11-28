import { useLocation, Link } from 'react-router-dom'
import { motion } from 'framer-motion'
import { CheckCircle2, ShoppingBag, ArrowRight, MapPin, Phone, Package, QrCode, Printer } from 'lucide-react'
import { useState } from 'react'
import { formatPrice } from '../utils/formatPrice.js'
import { EASE_PREMIUM } from '../utils/motion.js'
import VietQRModal from '../components/VietQRModal/VietQRModal.jsx'
import InvoiceModal from '../components/InvoiceModal/InvoiceModal.jsx'
import { useAuth } from '../context/AuthContext.jsx'

const PAYMENT_LABELS = {
  cod: 'Thanh toán khi nhận hàng (COD)',
  bank: 'Chuyển khoản ngân hàng (VietQR)',
  momo: 'Ví điện tử MoMo',
  vnpay: 'Cổng thanh toán VNPay',
}

export default function OrderSuccess() {
  const { state } = useLocation()
  const { user } = useAuth()
  const order = state?.order
  const [qrOpen, setQrOpen] = useState(false)
  const [invoiceOpen, setInvoiceOpen] = useState(false)
  
  const isQR = order && ['bank', 'momo', 'vnpay'].includes(order.paymentMethod)

  return (
    <div className="page-container py-12 max-w-2xl mx-auto">
      <motion.div initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.5, ease: EASE_PREMIUM }} className="text-center mb-8">
        <div className="flex h-20 w-20 mx-auto items-center justify-center rounded-3xl bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-100 dark:border-emerald-800/60 mb-4">
          <CheckCircle2 className="h-10 w-10 text-emerald-500" />
        </div>
        <h1 className="text-3xl font-black text-slate-900 dark:text-white">Đặt hàng thành công!</h1>
        <p className="mt-2 text-slate-600 dark:text-slate-400">Cảm ơn bạn đã tin tưởng LAPTOPAI. Chúng tôi sẽ xử lý đơn hàng trong thời gian sớm nhất.</p>
        {order && <p className="mt-3 font-mono text-sm text-indigo-600 dark:text-indigo-400 font-bold">Mã đơn hàng: #{order.id}</p>}
      </motion.div>

      {order && (
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2, duration: 0.5, ease: EASE_PREMIUM }} className="space-y-4">
          {/* Shipping info */}
          <div className="card p-5">
            <h2 className="font-bold text-slate-900 dark:text-white mb-3">Thông tin giao hàng</h2>
            <div className="space-y-2 text-sm">
              <div className="flex items-center gap-2 text-slate-600 dark:text-slate-400">
                <Phone className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                <span>{order.phone}</span>
              </div>
              <div className="flex items-center gap-2 text-slate-600 dark:text-slate-400">
                <MapPin className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                <span>{order.shippingAddress}</span>
              </div>
              <div className="flex items-center gap-2 text-slate-600 dark:text-slate-400">
                <ShoppingBag className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
                <span>{PAYMENT_LABELS[order.paymentMethod] || order.paymentMethod}</span>
              </div>
            </div>
          </div>

          {/* Items */}
          <div className="card p-5">
            <h2 className="font-bold text-slate-900 dark:text-white mb-3">Sản phẩm đã đặt</h2>
            <div className="space-y-2">
              {(order.items || []).map((item, i) => (
                <div key={i} className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-2">
                    <Package className="h-4 w-4 text-slate-400" />
                    <span className="text-slate-800 dark:text-slate-200">{item.productName}</span>
                    <span className="text-slate-400">×{item.qty}</span>
                  </div>
                  <span className="font-mono font-semibold text-indigo-600 dark:text-indigo-400">{formatPrice(item.subtotal || item.unitPrice * item.qty)}</span>
                </div>
              ))}
            </div>
            <div className="mt-4 flex justify-between border-t border-slate-100 dark:border-slate-800 pt-3 font-bold">
              <span className="text-slate-900 dark:text-white">Tổng cộng thanh toán</span>
              <span className="text-indigo-600 dark:text-indigo-400 text-lg font-mono">{formatPrice(order.totalPrice)}</span>
            </div>
          </div>

          {/* Actions */}
          <div className="flex flex-col gap-3">
            {isQR && (
              <button onClick={() => setQrOpen(true)} className="btn btn-primary w-full justify-center text-lg shadow-brand-md h-12">
                <QrCode className="h-5 w-5" /> Thanh toán ngay (Quét QR Ngân hàng)
              </button>
            )}

            <button
              onClick={() => setInvoiceOpen(true)}
              className="btn btn-outline w-full justify-center text-sm font-bold border-brand-300 dark:border-brand-700 text-brand dark:text-brand-300 hover:bg-brand-50 dark:hover:bg-brand-950/50 h-11"
            >
              <Printer className="h-4 w-4 text-brand" /> Xem & In hóa đơn VAT điện tử
            </button>

            <div className="flex gap-3">
              <Link to="/orders" className="btn btn-outline flex-1 justify-center">
                <ShoppingBag className="h-4 w-4" /> Xem đơn hàng của tôi
              </Link>
              <Link to="/products" className="btn btn-primary flex-1 justify-center">
                Tiếp tục mua sắm <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </motion.div>
      )}

      {!order && (
        <div className="text-center">
          <Link to="/orders" className="btn btn-primary">
            Xem đơn hàng của tôi <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      )}

      {isQR && <VietQRModal isOpen={qrOpen} onClose={() => setQrOpen(false)} order={order} />}
      {order && (
        <InvoiceModal
          isOpen={invoiceOpen}
          onClose={() => setInvoiceOpen(false)}
          order={order}
          currentUser={user}
        />
      )}
    </div>
  )
}
