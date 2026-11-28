/**
 * EmptySlot.jsx — Ghost placeholder shown where a part is not installed yet.
 * Clicking it opens the part picker (like dropping a component into the slot).
 */
import { useState } from 'react'
import { Html, useCursor } from '@react-three/drei'
import * as THREE from 'three'

const EDGES = new THREE.EdgesGeometry(new THREE.BoxGeometry(1, 1, 1))

export default function EmptySlot({ type, label, position, size, onClick }) {
  const [hov, setHov] = useState(false)
  useCursor(hov)
  const color = hov ? '#22d3ee' : '#94a3b8'

  return (
    <group
      position={position}
      onPointerOver={(e) => { e.stopPropagation(); setHov(true) }}
      onPointerOut={() => setHov(false)}
      onClick={(e) => { e.stopPropagation(); onClick?.(type) }}
    >
      <mesh>
        <boxGeometry args={size} />
        <meshBasicMaterial color={color} transparent opacity={hov ? 0.22 : 0.07} depthWrite={false} />
      </mesh>
      <lineSegments geometry={EDGES} scale={size}>
        <lineBasicMaterial color={color} transparent opacity={hov ? 1 : 0.55} toneMapped={false} />
      </lineSegments>
      <Html center distanceFactor={6} zIndexRange={[40, 0]} style={{ pointerEvents: 'none' }}>
        <div
          className={`select-none whitespace-nowrap rounded-full border px-2.5 py-1 text-[11px] font-bold backdrop-blur-md transition-all ${
            hov
              ? 'border-cyan-400 bg-cyan-500/90 text-white scale-110 shadow-lg shadow-cyan-500/40'
              : 'border-white/20 bg-slate-900/70 text-slate-200'
          }`}
        >
          + {label}
        </div>
      </Html>
    </group>
  )
}
