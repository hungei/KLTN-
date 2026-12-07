import { useEffect } from 'react'
import { createPortal } from 'react-dom'

/**
 * Shared Portal Modal for all Admin pages.
 * Renders directly into document.body with z-[9999] so it is never clipped
 * by the sticky Navbar or parent stacking contexts on 16:10 / 16:9 / mobile screens.
 */
export default function AdminModal({
  open = true,
  onClose,
  backdropClassName = 'bg-slate-950/70 backdrop-blur-sm',
  children,
}) {
  useEffect(() => {
    if (!open) return undefined
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && typeof onClose === 'function') {
        onClose()
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => {
      document.body.style.overflow = prevOverflow
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [open, onClose])

  if (!open || typeof document === 'undefined') return null

  return createPortal(
    <div
      className={`fixed inset-0 z-[9999] flex items-center justify-center p-3 sm:p-4 ${backdropClassName}`}
      onClick={(e) => {
        if (e.target === e.currentTarget && typeof onClose === 'function') {
          onClose()
        }
      }}
    >
      {children}
    </div>,
    document.body
  )
}
