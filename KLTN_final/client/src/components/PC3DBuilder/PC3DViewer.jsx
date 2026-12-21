/**
 * PC3DViewer.jsx — BuildCores-Grade 3D Custom PC Studio
 *
 * Enhanced features:
 * - Bloom post-processing for RGB LED glow
 * - SSAO ambient occlusion for depth between components
 * - Improved studio lighting with fill + rim lights
 * - HDR environment for realistic metal reflections
 * - Contact shadows and floor grid
 */
import { Suspense, useRef, useState, useEffect, useCallback, useMemo, Component } from 'react'

import { Canvas, useThree, useFrame } from '@react-three/fiber'
import { OrbitControls, Environment, Lightformer, ContactShadows, Center, Html, AdaptiveDpr, AdaptiveEvents } from '@react-three/drei'
import { EffectComposer, Bloom, Vignette } from '@react-three/postprocessing'
import * as THREE from 'three'
import {
  Eye, EyeOff, RotateCcw, Play, Pause, Palette,
  Wind, Layers, Camera, Cpu, Zap, Sun, Sparkles,
  Search, X, ZoomIn, ImageDown, Maximize2, Minimize2, HelpCircle,
  RefreshCw, Trash2, ChevronUp, ChevronDown, Move3d, ScanLine,
  ArrowUpToLine, ArrowLeftToLine, MemoryStick, HardDrive, Power,
  ChevronLeft, ChevronRight,
} from 'lucide-react'

import HotspotPins from './HotspotPins.jsx'
import DreamGamingSetup3D from './DreamGamingSetup3D.jsx'
import { useProgressivePartStreamer } from '../../utils/modelStreamLoader.js'


import CaseModel from './CaseModel.jsx'
import MainboardModel from './MainboardModel.jsx'
import CpuModel from './CpuModel.jsx'
import RamModel from './RamModel.jsx'
import GpuModel from './GpuModel.jsx'
import CoolerModel from './CoolerModel.jsx'
import PsuModel from './PsuModel.jsx'
import StorageModel from './StorageModel.jsx'
import SleevedCables from './SleevedCables.jsx'
import PartShell from './PartShell.jsx'
import EmptySlot from './EmptySlot.jsx'
import { MB_POSITION, PSU_POS, RGB_THEMES } from '../../data/pc3dConfig.js'
import { getRealBoardSlots, pickRealSpec } from '../../data/realModels.js'

const ORBIT_TARGET = [0, -0.05, 0]

// Showroom Turntable Pedestal under the PC (VinFast Showroom Style)
function ShowroomPedestal({ isLight = false }) {
  return (
    <group position={[0, -1.33, 0]}>
      {/* Outer Accent Rim */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.005, 0]}>
        <ringGeometry args={[1.85, 1.90, 64]} />
        <meshBasicMaterial color={isLight ? '#0284c7' : '#06b6d4'} transparent opacity={0.65} />
      </mesh>
      {/* Main Pedestal Disc */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.015, 0]}>
        <circleGeometry args={[1.85, 64]} />
        <meshStandardMaterial
          color={isLight ? '#f1f5f9' : '#0a0e17'}
          roughness={isLight ? 0.35 : 0.4}
          metalness={isLight ? 0.05 : 0.85}
        />
      </mesh>
    </group>
  )
}

// BuildCores & Showroom Photorealistic HDRI Environments
export const ENV_PRESETS = {
  showroom: {
    id: 'showroom',
    name: 'Showroom Trắng Studio',
    preset: 'apartment',
    hasBg: false,
    bgColor: '#f8fafc',
    sunColor: '#ffffff',
    sunIntensity: 2.8,
    ambientIntensity: 1.25,
    exposure: 1.05,
    hasFog: false,
    hasGrid: false,
    isLight: true,
  },
  buildcores: {
    id: 'buildcores',
    name: 'BuildCores Dark Studio',
    preset: 'city',
    hasBg: false,
    bgColor: '#06080e',
    sunColor: '#ffffff',
    sunIntensity: 2.8,
    ambientIntensity: 0.85,
    exposure: 1.16,
    hasFog: false,
    hasGrid: true,
    isLight: false,
  },
  studio: {
    id: 'studio',
    name: 'Studio Tối Pro',
    preset: 'studio',
    hasBg: false,
    bgColor: '#05070c',
    sunColor: '#ffffff',
    sunIntensity: 2.6,
    ambientIntensity: 0.75,
    exposure: 1.15,
    hasFog: true,
    hasGrid: true,
  },
  sunset: {
    id: 'sunset',
    name: 'Hoàng Hôn Biển',
    preset: 'sunset',
    hasBg: true,
    sunColor: '#fff1d0',
    sunIntensity: 3.5,
    exposure: 1.25,
    hasFog: false,
    hasGrid: false,
  },
  dawn: {
    id: 'dawn',
    name: 'Bình Minh Bờ Biển',
    preset: 'dawn',
    hasBg: true,
    sunColor: '#ffe4d4',
    sunIntensity: 3.2,
    exposure: 1.25,
    hasFog: false,
    hasGrid: false,
  },
  city: {
    id: 'city',
    name: 'Cyberpunk Neon',
    preset: 'city',
    hasBg: true,
    sunColor: '#c7d2fe',
    sunIntensity: 2.2,
    exposure: 1.15,
    hasFog: false,
    hasGrid: true,
  },
}

const CAMERA_PRESETS = [
  {
    id: 'showcase',
    name: 'Toàn Cảnh 3/4',
    icon: Camera,
    pos: [1.35, 0.40, 4.45],
    target: [0, -0.08, 0],
    desc: 'Góc 3/4 bao quát toàn bộ case máy'
  },
  {
    id: 'motherboard',
    name: 'Mainboard & CPU',
    icon: Cpu,
    pos: [-0.18, 0.38, 1.65],
    target: [-0.18, 0.22, -0.35],
    desc: 'Cận cảnh socket CPU, VRM heatsink & RAM'
  },
  {
    id: 'gpu',
    name: 'Card VGA',
    icon: Zap,
    pos: [-0.08, -0.15, 1.95],
    target: [-0.10, -0.28, 0.10],
    desc: 'Cận cảnh chi tiết quạt, tản nhiệt & cáp nguồn 12VHPWR'
  },
  {
    id: 'cooling',
    name: 'Nóc Tản Nhiệt',
    icon: Wind,
    pos: [0.15, 0.85, 1.85],
    target: [0.0, 1.05, -0.05],
    desc: 'Góc nhìn tản nhiệt nước AIO 360mm & ống dẫn nước'
  },
  {
    id: 'top',
    name: 'Từ Trên',
    icon: ArrowUpToLine,
    pos: [0.2, 4.2, 1.2],
    target: [0, 0.1, 0],
    desc: 'Nhìn từ trên xuống: quạt, tản nhiệt & luồng khí'
  },
  {
    id: 'rear',
    name: 'Mặt Sau',
    icon: ArrowLeftToLine,
    pos: [-4.2, 0.3, 1.8],
    target: [-0.4, 0, 0],
    desc: 'Mặt sau case: cổng I/O, khe PCIe & nguồn'
  }
]

const DREAM_SETUP_CAMERA_PRESETS = [
  {
    id: 'dream_overview',
    name: 'Góc Gaming Toàn Cảnh',
    icon: Camera,
    pos: [0.35, 0.32, 4.55],
    target: [-0.12, -0.58, -0.10],
    desc: 'Bao quát trọn bộ phòng Gaming Simulator: Bàn nâng hạ, màn hình cong, ghế, loa, tai nghe và dàn PC'
  },
  {
    id: 'dream_pov',
    name: 'Góc Ngồi Chiến Game',
    icon: Cpu,
    pos: [-0.38, 0.12, 1.95],
    target: [-0.38, -0.25, -0.55],
    desc: 'Góc nhìn trực diện từ vị trí người ngồi trước màn hình cong, loa kiểm âm & phím cơ'
  },
  {
    id: 'dream_pc_closeup',
    name: 'Cận Cảnh Dàn PC Trên Bàn',
    icon: Zap,
    pos: [1.18, -0.05, 1.85],
    target: [1.56, -0.40, -0.14],
    desc: 'Ngắm trọn thùng máy PC 3D với đầy đủ 8 linh kiện đặt trên mặt bàn'
  },
  {
    id: 'dream_gear',
    name: 'Cận Cảnh Phím Cơ & Gear',
    icon: MemoryStick,
    pos: [-0.38, -0.10, 1.45],
    target: [-0.45, -0.88, 0.25],
    desc: 'Cận cảnh bàn phím cơ RGB, chuột Ice Claw, loa kiểm âm và giá treo tai nghe'
  },
]

export const INSPECTABLE_PARTS = [
  { id: 'gpu', name: 'Card VGA', icon: Zap },
  { id: 'motherboard', name: 'Mainboard', icon: Cpu },
  { id: 'cpu', name: 'CPU', icon: Cpu },
  { id: 'ram', name: 'RAM', icon: MemoryStick },
  { id: 'cpu_cooler', name: 'Tản nhiệt', icon: Wind },
  { id: 'storage', name: 'Ổ cứng', icon: HardDrive },
  { id: 'psu', name: 'Nguồn PSU', icon: Power },
  { id: 'case', name: 'Vỏ Case', icon: Camera },
]

function CameraController({ cameraTarget, controlsRef, onTransitionEnd }) {
  const { camera } = useThree()
  const isTransitioning = useRef(false)
  const goalPos = useRef(new THREE.Vector3())
  const goalTarget = useRef(new THREE.Vector3())

  useEffect(() => {
    if (!cameraTarget) return
    goalPos.current.set(...cameraTarget.pos)
    goalTarget.current.set(...cameraTarget.target)
    isTransitioning.current = true
  }, [cameraTarget])

  useEffect(() => {
    const controls = controlsRef?.current
    if (!controls) return
    const onStart = () => {
      isTransitioning.current = false
      onTransitionEnd?.()
    }
    controls.addEventListener('start', onStart)
    return () => {
      controls.removeEventListener('start', onStart)
    }
  }, [controlsRef, onTransitionEnd])

  useFrame((_, delta) => {
    if (!isTransitioning.current) return

    const factor = Math.min(1, delta * 5)
    camera.position.lerp(goalPos.current, factor)

    if (controlsRef?.current) {
      controlsRef.current.target.lerp(goalTarget.current, factor)
      controlsRef.current.update()
    }

    if (
      camera.position.distanceTo(goalPos.current) < 0.02 &&
      (!controlsRef?.current || controlsRef.current.target.distanceTo(goalTarget.current) < 0.02)
    ) {
      isTransitioning.current = false
      onTransitionEnd?.()
    }
  })

  return null
}

// Post-processing is optional — renders without effects if package unavailable

function Loader() {
  return (
    <Html center>
      <div className="flex flex-col items-center gap-3 text-cyan-400 font-sans">
        <div className="w-10 h-10 border-3 border-cyan-500/20 border-t-cyan-400 rounded-full animate-spin" />
        <span className="text-xs font-bold tracking-wider uppercase">Loading 3D Studio...</span>
      </div>
    </Html>
  )
}

function AirflowVectors() {
  return (
    <group>
      {/* Cool Intake arrows from side */}
      {[0.4, 0, -0.4].map((y, i) => (
        <group key={`intake-${i}`} position={[0.55, y, -0.2]} rotation={[0, -0.4, 0]}>
          <coneGeometry args={[0.04, 0.12, 12]} />
          <meshStandardMaterial color="#38bdf8" emissive="#38bdf8" emissiveIntensity={3} transparent opacity={0.7} />
        </group>
      ))}
      {/* Hot Exhaust rear */}
      <group position={[-0.85, 0.52, -0.2]} rotation={[0, 0, Math.PI / 2]}>
        <coneGeometry args={[0.04, 0.12, 12]} />
        <meshStandardMaterial color="#ef4444" emissive="#ef4444" emissiveIntensity={3} transparent opacity={0.7} />
      </group>
      {/* Hot Exhaust top */}
      {[-0.2, 0.2].map((x, i) => (
        <group key={`exhaust-top-${i}`} position={[x, 1.05, 0]}>
          <coneGeometry args={[0.04, 0.12, 12]} />
          <meshStandardMaterial color="#f97316" emissive="#f97316" emissiveIntensity={3} transparent opacity={0.7} />
        </group>
      ))}
    </group>
  )
}

class SafePostEffects extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }
  static getDerivedStateFromError() {
    return { hasError: true }
  }
  componentDidCatch(err) {
    console.warn('[SafePostEffects] Disabled due to environment incompatibility:', err)
  }
  render() {
    if (this.state.hasError) return null
    return this.props.children
  }
}

function PostEffectsInner({ theme }) {
  return (
    <EffectComposer disableNormalPass multisampling={4}>
      <Bloom
        luminanceThreshold={0.82}
        luminanceSmoothing={0.25}
        intensity={theme?.intensity ? 0.65 : 0.25}
        mipmapBlur
      />
    </EffectComposer>
  )
}

function PostEffects({ theme, enabled = false }) {
  if (!enabled) return null
  return (
    <SafePostEffects>
      <PostEffectsInner theme={theme} />
    </SafePostEffects>
  )
}

function GlScreenshotBridge({ glRef }) {
  const { gl, scene, camera } = useThree()
  useEffect(() => {
    if (glRef) {
      glRef.current = { gl, scene, camera }
    }
  }, [gl, scene, camera, glRef])
  return null
}


/**
 * Isolated Macro 360 Turntable Studio for Inspecting Single Components
 */
const INSPECT_SCALE = { cpu: 4.2, ram: 1.7, storage: 2.4, psu: 1.8, cpu_cooler: 1.2, gpu: 1.05, motherboard: 1.0, case: 0.85 }

function InspectStudio({ partKey, selections, rgbThemeKey }) {
  const compData = selections?.[partKey]
  const theme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.solar_flare

  return (
    <group>
      {/* Studio Turntable Pedestal */}
      <group position={[0, -0.65, 0]}>
        <mesh receiveShadow>
          <cylinderGeometry args={[1.2, 1.25, 0.15, 64]} />
          <meshStandardMaterial color="#0b0f17" metalness={0.92} roughness={0.15} />
        </mesh>
        <mesh position={[0, 0.08, 0]} receiveShadow>
          <cylinderGeometry args={[1.15, 1.15, 0.015, 64]} />
          <meshStandardMaterial color="#1a202c" metalness={0.95} roughness={0.12} />
        </mesh>
        {/* ARGB Base Ring */}
        <mesh position={[0, 0.075, 0]}>
          <torusGeometry args={[1.16, 0.018, 16, 64]} />
          <meshStandardMaterial
            color={theme.primary}
            emissive={theme.primary}
            emissiveIntensity={3.5}
            toneMapped={false}
          />
        </mesh>
      </group>

      {/* Direct studio key/fill lights focused on component */}
      <spotLight
        position={[2.5, 3.0, 2.5]}
        intensity={5.5}
        angle={0.6}
        penumbra={0.5}
        color="#ffffff"
        castShadow
        shadow-mapSize-width={2048}
        shadow-mapSize-height={2048}
      />
      <directionalLight position={[-2.5, 2.0, -2.5]} intensity={2.0} color="#93c5fd" />
      <directionalLight position={[0, -1.5, 2.0]} intensity={1.2} color="#ffffff" />

      {/* Component Centered on Pedestal */}
      <Center>
        <group scale={INSPECT_SCALE[partKey] || 1}>
          {partKey === 'gpu' && (
            <GpuModel
              data={compData}
              isVertical={true}
              rgbThemeKey={rgbThemeKey}
            />
          )}
          {partKey === 'motherboard' && (
            <MainboardModel
              data={compData}
              rgbThemeKey={rgbThemeKey}
            />
          )}
          {partKey === 'ram' && (
            <RamModel
              data={compData}
              rgbThemeKey={rgbThemeKey}
            />
          )}
          {partKey === 'cpu_cooler' && (
            <CoolerModel
              data={compData}
              rgbThemeKey={rgbThemeKey}
            />
          )}
          {partKey === 'case' && (
            <CaseModel
              data={compData}
              showGlass={true}
              rgbThemeKey={rgbThemeKey}
            />
          )}
          {partKey === 'psu' && (
            <PsuModel
              data={compData}
            />
          )}
          {partKey === 'storage' && (
            <StorageModel
              data={compData}
            />
          )}
          {partKey === 'cpu' && (
            <CpuModel
              data={compData}
            />
          )}
        </group>
      </Center>
    </group>
  )
}


const PART_META = {
  case: { label: 'Vỏ Case' },
  motherboard: { label: 'Mainboard' },
  cpu: { label: 'CPU' },
  cpu_cooler: { label: 'Tản nhiệt' },
  ram: { label: 'RAM' },
  gpu: { label: 'Card VGA' },
  storage: { label: 'Ổ cứng' },
  psu: { label: 'Nguồn PSU' },
}

// Precise CAD engineering exploded view vectors (physical separation along mounting axes without clipping through case roof/walls)
const EXPLODE_VEC = {
  motherboard: [0, 0, 0.08],
  cpu: [0, 0, 0.22],
  cpu_cooler: [0, 0, 0.42],
  ram: [0, 0, 0.30],
  storage: [0, 0, 0.28],
  gpu: [0, 0, 0.48],
  psu: [0, 0, 0.26],
}

function Scene({
  selections,
  caseColor = 'white',
  hasCase,
  showGlass,
  verticalGpu,
  rgbThemeKey,
  readyParts,
  isDreamSetup = false,
  selectedType,
  hiddenParts,
  explode,
  xray,
  registry,
  onSelect,
  onChangePart,
  onFocus,
}) {
  const caseData = selections?.case
  const mbData = selections?.motherboard
  const cpuData = selections?.cpu
  const ramData = selections?.ram
  const gpuData = selections?.gpu
  const coolerData = selections?.cpu_cooler
  const psuData = selections?.psu
  const storageData = selections?.storage
  const isPartReady = (k) => !readyParts || readyParts.has(k)

  const board = getRealBoardSlots(mbData || {})
  const at = (x, y, z) => [MB_POSITION[0] + x, MB_POSITION[1] + y, MB_POSITION[2] + z]
  const hidden = (t) => hiddenParts.has(t)
  const shellProps = (t) => ({
    type: t,
    selected: selectedType === t,
    hidden: hidden(t),
    xray,
    explode,
    explodeVec: EXPLODE_VEC[t],
    registry,
    onFocus,
  })
  const pick = (t) => () => onSelect?.(t)

  // GPU placement: aligned with PCIe x16 slot on real motherboard GLB and rear PCIe bracket of NZXT case
  const gpuSpec = pickRealSpec('gpu', gpuData || {}, { vertical: verticalGpu })
  const gpuLen = gpuSpec?.fitSize || 1.54
  const gpuPos = verticalGpu
    ? [-0.18, -0.18, 0.04]
    : at(-board.W / 2 + gpuLen / 2 - 0.01, board.pcie[1] - 0.06, 0.035)

  // Storage placement: 3.5" HDD sits in the lower cage, 2.5" SSD on shroud tray, M.2 NVMe on the board M.2 slot
  const storageSpec = storageData ? pickRealSpec('storage', storageData) : null
  const m2Pos = at(board.m2[0], board.m2[1], 0.025)

  const ramSticks = [board.ram[1], board.ram[3]]
  const ramMid = [(ramSticks[0][0] + ramSticks[1][0]) / 2, ramSticks[0][1]]

  const rawCaseSpec = pickRealSpec('case', caseData)
  const isShowcaseFullRoomCase =
    rawCaseSpec?.id === 'dream_setup_pc' ||
    rawCaseSpec?.id === 'custom_gaming_showcase' ||
    rawCaseSpec?.id === 'gaming_desktop_master'

  // Trong chế độ Góc Gaming Dream Setup 3D: giữ nguyên vỏ Case người dùng đã chọn;
  // chỉ fallback sang NZXT Flow khi người dùng đang chọn mô hình nguyên căn phòng/showcase để tránh lồng 2 phòng vào nhau.
  const effectiveCaseData =
    isDreamSetup && isShowcaseFullRoomCase
      ? { name: 'Vỏ Case Gaming NZXT Flow Mid-Tower' }
      : caseData
  const isFullBuildCase = !isDreamSetup && isShowcaseFullRoomCase

  return (
    <group>
      {/* ── Case shell (renders complete PC build when isFullBuildCase is true, or modular chassis) ── */}
      <PartShell {...shellProps('case')} dropVec={[0, 0, 0]} explode={0}>
        <CaseModel
          data={effectiveCaseData}
          caseColor={caseColor}
          showGlass={showGlass}
          rgbThemeKey={rgbThemeKey}
          explode={explode}
          onClick={hasCase ? pick('case') : () => onChangePart?.('case')}
        />
      </PartShell>

      {/* When a complete showcase PC is loaded outside Dream Room, internal parts are already modeled */}
      {!isFullBuildCase && (
        <>
          {/* ── PSU ────────────────────────────────────────────── */}
      {psuData && isPartReady('psu') ? (
        <PartShell {...shellProps('psu')} position={PSU_POS} dropVec={[0, 0.9, 0]}>
          <PsuModel data={psuData} onClick={pick('psu')} />
        </PartShell>
      ) : (
        <EmptySlot type="psu" label="Nguồn PSU" position={PSU_POS} size={[0.92, 0.42, 0.72]} onClick={onChangePart} />
      )}

      {/* ── Motherboard ────────────────────────────────────── */}
      {mbData && isPartReady('motherboard') ? (
        <PartShell {...shellProps('motherboard')} position={MB_POSITION}>
          <MainboardModel data={mbData} rgbThemeKey={rgbThemeKey} onClick={pick('motherboard')} />
        </PartShell>
      ) : (
        <EmptySlot
          type="motherboard"
          label="Mainboard"
          position={at(0, 0, 0.05)}
          size={[board.W, board.H, 0.1]}
          onClick={onChangePart}
        />
      )}

      {/* ── CPU ────────────────────────────────────────────── */}
      {cpuData && isPartReady('cpu') ? (
        <PartShell {...shellProps('cpu')} position={at(board.cpu[0], board.cpu[1], 0.024)}>
          <CpuModel data={cpuData} onClick={pick('cpu')} />
        </PartShell>
      ) : (
        <EmptySlot type="cpu" label="CPU" position={at(board.cpu[0], board.cpu[1], 0.04)} size={[0.24, 0.24, 0.05]} onClick={onChangePart} />
      )}

      {/* ── CPU cooler ─────────────────────────────────────── */}
      {coolerData && isPartReady('cpu_cooler') ? (
        <PartShell {...shellProps('cpu_cooler')} position={at(board.cpu[0], board.cpu[1], 0.040)}>
          <CoolerModel data={coolerData} rgbThemeKey={rgbThemeKey} explode={explode} onClick={pick('cpu_cooler')} />
        </PartShell>
      ) : (
        <EmptySlot type="cpu_cooler" label="Tản nhiệt" position={at(board.cpu[0], board.cpu[1], 0.42)} size={[0.62, 0.62, 0.7]} onClick={onChangePart} />
      )}

      {/* ── RAM ────────────────────────────────────────────── */}
      {ramData && isPartReady('ram') ? (
        <PartShell {...shellProps('ram')} position={at(0, 0, 0.018)}>
          <RamModel data={ramData} slots={board.ram} rgbThemeKey={rgbThemeKey} onClick={pick('ram')} />
        </PartShell>
      ) : (
        <EmptySlot type="ram" label="RAM" position={at(ramMid[0], ramMid[1], 0.14)} size={[0.2, 0.56, 0.24]} onClick={onChangePart} />
      )}

      {/* ── Storage (Anatomical 3D placement: M.2 on motherboard, 2.5" on flat left PSU shroud tray, 3.5" HDD in cage) ── */}
      {(() => {
        const isM2 = !storageSpec || storageSpec?.id === 'samsung_ssd_kit'
        const isHdd = storageSpec?.id === 'wd_green_hdd'
        const storagePos = isM2
          ? m2Pos
          : isHdd
          ? [0.35, -0.96, 0.0]
          : [-0.58, -0.562, 0.08]
        const storageDrop = isM2
          ? [0, 0, 0.5]
          : isHdd
          ? [0.25, 0, 0.45]
          : [0, 0.35, 0.35]

        return storageData && isPartReady('storage') ? (
          <PartShell
            {...shellProps('storage')}
            position={storagePos}
            dropVec={storageDrop}
          >
            <StorageModel data={storageData} onClick={pick('storage')} />
          </PartShell>
        ) : (
          <EmptySlot type="storage" label="Ổ cứng" position={m2Pos} size={[0.42, 0.14, 0.04]} onClick={onChangePart} />
        )
      })()}

      {/* ── GPU ────────────────────────────────────────────── */}
      {gpuData && isPartReady('gpu') ? (
        <PartShell {...shellProps('gpu')} position={gpuPos}>
          <GpuModel data={gpuData} isVertical={verticalGpu} rgbThemeKey={rgbThemeKey} onClick={pick('gpu')} />
        </PartShell>
      ) : (
        <EmptySlot
          type="gpu"
          label="Card VGA"
          position={verticalGpu ? [-0.05, -0.2, 0.27] : at(gpuPos[0] - MB_POSITION[0], gpuPos[1] - MB_POSITION[1] - 0.02, 0.4)}
          size={verticalGpu ? [1.62, 0.82, 0.3] : [1.62, 0.3, 0.8]}
          onClick={onChangePart}
        />
      )}

      {/* ── Braided cables ─────────────────────────────────── */}
      {mbData && !hidden('cables') && (
        <SleevedCables
          verticalGpu={verticalGpu}
          hasGpu={Boolean(gpuData)}
          isWhite={Boolean(caseData?.name?.toLowerCase().includes('white'))}
        />
      )}
        </>
      )}
    </group>
  )
}

const fmtPrice = (v) => (v ? Math.round(Number(v)).toLocaleString('vi-VN', { maximumFractionDigits: 0 }) + ' ₫' : '')

const SPEC_LABELS = [
  ['socket', 'Socket'], ['chipset', 'Chipset'], ['formFactor', 'Form'], ['cores', 'Nhân'], ['threads', 'Luồng'],
  ['tdp', 'TDP'], ['vramGb', 'VRAM'], ['ramType', 'Loại'], ['capacityGb', 'Dung lượng'], ['busMhz', 'Bus'],
  ['wattage', 'Công suất'], ['efficiency', 'Chuẩn'], ['radiatorMm', 'Radiator'], ['interface', 'Giao tiếp'],
  ['color', 'Màu'],
]
const UNIT = { tdp: 'W', vramGb: 'GB', capacityGb: 'GB', busMhz: 'MHz', wattage: 'W', radiatorMm: 'mm' }

function specChips(p) {
  const s = { ...(p?.technicalAttributes || {}), ...(p?.specs || {}) }
  const out = []
  for (const [k, label] of SPEC_LABELS) {
    const v = s[k]
    if (v === undefined || v === null || v === '' || typeof v === 'object') continue
    out.push(`${label}: ${v}${UNIT[k] || ''}`)
    if (out.length >= 5) break
  }
  return out
}

const HELP_ITEMS = [
  ['Chuột trái + kéo', 'Xoay mô hình 360°'],
  ['Chuột phải + kéo', 'Di chuyển (pan)'],
  ['Cuộn chuột / chụm 2 ngón', 'Phóng to / thu nhỏ tại vị trí trỏ'],
  ['Click linh kiện', 'Chọn & xem thông tin'],
  ['Double-click linh kiện', 'Zoom sát vào linh kiện'],
  ['Click ô “+”', 'Lắp linh kiện vào vị trí trống'],
  ['Click nền trống / Esc', 'Bỏ chọn'],
  ['R', 'Đặt lại góc nhìn'],
  ['E', 'Bật / tắt tách rời linh kiện'],
  ['X', 'Chế độ xuyên thấu (X-ray)'],
  ['G', 'Tháo / lắp kính cường lực'],
  ['Space', 'Tự động xoay'],
  ['F', 'Zoom vào linh kiện đang chọn'],
  ['H', 'Ẩn / hiện linh kiện đang chọn'],
  ['Delete', 'Gỡ linh kiện đang chọn'],
  ['1 – 6', 'Chuyển nhanh góc máy'],
]

export default function PC3DViewer({
  selections = {},
  caseColor: caseColorProp,
  onCaseColorChange,
  onPartClick,            // (type) → open the part picker (swap / add)
  onRemovePart,           // (type) → uninstall
  selectedType: selectedProp,
  onSelectedTypeChange,
  inspectedType: inspectedProp,
  onInspectedTypeChange,
  onApplyPreset,
  activePreset: activeBuildPreset,
  isModalOpen = false,
  debugInit = null,       // test hook: { vertical, explode, xray, glass, select, camera:{pos,target}, hidden:[] }
}) {
  const urlParams = useMemo(() => {
    if (typeof window === 'undefined') return new URLSearchParams()
    return new URLSearchParams(window.location.search)
  }, [])
  const initPresetId = urlParams.get('camera') || 'showcase'
  const initPresetObj = CAMERA_PRESETS.find(p => p.id === initPresetId) || CAMERA_PRESETS[0]
  const initExplode = urlParams.has('explode') ? parseFloat(urlParams.get('explode') || '0') : (debugInit?.explode ?? 0)
  const initHotspots = urlParams.get('hotspots') === '1'

  const [showGlass, setShowGlass] = useState(debugInit?.glass ?? true)
  const [verticalGpu, setVerticalGpu] = useState(debugInit?.vertical ?? false)
  const [autoRotate, setAutoRotate] = useState(false)
  const [rgbThemeKey] = useState('cyberpunk')
  const [isDreamSetup, setIsDreamSetup] = useState(activeBuildPreset === 'dream_pc')
  const [activePreset, setActivePreset] = useState(initPresetId)
  const [cameraTarget, setCameraTarget] = useState(
    debugInit?.camera
      ? { id: 'dbg', ...debugInit.camera }
      : (initPresetId !== 'showcase' ? initPresetObj : null)
  )
  const [envKey, setEnvKey] = useState('buildcores')
  const [showHotspots, setShowHotspots] = useState(initHotspots)
  const [showCameraMenu, setShowCameraMenu] = useState(false)
  const effectiveCaseColor = caseColorProp !== undefined ? caseColorProp : 'white'

  const [internalInspected, setInternalInspected] = useState(null)
  const inspectedPart = inspectedProp !== undefined ? inspectedProp : internalInspected
  const [showInspectPicker, setShowInspectPicker] = useState(false)
  const [explode, setExplode] = useState(initExplode)
  const [xray, setXray] = useState(debugInit?.xray ?? false)
  const [hiddenParts, setHiddenParts] = useState(() => new Set(debugInit?.hidden || []))
  const [showPanel, setShowPanel] = useState(true)
  const [showHelp, setShowHelp] = useState(false)
  const [selectedLocal, setSelectedLocal] = useState(debugInit?.select ?? null)
  const [isFullscreen, setIsFullscreen] = useState(false)
  const controlsRef = useRef()
  const wrapperRef = useRef()
  const registry = useRef({})
  const glBridgeRef = useRef(null)

  const controlled = selectedProp !== undefined
  const selectedType = controlled ? selectedProp : selectedLocal
  const select = useCallback((t) => {
    if (!controlled) setSelectedLocal(t)
    onSelectedTypeChange?.(t)
  }, [controlled, onSelectedTypeChange])

  const setInspectedPart = useCallback((p) => {
    if (inspectedProp === undefined) setInternalInspected(p)
    onInspectedTypeChange?.(p)
  }, [inspectedProp, onInspectedTypeChange])

  const currentTheme = RGB_THEMES[rgbThemeKey] || RGB_THEMES.cyberpunk
  const currentEnv = ENV_PRESETS[envKey] || ENV_PRESETS.showroom
  const isLight = currentEnv.isLight ?? (envKey === 'showroom')

  const activeCameraList = isDreamSetup ? DREAM_SETUP_CAMERA_PRESETS : CAMERA_PRESETS
  const currentPresetIndex = activeCameraList.findIndex((p) => p.id === activePreset)
  const safePresetIndex = currentPresetIndex >= 0 ? currentPresetIndex : 0

  const handlePrevPreset = () => {
    const nextIdx = (safePresetIndex - 1 + activeCameraList.length) % activeCameraList.length
    handleSelectPreset(activeCameraList[nextIdx])
  }

  const handleNextPreset = () => {
    const nextIdx = (safePresetIndex + 1) % activeCameraList.length
    handleSelectPreset(activeCameraList[nextIdx])
  }

  const visualSelections = {
    ...selections,
    case: {
      ...(selections?.case || { name: 'Vỏ Case NZXT Flow' }),
      specs: { ...(selections?.case?.specs || {}), color: effectiveCaseColor },
    },
  }
  const hasCase = Boolean(selections?.case)
  const { readyParts, progress: streamProgress } = useProgressivePartStreamer(visualSelections, true)

  const handleSelectPreset = useCallback((preset) => {
    setActivePreset(preset.id)
    setCameraTarget({ ...preset })
  }, [])

  const resetCamera = () => handleSelectPreset(activeCameraList[0])

  useEffect(() => {
    if (activeBuildPreset === 'dream_pc' && !isDreamSetup) {
      setIsDreamSetup(true)
      setInspectedPart(null)
      handleSelectPreset(DREAM_SETUP_CAMERA_PRESETS[0])
    }
  }, [activeBuildPreset])

  const handleToggleDreamSetup = () => {
    const next = !isDreamSetup
    setIsDreamSetup(next)
    setInspectedPart(null)
    if (next) {
      handleSelectPreset(DREAM_SETUP_CAMERA_PRESETS[0])
    } else {
      handleSelectPreset(CAMERA_PRESETS[0])
    }
  }

  const focusPart = useCallback((type) => {
    const ref = registry.current[type]
    const obj = ref?.current?.children?.[0]
    if (!obj) return
    const box = new THREE.Box3().setFromObject(obj)
    if (box.isEmpty()) return
    const size = box.getSize(new THREE.Vector3())
    const c = box.getCenter(new THREE.Vector3())
    const dist = Math.max(size.x, size.y, size.z) * 1.6 + 0.55
    const dir = new THREE.Vector3(0.32, 0.2, 1).normalize()
    const pos = c.clone().addScaledVector(dir, dist)
    setInspectedPart(null)
    handleSelectPreset({ id: 'focus', pos: pos.toArray(), target: c.toArray() })
  }, [handleSelectPreset])

  const onSelectPart = useCallback((type) => {
    select(type)
  }, [select])

  const toggleHidden = useCallback((type) => {
    setHiddenParts((prev) => {
      const next = new Set(prev)
      if (next.has(type)) next.delete(type); else next.add(type)
      return next
    })
  }, [])

  // Selecting something from outside (sidebar) → fly the camera to it
  const lastExternal = useRef(null)
  useEffect(() => {
    if (!controlled || !selectedProp || selectedProp === lastExternal.current) return
    lastExternal.current = selectedProp
    const t = setTimeout(() => focusPart(selectedProp), 120)
    return () => clearTimeout(t)
  }, [controlled, selectedProp, focusPart])
  useEffect(() => { if (!selectedProp) lastExternal.current = null }, [selectedProp])

  // Part that is no longer installed cannot stay selected
  useEffect(() => {
    if (selectedType && !selections?.[selectedType] && selectedType !== 'case') select(null)
    if (inspectedPart && !selections?.[inspectedPart]) setInspectedPart(null)
  }, [selections, selectedType, inspectedPart, select])

  const installed = INSPECTABLE_PARTS.filter((p) => selections?.[p.id])

  useEffect(() => {
    if (inspectedPart) {
      handleSelectPreset({ id: 'inspect', name: 'Cận Cảnh 360°', pos: [0, 0.08, 2.3], target: [0, 0, 0] })
    }
  }, [inspectedPart, handleSelectPreset])

  const handleInspect = (partId) => {
    setInspectedPart(partId)
    setShowInspectPicker(false)
    handleSelectPreset({ id: 'inspect', name: 'Cận Cảnh 360°', pos: [0, 0.08, 2.3], target: [0, 0, 0] })
  }
  const exitInspect = () => {
    setInspectedPart(null)
    handleSelectPreset(CAMERA_PRESETS[0])
  }

  const takeScreenshot = () => {
    if (glBridgeRef.current) {
      const { gl, scene, camera } = glBridgeRef.current
      gl.render(scene, camera)
    }
    const canvas = wrapperRef.current?.querySelector('canvas')
    if (!canvas) return
    const a = document.createElement('a')
    a.href = canvas.toDataURL('image/png')
    a.download = `aibuild-pc-build-${Date.now()}.png`
    a.click()
  }

  const toggleFullscreen = () => {
    const el = wrapperRef.current
    if (!el) return
    if (document.fullscreenElement) document.exitFullscreen?.()
    else el.requestFullscreen?.()
  }
  useEffect(() => {
    const fn = () => setIsFullscreen(Boolean(document.fullscreenElement))
    document.addEventListener('fullscreenchange', fn)
    return () => document.removeEventListener('fullscreenchange', fn)
  }, [])

  const resetAll = () => {
    setExplode(0); setXray(false); setHiddenParts(new Set()); setAutoRotate(false)
    setShowGlass(true); setInspectedPart(null); select(null); resetCamera()
  }

  const onKeyDown = (e) => {
    if (e.target?.tagName === 'INPUT' || e.metaKey || e.ctrlKey || e.altKey) return
    const k = e.key.toLowerCase()
    const num = Number(k)
    if (num >= 1 && num <= CAMERA_PRESETS.length) { handleSelectPreset(CAMERA_PRESETS[num - 1]); return }
    switch (k) {
      case 'r': resetCamera(); break
      case 'e': setExplode((v) => (v > 0.5 ? 0 : 1)); break
      case 'x': setXray((v) => !v); break
      case 'g': setShowGlass((v) => !v); break
      case ' ': e.preventDefault(); setAutoRotate((v) => !v); break
      case 'f': if (selectedType) focusPart(selectedType); break
      case 'h': if (selectedType) toggleHidden(selectedType); break
      case 'escape': if (inspectedPart) exitInspect(); else select(null); break
      case 'delete': case 'backspace':
        if (selectedType && selectedType !== 'case' && selections?.[selectedType]) { onRemovePart?.(selectedType); select(null) }
        break
      default:
    }
  }

  const selProduct = selectedType ? selections?.[selectedType] : null
  const selMeta = selectedType ? PART_META[selectedType] : null

  return (
    <div
      ref={wrapperRef}
      tabIndex={0}
      onKeyDown={onKeyDown}
      onPointerEnter={() => wrapperRef.current?.focus({ preventScroll: true })}
      style={{
        background: isLight
          ? 'radial-gradient(circle at 50% 30%, #ffffff 0%, #f1f5f9 60%, #e2e8f0 100%)'
          : 'radial-gradient(circle at 50% 35%, #0f172a 0%, #090d16 55%, #020408 100%)',
        border: isLight ? '1px solid rgba(0, 0, 0, 0.08)' : '1px solid rgba(255, 255, 255, 0.08)',
        boxShadow: isLight
          ? '0 20px 40px -15px rgba(0, 0, 0, 0.07), inset 0 1px 0 0 rgba(255, 255, 255, 0.9)'
          : '0 30px 60px -15px rgba(0, 0, 0, 0.8), inset 0 1px 0 0 rgba(255, 255, 255, 0.1)',
      }}
      className="pc3d-canvas-wrapper relative outline-none"
    >
      {/* ── Inspect Mode Floating HUD Banner ──────────────────── */}
      {inspectedPart && (
        <div className="absolute top-3 left-1/2 -translate-x-1/2 z-50 flex items-center justify-between gap-4 bg-slate-900 border border-purple-500/80 rounded-2xl px-5 py-2.5 shadow-2xl backdrop-blur-2xl max-w-xl w-[90%] sm:w-auto">
          <div className="flex items-center gap-3 min-w-0">
            <span className="relative flex h-3 w-3 shrink-0">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-purple-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-3 w-3 bg-purple-500"></span>
            </span>
            <div className="min-w-0">
              <div className="text-xs font-bold text-white flex items-center gap-1.5 truncate">
                <span className="text-purple-400 uppercase tracking-wider text-[10px] font-black shrink-0">Bục Xoay 360°:</span>
                <span className="text-white font-extrabold truncate">
                  {selections?.[inspectedPart]?.name || PART_META[inspectedPart]?.label}
                </span>
              </div>
              <div className="text-[10px] text-slate-300">
                Cuộn chuột để zoom • Kéo để xoay 360° • Thoát để quay lại thùng máy
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={exitInspect}
            className="flex items-center gap-1.5 shrink-0 px-3.5 py-1.5 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold transition-all shadow-lg shadow-purple-600/40 active:scale-95 cursor-pointer"
          >
            <X className="h-3.5 w-3.5" />
            <span>Thoát</span>
          </button>
        </div>
      )}

      {/* ── Top HUD: Balanced & Responsive (Hidden during 360 Inspect) ──── */}
      {!inspectedPart && (
        <div className="pc3d-hud-top flex flex-wrap sm:flex-nowrap items-center justify-between gap-1.5 sm:gap-2 pointer-events-none">
          {/* Left: Studio Environment & Dream Gaming Setup 3D Transition */}
          <div className="flex items-center gap-1 sm:gap-1.5 pointer-events-auto shrink-0">
            {/* Showroom Sáng vs Dark Studio Toggle */}
            <button
              type="button"
              onClick={() => setEnvKey((k) => (k === 'showroom' ? 'buildcores' : 'showroom'))}
              className={`flex items-center gap-1 sm:gap-1.5 px-2 sm:px-3 py-1 sm:py-1.5 rounded-full text-[11px] sm:text-xs font-bold transition-all shadow-md whitespace-nowrap ${
                isLight
                  ? 'bg-white/95 text-slate-800 border border-slate-200/80 hover:bg-slate-50'
                  : 'bg-slate-950/85 text-amber-300 border border-amber-500/30 hover:bg-slate-900'
              }`}
            >
              <Sun className={`h-3.5 w-3.5 shrink-0 ${isLight ? 'text-amber-500' : 'text-amber-400'}`} />
              <span className="hidden sm:inline">{isLight ? 'Showroom Sáng' : 'Dark Studio'}</span>
              <span className="sm:hidden">{isLight ? 'Sáng' : 'Tối'}</span>
            </button>

            {/* Dream Setup 3D Full Gaming Room Switcher */}
            <button
              type="button"
              onClick={handleToggleDreamSetup}
              title="Chuyển cảnh sang Góc Gaming Dream Setup 3D hoàn chỉnh (Bàn ghế, 2 Màn hình, Phím Chuột, Loa, Tai nghe & Dàn PC)"
              className={`flex items-center gap-1 sm:gap-1.5 px-2.5 sm:px-3.5 py-1 sm:py-1.5 rounded-full text-[11px] sm:text-xs font-black transition-all shadow-lg select-none cursor-pointer whitespace-nowrap ${
                isDreamSetup
                  ? 'bg-gradient-to-r from-purple-600 via-pink-600 to-indigo-600 text-white ring-2 ring-purple-300 shadow-purple-500/50 sm:scale-105'
                  : 'bg-gradient-to-r from-purple-950/90 to-indigo-950/90 text-purple-200 border border-purple-500/50 hover:border-purple-400 hover:shadow-purple-500/30'
              }`}
            >
              <Sparkles className="h-3.5 w-3.5 text-purple-300 animate-pulse shrink-0" />
              <span className="hidden sm:inline">{isDreamSetup ? 'Thoát Góc Gaming 3D' : 'Dream Setup 3D (Góc Gaming)'}</span>
              <span className="sm:hidden">{isDreamSetup ? 'Thoát 3D' : 'Dream 3D'}</span>
            </button>
          </div>

          {/* Center: Camera Preset Dropdown Menu */}
          <div className="relative pointer-events-auto shrink-0">
            <button
              type="button"
              onPointerDown={(e) => e.stopPropagation()}
              onClick={(e) => {
                e.stopPropagation()
                setShowCameraMenu((m) => !m)
              }}
              title="Nhấn để đổi góc nhìn camera 3D"
              className="flex items-center gap-1 sm:gap-1.5 px-2.5 sm:px-3 py-1 rounded-full bg-slate-950/80 hover:bg-slate-900 border border-white/15 backdrop-blur-xl shadow-lg transition-all text-[11px] sm:text-xs font-bold text-white select-none cursor-pointer whitespace-nowrap"
            >
              <Camera className="h-3 w-3 text-cyan-400 shrink-0" />
              <span className="max-w-[115px] sm:max-w-none truncate">{activeCameraList[safePresetIndex]?.name}</span>
              <ChevronDown className="h-3 w-3 text-slate-400 shrink-0" />
            </button>

            {showCameraMenu && (
              <div
                onPointerDown={(e) => e.stopPropagation()}
                className="absolute top-full left-0 sm:left-1/2 sm:-translate-x-1/2 mt-2 w-52 bg-slate-950/95 border border-white/15 rounded-2xl p-1.5 shadow-2xl backdrop-blur-2xl z-50 flex flex-col gap-0.5"
              >
                {activeCameraList.map((p, idx) => (
                  <button
                    key={p.id}
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation()
                      handleSelectPreset(p)
                      setShowCameraMenu(false)
                    }}
                    className={`flex items-center gap-2 px-2.5 py-1.5 rounded-xl text-xs font-medium transition-all text-left ${
                      idx === safePresetIndex
                        ? 'bg-cyan-500/25 text-cyan-300 font-bold border border-cyan-400/30'
                        : 'text-slate-300 hover:bg-white/10 hover:text-white'
                    }`}
                  >
                    <span className="h-1.5 w-1.5 rounded-full bg-cyan-400" />
                    <span>{p.name}</span>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Right: Symmetrical Action Icons Pill */}
          <div className="flex items-center gap-0.5 sm:gap-1 p-0.5 sm:p-1 rounded-full bg-slate-950/80 border border-white/15 backdrop-blur-xl shadow-xl pointer-events-auto shrink-0">
            <button
              type="button"
              onClick={() => setShowGlass((g) => !g)}
              title={`${showGlass ? 'Tháo' : 'Lắp'} kính cường lực (G)`}
              className={`h-6 w-6 sm:h-7 sm:w-7 flex items-center justify-center rounded-full transition-colors ${
                !showGlass ? 'bg-cyan-500/30 text-cyan-300' : 'text-slate-300 hover:text-white hover:bg-white/10'
              }`}
            >
              {showGlass ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
            </button>
            <button
              type="button"
              onClick={() => setAutoRotate((r) => !r)}
              title="Tự động xoay 360° (Space)"
              className={`h-6 w-6 sm:h-7 sm:w-7 flex items-center justify-center rounded-full transition-colors ${
                autoRotate ? 'bg-cyan-500/30 text-cyan-300' : 'text-slate-300 hover:text-white hover:bg-white/10'
              }`}
            >
              {autoRotate ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
            </button>
            <button
              type="button"
              onClick={resetCamera}
              title="Đặt lại góc nhìn (R)"
              className="h-6 w-6 sm:h-7 sm:w-7 flex items-center justify-center rounded-full text-slate-300 hover:text-white hover:bg-white/10 transition-colors"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={takeScreenshot}
              title="Chụp ảnh cấu hình"
              className="h-6 w-6 sm:h-7 sm:w-7 flex items-center justify-center rounded-full text-slate-300 hover:text-white hover:bg-white/10 transition-colors"
            >
              <ImageDown className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={toggleFullscreen}
              title="Toàn màn hình"
              className="h-6 w-6 sm:h-7 sm:w-7 flex items-center justify-center rounded-full text-slate-300 hover:text-white hover:bg-white/10 transition-colors"
            >
              {isFullscreen ? <Minimize2 className="h-3.5 w-3.5" /> : <Maximize2 className="h-3.5 w-3.5" />}
            </button>
            <button
              type="button"
              onClick={() => setShowHelp((h) => !h)}
              title="Hướng dẫn phím tắt"
              className={`hidden sm:flex h-7 w-7 items-center justify-center rounded-full transition-colors ${
                showHelp ? 'bg-cyan-500/30 text-cyan-300' : 'text-slate-300 hover:text-white hover:bg-white/10'
              }`}
            >
              <HelpCircle className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      {/* Floating Shortcut Help Modal */}
      {showHelp && (
        <div className="absolute top-14 right-4 z-50 pointer-events-auto rounded-2xl border border-white/15 bg-slate-950/92 p-3.5 shadow-2xl backdrop-blur-2xl w-64 animate-in fade-in duration-200">
          <div className="mb-2 flex items-center justify-between text-[11px] font-bold uppercase tracking-wider text-cyan-400">
            <span>Hướng dẫn phím tắt</span>
            <button type="button" onClick={() => setShowHelp(false)} className="text-slate-400 hover:text-white">
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
          <ul className="space-y-1.5">
            {HELP_ITEMS.map(([k, v]) => (
              <li key={k} className="flex justify-between gap-2 text-[10.5px]">
                <span className="shrink-0 rounded bg-white/10 px-1.5 py-0.5 font-mono font-bold text-slate-100">{k}</span>
                <span className="text-right text-slate-300">{v}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* ── Bottom HUD: Symmetrical VinFast Carousel & Controls ── */}
      <div className="pc3d-hud-bottom flex flex-wrap sm:flex-nowrap items-center justify-center sm:justify-between gap-1.5 sm:gap-2 pointer-events-none">
        {/* Left: Hotspot Toggle & Chunked Streaming Progress Indicator */}
        <div className="flex items-center gap-1 sm:gap-1.5 pointer-events-auto shrink-0">
          {/* Hotspots Toggle */}
          <button
            type="button"
            onClick={() => setShowHotspots((h) => !h)}
            title="Bật/Tắt điểm chạm tương tác 3D trên linh kiện"
            className={`flex items-center gap-1 sm:gap-1.5 px-2 sm:px-3 py-1.5 rounded-full text-xs font-bold transition-all shadow-lg shrink-0 whitespace-nowrap select-none ${
              showHotspots
                ? 'bg-slate-950/90 text-cyan-300 border border-cyan-400/60 ring-1 ring-cyan-400/30'
                : 'bg-slate-950/80 text-slate-400 border border-white/10 hover:text-white'
            }`}
          >
            <span className={`h-2 w-2 rounded-full shrink-0 ${showHotspots ? 'bg-cyan-400 animate-ping' : 'bg-slate-500'}`} />
            <span className="hidden 2xl:inline">Điểm chạm 3D</span>
            <span className="2xl:hidden">Điểm 3D</span>
          </button>

          {/* Progressive Part-by-Part Streaming Status Badge */}
          {!streamProgress.isComplete && (
            <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-950/85 border border-cyan-500/40 text-[10px] font-bold text-cyan-300 shadow-lg whitespace-nowrap">
              <span className="h-2 w-2 rounded-full bg-cyan-400 animate-ping" />
              <span>Nạp từng bộ phận: {streamProgress.loadedCount}/{streamProgress.totalCount} ({streamProgress.currentPartLabel})</span>
            </div>
          )}
        </div>

        {/* Center: VinFast Carousel Angle Switcher (< • • • • • • >) */}
        <div className="flex items-center gap-1 sm:gap-1.5 bg-slate-950/85 border border-white/15 px-1.5 sm:px-2.5 py-1.5 rounded-full shadow-2xl backdrop-blur-xl pointer-events-auto shrink-0 select-none">
          <button
            type="button"
            onClick={handlePrevPreset}
            title="Góc nhìn trước (‹)"
            className="flex h-5 w-5 sm:h-6 sm:w-6 items-center justify-center rounded-full text-slate-300 hover:text-white hover:bg-white/10 transition-colors"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
          </button>

          <span className="text-[10px] sm:text-xs font-bold text-slate-200 px-1 truncate max-w-[110px] sm:max-w-none">
            {activeCameraList[safePresetIndex]?.name}
          </span>

          <div className="hidden lg:flex items-center gap-1 px-0.5">
            {activeCameraList.map((p, idx) => (
              <span
                key={p.id}
                onClick={() => handleSelectPreset(p)}
                title={p.name}
                className={`h-1.5 rounded-full transition-all cursor-pointer ${
                  idx === safePresetIndex ? 'w-3.5 sm:w-4.5 bg-cyan-400' : 'w-1.5 bg-white/30 hover:bg-white/60'
                }`}
              />
            ))}
          </div>

          <button
            type="button"
            onClick={handleNextPreset}
            title="Góc nhìn tiếp theo (›)"
            className="flex h-5 w-5 sm:h-6 sm:w-6 items-center justify-center rounded-full text-slate-300 hover:text-white hover:bg-white/10 transition-colors"
          >
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>

        {/* Right: Explode Slider (Đã bỏ Bảng màu & Luồng khí) */}
        <div className="flex items-center gap-1 sm:gap-1.5 pointer-events-auto shrink-0">
          <div className="flex items-center gap-1 sm:gap-1.5 px-1.5 sm:px-2.5 py-1.5 rounded-full text-xs font-bold bg-slate-950/80 text-slate-200 border border-white/15 shadow-lg shrink-0 whitespace-nowrap select-none">
            <Move3d className="h-3.5 w-3.5 text-cyan-400 shrink-0" />
            <span className="hidden 2xl:inline text-[11px]">Bóc tách:</span>
            <input
              type="range"
              min="0"
              max="1"
              step="0.01"
              value={explode}
              onChange={(e) => setExplode(Number(e.target.value))}
              className="w-8 sm:w-12 md:w-14 h-1 cursor-pointer accent-cyan-400"
              title="Kéo để bóc tách các linh kiện ra xa nhau"
            />
            <span className="text-[10px] font-mono text-cyan-300 w-5 sm:w-6 text-right">
              {Math.round(explode * 100)}%
            </span>
          </div>
        </div>
      </div>

      {/* ── 3D Canvas (Adaptive 1.5x DPR + Hardware MSAA + Optimized 1024 Shadow Map) ── */}
      <Canvas
        camera={{ position: [1.35, 0.40, 4.45], fov: 38, near: 0.05, far: 60 }}
        dpr={[1, Math.min(typeof window !== 'undefined' ? window.devicePixelRatio || 1.5 : 1.5, 1.5)]}
        shadows="soft"
        gl={{
          antialias: true,
          alpha: false,
          stencil: false,
          depth: true,
          powerPreference: 'high-performance',
          preserveDrawingBuffer: false,
          toneMapping: 3, /* ACESFilmic */
          toneMappingExposure: currentEnv.exposure,
        }}
        onPointerMissed={() => select(null)}
      >
        <GlScreenshotBridge glRef={glBridgeRef} />
        <AdaptiveDpr pixelated={false} />
        <AdaptiveEvents />
        <Suspense fallback={<Loader />}>
          {!currentEnv.hasBg && <color attach="background" args={[currentEnv.bgColor || '#06080e']} />}
          {currentEnv.hasFog && <fog attach="fog" args={['#06080d', 8, 18]} />}

          <ambientLight intensity={currentEnv.ambientIntensity || (currentEnv.hasBg ? 0.75 : 0.45)} color="#fff8f0" />

          <directionalLight
            position={[4.5, 2.8, 4.0]}
            intensity={currentEnv.sunIntensity}
            color={currentEnv.sunColor}
            castShadow
            shadow-mapSize-width={1024}
            shadow-mapSize-height={1024}
            shadow-camera-near={0.5}
            shadow-camera-far={12}
            shadow-camera-left={-3.5}
            shadow-camera-right={3.5}
            shadow-camera-top={3.5}
            shadow-camera-bottom={-3.5}
            shadow-bias={-0.0004}
          />
          <directionalLight position={[-3.5, 2.5, 3.0]} intensity={1.2} color="#dbeafe" />
          <directionalLight position={[-2.5, 3.0, -5.0]} intensity={1.0} color="#b8c8e0" />
          <directionalLight position={[0.2, 5.0, 0.5]} intensity={1.4} color="#ffffff" />
          <spotLight position={[0.8, 0.5, 2.5]} angle={0.45} penumbra={0.6} intensity={currentEnv.hasBg ? 4.0 : 3.0} color="#ffffff" distance={6} />

          {currentTheme.intensity > 0 && (
            <>
              <pointLight position={[0, 0.2, 0.3]} intensity={currentTheme.intensity * 1.0} color={currentTheme.primary} distance={3.2} />
              <pointLight position={[0.5, -0.3, 0.3]} intensity={currentTheme.intensity * 0.7} color={currentTheme.secondary} distance={2.8} />
            </>
          )}

          {currentEnv.hasGrid && !isDreamSetup && !inspectedPart && (
            <gridHelper args={[16, 16, '#1e293b', '#141b2a']} position={[0, -1.35, 0]} />
          )}

          <CameraController
            cameraTarget={cameraTarget}
            controlsRef={controlsRef}
            onTransitionEnd={() => setCameraTarget(null)}
          />

          {inspectedPart ? (
            <InspectStudio partKey={inspectedPart} selections={visualSelections} rgbThemeKey={rgbThemeKey} />
          ) : isDreamSetup ? (
            <DreamGamingSetup3D>
              <Scene
                selections={visualSelections}
                caseColor={effectiveCaseColor}
                hasCase={hasCase}
                showGlass={showGlass}
                verticalGpu={verticalGpu}
                rgbThemeKey={rgbThemeKey}
                readyParts={readyParts}
                isDreamSetup={true}
                selectedType={selectedType}
                hiddenParts={hiddenParts}
                explode={explode}
                xray={xray}
                registry={registry}
                onSelect={onSelectPart}
                onChangePart={onPartClick}
                onFocus={focusPart}
              />
            </DreamGamingSetup3D>
          ) : (
            <>
              <Scene
                selections={visualSelections}
                caseColor={effectiveCaseColor}
                hasCase={hasCase}
                showGlass={showGlass}
                verticalGpu={verticalGpu}
                rgbThemeKey={rgbThemeKey}
                readyParts={readyParts}
                isDreamSetup={false}
                selectedType={selectedType}
                hiddenParts={hiddenParts}
                explode={explode}
                xray={xray}
                registry={registry}
                onSelect={onSelectPart}
                onChangePart={onPartClick}
                onFocus={focusPart}
              />

              {/* Showroom Turntable Pedestal (VinFast Style) */}
              <ShowroomPedestal isLight={isLight} />

              {/* Interactive 3D Hotspot Pins */}
              <HotspotPins
                selections={visualSelections}
                selectedType={selectedType}
                hiddenParts={hiddenParts}
                explode={explode}
                onSelectPart={focusPart}
                onChangePart={onPartClick}
                onInspectPart={handleInspect}
                visible={showHotspots && !isModalOpen}
              />
            </>
          )}

          <PostEffects theme={currentTheme} />

          <ContactShadows
            position={[0, isDreamSetup ? -2.29 : -1.34, 0]}
            opacity={currentEnv.hasBg ? 0.85 : 0.72}
            scale={isDreamSetup ? 12 : 10}
            blur={1.4}
            far={4.0}
            resolution={256}
            frames={1}
            color={currentEnv.hasBg ? '#2d251d' : '#000000'}
          />

          <SafePostEffects>
            <Environment frames={1} resolution={256}>
              <Lightformer intensity={2.4} rotation-x={Math.PI / 2} position={[0, 4.5, 0]} scale={[8, 8, 1]} color="#ffffff" />
              <Lightformer intensity={1.8} rotation-y={Math.PI / 2} position={[-5, 1.5, 0]} scale={[8, 3, 1]} color="#dbeafe" />
              <Lightformer intensity={1.8} rotation-y={-Math.PI / 2} position={[5, 1.5, 0]} scale={[8, 3, 1]} color="#f8fafc" />
              <Lightformer intensity={1.2} position={[0, 1.2, 5]} scale={[6, 3, 1]} color="#e0f2fe" />
            </Environment>
          </SafePostEffects>

          <OrbitControls
            ref={controlsRef}
            enablePan
            screenSpacePanning
            zoomToCursor
            enableDamping
            dampingFactor={0.06}
            target={ORBIT_TARGET}
            minDistance={0.35}
            maxDistance={14}
            minPolarAngle={0.05}
            maxPolarAngle={Math.PI / 2 + 0.35}
            autoRotate={autoRotate}
            autoRotateSpeed={1.2}
            makeDefault
          />
        </Suspense>
      </Canvas>
    </div>
  )
}
