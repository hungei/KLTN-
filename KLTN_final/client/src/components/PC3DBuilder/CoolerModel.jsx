/**
 * CoolerModel.jsx — Real 3D AIO Liquid Cooler & Air Tower GLB Models from mohinhAI
 *
 * Key Realism Guarantees:
 * - For Air Tower Coolers: Loads real GLB models via RealPart (hyper_212_spectrum.glb, cooler_master_cpu_cooler.glb, cooler_rbg.glb, pc_cooler_2.glb, pc_cooler.glb).
 * - For AIO Liquid Coolers: Loads the REAL 19.7MB /models/real/corsair_h150i_elitie_cpu_liquid_cooler.glb model,
 *   placing its real Corsair iCUE Pump Block on the CPU socket and its real 360mm Radiator + Fin Array + 3 Real Corsair Fans
 *   horizontally under the top case roof ceiling, connected by smooth braided coolant tubes.
 */
import { useMemo, useState, Suspense, Component } from 'react'
import { useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import { RGB_THEMES } from '../../data/pc3dConfig'
import { getPanoramicAioTexture } from '../../utils/pcTextures'
import PartLabel from './PartLabel.jsx'
import RealPart from './RealPart.jsx'
import { pickRealSpec } from '../../data/realModels.js'

const PUMP_NODES = new Set([
  'Cube.011_35', 'Cube.012_38', 'Cylinder.002_39', 'Cube.015_40',
  'Cylinder.004_41', 'Cylinder.006_42', 'Cube.018_43', 'Cylinder.005_44',
  'Cylinder.007_45', 'Cube.019_46', 'Curve.001_61'
])
const HOSE_NODES = new Set(['BezierCurve.002_18', 'BezierCurve.003_19'])

class AioErrorBoundary extends Component {
  state = { hasError: false }
  static getDerivedStateFromError() { return { hasError: true } }
  componentDidCatch(err) { console.warn('[CoolerModel] AIO GLB load error:', err) }
  render() { return this.state.hasError ? null : this.props.children }
}

/** Smooth Curved Braided Coolant Hose */
function BraidedHose({ points, radius = 0.017, color = '#0a0e16' }) {
  const geometry = useMemo(() => {
    const curve = new THREE.CatmullRomCurve3(points.map(p => new THREE.Vector3(...p)))
    return new THREE.TubeGeometry(curve, 36, radius, 12, false)
  }, [points, radius])

  return (
    <mesh geometry={geometry} castShadow>
      <meshStandardMaterial color={color} roughness={0.78} metalness={0.18} />
    </mesh>
  )
}

/** Tryx Panorama 6.5" Curved AMOLED Screen Overlay when Panorama AIO is selected */
function TryxPanoramaPumpBlock({ rgbThemeKey = 'cyberpunk', isWhite = false }) {
  const theme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.cyberpunk
  const screenTexture = useMemo(() => getPanoramicAioTexture(theme, 27), [theme])
  const housingColor = isWhite ? '#f8fafc' : '#0e1218'
  const bezelColor = isWhite ? '#cbd5e1' : '#1e2430'

  return (
    <group position={[0.04, 0, 0.09]}>
      <mesh position={[-0.04, 0, -0.075]}>
        <boxGeometry args={[0.24, 0.24, 0.014]} />
        <meshStandardMaterial color="#c47a0a" metalness={0.96} roughness={0.08} />
      </mesh>
      <group position={[0, 0, 0.02]}>
        <mesh>
          <boxGeometry args={[0.52, 0.24, 0.042]} />
          <meshStandardMaterial color={housingColor} metalness={0.88} roughness={0.16} />
        </mesh>
        <mesh position={[0, 0, 0.021]}>
          <boxGeometry args={[0.50, 0.22, 0.004]} />
          <meshStandardMaterial color={bezelColor} metalness={0.95} roughness={0.08} />
        </mesh>
        <mesh position={[0, 0, 0.024]}>
          <planeGeometry args={[0.48, 0.20]} />
          <meshStandardMaterial
            map={screenTexture}
            emissive="#ffffff"
            emissiveMap={screenTexture}
            emissiveIntensity={1.15}
            toneMapped={false}
            metalness={0.08}
            roughness={0.12}
          />
        </mesh>
      </group>
    </group>
  )
}

/** Clean, Centered PBR AIO Pump Block resting flush on the CPU IHS with 2 rotary 90° hose fittings */
function StandardAioPumpBlock({ rgbThemeKey = 'cyberpunk', isWhite = false }) {
  const theme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.cyberpunk
  const bodyColor = isWhite ? '#f1f5f9' : '#111622'
  const capColor = isWhite ? '#e2e8f0' : '#0a0e16'
  const fittingColor = isWhite ? '#cbd5e1' : '#334155'

  return (
    <group position={[0, 0, 0.01]}>
      {/* Copper coldplate flush on CPU IHS */}
      <mesh position={[0, 0, 0.008]} castShadow receiveShadow>
        <boxGeometry args={[0.24, 0.24, 0.016]} />
        <meshStandardMaterial color="#b87333" metalness={0.92} roughness={0.22} />
      </mesh>
      {/* Main CNC aluminum pump housing */}
      <mesh position={[0, 0, 0.052]} castShadow receiveShadow>
        <boxGeometry args={[0.22, 0.22, 0.076]} />
        <meshStandardMaterial color={bodyColor} metalness={0.55} roughness={0.28} />
      </mesh>
      {/* Glossy infinity mirror face cap */}
      <mesh position={[0, 0, 0.092]}>
        <boxGeometry args={[0.19, 0.19, 0.008]} />
        <meshStandardMaterial color={capColor} metalness={0.85} roughness={0.12} />
      </mesh>
      {/* Synchronized ARGB Ring */}
      <mesh position={[0, 0, 0.097]}>
        <ringGeometry args={[0.055, 0.072, 32]} />
        <meshStandardMaterial
          color={theme.primary}
          emissive={theme.primary}
          emissiveIntensity={Math.max(0.8, theme.intensity * 0.9)}
          toneMapped={false}
        />
      </mesh>
      {/* Center emblem pip */}
      <mesh position={[0, 0, 0.097]}>
        <circleGeometry args={[0.022, 24]} />
        <meshStandardMaterial
          color={theme.secondary || theme.primary}
          emissive={theme.secondary || theme.primary}
          emissiveIntensity={Math.max(0.6, theme.intensity * 0.6)}
          toneMapped={false}
        />
      </mesh>
      {/* Two 90-degree rotary barb fittings on the right side matching tube1/tube2 start points [0.11, ±0.035, 0.09] */}
      <mesh position={[0.105, 0.035, 0.068]} rotation={[0, 0, Math.PI / 2]} castShadow>
        <cylinderGeometry args={[0.021, 0.021, 0.042, 16]} />
        <meshStandardMaterial color={fittingColor} metalness={0.85} roughness={0.25} />
      </mesh>
      <mesh position={[0.105, -0.035, 0.068]} rotation={[0, 0, Math.PI / 2]} castShadow>
        <cylinderGeometry args={[0.021, 0.021, 0.042, 16]} />
        <meshStandardMaterial color={fittingColor} metalness={0.85} roughness={0.25} />
      </mesh>
    </group>
  )
}

/**
 * Real Corsair iCUE H150i Elite 360mm AIO Liquid Cooler loaded directly from
 * /models/real/corsair_h150i_elitie_cpu_liquid_cooler.glb
 */
function RealCorsairH150iAIO({
  rgbThemeKey = 'cyberpunk',
  isWhite = false,
  isPanorama = false,
  explode = 0,
}) {
  const { scene } = useGLTF('/models/real/corsair_h150i_elitie_cpu_liquid_cooler.glb')
  const theme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.cyberpunk

  const { pumpGroup, radGroup } = useMemo(() => {
    const rootChildren = scene.children?.[0]?.children?.[0]?.children || []

    // 1. Build Real Pump Block sub-assembly from corsair_h150i_elitie_cpu_liquid_cooler.glb
    const pumpClone = scene.clone(true)
    const pumpRoot = pumpClone.children?.[0]?.children?.[0]
    if (pumpRoot) {
      pumpRoot.children.forEach((n) => {
        n.visible = PUMP_NODES.has(n.name)
      })
    }
    pumpClone.traverse((o) => {
      if (!o.isMesh || !o.material) return
      o.castShadow = true
      o.receiveShadow = true
      const m = o.material.clone()
      ;['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap'].forEach((k) => {
        if (m[k]) {
          m[k].anisotropy = 16
          m[k].needsUpdate = true
        }
      })
      if (!isWhite && m.name === 'white') {
        m.color = new THREE.Color('#1e293b')
      }
      if (m.name === 'SVGMat.001' || m.name === 'Material.002') {
        m.emissive = new THREE.Color(theme.primary)
        m.emissiveIntensity = theme.intensity * 0.45
      }
      o.material = m
    })
    // Pump native bounds: min=[-0.269, -0.467, 0.794], max=[0.202, 0.297, 1.556], center=[-0.034, -0.085, 1.175]
    // Anchor coldplate at X=-0.269, center Y=-0.085, center Z=1.175
    pumpClone.position.set(0.269, 0.085, -1.175)
    const pWrapper = new THREE.Group()
    pWrapper.add(pumpClone)
    // Rotate -90 deg around Y so +X pump face (with Corsair logo) points towards +Z viewer, coldplate (-X) rests at Z=0 on CPU
    pWrapper.rotation.set(0, -Math.PI / 2, 0)
    const pScale = 0.36 / 0.764
    pWrapper.scale.set(pScale, pScale, pScale)

    // 2. Build Real 360mm Radiator + Fin Array + 3 Corsair Fans sub-assembly
    const radClone = scene.clone(true)
    const radRoot = radClone.children?.[0]?.children?.[0]
    if (radRoot) {
      radRoot.children.forEach((n) => {
        n.visible = !PUMP_NODES.has(n.name) && !HOSE_NODES.has(n.name)
      })
    }
    radClone.traverse((o) => {
      if (!o.isMesh || !o.material) return
      if (o.geometry && !o.geometry.boundingSphere) o.geometry.computeBoundingSphere()
      const r = o.geometry?.boundingSphere?.radius ?? 1
      o.castShadow = r > 0.12
      o.receiveShadow = true
      const m = o.material.clone()
      // Allow dark or white colorway while preserving Corsair hub logo decals (CRSR.D-e6f23eef)
      if (!isWhite && (m.name === 'white' || m.name === 'gray_plastic')) {
        m.color = new THREE.Color(m.name === 'white' ? '#1e2430' : '#111622')
      }
      o.material = m
    })
    // Radiator+Fans native bounds: min=[-0.820, -0.290, -1.886], max=[-0.295, 0.979, 2.295], center=[-0.5575, 0.3445, 0.2045], length=4.182
    radClone.position.set(0.5575, -0.3445, -0.2045)
    const rInner = new THREE.Group()
    rInner.add(radClone)
    // Rotate -90 deg around Z then -90 deg around Y: maps (x, y, z) -> (-z, -x, y)
    // Native +X (3 Corsair fan faces) points DOWN (-Y) into the case; native -Z (barb fittings) points to +X (front of case)
    rInner.rotation.set(0, 0, -Math.PI / 2)
    const rWrapper = new THREE.Group()
    rWrapper.add(rInner)
    rWrapper.rotation.set(0, -Math.PI / 2, 0)
    const rScale = 1.40 / 4.182
    rWrapper.scale.set(rScale, rScale, rScale)

    return { pumpGroup: pWrapper, radGroup: rWrapper }
  }, [scene, isWhite, theme])

  // CPU cooler PartShell sits on MB_POSITION Z = -0.37 (+0.040 = -0.33).
  // Placing radGroup at local [0.16, 0.50, 0.28] centers it cleanly under the top case ceiling (world Z ≈ -0.05).
  const radLocalPos = [0.16, 0.50, 0.28 - explode * 0.20]

  // Route braided coolant hoses cleanly FROM the pump rotary barb fittings ([0.11, ±0.035, 0.075])
  // and IN FRONT OF the RAM sticks (Z >= 0.28 over X ∈ [0.22..0.48]) up to the radiator barbs.
  const tube1Points = [
    [0.11,  0.035, 0.075 + explode * 0.25],
    [0.24,  0.09 + explode * 0.10, 0.28 + explode * 0.20],
    [0.48,  0.22 + explode * 0.18, 0.35 + explode * 0.12],
    [0.70,  0.37 + explode * 0.28, 0.36 + explode * 0.06],
    [radLocalPos[0] + 0.66, radLocalPos[1] - 0.03, radLocalPos[2] + 0.08],
  ]
  const tube2Points = [
    [0.11, -0.035, 0.075 + explode * 0.25],
    [0.26,  0.01 + explode * 0.10, 0.31 + explode * 0.20],
    [0.52,  0.17 + explode * 0.18, 0.37 + explode * 0.12],
    [0.73,  0.34 + explode * 0.28, 0.30 + explode * 0.06],
    [radLocalPos[0] + 0.66, radLocalPos[1] - 0.03, radLocalPos[2] - 0.08],
  ]

  const hoseColor = isWhite ? '#e2e8f0' : '#0b0f17'

  return (
    <group>
      {/* Pump Block centered flush on CPU Socket with rotary fittings matching hoses */}
      <group position={[0, 0, explode * 0.25]}>
        {isPanorama ? (
          <TryxPanoramaPumpBlock rgbThemeKey={rgbThemeKey} isWhite={isWhite} />
        ) : (
          <StandardAioPumpBlock rgbThemeKey={rgbThemeKey} isWhite={isWhite} />
        )}
      </group>

      {/* Top 360mm Radiator + Fin Array + 3 Real Corsair Fans */}
      <group position={radLocalPos}>
        <primitive object={radGroup} />
      </group>

      {/* Braided Coolant Hoses connecting CPU Pump to Radiator Barbs */}
      <BraidedHose points={tube1Points} radius={0.017} color={hoseColor} />
      <BraidedHose points={tube2Points} radius={0.017} color={hoseColor} />
    </group>
  )
}

export default function CoolerModel({
  data,
  rgbThemeKey = 'cyberpunk',
  explode = 0,
  onClick
}) {
  const [hovered, setHovered] = useState(false)
  const spec = pickRealSpec('cpu_cooler', data)

  if (spec) {
    return <RealPart spec={spec} data={data} rgbThemeKey={rgbThemeKey} onClick={onClick} labelPos={[0, 0.2, 0.7]} />
  }

  const name = (data?.name || '').toUpperCase()
  const isWhite = name.includes('WHITE') || name.includes('TRẮNG') || (data?.specs?.color || '').toLowerCase().includes('white')
  const isPanorama = /panorama|tryx/i.test(name)

  return (
    <group
      onPointerOver={(e) => { e.stopPropagation(); setHovered(true) }}
      onPointerOut={() => setHovered(false)}
      onClick={(e) => { e.stopPropagation(); onClick?.() }}
    >
      <AioErrorBoundary>
        <Suspense fallback={null}>
          <RealCorsairH150iAIO
            rgbThemeKey={rgbThemeKey}
            isWhite={isWhite}
            isPanorama={isPanorama}
            explode={explode}
          />
        </Suspense>
      </AioErrorBoundary>

      {hovered && data && (
        <PartLabel
          name={data.name || 'Tản nhiệt nước AIO 360mm'}
          price={data.price}
          position={[0, 0.45, 0.4]}
        />
      )}
    </group>
  )
}

// Chỉ tải mô hình 3D tản nhiệt khi được chọn trong phòng máy 3D (On-demand loading)
