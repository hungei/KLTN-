import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, ChevronLeft, ChevronRight, Zap } from 'lucide-react'
import ProductCard from '../ProductCard/ProductCard.jsx'

const LAPTOP_SELECTION = [
  {
    id: 150,
    name: 'Asus ROG Zephyrus G16 (Core i9 14900HX, RTX 4080 12GB)',
    category: 'laptop',
    price: 64990000,
    image: 'https://lh3.googleusercontent.com/1aCxMXRyqCgL5bumGASX_9j-QOgHZCA3rXD2W5Wn3FlYLz0TjCAFGFgoIErqfejhRTVARhm6TqwGkkILVq5pVQc4jaGc4lRz'
  },
  {
    id: 170,
    name: 'Asus Zenbook Duo OLED Dual Screen (Core Ultra 9, 32GB RAM)',
    category: 'laptop',
    price: 49990000,
    image: 'https://lh3.googleusercontent.com/er7FU3ruRjLjAn5X2EF08fBL5zCK3llwDBKvSELlMjHP73G9CNJY5q435AKFQ4pOluPpj4JjKWhqL4oStgCY3ZBkqtdp6JQC'
  },
  {
    id: 11,
    name: 'LG Gram Pro 16Z90U OLED 3K 120Hz Siêu Mỏng Nhẹ 1.1kg',
    category: 'laptop',
    price: 36990000,
    image: 'https://lh3.googleusercontent.com/sLqBbIS-RvFxzOK9DSyMoujBFarSZ5WW3YldYfhj9DPpjJqdQxPFXb69F2hVWYbOvGlhYuzUwcpvgegUz_lmUuxfzitgQfPR=s0'
  },
  {
    id: 29,
    name: 'Acer Nitro V 15 Gaming (Core i5 13420H, RTX 4050 6GB)',
    category: 'laptop',
    price: 25490000,
    image: 'https://lh3.googleusercontent.com/mHVg3XeWs6q2QVY1ZSuEcoThccxqZZwu9rPsLq4pzVVJtrTYJXQD_ioYFioeqfXSR2LcYDMwP3Ryrhd8lJPeQHD_3575IMOx'
  },
  {
    id: 69,
    name: 'HP OmniBook 5 AI (Snapdragon X Plus, NPU 45 TOPS)',
    category: 'laptop',
    price: 31990000,
    image: 'https://lh3.googleusercontent.com/iknrp6AMZibCw6Xmo36O6fUOAYndVJv5HFDr0b81OO9EQIFvmsG49GTF79PZ_lf936DOewS0PWc9MfnE7rnqm0pQu_EPoXRI1Q=s0'
  },
  {
    id: 89,
    name: 'Lenovo ThinkPad E14 Gen 6 Doanh Nhân Bền Bỉ Chuẩn Quân Đội',
    category: 'laptop',
    price: 24590000,
    image: 'https://lh3.googleusercontent.com/j59CqtpuhO237FCVTvFF0IvqUWn0IRzkPWIPRfVpPjk2t1wL28z9DazSDodRsyQUNI0l0Nae230O9_AHKaXfnE-7PCQRdXV2dg'
  },
  {
    id: 109,
    name: 'MSI Sword 16 HX Gaming (Core i7 14700HX, RTX 4070 8GB)',
    category: 'laptop',
    price: 35990000,
    image: 'https://lh3.googleusercontent.com/bMhCyUc41lyItzrE01xLzMLpnvPX3UbutTd-vQg7GUgB-epwGDh94pz1yO7TlO_pn-fAsn_JHNhZ2MXZdrM0YcnNKvA2lfmM=s0'
  },
  {
    id: 190,
    name: 'Dell Pro 13 Plus Core Ultra 7 Màn Hình InfinityEdge 2.8K',
    category: 'laptop',
    price: 28990000,
    image: 'https://lh3.googleusercontent.com/2uvpoz_IpsUs4EsDwglDgF4glt-gDY9tm6wDLvp5Q3r1dahwJQqdbjoWqfcT950T-K-d25Xm-oS97NoJnksKuaPTXsg7sFw=s0'
  },
  {
    id: 250,
    name: 'Lenovo LOQ 15 Gaming (Ryzen 7 7435HS, RTX 4060 8GB)',
    category: 'laptop',
    price: 22890000,
    image: 'https://lh3.googleusercontent.com/lZoZAHYrNBdQY7Ea0fd7ndaGGIC_9eyStvfadTkdXxlqB6fDqxXRz87JJPYuZkKBASZulprwZIUiRSf2C5NSJjAKA05VHBs'
  },
  {
    id: 270,
    name: 'MSI Katana 15 Gaming (Core i7 13620H, RTX 4060 8GB 144Hz)',
    category: 'laptop',
    price: 27990000,
    image: 'https://lh3.googleusercontent.com/6Ii-LB_g6k3XlqPN8nQEDg0PxeH-ffXPSS9v-PscCujp6mS6G_Scka8ZNaaF6CuU_5q1IrkFlD1JO23agY17AzOgF4qEoha2HQ=s0'
  }
]

const HARDWARE_SELECTION = [
  {
    id: 792,
    name: 'Màn hình Samsung 32" Odyssey OLED G8 (4K, 240Hz, 0.03ms)',
    category: 'monitor',
    price: 29990000
  },
  {
    id: 752,
    name: 'Màn hình Asus ProArt 27" PA278CGV (2K, 144Hz, 100% sRGB)',
    category: 'monitor',
    price: 12490000
  },
  {
    id: 632,
    name: 'Vỏ Case NZXT H9 Flow White Kính Cường Lực Dual Chamber',
    category: 'linhkien',
    price: 4290000,
    image: 'https://lh3.googleusercontent.com/NhSni7Etsjm_l0A2VGcqD6Z1b-EniuIcohwA-eLkKCgIjcELmWJ7K-tM2zZJZUEKHcuKjw4oyBmDWatH8Oy514ULK-rwMQOl'
  },
  {
    id: 832,
    name: 'Chuột Gaming Corsair Harpoon RGB PRO Cảm Biến 12.000 DPI',
    category: 'linhkien',
    price: 590000,
    image: 'https://lh3.googleusercontent.com/-YzoMtrktRreYdghbV45b5q67Pn4gkHGSRM-Vhn3cmBoEDPNo0LF7Pdy92w-s4UpV7oB5GquYF2OxrRLhogWzSupa_cgnr2DjQ'
  },
  {
    id: 552,
    name: 'Ổ Cứng SSD Di Động SanDisk Extreme Pro 1TB Tốc Độ 2000MB/s',
    category: 'linhkien',
    price: 3890000,
    image: 'https://lh3.googleusercontent.com/dv2LFGLv4ux77WVlTtG2b8bJTnP4luTXXxF8PV6muBPJHtBgmrOGQXs6LH6YoIyV0jx-l5y_hhV6dbXPrW8mSo7AF8XGXaqRxA'
  },
  {
    id: 432,
    name: 'CPU Intel Core i5-14600K (14 Nhân 20 Luồng, Turbo 5.3GHz)',
    category: 'linhkien',
    price: 8490000,
    image: 'https://lh3.googleusercontent.com/R9jI49lejTc9SfMqfyCwcLrT-YBtwKrCGF0SG8Lsp-P2WCGvHgRJBf7OaVdGMMqIc7788H9m26Mh4N3u_t0Ofw4nphzw8oIX'
  },
  {
    id: 1,
    name: 'RAM Laptop Kingston Fury Impact 8GB DDR5 4800MHz Siêu Tốc',
    category: 'linhkien',
    price: 1190000,
    image: 'https://lh3.googleusercontent.com/ki1cwlsfBzjoK1Xlo2805Nsvn4oxxn24IU8X7tRIUSl5EikmDVPiz6R1NgRcygnCfJqAP7t4YecX_y8JJ8YxJ8QqQcMzZT7t4Q'
  },
  {
    id: 672,
    name: 'Tản Nhiệt Khí JONSBO CB40 BLACK ARGB 4 Ống Đồng Hiệu Năng Cao',
    category: 'linhkien',
    price: 650000,
    image: 'https://lh3.googleusercontent.com/B8fP1zelBYAk2LVErKsuECyAks9JFU3y60kxVwNt4szjqDLDDgi4eegHtcYCT4AZikpzpIZk3PPqtRr2VccPawen4OliDh29'
  },
  {
    id: 712,
    name: 'Màn hình LCD DELL 27" Gaming SE2725HG (FHD, 180Hz, 1ms)',
    category: 'monitor',
    price: 4290000,
    image: 'https://lh3.googleusercontent.com/a6U74NYWelrVOgl-v1KKH4Hc6N88JqkLCjNb4KKIE5C5SaaFDev3T-MLS6qGug66MOqozYPRBBk8udkGkXkme19WiYKWUadt'
  },
  {
    id: 512,
    name: 'Mainboard MSI PRO H610M-E DDR4 Socket LGA1700 Bền Bỉ',
    category: 'linhkien',
    price: 1890000,
    image: 'https://lh3.googleusercontent.com/4hH0wL0dbi0qBhWejIXnWLoSctWJD89WXYCPv7VpK6yesqgvebPplpJGzqqes0nTQCAxC_9OK96Ymf_f9KPXNpI70e6x0hKc'
  }
]

const GROUPS = [
  { key: 'all', label: 'Tất cả' },
  { key: 'laptop', label: 'Laptop' },
  { key: 'display', label: 'Màn hình & PC' },
  { key: 'hardware', label: 'Linh kiện' },
  { key: 'accessory', label: 'Phụ kiện' },
]

const TYPES = {
  laptop: { label: 'Laptop', group: 'laptop' },
  monitor: { label: 'Màn hình', group: 'display' },
  pc: { label: 'Máy tính PC', group: 'display' },
  cpu: { label: 'CPU', group: 'hardware' },
  gpu: { label: 'Card đồ họa', group: 'hardware' },
  motherboard: { label: 'Bo mạch chủ', group: 'hardware' },
  ram: { label: 'RAM', group: 'hardware' },
  storage: { label: 'SSD', group: 'hardware' },
  psu: { label: 'Nguồn', group: 'hardware' },
  case: { label: 'Vỏ máy', group: 'hardware' },
  cooler: { label: 'Tản nhiệt', group: 'hardware' },
  mouse: { label: 'Chuột', group: 'accessory' },
  keyboard: { label: 'Bàn phím', group: 'accessory' },
  audio: { label: 'Âm thanh', group: 'accessory' },
  accessory: { label: 'Phụ kiện khác', group: 'accessory' },
  linhkien: { label: 'Linh kiện khác', group: 'hardware' },
}
const FALLBACK_TYPES = { 632: 'case', 832: 'mouse', 552: 'storage', 432: 'cpu', 1: 'ram', 672: 'cooler', 512: 'motherboard' }
const SELECTION = [
  LAPTOP_SELECTION[0], HARDWARE_SELECTION[8], HARDWARE_SELECTION[3], HARDWARE_SELECTION[2], LAPTOP_SELECTION[1],
  ...LAPTOP_SELECTION.slice(2),
  ...HARDWARE_SELECTION.filter((_, index) => ![2, 3, 8].includes(index)),
]
const SELECTION_IDS = new Set(SELECTION.map(product => product.id))

function getType(product) {
  const component = product.componentType || product.component_type
  if (product.category === 'laptop' || product.category === 'pc') return product.category
  if (component === 'cpu_cooler') return 'cooler'
  if (component && Object.hasOwn(TYPES, component)) return component
  return FALLBACK_TYPES[product.id] || (Object.hasOwn(TYPES, product.category) ? product.category : 'linhkien')
}

export default function FeaturedDevices({ liveProducts = [], rankedProducts = [] }) {
  const [group, setGroup] = useState('all')
  const [inView, setInView] = useState(false)
  const [interacting, setInteracting] = useState(false)
  const [edges, setEdges] = useState({ start: true, end: false })
  const railRef = useRef(null)
  const catalog = new Map(liveProducts.map(product => [Number(product.id), product]))
  const baseList = rankedProducts.length > 0 ? rankedProducts : SELECTION
  const collection = baseList.map(product => {
    const live = catalog.get(Number(product.id))
    const price = product.price ?? live?.price ?? 0
    const originalPrice = Number(product.original_price ?? product.originalPrice ?? live?.original_price ?? live?.originalPrice ?? 0)
    const discount = originalPrice > price && price > 0
      ? Math.round((1 - price / originalPrice) * 100)
      : Number(product.discount || live?.discount || 0)
    const typeKey = getType({ ...live, ...product })
    return {
      ...live,
      ...product,
      id: Number(product.id),
      name: product.name || live?.name,
      price,
      original_price: originalPrice,
      discount,
      type: Object.hasOwn(TYPES, typeKey) ? typeKey : 'linhkien',
      image: product.imageUrls?.[0] || product.image_urls?.[0] || product.image || live?.imageUrls?.[0] || live?.image,
    }
  })
  const filtered = collection.filter(product => group === 'all' || (TYPES[product.type]?.group || 'hardware') === group)

  function updateEdges() {
    const rail = railRef.current
    if (!rail) return
    const start = rail.scrollLeft <= 1
    const end = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 1
    setEdges(previous => previous.start === start && previous.end === end ? previous : { start, end })
  }

  useEffect(() => {
    const rail = railRef.current
    rail.scrollLeft = 0
    const observer = new ResizeObserver(updateEdges)
    observer.observe(rail)
    updateEdges()
    return () => observer.disconnect()
  }, [group, filtered.length])

  useEffect(() => {
    const observer = new IntersectionObserver(([entry]) => setInView(entry.isIntersecting), { threshold: 0.25 })
    observer.observe(railRef.current)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    if (!inView || interacting) return
    const rail = railRef.current
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)')
    const timer = window.setInterval(() => {
      if (document.hidden || reducedMotion.matches || rail.scrollWidth <= rail.clientWidth) return
      const atEnd = rail.scrollLeft + rail.clientWidth >= rail.scrollWidth - 1
      rail.scrollTo({ left: atEnd ? 0 : rail.scrollLeft + rail.clientWidth, behavior: 'smooth' })
    }, 7000)
    return () => window.clearInterval(timer)
  }, [group, inView, interacting])

  function moveRail(direction) {
    const rail = railRef.current
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    rail.scrollBy({ left: direction * rail.clientWidth, behavior: reducedMotion ? 'auto' : 'smooth' })
  }

  return (
    <section className="page-container" aria-labelledby="featured-devices-title">
      <div className="home-bestsellers">
        <div className="home-bestsellers-heading">
          <h2 id="featured-devices-title"><Zap aria-hidden="true" /> Mặt hàng bán chạy</h2>
          <Link to="/products" className="inline-flex min-h-11 items-center gap-1.5 text-sm font-bold hover:underline">
            Tất cả sản phẩm <ArrowRight aria-hidden="true" className="h-4 w-4" />
          </Link>
        </div>

        <div role="group" aria-label="Nhóm hàng" className="mb-2 flex flex-wrap gap-2 px-1">
          {GROUPS.map(({ label, key }) => (
            <FilterButton key={key} active={group === key} onClick={() => setGroup(key)}>
              {label}
            </FilterButton>
          ))}
        </div>

        <p className="sr-only" role="status">{filtered.length} sản phẩm</p>
        <div
          className="relative px-2 sm:px-3"
          onMouseEnter={() => setInteracting(true)}
          onMouseLeave={event => setInteracting(event.currentTarget.contains(document.activeElement))}
          onFocus={() => setInteracting(true)}
          onBlur={event => {
            if (!event.currentTarget.contains(event.relatedTarget)) {
              setInteracting(event.currentTarget.matches(':hover'))
            }
          }}
        >
          <ul id="featured-devices-rail" ref={railRef} onScroll={updateEdges} aria-label="Sản phẩm" className="grid snap-x snap-mandatory auto-cols-[min(100%,19rem)] grid-flow-col gap-3 overflow-x-auto pb-2 pt-1 [scrollbar-color:#94a3b8_transparent] [scrollbar-width:thin] sm:auto-cols-[calc((100%-0.75rem)/2)] lg:auto-cols-[calc((100%-1.5rem)/3)] xl:auto-cols-[calc((100%-2.25rem)/4)]">
            {filtered.map(product => (
              <li key={product.id} className="grid min-w-0 snap-start">
                <ProductCard p={product} />
              </li>
            ))}
          </ul>
          <RailButton side="left-0" label="Sản phẩm trước" disabled={edges.start} onClick={() => moveRail(-1)} icon={ChevronLeft} />
          <RailButton side="right-0" label="Sản phẩm tiếp theo" disabled={edges.end} onClick={() => moveRail(1)} icon={ChevronRight} />
        </div>
      </div>
    </section>
  )
}

function FilterButton({ active, onClick, children }) {
  return (
    <button type="button" aria-pressed={active} aria-controls="featured-devices-rail" onClick={onClick}
      className="home-bestsellers-filter inline-flex min-h-11 shrink-0 items-center gap-2 rounded-md border px-3 text-sm font-semibold">
      {children}
    </button>
  )
}

function RailButton({ label, side, icon: Icon, disabled, onClick }) {
  return (
    <button type="button" aria-label={label} aria-controls="featured-devices-rail" aria-disabled={disabled} onClick={disabled ? undefined : onClick}
      className={`absolute top-1/2 z-10 grid h-11 w-11 -translate-y-1/2 place-items-center rounded-full border border-blue-200 bg-white text-blue-700 shadow-md hover:border-blue-500 aria-disabled:opacity-45 dark:border-slate-700 dark:bg-slate-900 dark:text-sky-300 ${side}`}>
      <Icon aria-hidden="true" className="h-5 w-5" />
    </button>
  )
}
