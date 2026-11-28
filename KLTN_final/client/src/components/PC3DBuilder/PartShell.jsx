/**
 * PartShell.jsx — High-Performance Interaction Shell for PC 3D Components
 *
 * Performance Hardening:
 * - Bounding box is computed once via async debounced measurement, avoiding frame-by-frame traversal.
 * - Smooth lerped drop-in install animation and exploded-view separation.
 * - Handles selection highlight, double-click focus, and camera target registry.
 */
import { useRef, useEffect } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { PartStateContext } from './FitGLB.jsx'

const EDGES = new THREE.EdgesGeometry(new THREE.BoxGeometry(1, 1, 1))

function SelectionBox({ target, color = '#22d3ee' }) {
  const lines = useRef()
  const boxRef = useRef(null)

  useEffect(() => {
    if (!target?.current) return
    const timer = setTimeout(() => {
      if (!target.current) return
      const targetObj = target.current.children[0]
      if (!targetObj) return
      const box = new THREE.Box3().setFromObject(targetObj)
      if (!box.isEmpty()) {
        const size = new THREE.Vector3()
        const center = new THREE.Vector3()
        box.getSize(size)
        box.getCenter(center)
        target.current.worldToLocal(center)
        boxRef.current = { size, center }
        if (lines.current) {
          lines.current.visible = true
          lines.current.position.copy(center)
          lines.current.scale.set(size.x + 0.03, size.y + 0.03, size.z + 0.03)
        }
      }
    }, 40)
    return () => clearTimeout(timer)
  }, [target])

  useFrame(({ clock }) => {
    if (lines.current && boxRef.current) {
      lines.current.material.opacity = 0.55 + Math.sin(clock.elapsedTime * 4) * 0.35
    }
  })

  return (
    <lineSegments ref={lines} geometry={EDGES} renderOrder={999} visible={false}>
      <lineBasicMaterial color={color} transparent opacity={0.4} depthTest={true} toneMapped={false} />
    </lineSegments>
  )
}

export default function PartShell({
  type,
  position = [0, 0, 0],
  selected = false,
  hidden = false,
  xray = false,
  explode = 0,
  explodeVec = [0, 0, 0],
  dropVec = [0, 0, 0.7],
  registry,
  onFocus,
  children,
}) {
  const outer = useRef()
  const inner = useRef()
  const drop = useRef(1)
  const exp = useRef(0)

  useEffect(() => {
    if (registry) registry.current[type] = outer
    return () => {
      if (registry && registry.current[type] === outer) delete registry.current[type]
    }
  }, [registry, type])

  // Reset the drop animation when component mounts or becomes visible
  useEffect(() => {
    if (!hidden) drop.current = 1
  }, [hidden])

  useFrame((_, dt) => {
    if (!inner.current) return
    const k = 1 - Math.exp(-8 * Math.min(dt, 0.05))
    drop.current += (0 - drop.current) * k
    exp.current += (explode - exp.current) * k

    const d = Math.abs(drop.current) < 0.002 ? 0 : drop.current
    inner.current.position.set(
      explodeVec[0] * exp.current + dropVec[0] * d,
      explodeVec[1] * exp.current + dropVec[1] * d,
      explodeVec[2] * exp.current + dropVec[2] * d
    )
  })

  if (hidden) return null

  return (
    <group
      ref={outer}
      position={position}
      onDoubleClick={(e) => {
        e.stopPropagation()
        onFocus?.(type)
      }}
    >
      <group ref={inner}>
        <PartStateContext.Provider value={{ selected, xray }}>
          {children}
        </PartStateContext.Provider>
      </group>
      {selected && type !== 'case' && <SelectionBox target={outer} />}
    </group>
  )
}
