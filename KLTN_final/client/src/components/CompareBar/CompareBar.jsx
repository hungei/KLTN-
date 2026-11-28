import React from 'react'
import { Link } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import { ArrowLeftRight, X, Trash2 } from 'lucide-react'
import { useCompare } from '../../context/CompareContext.jsx'
import { formatPrice } from '../../utils/formatPrice.js'

export default function CompareBar() {
  const { compareList, removeCompare, clearCompare } = useCompare()

  if (!compareList || compareList.length === 0) return null

  return (
    <AnimatePresence>
      <motion.aside
        initial={{ y: 80, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        exit={{ y: 80, opacity: 0 }}
        transition={{ type: 'spring', damping: 25, stiffness: 300 }}
        className="fixed bottom-4 inset-x-4 max-w-4xl mx-auto z-40 bg-white/95 dark:bg-slate-900/95 backdrop-blur-md rounded-2xl border border-slate-200 dark:border-slate-800 shadow-2xl p-3 sm:p-4 transition-colors"
        aria-label="Thanh so sánh sản phẩm"
      >
        <div className="flex flex-col sm:flex-row items-center justify-between gap-3">
          
          {/* Left: Product List */}
          <div className="flex items-center gap-2 sm:gap-3 overflow-x-auto w-full sm:w-auto pb-1 sm:pb-0 scrollbar-none">
            <div className="flex items-center gap-1.5 text-xs font-bold text-slate-700 dark:text-slate-300 pr-2 border-r border-slate-200 dark:border-slate-800 shrink-0">
              <ArrowLeftRight className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              <span>So sánh ({compareList.length}/4)</span>
            </div>

            {compareList.map((item) => {
              const imgUrl = item.imageUrls?.[0] || item.image_urls?.[0] || item.image || '/vite.svg'
              const itemId = item.id || item._id

              return (
                <div
                  key={itemId}
                  className="group relative flex items-center gap-2 p-1.5 pr-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200/80 dark:border-slate-700 shrink-0 max-w-[180px] sm:max-w-[210px]"
                >
                  <img
                    src={imgUrl}
                    alt={item.name}
                    className="h-9 w-9 object-contain rounded-lg bg-white dark:bg-slate-900 p-0.5 shrink-0"
                    loading="lazy"
                  />
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate">
                      {item.name}
                    </p>
                    <p className="text-[11px] font-mono font-bold text-indigo-600 dark:text-indigo-400">
                      {formatPrice(item.price)}
                    </p>
                  </div>

                  <button
                    onClick={() => removeCompare(itemId)}
                    className="h-5 w-5 rounded-full flex items-center justify-center bg-slate-200 hover:bg-rose-500 hover:text-white dark:bg-slate-700 dark:hover:bg-rose-500 text-slate-600 dark:text-slate-300 transition-colors ml-1 shrink-0"
                    title="Xóa khỏi so sánh"
                    aria-label={`Xóa ${item.name} khỏi so sánh`}
                  >
                    <X className="h-3 w-3" />
                  </button>
                </div>
              )
            })}
          </div>

          {/* Right: Actions */}
          <div className="flex items-center gap-2 w-full sm:w-auto shrink-0 justify-end">
            <button
              onClick={clearCompare}
              className="btn btn-outline btn-sm text-xs py-2 px-3 text-slate-600 dark:text-slate-400 hover:text-rose-600 dark:hover:text-rose-400"
              title="Xóa tất cả sản phẩm so sánh"
            >
              <Trash2 className="h-3.5 w-3.5" />
              <span className="hidden xs:inline">Xóa hết</span>
            </button>

            <Link
              to="/compare"
              className="btn btn-primary btn-sm text-xs py-2 px-4 shadow-brand-glow"
            >
              <ArrowLeftRight className="h-3.5 w-3.5" />
              <span>So sánh ngay</span>
            </Link>
          </div>

        </div>
      </motion.aside>
    </AnimatePresence>
  )
}
