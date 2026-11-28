/**
 * GLBPartModel.jsx — High-Fidelity 3D Part Loader for PC Builder
 *
 * Professional 3D Model Pipeline:
 * - Loads industry-standard .glb/.gltf models with full PBR textures
 * - Automatically enables cast/receive shadows for realistic occlusions
 * - Maximizes texture anisotropy (16x) for razor-sharp details at glancing angles
 * - Syncs ARGB emissive strips/logos with dynamic PC RGB themes
 * - Provides graceful fallback to procedural meshes when model is not available
 * - Supports auto-centering, normalized bounding-box scaling, and hover highlights
 */
import { Suspense, useMemo, useState, useEffect, Component } from 'react'
import { useGLTF } from '@react-three/drei'
import { useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { RGB_THEMES } from '../../data/pc3dConfig'
import PartLabel from './PartLabel'

// Error boundary to catch any corrupted or 404 GLB models cleanly
class GLTFErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }
  static getDerivedStateFromError() {
    return { hasError: true }
  }
  componentDidCatch(err) {
    console.warn(`[GLBPartModel] Failed to load model "${this.props.url}":`, err)
  }
  render() {
    if (this.state.hasError) {
      return this.props.fallback || null
    }
    return this.props.children
  }
}

/**
 * Inner component that actually calls useGLTF
 */
function GLBModelInner({
  modelUrl,
  scale = [1, 1, 1],
  position = [0, 0, 0],
  rotation = [0, 0, 0],
  rgbThemeKey = 'solar_flare',
  rgbKeywords = ['rgb', 'led', 'glow', 'light', 'emissive', 'neon', 'strip'],
  autoCenter = false,
  normalizeSize = null, // e.g. target maximum dimension in meters
  onClick,
  onPointerOver,
  onPointerOut,
  label = null,
  metalnessBoost = 0.0,
  roughnessFactor = 1.0,
  ...props
}) {
  const { gl } = useThree()
  const { scene } = useGLTF(modelUrl)
  const [hovered, setHovered] = useState(false)
  const theme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.solar_flare

  // Deep clone scene so multiple instances don't collide
  const clonedScene = useMemo(() => {
    if (!scene) return null
    const clone = scene.clone(true)

    // Calculate bounding box for auto-center or auto-normalize
    const box = new THREE.Box3().setFromObject(clone)
    const size = new THREE.Vector3()
    const center = new THREE.Vector3()
    box.getSize(size)
    box.getCenter(center)

    if (autoCenter) {
      clone.position.x -= center.x
      clone.position.y -= center.y
      clone.position.z -= center.z
    }

    if (normalizeSize && normalizeSize > 0) {
      const maxDim = Math.max(size.x, size.y, size.z)
      if (maxDim > 0) {
        const factor = normalizeSize / maxDim
        clone.scale.multiplyScalar(factor)
      }
    }

    const maxAnisotropy = gl?.capabilities?.getMaxAnisotropy?.() || 16

    // Optimize materials, shadows & textures
    clone.traverse((child) => {
      if (child.isMesh) {
        child.castShadow = true
        child.receiveShadow = true

        const applyMaterialSharpness = (mat) => {
          if (!mat) return
          // Enhance all textures for maximum clarity
          ;['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap'].forEach((texKey) => {
            if (mat[texKey]) {
              mat[texKey].anisotropy = maxAnisotropy
              mat[texKey].needsUpdate = true
            }
          })

          if (metalnessBoost > 0 && mat.metalness !== undefined) {
            mat.metalness = Math.min(1.0, mat.metalness + metalnessBoost)
          }
          if (roughnessFactor !== 1.0 && mat.roughness !== undefined) {
            mat.roughness = Math.min(1.0, Math.max(0.05, mat.roughness * roughnessFactor))
          }

          // Check if this material or mesh is an RGB element
          const nameLower = (child.name + ' ' + (mat.name || '')).toLowerCase()
          const isRGB = rgbKeywords.some((kw) => nameLower.includes(kw.toLowerCase()))

          if (isRGB && theme) {
            mat.emissive = new THREE.Color(theme.primary)
            mat.emissiveIntensity = theme.intensity || 2.5
            mat.toneMapped = false // Ensure Bloom picks it up
          }
        }

        if (Array.isArray(child.material)) {
          child.material = child.material.map(m => m.clone())
          child.material.forEach(applyMaterialSharpness)
        } else if (child.material) {
          child.material = child.material.clone()
          applyMaterialSharpness(child.material)
        }
      }
    })

    return clone
  }, [scene, autoCenter, normalizeSize, gl, metalnessBoost, roughnessFactor])

  // Live RGB update without re-cloning scene
  useEffect(() => {
    if (!clonedScene || !theme) return
    clonedScene.traverse((child) => {
      if (child.isMesh && child.material) {
        const mats = Array.isArray(child.material) ? child.material : [child.material]
        mats.forEach((mat) => {
          const nameLower = (child.name + ' ' + (mat.name || '')).toLowerCase()
          const isRGB = rgbKeywords.some((kw) => nameLower.includes(kw.toLowerCase()))
          if (isRGB) {
            mat.emissive = new THREE.Color(theme.primary)
            mat.emissiveIntensity = theme.intensity || 2.5
            mat.toneMapped = false
          }
        })
      }
    })
  }, [clonedScene, theme, rgbKeywords])

  // Scale vector conversion
  const finalScale = useMemo(() => {
    if (typeof scale === 'number') return [scale, scale, scale]
    return scale
  }, [scale])

  if (!clonedScene) return null

  return (
    <group
      position={position}
      rotation={rotation}
      scale={finalScale}
      onClick={(e) => {
        e.stopPropagation()
        onClick?.(e)
      }}
      onPointerOver={(e) => {
        e.stopPropagation()
        setHovered(true)
        onPointerOver?.(e)
      }}
      onPointerOut={(e) => {
        e.stopPropagation()
        setHovered(false)
        onPointerOut?.(e)
      }}
      {...props}
    >
      <primitive object={clonedScene} />

      {/* Optional Interactive Part Label */}
      {label && <PartLabel label={label} visible={hovered} />}

      {/* Subtle highlight ring or box when hovered */}
      {hovered && (
        <mesh visible={false}>
          <boxGeometry args={[1, 1, 1]} />
          <meshBasicMaterial wireframe color="#38bdf8" />
        </mesh>
      )}
    </group>
  )
}

/**
 * Main GLBPartModel Component with Error Boundary and Suspense
 */
export default function GLBPartModel({
  modelUrl,
  fallback = null,
  ...rest
}) {
  if (!modelUrl) {
    return fallback
  }

  return (
    <GLTFErrorBoundary url={modelUrl} fallback={fallback}>
      <Suspense fallback={fallback}>
        <GLBModelInner modelUrl={modelUrl} {...rest} />
      </Suspense>
    </GLTFErrorBoundary>
  )
}

/**
 * Preload helper for snappy asset loading
 */
export function preloadGLBModel(url) {
  if (url) {
    try {
      useGLTF.preload(url)
    } catch {
      // Ignore preload issues
    }
  }
}
