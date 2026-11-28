import React, { useEffect } from 'react';
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { X, ShoppingCart, Eye, Package, CheckCircle2 } from 'lucide-react';
import { formatPrice } from '../../utils/formatPrice.js';
import { useCart } from '../../context/CartContext.jsx';
import { useNavigate } from 'react-router-dom';
import { useToast } from '../../context/ToastContext.jsx';

import laptopImg from '../../assets/images/laptop_hero.png';
import pcImg from '../../assets/images/pc_hero.png';
import accessoriesImg from '../../assets/images/accessories_hero.png';

const CATEGORY_META = {
  laptop:   { label: 'Laptop',    img: laptopImg,      color: 'from-blue-50 to-indigo-50 dark:from-slate-800/80 dark:to-indigo-950/40'   },
  pc:       { label: 'PC',        img: pcImg,          color: 'from-violet-50 to-purple-50 dark:from-slate-800/80 dark:to-purple-950/40' },
  linhkien: { label: 'Linh kiện', img: accessoriesImg, color: 'from-emerald-50 to-teal-50 dark:from-slate-800/80 dark:to-teal-950/40'  },
};

export default function QuickViewModal({ product, onClose }) {
  const { add, getLiveStock } = useCart();
  const nav = useNavigate();
  const { addToast } = useToast();

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', handleKeyDown);
    document.body.style.overflow = 'hidden';

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = 'unset';
    };
  }, [onClose]);

  if (!product) return null;

  const meta = CATEGORY_META[product.category] || { label: 'Sản phẩm', img: laptopImg, color: 'from-slate-50 to-slate-100 dark:from-slate-800 dark:to-slate-850' };
  const imageUrl = product.imageUrls?.[0] || meta.img;
  const currentStock = getLiveStock ? getLiveStock(product) : Math.max(0, Number(product.stock ?? 0));
  const inStock = currentStock > 0;

  const modalContent = (
    <AnimatePresence>
      <div 
        className="fixed inset-0 z-[99999] flex items-center justify-center p-4 sm:p-6 md:p-8"
        role="dialog"
        aria-modal="true"
      >
        {/* Backdrop */}
        <motion.div 
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 bg-black/60 backdrop-blur-sm"
          onClick={onClose}
        />

        {/* Modal Dialog */}
        <motion.div 
          initial={{ opacity: 0, scale: 0.94, y: 15 }} 
          animate={{ opacity: 1, scale: 1, y: 0 }} 
          exit={{ opacity: 0, scale: 0.94, y: 15 }}
          transition={{ type: "spring", duration: 0.3, bounce: 0.1 }}
          className="relative w-full max-w-4xl max-h-[90vh] bg-white dark:bg-slate-900 rounded-3xl shadow-2xl overflow-y-auto z-10 flex flex-col md:flex-row border border-slate-200 dark:border-slate-800"
          onClick={(e) => e.stopPropagation()}
        >
          {/* Close button */}
          <button 
            onClick={onClose} 
            className="absolute top-4 right-4 z-20 flex h-9 w-9 items-center justify-center rounded-full bg-white/90 dark:bg-slate-800/90 hover:bg-slate-100 dark:hover:bg-slate-700 text-slate-500 dark:text-slate-300 shadow-sm transition-all"
            aria-label="Đóng"
          >
            <X className="h-5 w-5"/>
          </button>
          
          {/* Left: Image Container */}
          <div className={`w-full md:w-1/2 p-6 sm:p-8 bg-gradient-to-br ${meta.color} flex items-center justify-center relative min-h-[260px] md:min-h-[380px]`}>
            <img 
              src={imageUrl} 
              alt={product.name} 
              className="max-h-72 w-auto object-contain drop-shadow-xl transition-transform hover:scale-105 duration-300" 
            />
            {product.discount > 0 && (
              <div className="absolute top-4 left-4 badge badge-danger text-xs font-bold shadow-sm">
                -{product.discount}%
              </div>
            )}
          </div>
          
          {/* Right: Info */}
          <div className="w-full md:w-1/2 p-6 sm:p-8 flex flex-col justify-between bg-white dark:bg-slate-900 text-slate-800 dark:text-slate-100">
            <div>
              <div className="flex items-center gap-2 mb-3">
                <span className="badge badge-neutral text-xs uppercase tracking-wider font-semibold">
                  {meta.label}
                </span>
                {product.brand && (
                  <span className="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">
                    {product.brand}
                  </span>
                )}
                <span className={`inline-flex items-center gap-1 text-xs font-semibold px-2.5 py-0.5 rounded-full ${inStock ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300' : 'bg-rose-50 dark:bg-rose-950/60 text-rose-700 dark:text-rose-300'}`}>
                  {inStock ? (
                    <><CheckCircle2 className="h-3.5 w-3.5 text-emerald-500" /> Còn {currentStock} sản phẩm</>
                  ) : (
                    <><Package className="h-3.5 w-3.5" /> Hết hàng</>
                  )}
                </span>
              </div>

              <h2 className="text-xl sm:text-2xl font-bold text-slate-900 dark:text-white leading-snug mb-3">
                {product.name}
              </h2>

              <div className="flex items-baseline gap-3 mb-4">
                <span className="text-2xl sm:text-3xl font-extrabold text-indigo-600 dark:text-indigo-400">
                  {formatPrice(product.price)}
                </span>
                {product.original_price && product.original_price > product.price && (
                  <span className="text-sm text-slate-400 dark:text-slate-500 line-through">
                    {formatPrice(product.original_price)}
                  </span>
                )}
              </div>
              
              <p className="text-sm text-slate-600 dark:text-slate-300 leading-relaxed mb-6 line-clamp-4">
                {product.description || 'Sản phẩm chính hãng với hiệu năng ổn định, đáp ứng tốt nhu cầu học tập, làm việc và giải trí.'}
              </p>

              {/* Quick specs highlights if technicalAttributes exist */}
              {product.technicalAttributes && Object.keys(product.technicalAttributes).length > 0 && (
                <div className="mb-6 grid grid-cols-2 gap-2 text-xs">
                  {Object.entries(product.technicalAttributes)
                    .filter(([key, val]) => {
                      const k = key.toLowerCase()
                      if (['referenceurl', 'vendor', 'sourceprice', 'source_url', 'source', 'url', 'rating', 'reviewcount'].includes(k)) return false
                      if (typeof val === 'string' && (val.toLowerCase().includes('phongvu') || val.startsWith('http://') || val.startsWith('https://'))) return false
                      return true
                    })
                    .slice(0, 4)
                    .map(([key, val]) => (
                      val && typeof val !== 'object' ? (
                        <div key={key} className="bg-slate-50 dark:bg-slate-800/60 p-2.5 rounded-xl border border-slate-200/80 dark:border-slate-800 flex flex-col">
                          <span className="text-slate-400 dark:text-slate-500 capitalize font-medium">{key.replace(/_/g, ' ')}</span>
                          <span className="text-slate-800 dark:text-slate-200 font-bold truncate">{String(val)}</span>
                        </div>
                      ) : null
                  ))}
                </div>
              )}
            </div>
            
            {/* Actions */}
            <div className="flex flex-col sm:flex-row gap-3 pt-4 border-t border-slate-100 dark:border-slate-800">
              <button 
                onClick={() => { 
                  if (!inStock) return;
                  add(product, 1); 
                  addToast(`Đã thêm "${product.name.slice(0, 25)}..." vào giỏ hàng (Kho còn: ${Math.max(0, currentStock - 1)})`, 'success'); 
                  onClose(); 
                }} 
                disabled={!inStock}
                className="btn btn-primary flex-1 py-3 justify-center shadow-md disabled:opacity-50"
              >
                <ShoppingCart className="h-4 w-4"/> {inStock ? 'Thêm giỏ hàng' : 'Hết hàng'}
              </button>
              <button 
                onClick={() => { nav('/products/' + product.id); onClose(); }} 
                className="btn btn-outline flex-1 py-3 justify-center"
              >
                <Eye className="h-4 w-4"/> Xem chi tiết
              </button>
            </div>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );

  return createPortal(modalContent, document.body);
}
