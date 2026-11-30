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
    const measure = () => {
      if (!target.current) return
      const box = new THREE.Box3().setFromObject(target.current)
      if (!box.isEmpty()) {
        const size = new THREE.Vector3()
        const center = new THREE.Vector3()
        const worldScale = new THREE.Vector3(1, 1, 1)
        box.getSize(size)
        box.getCenter(center)
        target.current.getWorldScale(worldScale)
        if (worldScale.x > 0 && worldScale.y > 0 && worldScale.z > 0) {
          size.divide(worldScale)
        }
        target.current.worldToLocal(center)
        boxRef.current = { size, center }
        if (lines.current) {
          lines.current.visible = true
          lines.current.position.copy(center)
          lines.current.scale.set(size.x + 0.03, size.y + 0.03, size.z + 0.03)
        }
      }
    }
    const t1 = setTimeout(measure, 40)
    const t2 = setTimeout(measure, 240)
    return () => {
      clearTimeout(t1)
      clearTimeout(t2)
    }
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
  const contentRef = useRef()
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
    const dropDiff = Math.abs(drop.current)
    const expDiff = Math.abs(explode - exp.current)
    if (dropDiff < 0.001 && expDiff < 0.001) return

    const k = 1 - Math.exp(-8 * Math.min(dt, 0.05))
    drop.current = dropDiff < 0.0015 ? 0 : drop.current + (0 - drop.current) * k
    exp.current = expDiff < 0.0015 ? explode : exp.current + (explode - exp.current) * k

    inner.current.position.set(
      explodeVec[0] * exp.current + dropVec[0] * drop.current,
      explodeVec[1] * exp.current + dropVec[1] * drop.current,
      explodeVec[2] * exp.current + dropVec[2] * drop.current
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
        <group ref={contentRef}>
          <PartStateContext.Provider value={{ selected, xray }}>
            {children}
          </PartStateContext.Provider>
        </group>
        {selected && type !== 'case' && <SelectionBox target={contentRef} />}
      </group>
    </group>
  )
}
