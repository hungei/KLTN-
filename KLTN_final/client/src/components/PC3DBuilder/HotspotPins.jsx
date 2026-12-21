/**
 * HotspotPins.jsx — Interactive 3D Hotspot Pins (VinFast VF3 Showroom Style)
 *
 * Places subtle, elegant pulsing target pins on key PC components.
 * Clicking a pin focuses on that component and reveals a sleek info popover.
 */
import { useState } from 'react'
import { Html } from '@react-three/drei'
import { RefreshCw, Search } from 'lucide-react'

// Well-spaced 8-part coordinates avoiding any overlapping or clustering
const HOTSPOT_DEFS = [
  { id: 'case',        label: 'Vỏ Case PC',         pos: [-0.92, 0.88, 0.48],  explodeVec: [-0.32, 0.08, 0.22], desc: 'Khung vỏ & luồng gió tản nhiệt' },
  { id: 'motherboard', label: 'Bo Mạch Chủ',        pos: [-0.78, 0.22, -0.36], explodeVec: [0, 0, 0.08],        desc: 'Nền tảng kết nối toàn hệ thống' },
  { id: 'cpu',         label: 'Bộ Xử Lý (CPU)',     pos: [-0.50, 0.46, -0.35], explodeVec: [0, 0, 0.22],        desc: 'Socket AM5 / LGA1700' },
  { id: 'gpu',         label: 'Card VGA Đồ Họa',   pos: [-0.14, -0.18, 0.16], explodeVec: [0, 0, 0.48],        desc: 'Khe PCIe 5.0 x16' },
  { id: 'cpu_cooler',  label: 'Tản Nhiệt CPU',      pos: [-0.08, 1.00, 0.05],  explodeVec: [0, 0, 0.42],        desc: 'Giải nhiệt CPU tải nặng' },
  { id: 'ram',         label: 'Bộ Nhớ RAM',         pos: [-0.08, 0.46, -0.24], explodeVec: [0, 0, 0.30],        desc: 'Kênh đôi Dual-Channel' },
  { id: 'storage',     label: 'Ổ Cứng SSD M.2',     pos: [-0.44, 0.10, -0.34], explodeVec: [0, 0, 0.28],        desc: 'NVMe PCIe Gen 4x4' },
  { id: 'psu',         label: 'Bộ Nguồn PSU',       pos: [-0.64, -0.92, 0.25], explodeVec: [0, 0, 0.26],        desc: 'Khoang nguồn ATX 3.0' },
]

function formatPrice(v) {
  if (!v) return ''
  return Number(v).toLocaleString('vi-VN') + ' ₫'
}

export default function HotspotPins({
  selections = {},
  selectedType = null,
  hiddenParts = {},
  explode = 0,
  onSelectPart,
  onChangePart,
  onInspectPart,
  visible = true,
}) {
  const [hoveredId, setHoveredId] = useState(null)

  if (!visible) return null

  const exp = Math.max(0, Math.min(1, Number(explode) || 0))

  return (
    <group>
      {HOTSPOT_DEFS.map((spot) => {
        if (hiddenParts?.[spot.id]) return null
        const prod = selections[spot.id]
        const prodName = prod?.name || ''
        const isHdd = /hdd|barracuda|wd.*green/i.test(prodName)
        const basePos = spot.id === 'storage' && isHdd ? [0.35, -0.92, 0.20] : spot.pos
        const ev = spot.explodeVec || [0, 0, 0]
        const spotPos = [
          basePos[0] + ev[0] * exp,
          basePos[1] + ev[1] * exp,
          basePos[2] + ev[2] * exp,
        ]
        let prodLabel = spot.label
        if (spot.id === 'storage' && isHdd) prodLabel = 'Ổ Cứng HDD 3.5"'
        else if (spot.id === 'cpu_cooler') {
          prodLabel = /aio|nước|water|liquid|360|240|kraken/i.test(prodName)
            ? 'Tản Nhiệt Nước AIO'
            : 'Tản Nhiệt Khí CPU'
        } else if (spot.id === 'ram') {
          prodLabel = /ddr4/i.test(prodName) ? 'Bộ Nhớ RAM DDR4' : 'Bộ Nhớ RAM DDR5'
        }
        const isHovered = hoveredId === spot.id
        const isSelected = selectedType === spot.id
        const isTopPin = spotPos[1] > 0.4

        return (
          <group key={spot.id} position={spotPos}>
            {/* Standard Drei Html without distanceFactor to preserve crisp fixed pixel size */}
            <Html center zIndexRange={[25, 0]}>
              <div
                className="relative select-none pointer-events-auto"
                onMouseEnter={() => setHoveredId(spot.id)}
                onMouseLeave={() => setHoveredId(null)}
              >
                {/* ── Circular Hotspot Target (VinFast VF3 Style: Sleek Holographic HUD Target) ── */}
                <button
                  type="button"
                  onPointerDown={(e) => e.stopPropagation()}
                  onClick={(e) => {
                    e.stopPropagation()
                    onSelectPart?.(spot.id)
                  }}
                  title={`Xem chi tiết ${prodLabel}`}
                  style={{
                    width: '18px',
                    height: '18px',
                    minWidth: '18px',
                    minHeight: '18px',
                    padding: 0,
                  }}
                  className={`relative flex items-center justify-center rounded-full transition-all duration-300 cursor-pointer backdrop-blur-md outline-none ${
                    isSelected
                      ? 'scale-115 bg-cyan-950/90 ring-2 ring-cyan-400 shadow-[0_0_12px_rgba(6,182,212,0.8)]'
                      : isHovered
                      ? 'scale-110 bg-slate-900/90 ring-1.5 ring-white shadow-[0_0_10px_rgba(255,255,255,0.7)]'
                      : 'bg-slate-950/75 ring-1 ring-white/80 shadow-md hover:ring-cyan-300 hover:scale-105'
                  }`}
                >
                  {/* Outer subtle animated radar ping */}
                  <span
                    className={`absolute -inset-1 rounded-full pointer-events-none transition-all ${
                      isSelected
                        ? 'border border-cyan-400 animate-ping opacity-60'
                        : isHovered
                        ? 'border border-white/60 animate-pulse opacity-40'
                        : 'border border-cyan-300/40 animate-ping opacity-25'
                    }`}
                  />
                  {/* Inner crisp laser center pip */}
                  <span
                    className={`rounded-full transition-all pointer-events-none ${
                      isSelected
                        ? 'w-1.5 h-1.5 bg-cyan-300 shadow-[0_0_5px_rgba(6,182,212,1)]'
                        : isHovered
                        ? 'w-1.5 h-1.5 bg-white shadow-[0_0_4px_rgba(255,255,255,1)]'
                        : 'w-1 h-1 bg-white shadow-[0_0_3px_rgba(255,255,255,0.9)]'
                    }`}
                  />
                </button>

                {/* ── Popover Tooltip Card on Hover / Active ── */}
                {(isHovered || isSelected) && (
                  <div
                    className={`absolute left-1/2 -translate-x-1/2 w-56 rounded-2xl border border-white/20 bg-slate-950/95 p-3 shadow-2xl backdrop-blur-xl animate-in fade-in zoom-in-95 duration-200 text-left z-50 pointer-events-auto ${
                      isTopPin ? 'top-full mt-3' : 'bottom-full mb-3'
                    }`}
                    onPointerDown={(e) => e.stopPropagation()}
                    onClick={(e) => e.stopPropagation()}
                  >
                    <div className="flex items-center justify-between gap-1 mb-1">
                      <span className="text-[10px] font-bold uppercase tracking-wider text-cyan-400">
                        {prodLabel}
                      </span>
                      {prod && (
                        <span className="text-[10px] font-mono font-bold text-amber-300">
                          {formatPrice(prod.price)}
                        </span>
                      )}
                    </div>

                    <p className="text-xs font-bold text-white line-clamp-2 leading-snug">
                      {prod ? prod.name : 'Chưa lắp linh kiện'}
                    </p>

                    <p className="text-[10px] text-slate-400 mt-0.5">
                      {spot.desc}
                    </p>

                    <div className="mt-2.5 flex items-center gap-1.5 pt-2 border-t border-white/10">
                      <button
                        type="button"
                        onPointerDown={(e) => e.stopPropagation()}
                        onClick={(e) => {
                          e.stopPropagation()
                          onChangePart?.(spot.id)
                        }}
                        className="flex-1 flex items-center justify-center gap-1 rounded-lg bg-cyan-500/20 hover:bg-cyan-500/30 text-cyan-300 py-1 text-[11px] font-bold transition-all"
                      >
                        <RefreshCw className="h-3 w-3" />
                        <span>{prod ? 'Đổi' : 'Chọn ngay'}</span>
                      </button>

                      {prod && onInspectPart && (
                        <button
                          type="button"
                          onPointerDown={(e) => e.stopPropagation()}
                          onClick={(e) => {
                            e.stopPropagation()
                            onInspectPart(spot.id)
                          }}
                          className="flex items-center justify-center gap-1 rounded-lg bg-white/10 hover:bg-white/20 text-slate-200 px-2 py-1 text-[11px] font-bold transition-all"
                          title="Soi cận cảnh 360°"
                        >
                          <Search className="h-3 w-3" />
                          <span>360°</span>
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </div>
            </Html>
          </group>
        )
      })}
    </group>
  )
}
