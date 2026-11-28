import { createContext, useContext, useEffect, useState } from 'react'

const WishlistContext = createContext(null)
const KEY = 'laptopai_wishlist'

export function WishlistProvider({ children }) {
  const [ids, setIds] = useState(() => {
    try { return new Set(JSON.parse(localStorage.getItem(KEY) || '[]')) }
    catch { return new Set() }
  })

  useEffect(() => {
    localStorage.setItem(KEY, JSON.stringify([...ids]))
  }, [ids])

  const toggle = (id) => setIds(prev => {
    const next = new Set(prev)
    next.has(id) ? next.delete(id) : next.add(id)
    return next
  })

  const has = (id) => ids.has(id)
  const count = ids.size
  const wishlistIds = [...ids]

  const clear = () => setIds(new Set())

  return (
    <WishlistContext.Provider value={{ toggle, has, count, wishlistIds, clear }}>
      {children}
    </WishlistContext.Provider>
  )
}

export function useWishlist() {
  return useContext(WishlistContext)
}
