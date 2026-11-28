import { useState, useMemo } from 'react'
import { Link } from 'react-router-dom'
import {
  Sparkles, Zap, Pause, Play,
  ArrowRight, Star
} from 'lucide-react'
import { formatPrice } from '../../utils/formatPrice.js'

/**
 * Curated Top Verified Products for Track A (Laptops)
 * All IDs exist in runtime_store.json and route directly to /products/:id
 */
const TRACK_A_PRODUCTS = [
  {
    id: 150,
    name: 'Asus ROG Zephyrus G16 (Core i9 14900HX, RTX 4080 12GB)',
    category: 'laptop',
    badge: 'ROG ZEPHYRUS',
    price: 64990000,
    image: 'https://lh3.googleusercontent.com/1aCxMXRyqCgL5bumGASX_9j-QOgHZCA3rXD2W5Wn3FlYLz0TjCAFGFgoIErqfejhRTVARhm6TqwGkkILVq5pVQc4jaGc4lRz'
  },
  {
    id: 170,
    name: 'Asus Zenbook Duo OLED Dual Screen (Core Ultra 9, 32GB RAM)',
    category: 'laptop',
    badge: 'ZENBOOK DUO OLED',
    price: 49990000,
    image: 'https://lh3.googleusercontent.com/er7FU3ruRjLjAn5X2EF08fBL5zCK3llwDBKvSELlMjHP73G9CNJY5q435AKFQ4pOluPpj4JjKWhqL4oStgCY3ZBkqtdp6JQC'
  },
  {
    id: 11,
    name: 'LG Gram Pro 16Z90U OLED 3K 120Hz Siêu Mỏng Nhẹ 1.1kg',
    category: 'laptop',
    badge: 'LG GRAM PRO OLED',
    price: 36990000,
    image: 'https://lh3.googleusercontent.com/sLqBbIS-RvFxzOK9DSyMoujBFarSZ5WW3YldYfhj9DPpjJqdQxPFXb69F2hVWYbOvGlhYuzUwcpvgegUz_lmUuxfzitgQfPR=s0'
  },
  {
    id: 29,
    name: 'Acer Nitro V 15 Gaming (Core i5 13420H, RTX 4050 6GB)',
    category: 'laptop',
    badge: 'ACER NITRO V',
    price: 25490000,
    image: 'https://lh3.googleusercontent.com/mHVg3XeWs6q2QVY1ZSuEcoThccxqZZwu9rPsLq4pzVVJtrTYJXQD_ioYFioeqfXSR2LcYDMwP3Ryrhd8lJPeQHD_3575IMOx'
  },
  {
    id: 69,
    name: 'HP OmniBook 5 AI (Snapdragon X Plus, NPU 45 TOPS)',
    category: 'laptop',
    badge: 'HP OMNIBOOK AI',
    price: 31990000,
    image: 'https://lh3.googleusercontent.com/iknrp6AMZibCw6Xmo36O6fUOAYndVJv5HFDr0b81OO9EQIFvmsG49GTF79PZ_lf936DOewS0PWc9MfnE7rnqm0pQu_EPoXRI1Q=s0'
  },
  {
    id: 89,
    name: 'Lenovo ThinkPad E14 Gen 6 Doanh Nhân Bền Bỉ Chuẩn Quân Đội',
    category: 'laptop',
    badge: 'THINKPAD PRO',
    price: 24590000,
    image: 'https://lh3.googleusercontent.com/j59CqtpuhO237FCVTvFF0IvqUWn0IRzkPWIPRfVpPjk2t1wL28z9DazSDodRsyQUNI0l0Nae230O9_AHKaXfnE-7PCQRdXV2dg'
  },
  {
    id: 109,
    name: 'MSI Sword 16 HX Gaming (Core i7 14700HX, RTX 4070 8GB)',
    category: 'laptop',
    badge: 'MSI SWORD 16',
    price: 35990000,
    image: 'https://lh3.googleusercontent.com/bMhCyUc41lyItzrE01xLzMLpnvPX3UbutTd-vQg7GUgB-epwGDh94pz1yO7TlO_pn-fAsn_JHNhZ2MXZdrM0YcnNKvA2lfmM=s0'
  },
  {
    id: 190,
    name: 'Dell Pro 13 Plus Core Ultra 7 Màn Hình InfinityEdge 2.8K',
    category: 'laptop',
    badge: 'DELL PRO PLUS',
    price: 28990000,
    image: 'https://lh3.googleusercontent.com/2uvpoz_IpsUs4EsDwglDgF4glt-gDY9tm6wDLvp5Q3r1dahwJQqdbjoWqfcT950T-K-d25Xm-oS97NoJnksKuaPTXsg7sFw=s0'
  },
  {
    id: 250,
    name: 'Lenovo LOQ 15 Gaming (Ryzen 7 7435HS, RTX 4060 8GB)',
    category: 'laptop',
    badge: 'LENOVO LOQ GAMING',
    price: 22890000,
    image: 'https://lh3.googleusercontent.com/lZoZAHYrNBdQY7Ea0fd7ndaGGIC_9eyStvfadTkdXxlqB6fDqxXRz87JJPYuZkKBASZulprwZIUiRSf2C5NSJjAKA05VHBs'
  },
  {
    id: 270,
    name: 'MSI Katana 15 Gaming (Core i7 13620H, RTX 4060 8GB 144Hz)',
    category: 'laptop',
    badge: 'MSI KATANA 15',
    price: 27990000,
    image: 'https://lh3.googleusercontent.com/6Ii-LB_g6k3XlqPN8nQEDg0PxeH-ffXPSS9v-PscCujp6mS6G_Scka8ZNaaF6CuU_5q1IrkFlD1JO23agY17AzOgF4qEoha2HQ=s0'
  }
]

/**
 * Curated Top Verified Products for Track B (Monitors, Peripherals, Components)
 * All IDs exist in runtime_store.json and route directly to /products/:id
 */
const TRACK_B_PRODUCTS = [
  {
    id: 792,
    name: 'Màn hình Samsung 32" Odyssey OLED G8 (4K, 240Hz, 0.03ms)',
    category: 'linhkien',
    badge: 'SAMSUNG ODYSSEY OLED',
    price: 29990000,
    image: 'https://lh3.googleusercontent.com/ZSkqUTIivKK-4vKqvGiKBlMvpReGaikL-DxxFnjy6dpDG3yQMPdup7h8hIjZNhjwRmYMRaA9mIJlnlKvdRABQ7NwKPaBXSs'
  },
  {
    id: 752,
    name: 'Màn hình Asus ProArt 27" PA278CGV (2K, 144Hz, 100% sRGB)',
    category: 'linhkien',
    badge: 'ASUS PROART 2K',
    price: 12490000,
    image: 'https://lh3.googleusercontent.com/1RbRLZ9FwjUZkUl_4vPPc-GDtYJDW6tZptxFhdxDT04Zk0qUwUp91rpVTaYdkCRtnPfQQyK7tEnWyZ6M-UQpK_OGsu-6FfTI'
  },
  {
    id: 632,
    name: 'Vỏ Case NZXT H9 Flow White Kính Cường Lực Dual Chamber',
    category: 'linhkien',
    badge: 'NZXT H9 FLOW',
    price: 4290000,
    image: 'https://lh3.googleusercontent.com/NhSni7Etsjm_l0A2VGcqD6Z1b-EniuIcohwA-eLkKCgIjcELmWJ7K-tM2zZJZUEKHcuKjw4oyBmDWatH8Oy514ULK-rwMQOl'
  },
  {
    id: 832,
    name: 'Chuột Gaming Corsair Harpoon RGB PRO Cảm Biến 12.000 DPI',
    category: 'linhkien',
    badge: 'CORSAIR HARPOON',
    price: 590000,
    image: 'https://lh3.googleusercontent.com/-YzoMtrktRreYdghbV45b5q67Pn4gkHGSRM-Vhn3cmBoEDPNo0LF7Pdy92w-s4UpV7oB5GquYF2OxrRLhogWzSupa_cgnr2DjQ'
  },
  {
    id: 552,
    name: 'Ổ Cứng SSD Di Động SanDisk Extreme Pro 1TB Tốc Độ 2000MB/s',
    category: 'linhkien',
    badge: 'SANDISK EXTREME PRO',
    price: 3890000,
    image: 'https://lh3.googleusercontent.com/dv2LFGLv4ux77WVlTtG2b8bJTnP4luTXXxF8PV6muBPJHtBgmrOGQXs6LH6YoIyV0jx-l5y_hhV6dbXPrW8mSo7AF8XGXaqRxA'
  },
  {
    id: 432,
    name: 'CPU Intel Core i5-14600K (14 Nhân 20 Luồng, Turbo 5.3GHz)',
    category: 'linhkien',
    badge: 'INTEL CORE I5 14600K',
    price: 8490000,
    image: 'https://lh3.googleusercontent.com/R9jI49lejTc9SfMqfyCwcLrT-YBtwKrCGF0SG8Lsp-P2WCGvHgRJBf7OaVdGMMqIc7788H9m26Mh4N3u_t0Ofw4nphzw8oIX'
  },
  {
    id: 1,
    name: 'RAM Laptop Kingston Fury Impact 8GB DDR5 4800MHz Siêu Tốc',
    category: 'linhkien',
    badge: 'KINGSTON FURY DDR5',
    price: 1190000,
    image: 'https://lh3.googleusercontent.com/ki1cwlsfBzjoK1Xlo2805Nsvn4oxxn24IU8X7tRIUSl5EikmDVPiz6R1NgRcygnCfJqAP7t4YecX_y8JJ8YxJ8QqQcMzZT7t4Q'
  },
  {
    id: 672,
    name: 'Tản Nhiệt Khí JONSBO CB40 BLACK ARGB 4 Ống Đồng Hiệu Năng Cao',
    category: 'linhkien',
    badge: 'JONSBO ARGB',
    price: 650000,
    image: 'https://lh3.googleusercontent.com/B8fP1zelBYAk2LVErKsuECyAks9JFU3y60kxVwNt4szjqDLDDgi4eegHtcYCT4AZikpzpIZk3PPqtRr2VccPawen4OliDh29'
  },
  {
    id: 712,
    name: 'Màn hình LCD DELL 27" Gaming SE2725HG (FHD, 180Hz, 1ms)',
    category: 'linhkien',
    badge: 'DELL GAMING 180HZ',
    price: 4290000,
    image: 'https://lh3.googleusercontent.com/a6U74NYWelrVOgl-v1KKH4Hc6N88JqkLCjNb4KKIE5C5SaaFDev3T-MLS6qGug66MOqozYPRBBk8udkGkXkme19WiYKWUadt'
  },
  {
    id: 512,
    name: 'Mainboard MSI PRO H610M-E DDR4 Socket LGA1700 Bền Bỉ',
    category: 'linhkien',
    badge: 'MSI PRO MAINBOARD',
    price: 1890000,
    image: 'https://lh3.googleusercontent.com/4hH0wL0dbi0qBhWejIXnWLoSctWJD89WXYCPv7VpK6yesqgvebPplpJGzqqes0nTQCAxC_9OK96Ymf_f9KPXNpI70e6x0hKc'
  }
]

export default function TechMarqueeBanner({ liveProducts = [] }) {
  const [isPaused, setIsPaused] = useState(false)
  const [activeTab, setActiveTab] = useState('all')

  const liveMap = useMemo(() => {
    const map = new Map()
    ;(liveProducts || []).forEach(p => map.set(Number(p.id), p))
    return map
  }, [liveProducts])

  // Đồng bộ giá, tên, ảnh từ danh sách sản phẩm trực tiếp (cập nhật tức thì khi Admin thêm/sửa sản phẩm)
  const syncedTrackA = useMemo(() => {
    const base = TRACK_A_PRODUCTS.map(item => {
      const live = liveMap.get(Number(item.id))
      if (!live) return item
      return {
        ...item,
        name: live.name || item.name,
        price: live.price ?? item.price,
        image: live.imageUrls?.[0] || item.image,
      }
    })
    // Đưa các sản phẩm Laptop do Admin mới thêm (ID > 896) lên đầu băng chuyền
    const newLaptops = (liveProducts || [])
      .filter(p => Number(p.id) > 896 && p.category === 'laptop')
      .map(p => ({
        id: p.id,
        name: p.name,
        category: 'laptop',
        badge: 'MỚI CẬP NHẬT',
        price: p.price,
        image: p.imageUrls?.[0] || TRACK_A_PRODUCTS[0].image,
      }))
    return [...newLaptops, ...base]
  }, [liveMap, liveProducts])

  const syncedTrackB = useMemo(() => {
    const base = TRACK_B_PRODUCTS.map(item => {
      const live = liveMap.get(Number(item.id))
      if (!live) return item
      return {
        ...item,
        name: live.name || item.name,
        price: live.price ?? item.price,
        image: live.imageUrls?.[0] || item.image,
      }
    })
    const newParts = (liveProducts || [])
      .filter(p => Number(p.id) > 896 && p.category !== 'laptop')
      .map(p => ({
        id: p.id,
        name: p.name,
        category: p.category || 'linhkien',
        badge: 'MỚI CẬP NHẬT',
        price: p.price,
        image: p.imageUrls?.[0] || TRACK_B_PRODUCTS[0].image,
      }))
    return [...newParts, ...base]
  }, [liveMap, liveProducts])

  // Filter items based on activeTab
  const filteredTrackA = useMemo(() => {
    if (activeTab === 'all' || activeTab === 'laptop') return syncedTrackA
    return []
  }, [activeTab, syncedTrackA])

  const filteredTrackB = useMemo(() => {
    if (activeTab === 'all' || activeTab === 'linhkien') return syncedTrackB
    return []
  }, [activeTab, syncedTrackB])

  // Triplicate arrays to create continuous seamless 60fps infinite marquee
  const seamlessTrackA = useMemo(() => [...filteredTrackA, ...filteredTrackA, ...filteredTrackA], [filteredTrackA])
  const seamlessTrackB = useMemo(() => [...filteredTrackB, ...filteredTrackB, ...filteredTrackB], [filteredTrackB])

  return (
    <section className="relative w-screen left-1/2 right-1/2 -ml-[50vw] -mr-[50vw] overflow-hidden border-y border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 py-10 sm:py-14 transition-colors duration-200">
      {/* 1. Top Header & Interactive Navigation Controls */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mb-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-5 pb-5 border-b border-slate-200 dark:border-slate-800">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs font-bold tracking-wider uppercase mb-3">
              <Sparkles className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
              Trưng Bày Sản Phẩm Chính Hãng · Sẵn Hàng Tại Showroom
            </div>
            <h2 className="text-2xl sm:text-3xl font-black text-slate-900 dark:text-white tracking-tight">
              Danh Mục Thiết Bị <span className="text-indigo-600 dark:text-indigo-400">Bán Chạy & Linh Kiện Mới Nhất</span>
            </h2>
            <p className="mt-1.5 text-xs sm:text-sm text-slate-600 dark:text-slate-400 max-w-xl">
              Di chuột lên từng sản phẩm để tạm dừng băng chuyền và xem nhanh mức giá niêm yết. Nhấp vào thẻ để xem thông số kỹ thuật chi tiết.
            </p>
          </div>

          {/* Tab Filters & Play/Pause Controls */}
          <div className="flex flex-wrap items-center gap-3">
            {/* Filter Pills */}
            <div className="inline-flex items-center p-1 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs font-bold shadow-sm">
              <button
                type="button"
                onClick={() => setActiveTab('all')}
                className={`px-3.5 py-1.5 rounded-xl transition-all ${
                  activeTab === 'all'
                    ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                Tất cả
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('laptop')}
                className={`px-3.5 py-1.5 rounded-xl transition-all ${
                  activeTab === 'laptop'
                    ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                Laptop AI
              </button>
              <button
                type="button"
                onClick={() => setActiveTab('linhkien')}
                className={`px-3.5 py-1.5 rounded-xl transition-all ${
                  activeTab === 'linhkien'
                    ? 'bg-slate-900 text-white dark:bg-white dark:text-slate-900 shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                Linh kiện & Màn hình
              </button>
            </div>

            {/* Pause / Play button */}
            <button
              type="button"
              onClick={() => setIsPaused(p => !p)}
              className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-xs font-bold text-slate-700 dark:text-slate-300 hover:border-slate-400 dark:hover:border-slate-600 shadow-sm transition-all"
              title={isPaused ? 'Tiếp tục cuộn' : 'Tạm dừng băng chuyền'}
            >
              {isPaused ? <Play className="h-3.5 w-3.5 text-emerald-600" /> : <Pause className="h-3.5 w-3.5 text-slate-500" />}
              <span>{isPaused ? 'Tiếp tục' : 'Tạm dừng'}</span>
            </button>
          </div>
        </div>
      </div>

      {/* 2. Marquee Showcase Container (Full screen width edge-to-edge) */}
      <div className={`relative z-10 space-y-5 tech-marquee-container ${isPaused ? 'is-paused' : ''}`}>
        {/* Track A: Cuộn sang trái (Laptops Flagship) */}
        {seamlessTrackA.length > 0 && (
          <div className="tech-marquee-row" data-dir="left">
            <div className="tech-marquee-track">
              {seamlessTrackA.map((prod, idx) => (
                <ProductMarqueeCard key={`track-a-${prod.id}-${idx}`} product={prod} />
              ))}
            </div>
          </div>
        )}

        {/* Track B: Cuộn sang phải ngược chiều (Màn hình & Linh kiện & Phụ kiện) */}
        {seamlessTrackB.length > 0 && (
          <div className="tech-marquee-row" data-dir="right">
            <div className="tech-marquee-track">
              {seamlessTrackB.map((prod, idx) => (
                <ProductMarqueeCard key={`track-b-${prod.id}-${idx}`} product={prod} />
              ))}
            </div>
          </div>
        )}
      </div>

      {/* 3. Bottom Hint & Quick Links */}
      <div className="relative z-10 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-8">
        <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-200 dark:border-slate-800 text-xs text-slate-600 dark:text-slate-400">
          <div className="flex items-center gap-2">
            <span className="flex h-2 w-2 rounded-full bg-emerald-500" />
            <span className="font-semibold text-slate-800 dark:text-slate-200">
              Hơn 890+ sản phẩm & linh kiện chính hãng sẵn sàng giao hỏa tốc 2H
            </span>
          </div>
          <div className="flex items-center gap-6 font-bold text-indigo-600 dark:text-indigo-400">
            <Link to="/products" className="hover:underline flex items-center gap-1">
              Xem toàn bộ cửa hàng <ArrowRight className="h-3.5 w-3.5" />
            </Link>
            <Link to="/builder" className="hover:underline flex items-center gap-1">
              Mô phỏng PC Builder 3D <Zap className="h-3.5 w-3.5 text-amber-500" />
            </Link>
          </div>
        </div>
      </div>
    </section>
  )
}

/**
 * ProductMarqueeCard
 * Thẻ hiển thị sản phẩm đứng phong cách Sunrain Gallery chuẩn thương mại điện tử,
 * bo góc mềm mại (rounded-2xl), hình ảnh tự nhiên, tương thích hoàn hảo Light/Dark mode.
 */
function ProductMarqueeCard({ product }) {
  return (
    <Link
      to={`/products/${product.id}`}
      className="group relative flex-shrink-0 w-48 sm:w-56 h-68 sm:h-76 rounded-2xl overflow-hidden bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-slate-400 dark:hover:border-slate-600 shadow-sm hover:shadow-xl transition-all duration-300 hover:-translate-y-1.5 cursor-pointer flex flex-col p-3"
    >
      {/* Top Image Showcase */}
      <div className="relative w-full h-36 sm:h-44 rounded-xl overflow-hidden bg-slate-50 dark:bg-slate-800/60 flex items-center justify-center p-3 border border-slate-100 dark:border-slate-800">
        <img
          src={product.image}
          alt={product.name}
          className="w-full h-full object-contain object-center transition-transform duration-300 group-hover:scale-105"
          loading="lazy"
          onError={(e) => {
            e.target.onerror = null
            e.target.src = 'https://images.unsplash.com/photo-1593642632823-8f785ba67e45?w=400&q=80'
          }}
        />

        {/* Brand Badge */}
        <div className="absolute top-2 left-2">
          <span className="px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-slate-900/80 text-white dark:bg-slate-800 dark:text-slate-200 shadow-sm">
            {product.badge || product.category}
          </span>
        </div>
      </div>

      {/* Bottom Content Info */}
      <div className="flex-1 flex flex-col justify-between pt-2.5">
        <h3 className="text-xs sm:text-sm font-semibold text-slate-800 dark:text-slate-100 line-clamp-2 leading-snug group-hover:text-indigo-600 dark:group-hover:text-indigo-400 transition-colors">
          {product.name}
        </h3>

        <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
          <span className="text-xs sm:text-sm font-bold font-mono text-slate-900 dark:text-white">
            {formatPrice(product.price)}
          </span>
          <span className="text-[11px] font-semibold text-indigo-600 dark:text-indigo-400 group-hover:underline">
            Chi tiết →
          </span>
        </div>
      </div>
    </Link>
  )
}
