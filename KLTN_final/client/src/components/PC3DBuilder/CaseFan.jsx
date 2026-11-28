/**
 * CaseFan.jsx — Real 3D Gaming PC Fan (/models/real/computer_cooler_pc_fan.glb)
 *
 * Key Realism Guarantees:
 * - Loads the real 3D PC Fan GLB model from mohinhAI (/models/real/computer_cooler_pc_fan.glb)
 * - Preserves 100% of the fan's baked PBR texture without flooding the entire fan body with solid orange emissive color
 * - Subtle thin inner ARGB halo ring inside the fan frame synced with the selected RGB theme
 */
import { Suspense, useMemo, useRef, Component } from 'react'
import { useGLTF } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { RGB_THEMES } from '../../data/pc3dConfig'

class FanErrorBoundary extends Component {
  state = { hasError: false }
  static getDerivedStateFromError() { return { hasError: true } }
  componentDidCatch(err) { console.warn('[CaseFan] Falling back to procedural fan:', err) }
  render() {
    return this.state.hasError ? this.props.fallback : this.props.children
  }
}

/** Real Photorealistic 3D PC Fan GLB Model */
function RealFanGLB({
  size = 0.44,
  frameColor = '#141720',
  isWhite = false,
  rgb = true,
  rgbThemeKey = 'cyberpunk',
}) {
  const { scene } = useGLTF('/models/real/computer_cooler_pc_fan.glb')
  const theme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.cyberpunk
  const whiteMode = isWhite || frameColor?.toLowerCase()?.startsWith('#f') || frameColor === 'white'

  const fanGroup = useMemo(() => {
    const clone = scene.clone(true)

    clone.traverse((child) => {
      if (child.isMesh && child.material) {
        const m = child.material.clone()
        child.castShadow = true
        child.receiveShadow = true
        // Preserve authentic baked PBR texture of computer_cooler_pc_fan.glb!
        // NEVER set m.emissive to theme.primary on the whole fan mesh (which previously turned the fan into solid orange plastic).
        m.color = new THREE.Color(whiteMode ? '#f1f5f9' : '#ffffff')
        m.roughness = 0.42
        m.metalness = 0.22
        m.emissive = new THREE.Color('#000000')
        m.emissiveIntensity = 0
        child.material = m
      }
    })

    clone.updateMatrixWorld(true)
    const box = new THREE.Box3().setFromObject(clone)
    const center = box.getCenter(new THREE.Vector3())
    const sizeVec = box.getSize(new THREE.Vector3())

    clone.position.set(-center.x, -center.y, -center.z)

    const group = new THREE.Group()
    group.add(clone)

    // In computer_cooler_pc_fan.glb, the fan face is in X-Z and thickness is in Y
    // Rotate so thickness is along Z and the fan face is in X-Y
    const isYThickness = sizeVec.y < sizeVec.x && sizeVec.y < sizeVec.z
    if (isYThickness) {
      group.rotation.x = Math.PI / 2
    }

    const faceDim = Math.max(sizeVec.x, isYThickness ? sizeVec.z : sizeVec.y)
    const scaleFactor = faceDim > 0 ? size / faceDim : 1
    group.scale.set(scaleFactor, scaleFactor, scaleFactor)

    return group
  }, [scene, whiteMode, size])

  return (
    <group>
      <primitive object={fanGroup} />
      {/* Subtle thin inner ARGB halo ring inside the fan frame (does not tint the fan body) */}
      {rgb && theme?.intensity > 0 && (
        <mesh position={[0, 0, 0.012]}>
          <torusGeometry args={[size * 0.41, size * 0.011, 12, 48]} />
          <meshStandardMaterial
            color={theme.primary}
            emissive={theme.primary}
            emissiveIntensity={theme.intensity * 0.75}
            toneMapped={false}
          />
        </mesh>
      )}
    </group>
  )
}

/** Procedural Fallback Fan */
function ProceduralFanFallback({
  size = 0.44,
  speed = 4.2,
  rgb = true,
  rgbThemeKey = 'cyberpunk',
  frameColor = '#141720',
  isWhite = false,
}) {
  const rotorRef = useRef()
  const theme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.cyberpunk
  const whiteMode = isWhite || frameColor.toLowerCase().startsWith('#f') || frameColor === 'white'
  const R = size * 0.46
  const hubR = size * 0.165
  const depth = size * 0.18

  useFrame((_, delta) => {
    if (rotorRef.current && speed > 0) {
      rotorRef.current.rotation.z += delta * speed
    }
  })

  const bodyColor = whiteMode ? '#e2e8f0' : '#141824'

  return (
    <group>
      <mesh rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[R * 0.98, R * 0.96, depth, 36, 1, true]} />
        <meshStandardMaterial color={bodyColor} roughness={0.35} metalness={0.2} side={THREE.DoubleSide} />
      </mesh>
      {rgb && theme?.intensity > 0 && (
        <mesh position={[0, 0, 0.01]}>
          <torusGeometry args={[R * 0.92, size * 0.012, 12, 48]} />
          <meshStandardMaterial color={theme.primary} emissive={theme.primary} emissiveIntensity={theme.intensity * 0.75} toneMapped={false} />
        </mesh>
      )}
      <group ref={rotorRef}>
        <mesh rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[hubR, hubR, depth * 0.65, 24]} />
          <meshStandardMaterial color={bodyColor} roughness={0.25} metalness={0.4} />
        </mesh>
      </group>
    </group>
  )
}

export default function CaseFan({
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  size = 0.44,
  speed = 4.2,
  rgb = true,
  rgbThemeKey = 'cyberpunk',
  frameColor = '#141720',
  isWhite = false,
}) {
  return (
    <group position={position} rotation={rotation}>
      <FanErrorBoundary
        fallback={
          <ProceduralFanFallback
            size={size}
            speed={speed}
            rgb={rgb}
            rgbThemeKey={rgbThemeKey}
            frameColor={frameColor}
            isWhite={isWhite}
          />
        }
      >
        <Suspense
          fallback={
            <ProceduralFanFallback
              size={size}
              speed={speed}
              rgb={rgb}
              rgbThemeKey={rgbThemeKey}
              frameColor={frameColor}
              isWhite={isWhite}
            />
          }
        >
          <RealFanGLB
            size={size}
            frameColor={frameColor}
            isWhite={isWhite}
            rgb={rgb}
            rgbThemeKey={rgbThemeKey}
          />
        </Suspense>
      </FanErrorBoundary>
    </group>
  )
}

try {
  useGLTF.preload('/models/real/computer_cooler_pc_fan.glb')
} catch {
  // ignore in non-browser env
}
