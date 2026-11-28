/**
 * Loading.jsx — Fallback loading spinner (legacy compat).
 * New code should use SkeletonCard instead.
 */
export default function Loading() {
  return (
    <div className="flex min-h-[300px] items-center justify-center py-20">
      <div className="flex flex-col items-center gap-4">
        <div className="h-10 w-10 rounded-full border-4 border-surface-200 border-t-brand animate-spin" />
        <p className="text-sm text-ink-muted">Đang tải...</p>
      </div>
    </div>
  )
}
