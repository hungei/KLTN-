/**
 *SleevedCables.jsx — Custom Braided Modular Power Cables Aligned with New ATX Layout
 *
 * Connects:
 * 1. 24-Pin ATX Motherboard Header (world [-0.38 + 0.56 = +0.18, 0.38, -0.43]) -> Rubber Grommet at [0.30, 0.38, -0.48]
 * 2. 16-Pin 12VHPWR GPU Power Socket (world [-0.02, -0.02, +0.12]) -> PSU Shroud Grommet at [-0.08, -0.70, +0.12]
 * 3. Dual 8-Pin EPS CPU Power Headers (world [-0.82, 0.91, -0.43]) -> Top Grommet at [-0.82, 0.98, -0.48]
 */
import { useMemo } from 'react'
import * as THREE from 'three'

function BraidedWire({ points, radius = 0.0055, color = '#111622' }) {
  const geometry = useMemo(() => {
    const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)))
    return new THREE.TubeGeometry(curve, 24, radius, 8, false)
  }, [points, radius])

  return (
    <mesh geometry={geometry} castShadow>
      <meshStandardMaterial color={color} roughness={0.72} metalness={0.18} />
    </mesh>
  )
}

function CableComb({ position, rotation = [0, 0, 0], width = 0.10, height = 0.012, thickness = 0.008, isWhite = false }) {
  return (
    <group position={position} rotation={rotation}>
      <mesh>
        <boxGeometry args={[width, height, thickness]} />
        <meshStandardMaterial
          color={isWhite ? '#ffffff' : '#94a3b8'}
          metalness={0.85}
          roughness={0.15}
        />
      </mesh>
    </group>
  )
}

export default function SleevedCables({
  verticalGpu = false,
  hasGpu = true,
  isWhite = false,
}) {
  const wireColor = isWhite ? '#f8fafc' : '#0f172a'
  const altWireColor = isWhite ? '#cbd5e1' : '#1e293b'

  // 1. 24-Pin ATX Cable Bundle (aligned directly with the 24-pin header at X=0.135, Y=0.437, Z=-0.425)
  const atxWires = useMemo(() => {
    const wires = []
    for (let r = 0; r < 2; r++) {
      for (let c = 0; c < 8; c++) {
        const yOff = (c - 3.5) * 0.016
        const zOff = (r - 0.5) * 0.011
        wires.push({
          id: `atx-${r}-${c}`,
          points: [
            [0.132, 0.437 + yOff, -0.425 + zOff],
            [0.195, 0.437 + yOff * 0.95, -0.375 + zOff],
            [0.245, 0.437 + yOff * 0.9, -0.485 + zOff],
          ],
          color: (r + c) % 2 === 0 ? wireColor : altWireColor,
        })
      }
    }
    return wires
  }, [wireColor, altWireColor])

  // 2. 16-Pin 12VHPWR GPU Cable Bundle (curves cleanly around GPU front edge into rear shroud grommet)
  const gpuWires = useMemo(() => {
    if (!hasGpu) return []
    const wires = []
    const startX = 0.04
    const startY = verticalGpu ? -0.14 : -0.05
    const startZ = verticalGpu ? 0.06 : 0.14

    for (let r = 0; r < 2; r++) {
      for (let c = 0; c < 6; c++) {
        const xOff = (c - 2.5) * 0.012
        const zOff = (r - 0.5) * 0.010
        wires.push({
          id: `gpu-${r}-${c}`,
          points: [
            [startX + xOff, startY, startZ + zOff],
            [startX + xOff * 0.96, -0.32, startZ + 0.04 + zOff],
            [startX + xOff * 0.92, -0.58, -0.06 + zOff],
          ],
          color: c % 2 === 0 ? wireColor : altWireColor,
        })
      }
    }
    return wires
  }, [hasGpu, verticalGpu, wireColor, altWireColor])

  // 3. 8-Pin EPS CPU Power Cable Bundle (aligned with top-left 8-pin EPS socket at X=-0.68, Y=0.89, Z=-0.425)
  const epsWires = useMemo(() => {
    const wires = []
    for (let r = 0; r < 2; r++) {
      for (let c = 0; c < 4; c++) {
        const xOff = (c - 1.5) * 0.013
        const zOff = (r - 0.5) * 0.011
        wires.push({
          id: `eps-${r}-${c}`,
          points: [
            [-0.68 + xOff, 0.89, -0.425 + zOff],
            [-0.68 + xOff, 0.94, -0.39 + zOff],
            [-0.68 + xOff, 0.99, -0.485 + zOff],
          ],
          color: (r + c) % 2 === 0 ? wireColor : altWireColor,
        })
      }
    }
    return wires
  }, [wireColor, altWireColor])

  return (
    <group>
      {atxWires.map((w) => (
        <BraidedWire key={w.id} points={w.points} radius={0.0052} color={w.color} />
      ))}
      <CableComb position={[0.195, 0.437, -0.375]} rotation={[0, 0.2, Math.PI / 2]} width={0.13} isWhite={isWhite} />

      {hasGpu && (
        <group>
          {gpuWires.map((w) => (
            <BraidedWire key={w.id} points={w.points} radius={0.0048} color={w.color} />
          ))}
          <CableComb position={[0.04, -0.24, verticalGpu ? 0.09 : 0.17]} width={0.085} isWhite={isWhite} />
          <CableComb position={[0.04, -0.42, verticalGpu ? 0.06 : 0.09]} width={0.085} isWhite={isWhite} />
        </group>
      )}

      {epsWires.map((w) => (
        <BraidedWire key={w.id} points={w.points} radius={0.005} color={w.color} />
      ))}
    </group>
  )
}
