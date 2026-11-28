/**
 * PartLabel.jsx — Floating HTML label for 3D parts
 *
 * Shows part name and formatted price when hovering over a component.
 * Uses @react-three/drei Html component to overlay DOM on 3D scene.
 */
import { Html } from '@react-three/drei'

function formatPrice(v) {
  if (!v) return ''
  const num = Number(v || 0)
  const rounded = Number.isFinite(num) ? Math.round(num) : 0
  return rounded.toLocaleString('vi-VN', { maximumFractionDigits: 0 }) + ' ₫'
}

export default function PartLabel({ name, price, position = [0, 1, 0] }) {
  return (
    <Html position={position} center distanceFactor={6} zIndexRange={[100, 0]}>
      <div className="pc3d-part-label">
        <span className="pc3d-part-label-name">{name}</span>
        {price > 0 && (
          <span className="pc3d-part-label-price">{formatPrice(price)}</span>
        )}
      </div>
    </Html>
  )
}
