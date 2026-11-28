import { useState } from 'react'
import { useCursor } from '@react-three/drei'
import FitGLB from './FitGLB.jsx'
import PartLabel from './PartLabel.jsx'

/**
 * Interactive wrapper around a real GLB part: hover glow, pointer cursor,
 * floating name/price label and click callback.
 */
export default function RealPart({
  spec, data, vertical = false, rgbThemeKey, onClick, labelPos = [0, 0.5, 0.3], fallback = null, name,
}) {
  const [hovered, setHovered] = useState(false)
  useCursor(hovered)
  return (
    <group
      onPointerOver={(e) => { e.stopPropagation(); setHovered(true) }}
      onPointerOut={() => setHovered(false)}
      onClick={(e) => { e.stopPropagation(); onClick?.() }}
    >
      <FitGLB spec={spec} vertical={vertical} rgbThemeKey={rgbThemeKey} hovered={hovered} fallback={fallback} />
      {hovered && (
        <PartLabel name={data?.name || name || spec.label} price={data?.price} position={labelPos} />
      )}
    </group>
  )
}
