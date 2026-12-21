import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import api from '../services/api.js'

const CartContext = createContext(null)

const CART_STORAGE_KEY = 'laptopai_cart'

function loadCart() {
  try {
    const raw = localStorage.getItem(CART_STORAGE_KEY)
    if (raw) {
      const parsed = JSON.parse(raw)
      if (Array.isArray(parsed)) return parsed
    }
  } catch {
    // ignore
  }
  return []
}

function saveCart(items) {
  try {
    if (!Array.isArray(items) || items.length === 0) {
      localStorage.removeItem(CART_STORAGE_KEY)
    } else {
      localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(items))
    }
  } catch {
    // ignore
  }
}

export function CartProvider({ children }) {
  const [items, setItems] = useState(() => loadCart())
  const [liveStockMap, setLiveStockMap] = useState({})
  const itemsRef = useRef(items)
  itemsRef.current = items

  useEffect(() => {
    saveCart(items)
  }, [items])

  const stockInFlightRef = useRef(false)
  const lastStockFetchRef = useRef(0)

  const refreshLiveStock = useCallback(async (force = false) => {
    if (typeof document !== 'undefined' && document.hidden && !force) return
    const now = Date.now()
    if (!force && now - lastStockFetchRef.current < 15000) return
    if (stockInFlightRef.current) return
    stockInFlightRef.current = true
    try {
      const { data } = await api.get('/products/stock-map')
      lastStockFetchRef.current = Date.now()
      if (data && typeof data === 'object') {
        setLiveStockMap(data)
      }
    } catch {
      // ignore network error
    } finally {
      stockInFlightRef.current = false
    }
  }, [])

  // Đồng bộ tồn kho định kỳ mỗi 30 giây (chống gọi trùng lặp & bỏ qua khi tab ẩn) + cập nhật ngay khi có sự kiện đổi kho
  useEffect(() => {
    refreshLiveStock(true)
    const timer = window.setInterval(() => refreshLiveStock(false), 30000)
    const onFocus = () => refreshLiveStock(false)
    const onStockEvent = () => refreshLiveStock(true)
    window.addEventListener('focus', onFocus)
    window.addEventListener('productStockUpdated', onStockEvent)
    return () => {
      window.clearInterval(timer)
      window.removeEventListener('focus', onFocus)
      window.removeEventListener('productStockUpdated', onStockEvent)
    }
  }, [refreshLiveStock])

  // Tồn kho khả dụng = tồn kho thật trên server TRỪ đi số lượng đang nằm trong giỏ của khách
  // (không tự trừ vào liveStockMap để tuyệt đối không bị nhảy số khi server đồng bộ lại stock-map).
  const getLiveStock = useCallback((productOrId, fallbackStock = 0) => {
    if (productOrId == null) return 0
    const pid = typeof productOrId === 'object' ? productOrId.id : productOrId
    const key = String(pid)
    let serverStock
    if (liveStockMap[key] !== undefined) {
      serverStock = Math.max(0, Number(liveStockMap[key]))
    } else if (typeof productOrId === 'object' && productOrId.stock !== undefined) {
      serverStock = Math.max(0, Number(productOrId.stock))
    } else {
      serverStock = Math.max(0, Number(fallbackStock || 0))
    }
    const inCartQty = items
      .filter(x => String(x?.product?.id) === key)
      .reduce((sum, x) => sum + Math.max(0, Number(x.qty || 0)), 0)
    return Math.max(0, serverStock - inCartQty)
  }, [liveStockMap, items])

  const reserveBackendStock = useCallback(async (productId, delta) => {
    try {
      const { data } = await api.post('/products/cart-reserve', { productId, delta })
      if (data && data.stock !== undefined) {
        setLiveStockMap(prev => ({ ...prev, [String(productId)]: Math.max(0, Number(data.stock)) }))
      }
      return data
    } catch (err) {
      await refreshLiveStock(true)
      throw err
    }
  }, [refreshLiveStock])

  const add = useCallback((product, qty = 1) => {
    if (!product || product.id == null) return false
    const reqQty = Math.max(1, Number(qty || 1))
    const currentAvailable = getLiveStock(product)
    if (currentAvailable <= 0) {
      return false
    }
    const actualAdd = Math.min(reqQty, currentAvailable)
    const pid = product.id

    setItems(prev => {
      const idx = prev.findIndex(x => String(x.product.id) === String(pid))
      if (idx >= 0) {
        const copy = [...prev]
        const cur = copy[idx]
        copy[idx] = {
          ...cur,
          qty: Number(cur.qty || 0) + actualAdd,
          reservedQty: 0,
        }
        return copy
      }
      return [
        ...prev,
        {
          product: { ...product },
          qty: actualAdd,
          reservedQty: 0,
        },
      ]
    })

    reserveBackendStock(pid, -actualAdd).catch(() => {})
    return true
  }, [getLiveStock, reserveBackendStock])

  const updateQty = useCallback((productId, newQty) => {
    const targetQty = Math.max(1, Number(newQty || 1))
    const existing = itemsRef.current.find(x => String(x.product.id) === String(productId))
    if (!existing) return false

    const oldQty = Number(existing.qty || 1)
    const diff = targetQty - oldQty
    if (diff === 0) return true

    const currentAvailable = getLiveStock(existing.product)
    if (diff > 0 && currentAvailable < diff) {
      return false
    }

    setItems(prev =>
      prev.map(x =>
        String(x.product.id) === String(productId)
          ? {
              ...x,
              qty: targetQty,
              reservedQty: 0,
            }
          : x
      )
    )

    reserveBackendStock(productId, -diff).catch(() => {})
    return true
  }, [getLiveStock, reserveBackendStock])

  const remove = useCallback((productId) => {
    setItems(prev => prev.filter(x => String(x.product.id) !== String(productId)))
  }, [])

  const clear = useCallback((options = {}) => {
    const { skipRestore = false } = options
    itemsRef.current = []
    saveCart([])
    setItems([])
    if (skipRestore) {
      refreshLiveStock(true)
    }
  }, [refreshLiveStock])

  const removeCheckedOut = useCallback((productIds = []) => {
    const idSet = new Set((productIds || []).map(id => String(id)))
    if (idSet.size === 0) return
    const nextItems = itemsRef.current.filter(x => !idSet.has(String(x?.product?.id)))
    itemsRef.current = nextItems
    saveCart(nextItems)
    setItems(nextItems)
    refreshLiveStock()
  }, [refreshLiveStock])

  const count = useMemo(() => items.reduce((s, x) => s + Number(x.qty || 0), 0), [items])
  const total = useMemo(() => items.reduce((s, x) => s + Number(x.qty || 0) * Number(x.product?.price || 0), 0), [items])

  return (
    <CartContext.Provider
      value={{
        items,
        add,
        updateQty,
        remove,
        removeCheckedOut,
        clear,
        count,
        total,
        liveStockMap,
        getLiveStock,
        refreshLiveStock,
      }}
    >
      {children}
    </CartContext.Provider>
  )
}

export function useCart() {
  return useContext(CartContext)
}
