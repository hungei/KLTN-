/**
 * CaseModel.jsx — Real GLB PC Gaming Cases from mohinhAI (/models/real/*)
 *
 * Anatomically Calibrated Features:
 * - Loads real NZXT Flow mid-tower GLB (/models/real/nzxt_type_pc_case_fully_functional_and__free.glb),
 *   Lian Li O11 Dynamic (/models/real/lain_li_pc_case.glb),
 *   Fractal Design Meshify C (/models/real/fractal_design._meshify_c__-__pc_case.glb),
 *   and showcase builds (dream_computer_setup.glb, custom_gaming_pc_fbx_file.glb, gaming_desktop_pc.glb).
 * - Front intake 120mm fans aligned inside the exact upper (Y=0.61, Z=0.02) and lower (Y=-0.13, Z=0.02)
 *   bracket openings of the NZXT chassis (never clipping the horizontal divider bar at Y=0.25!).
 * - Rear exhaust 120mm fan centered on the rear honeycomb grille at [-1.04, 0.62, 0.16].
 */
import { Suspense, useMemo, useState, Component } from 'react'
import { useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import CaseFan from './CaseFan.jsx'
import PartLabel from './PartLabel.jsx'
import FitGLB from './FitGLB.jsx'
import { pickRealSpec } from '../../data/realModels.js'

const COLOR_MAP = {
  white: '#f8fafc',
  black: '#141820',
  titanium: '#334155',
  blue: '#0284c7',
  red: '#dc2626',
}

class CaseBoundary extends Component {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch(err) { console.warn('[CaseModel] Failed to load GLB case:', err) }
  render() { return this.state.failed ? this.props.fallback : this.props.children }
}

function RealNZXTCase({
  caseColor = 'white',
  isWhite = false,
  showGlass = true,
  rgbThemeKey = 'cyberpunk',
  explode = 0,
}) {
  const { scene } = useGLTF('/models/real/nzxt_type_pc_case_fully_functional_and__free.glb')
  const effectiveHex = COLOR_MAP[caseColor] || (isWhite ? '#f8fafc' : '#141820')
  const isWhiteEffective = caseColor === 'white'

  const { inner, glassMesh, outerMesh } = useMemo(() => {
    const clone = scene.clone(true)
    let glass = null
    let outer = null

    clone.traverse((child) => {
      if (child.isMesh) {
        if (child.geometry && !child.geometry.boundingSphere) child.geometry.computeBoundingSphere()
        const r = child.geometry?.boundingSphere?.radius ?? 1
        child.castShadow = r > 0.15
        child.receiveShadow = true
        const mat = child.material
        const matName = (mat?.name || '').toLowerCase()
        const meshName = (child.name || '').toLowerCase()
        const c = child.material.clone()
        ;['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap'].forEach((k) => {
          if (c[k]) {
            c[k].anisotropy = 16
            c[k].needsUpdate = true
          }
        })

        if (matName.includes('windows') || meshName === 'object_2') {
          glass = child
          c.color = new THREE.Color('#0b1220')
          c.opacity = 0.14
          c.transparent = true
          c.roughness = 0.04
          c.metalness = 0.6
          c.envMapIntensity = 1.6
          c.depthWrite = false
        } else if (matName.includes('caseout') || meshName === 'object_5') {
          outer = child
          c.color = new THREE.Color(effectiveHex)
          c.metalness = Math.max(c.metalness ?? 0.8, 0.75)
          c.roughness = Math.min(c.roughness ?? 0.28, 0.35)
        } else {
          // Preserve 100% of baked PBR textures and perforated honeycomb alpha cutouts
          c.color = new THREE.Color('#ffffff')
          c.roughness = Math.min(c.roughness ?? 0.5, 0.45)
          c.metalness = Math.max(c.metalness ?? 0.3, 0.35)
        }
        child.material = c
      }
    })

    const group = new THREE.Group()
    clone.position.set(0.8934, -12.1355, 9.0857)
    group.add(clone)
    group.rotation.set(0, Math.PI, 0)
    const scale = 2.45 / 47.78
    group.scale.set(scale, scale, scale)

    return { inner: group, glassMesh: glass, outerMesh: outer }
  }, [scene, effectiveHex])

  if (glassMesh) {
    glassMesh.visible = showGlass
    glassMesh.position.z = explode * 0.70
  }

  if (outerMesh && outerMesh.material) {
    outerMesh.material.color.set(effectiveHex)
  }

  return (
    <group position={[0, -0.05, 0]}>
      <primitive object={inner} />

      {/* Front Intake Fans: Centered inside Upper (Y=0.61) and Lower (Y=-0.13) bracket openings at X=0.83, Z=0.02 (clearing the divider bar at Y=0.25) */}
      <group position={[0.83 + explode * 0.45, 0.61, 0.02]} rotation={[0, Math.PI / 2, 0]}>
        <CaseFan rgbThemeKey={rgbThemeKey} size={0.42} isWhite={isWhiteEffective} />
      </group>
      <group position={[0.83 + explode * 0.45, -0.13, 0.02]} rotation={[0, Math.PI / 2, 0]}>
        <CaseFan rgbThemeKey={rgbThemeKey} size={0.42} isWhite={isWhiteEffective} />
      </group>

      {/* Rear Exhaust Fan: Centered on the rear honeycomb grille at X=-1.04, Y=0.62, Z=0.16 */}
      <group position={[-1.04 - explode * 0.40, 0.62, 0.16]} rotation={[0, Math.PI / 2, 0]}>
        <CaseFan rgbThemeKey={rgbThemeKey} size={0.42} isWhite={isWhiteEffective} />
      </group>
    </group>
  )
}

function ProceduralCaseFallback({ isWhite, showGlass }) {
  const W = 2.2, H = 2.45, D = 1.25
  const bodyColor = isWhite ? '#f1f5f9' : '#111827'
  return (
    <group position={[0, -0.05, 0]}>
      <mesh position={[0, H / 2 - 0.02, 0]}>
        <boxGeometry args={[W, 0.04, D]} />
        <meshStandardMaterial color={bodyColor} metalness={0.7} roughness={0.3} />
      </mesh>
      <mesh position={[0, -H / 2 + 0.02, 0]}>
        <boxGeometry args={[W, 0.04, D]} />
        <meshStandardMaterial color={bodyColor} metalness={0.7} roughness={0.3} />
      </mesh>
      <mesh position={[-W / 2 + 0.02, 0, 0]}>
        <boxGeometry args={[0.04, H, D]} />
        <meshStandardMaterial color={bodyColor} metalness={0.7} roughness={0.3} />
      </mesh>
      {showGlass && (
        <mesh position={[0, 0, D / 2 - 0.01]}>
          <boxGeometry args={[W * 0.98, H * 0.96, 0.015]} />
          <meshPhysicalMaterial color="#1e293b" opacity={0.16} transparent roughness={0.05} metalness={0.5} />
        </mesh>
      )}
    </group>
  )
}

export default function CaseModel({
  data,
  caseColor = 'white',
  showGlass = true,
  rgbThemeKey = 'cyberpunk',
  explode = 0,
  onClick,
  children
}) {
  const [hovered, setHovered] = useState(false)
  const isWhite = caseColor === 'white'
  const spec = pickRealSpec('case', data)
  const isNonNzxtSpec = spec && spec.id !== 'nzxt_h5'

  return (
    <group
      onPointerOver={(e) => { e.stopPropagation(); setHovered(true) }}
      onPointerOut={() => setHovered(false)}
      onClick={(e) => { e.stopPropagation(); onClick?.() }}
    >
      <CaseBoundary fallback={<ProceduralCaseFallback isWhite={isWhite} showGlass={showGlass} rgbThemeKey={rgbThemeKey} />}>
        <Suspense fallback={<ProceduralCaseFallback isWhite={isWhite} showGlass={showGlass} rgbThemeKey={rgbThemeKey} />}>
          {isNonNzxtSpec ? (
            <group position={[0, -0.05, 0]}>
              <FitGLB spec={spec} hovered={hovered} rgbThemeKey={rgbThemeKey} explode={explode} />
            </group>
          ) : (
            <RealNZXTCase
              caseColor={caseColor}
              isWhite={isWhite}
              showGlass={showGlass}
              rgbThemeKey={rgbThemeKey}
              explode={explode}
              hovered={hovered}
            />
          )}
        </Suspense>
      </CaseBoundary>

      {children}

      {hovered && (
        <PartLabel
          name={spec?.label || data?.name || 'Vỏ Case Gaming'}
          price={data?.price}
          position={[0, 1.35, 0]}
        />
      )}
    </group>
  )
}

// Chỉ tải mô hình 3D theo yêu cầu (On-demand loading) khi người dùng mở trang PC Builder 3D,
// tránh tải ngầm 80MB+ file GLB trên các trang khác của hệ thống.
