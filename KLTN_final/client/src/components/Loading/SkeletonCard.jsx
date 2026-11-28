/**
 * SkeletonCard — Premium shimmer skeleton loader for product cards.
 * Uses the .shimmer CSS animation from main.css.
 */
export function SkeletonCard() {
  return (
    <div className="product-card p-0 overflow-hidden">
      {/* Image placeholder */}
      <div className="shimmer h-[200px] w-full" />

      <div className="p-4 space-y-3">
        {/* Badge row */}
        <div className="flex items-center justify-between gap-3">
          <div className="shimmer h-4 w-3/5 rounded-lg" />
          <div className="shimmer h-5 w-14 rounded-full" />
        </div>

        {/* Price */}
        <div className="shimmer h-5 w-2/5 rounded-lg" />

        {/* Description lines */}
        <div className="space-y-2">
          <div className="shimmer h-3 w-full rounded" />
          <div className="shimmer h-3 w-4/5 rounded" />
        </div>

        {/* Stock */}
        <div className="shimmer h-3 w-1/3 rounded" />

        {/* Buttons */}
        <div className="flex gap-2 pt-2">
          <div className="shimmer h-10 flex-1 rounded-xl" />
          <div className="shimmer h-10 flex-1 rounded-xl" />
        </div>
      </div>
    </div>
  )
}

/**
 * SkeletonGrid — renders N skeleton cards in a responsive grid
 */
export function SkeletonGrid({ count = 4, cols = 'md:grid-cols-2 xl:grid-cols-4' }) {
  return (
    <div className={`grid gap-6 ${cols}`}>
      {Array.from({ length: count }).map((_, i) => (
        <SkeletonCard key={i} />
      ))}
    </div>
  )
}

/**
 * SkeletonText — inline text placeholder
 */
export function SkeletonText({ className = 'h-4 w-32' }) {
  return <div className={`shimmer rounded ${className}`} />
}

/**
 * SkeletonDetailPage — full product detail skeleton
 */
export function SkeletonDetailPage() {
  return (
    <div className="grid gap-10 lg:grid-cols-2">
      <div className="shimmer rounded-2xl h-96" />
      <div className="space-y-5">
        <div className="shimmer h-6 w-1/3 rounded-full" />
        <div className="shimmer h-9 w-4/5 rounded-xl" />
        <div className="shimmer h-8 w-2/5 rounded-xl" />
        <div className="space-y-2">
          {[...Array(4)].map((_, i) => (
            <div key={i} className="shimmer h-3 rounded" style={{ width: `${90 - i * 8}%` }} />
          ))}
        </div>
        <div className="flex gap-3 pt-4">
          <div className="shimmer h-12 flex-1 rounded-2xl" />
          <div className="shimmer h-12 flex-1 rounded-2xl" />
        </div>
      </div>
    </div>
  )
}
