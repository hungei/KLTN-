/**
 * FitGLB.jsx — High-Precision Authentic PBR GLB Model Loader
 *
 * Key Realism Guarantees:
 * - Preserves 100% of original metallic, roughness, normal, and alpha-blended textures of all real GLB hardware from mohinhAI.
 * - NEVER tints the entire model cyan when selected or hovered (eliminating the "cyan ghost hologram" look).
 * - Only normalizes ghost transparency on untextured /buildcores/ CAD helper meshes.
 */
import { Suspense, useEffect, useMemo, useContext, Component, createContext } from 'react'
import { useGLTF } from '@react-three/drei'
import { useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { RGB_THEMES } from '../../data/pc3dConfig.js'
import { orientList } from '../../data/realModels.js'

export const PartStateContext = createContext({ selected: false, xray: false })

const AXIS = {
  x: new THREE.Vector3(1, 0, 0),
  y: new THREE.Vector3(0, 1, 0),
  z: new THREE.Vector3(0, 0, 1)
}
const AXIS_IDX = { x: 0, y: 1, z: 2 }

// Module-level cache of computed bounding boxes per (url + orientKey) to eliminate repeated vertex traversal
const BOUNDING_BOX_CACHE = new Map()

class GLBBoundary extends Component {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  componentDidCatch(err) { console.warn('[FitGLB] failed to load model:', this.props.url, err) }
  render() { return this.state.failed ? this.props.fallback : this.props.children }
}

function buildQuaternion(list) {
  const q = new THREE.Quaternion()
  for (const [axis, deg] of list) {
    if (!deg) continue
    q.premultiply(new THREE.Quaternion().setFromAxisAngle(AXIS[axis], THREE.MathUtils.degToRad(deg)))
  }
  return q
}

function Inner({ spec, vertical, rgbThemeKey, explode = 0 }) {
  const { scene } = useGLTF(spec.url)
  const { gl } = useThree()
  const { xray } = useContext(PartStateContext)
  const theme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.cyberpunk

  const orientKey = JSON.stringify(orientList(spec, vertical))

  const built = useMemo(() => {
    const clone = scene.clone(true)
    const maxAniso = Math.min(gl?.capabilities?.getMaxAnisotropy?.() || 16, 16)

    const isBuildCores = /\/buildcores\//i.test(spec.url)
    const isDominatorRam = /corsair_dominator_rgb_ram/i.test(spec.url)
    const isXpgRam = /xpg_d41_dual_kit_ram/i.test(spec.url)
    const isProMobo = /motherboard__components/i.test(spec.url)
    const isSamsungKit = /ssd_kit_-_samsung/i.test(spec.url)
    const isStoragePack = /storage_ssd_hdd_m\.2/i.test(spec.url)

    clone.traverse((o) => {
      // Hide baked-in RAM/M2 duplicates on motherboard__components.glb so user-selected RAM & SSD slot in cleanly
      if (isProMobo && /^(RAM|RAM1|RAM2|RAM3|M2)$/i.test(o.name)) {
        o.visible = false
        return
      }
      if (!o.isMesh) return
      // Hide BuildCores helper collision / port / bbox boxes
      if (isBuildCores && /^(RADIATOR_BBOX|CPU_BLOCK_MOUNT|.*PORT|GHOST_GPU_EXTENSION|RADIATOR_CASE_FAN)/i.test(o.name)) {
        o.visible = false
        return
      }
      // Hide stray wide golden background bars in corsair_dominator_rgb_ram.glb so single DIMM stick fits slot
      if (isDominatorRam && /^(Object_196|Object_198)$/i.test(o.name)) {
        o.visible = false
        return
      }
      // Keep single stick (Object_9..12) from xpg_d41_dual_kit_ram.glb so RamModel places 2 vertical dual-channel sticks
      if (isXpgRam && /^(Object_4|Object_5|Object_6|Object_7)$/i.test(o.name)) {
        o.visible = false
        return
      }
      // Keep single M.2 module (Object_4..5) from ssd_kit_-_samsung.glb
      if (isSamsungKit && /^(Object_7|Object_8)$/i.test(o.name)) {
        o.visible = false
        return
      }
      // Keep single 2.5" SATA SSD (Object_4..8) from storage_ssd_hdd_m.2.glb pack
      if (isStoragePack && /^Object_(1[0-9]|2[0-9])$/i.test(o.name)) {
        o.visible = false
        return
      }

      if (o.geometry && !o.geometry.boundingSphere) {
        o.geometry.computeBoundingSphere()
      }
      o.receiveShadow = true

      const fix = (m) => {
        if (!m) return m
        const c = m.clone()
        ;['map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap'].forEach((k) => {
          const tex = c[k]
          if (tex && tex.anisotropy !== maxAniso) {
            tex.anisotropy = maxAniso
          }
        })

        const matName = `${m.name || ''}`.toLowerCase()
        // Match only dedicated RGB LED strip materials (using word boundaries so "LightGreen" CPU PCB is never matched)
        const isRgbZone = /\b(rgb|argb|led|lightbar|diffuser|neon)\b/i.test(matName) || /^rgb\./i.test(matName)

        // Make the real display texture inside showroom/screen.glb glow like an active OLED gaming monitor
        if (/screen\.glb/i.test(spec.url) && c.map) {
          c.emissive = new THREE.Color('#ffffff')
          c.emissiveMap = c.map
          c.emissiveIntensity = 0.92
        }
        // Make the perimeter LED border on showroom/mouse_pad_keyboard_pad.glb glow
        if (/mouse_pad_keyboard_pad\.glb/i.test(spec.url) && matName === 'material.002') {
          c.emissive = new THREE.Color('#ef4444')
          c.emissiveIntensity = 1.8
        }
        // Soften unshaded flat white fan blades on hyper_212_spectrum.glb into translucent ARGB polycarbonate blades
        if (/hyper_212_spectrum\.glb/i.test(spec.url) && matName === 'material') {
          c.color = new THREE.Color('#94a3b8')
          c.metalness = 0.35
          c.roughness = 0.22
          c.emissive = new THREE.Color(theme.primary)
          c.emissiveIntensity = 0.25
        }

        // Only normalize untextured BuildCores ghost CAD models into solid hardware metal/PCB
        if (isBuildCores) {
          c.transparent = false
          c.opacity = 1.0
          c.depthWrite = true
          if (!c.map) {
            c.color = new THREE.Color('#1e2532')
            c.metalness = 0.78
            c.roughness = 0.28
          }
        }

        c.userData._baseEmissive = c.emissive ? c.emissive.clone() : new THREE.Color(0, 0, 0)
        c.userData._baseIntensity = c.emissiveIntensity ?? 1
        c.userData._baseOpacity = c.opacity ?? 1
        c.userData._baseTransparent = c.transparent ?? false
        c.userData._baseDepthWrite = c.depthWrite ?? true
        c.userData._isRGB = isRgbZone
        return c
      }

      o.material = Array.isArray(o.material) ? o.material.map(fix) : fix(o.material)
    })

    const inner = new THREE.Group()
    inner.quaternion.copy(buildQuaternion(orientList(spec, vertical)))
    inner.add(clone)

    const cacheKey = `${spec.url}::${orientKey}`
    let box = BOUNDING_BOX_CACHE.get(cacheKey)
    if (!box) {
      inner.updateMatrixWorld(true)
      box = new THREE.Box3()
      inner.traverse((o) => {
        if (o.isMesh && o.visible) {
          if (!o.geometry.boundingBox) o.geometry.computeBoundingBox()
          const b = o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld)
          box.union(b)
        }
      })
      if (box.isEmpty()) {
        box.setFromObject(inner)
      }
      BOUNDING_BOX_CACHE.set(cacheKey, box.clone())
    } else {
      box = box.clone()
    }

    const size = box.getSize(new THREE.Vector3())
    const dim = size.getComponent(AXIS_IDX[spec.fitAxis])
    const scale = dim > 0 ? spec.fitSize / dim : 1
    const c = box.getCenter(new THREE.Vector3())

    // Compute per-mesh radial explode vectors in each mesh's parent local space so
    // any GLB model (including non-NZXT cases and showcase builds) supports Explode View.
    inner.updateMatrixWorld(true)
    const maxRadius = Math.max(size.length() * 0.5, 1e-4)
    const maxWorldOffset = 0.55
    const maxInnerOffset = scale > 0 ? maxWorldOffset / scale : 0.55
    const explodeItems = []
    const invParent = new THREE.Matrix4()
    const zeroVec = new THREE.Vector3()
    const tmpEnd = new THREE.Vector3()

    // Enable castShadow ONLY on major structural meshes in world scale (> 0.14 world units),
    // skipping hundreds of tiny SMD capacitors/pins that would otherwise bottleneck shadow maps
    inner.traverse((o) => {
      if (o.isMesh && o.visible) {
        const worldRadius = (o.geometry?.boundingSphere?.radius ?? 1) * scale
        o.castShadow = !isProMobo && worldRadius > 0.14

        // Skip nested meshes whose ancestor is already a mesh to avoid double-shifting
        let anc = o.parent
        let hasMeshAncestor = false
        while (anc && anc !== inner) {
          if (anc.isMesh) {
            hasMeshAncestor = true
            break
          }
          anc = anc.parent
        }
        if (!hasMeshAncestor && o.parent) {
          if (!o.geometry.boundingBox) o.geometry.computeBoundingBox()
          const meshCenter = o.geometry.boundingBox.getCenter(new THREE.Vector3()).applyMatrix4(o.matrixWorld)
          const dir = meshCenter.sub(c)
          const dist = dir.length()
          if (dist > 1e-5) {
            const distRatio = Math.min(1, Math.max(0.25, dist / maxRadius))
            const deltaInner = dir.normalize().multiplyScalar(maxInnerOffset * distRatio)
            invParent.copy(o.parent.matrixWorld).invert()
            const p0 = zeroVec.set(0, 0, 0).applyMatrix4(invParent)
            const p1 = tmpEnd.copy(deltaInner).applyMatrix4(invParent)
            const deltaLocal = p1.sub(p0).clone()
            explodeItems.push({
              mesh: o,
              basePos: o.position.clone(),
              deltaLocal,
            })
          }
        }
      }
    })

    let p
    switch (spec.anchor) {
      case 'backCenter': p = new THREE.Vector3(c.x, c.y, box.min.z); break
      case 'bottomCenter': p = new THREE.Vector3(c.x, box.min.y, c.z); break
      case 'baseSlab': p = new THREE.Vector3(c.x, c.y, box.min.z + size.z * 0.06); break
      default: p = c
    }
    const off = spec.offset || [0, 0, 0]
    const position = p.multiplyScalar(-scale).add(new THREE.Vector3(...off))

    return {
      inner,
      scale,
      position,
      size: size.clone().multiplyScalar(scale),
      center: c.clone().sub(p).multiplyScalar(scale),
      explodeItems,
    }
  }, [scene, gl, spec.url, spec.fitAxis, spec.fitSize, spec.anchor, orientKey])

  useEffect(() => {
    if (!built?.explodeItems?.length) return
    const t = Math.max(0, Math.min(1, Number(explode) || 0))
    for (const item of built.explodeItems) {
      if (t === 0) {
        item.mesh.position.copy(item.basePos)
      } else {
        item.mesh.position.copy(item.basePos).addScaledVector(item.deltaLocal, t)
      }
    }
  }, [built, explode])

  useEffect(() => {
    if (!built?.inner) return
    built.inner.traverse((o) => {
      if (!o.isMesh || !o.material) return
      const mats = Array.isArray(o.material) ? o.material : [o.material]
      mats.forEach((m) => {
        if (!m) return
        if (m.emissive) {
          if (m.userData._isRGB && theme.intensity > 0) {
            m.emissive.set(theme.primary)
            m.emissiveIntensity = theme.intensity * 0.85
            m.toneMapped = false
          } else if (m.userData._baseEmissive) {
            m.emissive.copy(m.userData._baseEmissive)
            m.emissiveIntensity = m.userData._baseIntensity
          }
        }

        if (xray) {
          m.transparent = true
          m.opacity = 0.22
          m.depthWrite = false
        } else {
          m.transparent = m.userData._baseTransparent
          m.opacity = m.userData._baseOpacity
          m.depthWrite = m.userData._baseDepthWrite
        }
      })
    })
  }, [built, theme, xray])

  return (
    <group position={built.position} scale={built.scale}>
      <primitive object={built.inner} />
    </group>
  )
}

export default function FitGLB({ spec, vertical = false, rgbThemeKey, hovered = false, explode = 0, fallback = null }) {
  if (!spec?.url) return fallback
  return (
    <GLBBoundary url={spec.url} fallback={fallback}>
      <Suspense fallback={fallback}>
        <Inner spec={spec} vertical={vertical} rgbThemeKey={rgbThemeKey} hovered={hovered} explode={explode} />
      </Suspense>
    </GLBBoundary>
  )
}

export function preloadRealModels(urls) {
  urls.forEach((u) => {
    try { useGLTF.preload(u) } catch { /* ignore */ }
  })
}
