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

  // 1. 24-Pin ATX Cable Bundle
  const atxWires = useMemo(() => {
    const wires = []
    for (let r = 0; r < 2; r++) {
      for (let c = 0; c < 8; c++) {
        const yOff = (c - 3.5) * 0.016
        const zOff = (r - 0.5) * 0.012
        wires.push({
          id: `atx-${r}-${c}`,
          points: [
            [0.18, 0.38 + yOff, -0.43 + zOff],
            [0.25, 0.38 + yOff * 0.95, -0.37 + zOff],
            [0.31, 0.38 + yOff * 0.9, -0.48 + zOff],
          ],
          color: (r + c) % 2 === 0 ? wireColor : altWireColor,
        })
      }
    }
    return wires
  }, [wireColor, altWireColor])

  // 2. 16-Pin 12VHPWR GPU Cable Bundle
  const gpuWires = useMemo(() => {
    if (!hasGpu) return []
    const wires = []
    const startX = 0.08
    const startY = verticalGpu ? -0.14 : -0.12
    const startZ = verticalGpu ? 0.05 : 0.12

    for (let r = 0; r < 2; r++) {
      for (let c = 0; c < 6; c++) {
        const xOff = (c - 2.5) * 0.013
        const zOff = (r - 0.5) * 0.012
        wires.push({
          id: `gpu-${r}-${c}`,
          points: [
            [startX + xOff, startY, startZ + zOff],
            [startX + xOff * 0.95, -0.38, startZ + 0.05 + zOff],
            [-0.06 + xOff * 0.9, -0.71, 0.12 + zOff],
          ],
          color: c % 2 === 0 ? wireColor : altWireColor,
        })
      }
    }
    return wires
  }, [hasGpu, verticalGpu, wireColor, altWireColor])

  // 3. 8-Pin EPS CPU Power Cable Bundle
  const epsWires = useMemo(() => {
    const wires = []
    for (let r = 0; r < 2; r++) {
      for (let c = 0; c < 4; c++) {
        const xOff = (c - 1.5) * 0.013
        const zOff = (r - 0.5) * 0.012
        wires.push({
          id: `eps-${r}-${c}`,
          points: [
            [-0.82 + xOff, 0.91, -0.43 + zOff],
            [-0.82 + xOff, 0.95, -0.39 + zOff],
            [-0.82 + xOff, 0.99, -0.48 + zOff],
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
        <BraidedWire key={w.id} points={w.points} radius={0.0055} color={w.color} />
      ))}
      <CableComb position={[0.25, 0.38, -0.37]} rotation={[0, 0.2, Math.PI / 2]} width={0.13} isWhite={isWhite} />

      {hasGpu && (
        <group>
          {gpuWires.map((w) => (
            <BraidedWire key={w.id} points={w.points} radius={0.005} color={w.color} />
          ))}
          <CableComb position={[0.05, -0.28, verticalGpu ? 0.09 : 0.16]} width={0.09} isWhite={isWhite} />
          <CableComb position={[0.0, -0.50, verticalGpu ? 0.10 : 0.15]} width={0.09} isWhite={isWhite} />
        </group>
      )}

      {epsWires.map((w) => (
        <BraidedWire key={w.id} points={w.points} radius={0.005} color={w.color} />
      ))}
    </group>
  )
}
