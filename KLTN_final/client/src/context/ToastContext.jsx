import { createContext, useCallback, useContext, useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { CheckCircle2, AlertCircle, AlertTriangle, Info, X } from 'lucide-react'

const ToastContext = createContext(null)

const ICONS = {
  success: CheckCircle2,
  error: AlertCircle,
  warning: AlertTriangle,
  info: Info,
}

const STYLES = {
  success: 'border-emerald-200 dark:border-emerald-500/30 bg-emerald-50 dark:bg-slate-900/95 text-emerald-800 dark:text-emerald-200',
  error:   'border-red-200 dark:border-red-500/30 bg-red-50 dark:bg-slate-900/95 text-red-800 dark:text-red-200',
  warning: 'border-amber-200 dark:border-amber-500/30 bg-amber-50 dark:bg-slate-900/95 text-amber-800 dark:text-amber-200',
  info:    'border-blue-200 dark:border-blue-500/30 bg-blue-50 dark:bg-slate-900/95 text-blue-800 dark:text-blue-200',
}

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const addToast = useCallback((message, type = 'success', duration = 3500) => {
    let cleanMessage = ''
    if (typeof message === 'string') {
      cleanMessage = message
    } else if (Array.isArray(message)) {
      cleanMessage = message
        .map(m => (typeof m === 'object' && m !== null ? (m.msg || m.message || JSON.stringify(m)) : String(m)))
        .join(', ')
    } else if (typeof message === 'object' && message !== null) {
      cleanMessage = message.msg || message.message || JSON.stringify(message)
    } else {
      cleanMessage = String(message ?? '')
    }

    const id = Date.now() + Math.random()
    setToasts(prev => [...prev, { id, message: cleanMessage, type }])
    setTimeout(() => setToasts(prev => prev.filter(t => t.id !== id)), duration)
  }, [])

  const showToast = useCallback((arg1, arg2, duration = 3500) => {
    let message = arg1
    let type = arg2 || 'success'
    if (['success', 'error', 'info', 'warning'].includes(arg1) && typeof arg2 === 'string') {
      type = arg1
      message = arg2
    }
    addToast(message, type, duration)
  }, [addToast])

  const removeToast = useCallback((id) => {
    setToasts(prev => prev.filter(t => t.id !== id))
  }, [])

  return (
    <ToastContext.Provider value={{ addToast, showToast }}>
      {children}
      {/* Toast container */}
      <div className="fixed top-20 right-4 z-[100] flex flex-col gap-2 max-w-sm w-full pointer-events-none">
        <AnimatePresence>
          {toasts.map(toast => {
            const Icon = ICONS[toast.type] || Info
            return (
              <motion.div
                key={toast.id}
                initial={{ opacity: 0, x: 60, scale: 0.9 }}
                animate={{ opacity: 1, x: 0, scale: 1 }}
                exit={{ opacity: 0, x: 60, scale: 0.9 }}
                transition={{ duration: 0.25, ease: [0.4,0,0.2,1] }}
                className={`pointer-events-auto flex items-center gap-3 rounded-2xl border px-4 py-3 shadow-lg text-sm font-medium ${STYLES[toast.type] || STYLES.info}`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span className="flex-1">{toast.message}</span>
                <button
                  onClick={() => removeToast(toast.id)}
                  className="ml-2 opacity-60 hover:opacity-100 transition-opacity"
                >
                  <X className="h-3.5 w-3.5" />
                </button>
              </motion.div>
            )
          })}
        </AnimatePresence>
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  return useContext(ToastContext)
}
