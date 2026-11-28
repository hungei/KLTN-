/**
 * pcTextures.js — Ultra-Definition Procedural Canvas Texture Generator
 *
 * Generates vector-grade, micro-detailed textures for PC components:
 * - Motherboard PCB circuit traces, silkscreen typography, solder pads, VRM lines
 * - CPU IHS laser-engraved typography, QR matrix, and specifications
 * - GPU shroud brushed carbon texture, fan holographic badges, RTX logo
 * - SSD M.2 label with PCIe 5.0 high-speed markings
 * - PSU 80 PLUS Gold certification badge & spec plate
 */
import * as THREE from 'three'

/** 1. Motherboard Multi-Layer PCB Texture (2048x2048 Ultra-HD) */
export function getMotherboardTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = 2048
  canvas.height = 2048
  const ctx = canvas.getContext('2d')

  // Dark matte circuit board background (military-grade 8-layer matte black PCB)
  ctx.fillStyle = '#080b10'
  ctx.fillRect(0, 0, 2048, 2048)

  // Micro fiberglass weave texture
  ctx.strokeStyle = '#0e141f'
  ctx.lineWidth = 1
  for (let i = 0; i < 2048; i += 8) {
    ctx.beginPath()
    ctx.moveTo(0, i)
    ctx.lineTo(2048, i)
    ctx.stroke()
    ctx.beginPath()
    ctx.moveTo(i, 0)
    ctx.lineTo(i, 2048)
    ctx.stroke()
  }

  // Inner power plane copper areas (subtle dark bronze)
  ctx.fillStyle = '#141824'
  ctx.fillRect(200, 300, 900, 600)
  ctx.fillRect(800, 1100, 1000, 700)

  // Sub-surface circuit bus lines (dark slate)
  ctx.strokeStyle = '#182438'
  ctx.lineWidth = 3
  for (let i = 0; i < 120; i++) {
    ctx.beginPath()
    const startX = 300 + (i % 35) * 45
    const startY = 160 + Math.floor(i / 35) * 420
    ctx.moveTo(startX, startY)
    ctx.lineTo(startX + 90, startY + 90)
    ctx.lineTo(startX + 320, startY + 90)
    ctx.stroke()
  }

  // Golden Copper High-Speed Data Trace Lines connecting CPU, RAM & PCIe
  ctx.strokeStyle = '#a88132'
  ctx.lineWidth = 2.4
  for (let i = 0; i < 90; i++) {
    ctx.beginPath()
    const y = 440 + i * 16
    ctx.moveTo(680, y)
    ctx.lineTo(920, y)
    ctx.lineTo(1040, y + 60)
    ctx.lineTo(1520, y + 60)
    ctx.stroke()
  }

  // High-density Differential Trace Pairs (RAM bus) with serpentine length-matching
  ctx.strokeStyle = '#caa042'
  ctx.lineWidth = 1.8
  for (let i = 0; i < 48; i++) {
    const x = 1160 + i * 14
    ctx.beginPath()
    ctx.moveTo(x, 240)
    ctx.lineTo(x, 520)
    // Serpentine wiggles for timing synchronization
    if (i % 3 === 0) {
      ctx.lineTo(x + 8, 540)
      ctx.lineTo(x - 8, 560)
      ctx.lineTo(x, 580)
    } else {
      ctx.lineTo(x, 580)
    }
    ctx.lineTo(x + 35, 640)
    ctx.lineTo(x + 35, 780)
    ctx.stroke()
  }

  // Solder pads and SMD component clusters (resistors/capacitors)
  ctx.fillStyle = '#d4af52'
  for (let i = 0; i < 600; i++) {
    const x = (i * 73) % 1920 + 60
    const y = (i * 97) % 1920 + 60
    ctx.fillRect(x, y, 7, 5)
    ctx.fillRect(x + 10, y, 7, 5)
    // Mini SMD resistor body (ceramic black)
    ctx.fillStyle = '#111827'
    ctx.fillRect(x + 4, y, 9, 5)
    ctx.fillStyle = '#d4af52'
  }

  // IC chip solder legs & BGA ball arrays
  for (let c = 0; c < 8; c++) {
    const chipX = 400 + (c % 4) * 350
    const chipY = 1200 + Math.floor(c / 4) * 350
    // Chip body
    ctx.fillStyle = '#0f172a'
    ctx.fillRect(chipX, chipY, 90, 90)
    // Pins around chip
    ctx.fillStyle = '#e2e8f0'
    for (let p = 0; p < 8; p++) {
      ctx.fillRect(chipX - 10, chipY + 10 + p * 9, 8, 4)
      ctx.fillRect(chipX + 92, chipY + 10 + p * 9, 8, 4)
      ctx.fillRect(chipX + 10 + p * 9, chipY - 10, 4, 8)
      ctx.fillRect(chipX + 10 + p * 9, chipY + 92, 4, 8)
    }
    // Chip label
    ctx.fillStyle = '#64748b'
    ctx.font = 'bold 10px monospace'
    ctx.fillText(`IC-${c + 1}`, chipX + 25, chipY + 48)
  }

  // Ground plane vias (gold plated circular rings)
  ctx.strokeStyle = '#b89038'
  ctx.lineWidth = 1.8
  for (let i = 0; i < 400; i++) {
    const vx = (i * 89) % 1900 + 80
    const vy = (i * 113) % 1900 + 80
    ctx.beginPath()
    ctx.arc(vx, vy, 3.5, 0, Math.PI * 2)
    ctx.stroke()
  }

  // Silk-Screen Crisp White/Silver Typography & Technical Markings
  ctx.fillStyle = '#78889b'
  ctx.font = 'bold 20px monospace'
  ctx.fillText('PCIEX16_GEN5 (CPU DIRECT 128GB/s)', 440, 1360)
  ctx.fillText('PCIEX4_GEN4 (CHIPSET CONTROLLER)', 440, 1660)
  ctx.fillText('M2_1 (PCIE 5.0 x4 HEATSINK READY)', 800, 1040)
  ctx.fillText('M2_2 (PCIE 4.0 x4 NVMe EXTENSION)', 800, 1200)
  ctx.fillText('DDR5_A1 / DDR5_A2 (DUAL CHANNEL A 6400+ MT/s)', 1320, 360)
  ctx.fillText('DDR5_B1 / DDR5_B2 (DUAL CHANNEL B 6400+ MT/s)', 1520, 360)
  ctx.fillText('ATX_PWR 24PIN (12V HIGH CURRENT SOLID PINS)', 1640, 840)
  ctx.fillText('SUPREMEFX 7.1 HD AUDIO CODEC • ALC4082 + ESS SABRE', 200, 1760)
  ctx.fillText('Q-LED DIAGNOSTIC: [CPU] [DRAM] [VGA] [BOOT]', 1640, 240)
  ctx.fillText('FAN_CPU / AIO_PUMP / CHA_FAN1 / CHA_FAN2 (PWM 4-PIN)', 600, 260)

  // Motherboard Model Badge in Silk-screen
  ctx.fillStyle = '#94a3b8'
  ctx.font = 'black 38px sans-serif'
  ctx.fillText('ROG STRIX B650-E GAMING WIFI', 920, 920)
  ctx.font = 'bold 18px sans-serif'
  ctx.fillText('MILITARY-GRADE 8-LAYER PCB • 16+2+2 POWER STAGES • 110A SPS', 920, 960)

  const texture = new THREE.CanvasTexture(canvas)
  texture.anisotropy = 16
  return texture
}

/** 2. CPU IHS Laser-Engraved Texture (512x512) */
export function getCpuIhsTexture(brand = 'AMD', model = 'Ryzen 7') {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 512
  const ctx = canvas.getContext('2d')

  // Brushed nickel metal gradient
  const grad = ctx.createLinearGradient(0, 0, 512, 512)
  grad.addColorStop(0, '#c7d2de')
  grad.addColorStop(0.3, '#edf3fa')
  grad.addColorStop(0.5, '#dfe7f0')
  grad.addColorStop(0.8, '#cbd8e6')
  grad.addColorStop(1, '#bcc8d6')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 512, 512)

  // Subtle circular brushed milling pattern
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.25)'
  ctx.lineWidth = 1
  for (let r = 20; r < 320; r += 8) {
    ctx.beginPath()
    ctx.arc(256, 256, r, 0, Math.PI * 2)
    ctx.stroke()
  }

  // Beveled outer edge frame
  ctx.strokeStyle = '#7c8d9f'
  ctx.lineWidth = 8
  ctx.strokeRect(16, 16, 480, 480)

  const isIntel = brand.toUpperCase().includes('INTEL')

  // Brand Header Logo
  ctx.fillStyle = '#0f172a'
  ctx.textAlign = 'center'
  if (isIntel) {
    ctx.font = 'black 48px sans-serif'
    ctx.fillText('intel.', 256, 165)
    ctx.font = 'bold 34px sans-serif'
    ctx.fillText('CORE i9', 256, 225)
    ctx.font = '16px monospace'
    ctx.fillText('14900K • LGA1700 • UNLOCKED', 256, 265)
  } else {
    ctx.font = 'black 52px sans-serif'
    ctx.fillText('AMD', 256, 155)
    ctx.font = 'bold 38px sans-serif'
    ctx.fillText('RYZEN 7', 256, 220)
    ctx.font = '16px monospace'
    ctx.fillText('7800X3D • AM5 • 3D V-CACHE', 256, 260)
  }

  // Laser Serial Number & Spec lines
  ctx.font = '13px monospace'
  ctx.fillStyle = '#334155'
  ctx.fillText('DIFFUSED IN GERMANY • MADE IN MALAYSIA', 256, 325)
  ctx.fillText('S/N: 9JE29480104829 • TDP 120W • 5.0GHz', 256, 355)

  // 2D DataMatrix QR Square
  ctx.fillStyle = '#0f172a'
  for (let r = 0; r < 7; r++) {
    for (let c = 0; c < 7; c++) {
      if ((r + c) % 2 === 0 || (r * c) % 3 === 0 || r === 0 || c === 0) {
        ctx.fillRect(215 + c * 12, 395 + r * 12, 10, 10)
      }
    }
  }

  const texture = new THREE.CanvasTexture(canvas)
  texture.anisotropy = 8
  return texture
}

/** 3. GPU Shroud Carbon / Brushed Metal Texture (2048x1024 Ultra-HD) */
export function getGpuShroudTexture(isWhite = false) {
  const canvas = document.createElement('canvas')
  canvas.width = 2048
  canvas.height = 1024
  const ctx = canvas.getContext('2d')

  // Base metal
  ctx.fillStyle = isWhite ? '#edf2f7' : '#0c1017'
  ctx.fillRect(0, 0, 2048, 1024)

  // 3K Carbon Weave Diagonal Micro-ribs
  ctx.strokeStyle = isWhite ? '#d8e0ec' : '#161c28'
  ctx.lineWidth = 4
  for (let x = -1000; x < 3000; x += 20) {
    ctx.beginPath()
    ctx.moveTo(x, 0)
    ctx.lineTo(x + 600, 1024)
    ctx.stroke()
  }

  // Cross-weave pattern
  ctx.strokeStyle = isWhite ? '#ccd5e2' : '#121620'
  ctx.lineWidth = 2
  for (let x = -1000; x < 3000; x += 40) {
    ctx.beginPath()
    ctx.moveTo(x + 600, 0)
    ctx.lineTo(x, 1024)
    ctx.stroke()
  }

  // Geometric Chamfer Lines (Anodized Aluminum Accents)
  ctx.strokeStyle = isWhite ? '#94a3b8' : '#334155'
  ctx.lineWidth = 3
  ctx.strokeRect(60, 60, 1928, 904)

  // Laser Etched GeForce RTX typography
  ctx.fillStyle = isWhite ? '#334155' : '#94a3b8'
  ctx.font = 'black 64px sans-serif'
  ctx.fillText('GEFORCE RTX', 240, 260)

  ctx.font = 'bold 30px monospace'
  ctx.fillStyle = '#10b981'
  ctx.fillText('RTX 4090 • 24GB GDDR6X • DLSS 3.5 • ADA LOVELACE', 244, 320)

  // Geometric diagonal ventilation slit silhouettes
  ctx.fillStyle = isWhite ? '#cbd5e1' : '#06080c'
  for (let s = 0; s < 18; s++) {
    ctx.save()
    ctx.translate(1200 + s * 38, 200)
    ctx.rotate(0.45)
    ctx.fillRect(0, 0, 16, 180)
    ctx.restore()
  }

  const texture = new THREE.CanvasTexture(canvas)
  texture.anisotropy = 16
  return texture
}

/** 4. Holographic Center Fan Sticker (256x256) */
export function getFanBadgeTexture(brand = 'ROG') {
  const canvas = document.createElement('canvas')
  canvas.width = 256
  canvas.height = 256
  const ctx = canvas.getContext('2d')
  const isWhiteBadge = brand.includes('WHITE')

  if (isWhiteBadge) {
    // Pearlescent silver-white holographic shimmer for Snow White builds
    const grad = ctx.createRadialGradient(128, 128, 8, 128, 128, 128)
    grad.addColorStop(0, '#ffffff')
    grad.addColorStop(0.3, '#f8fafc')
    grad.addColorStop(0.55, '#e2e8f0')
    grad.addColorStop(0.8, '#cbd5e1')
    grad.addColorStop(1, '#94a3b8')
    ctx.fillStyle = grad
    ctx.beginPath()
    ctx.arc(128, 128, 128, 0, Math.PI * 2)
    ctx.fill()

    // Inner chrome accent ring
    ctx.strokeStyle = '#38bdf8'
    ctx.lineWidth = 3
    ctx.beginPath()
    ctx.arc(128, 128, 110, 0, Math.PI * 2)
    ctx.stroke()

    // Geometric ROG center emblem in deep gunmetal
    ctx.fillStyle = '#1e293b'
    ctx.font = '900 36px sans-serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText('ROG', 128, 128)
  } else {
    // Circular holographic gradient with iridescent rainbow shimmer
    const grad = ctx.createRadialGradient(128, 128, 8, 128, 128, 128)
    grad.addColorStop(0, '#38bdf8')
    grad.addColorStop(0.3, '#818cf8')
    grad.addColorStop(0.5, '#c084fc')
    grad.addColorStop(0.75, '#1e293b')
    grad.addColorStop(1, '#090d16')
    ctx.fillStyle = grad
    ctx.beginPath()
    ctx.arc(128, 128, 128, 0, Math.PI * 2)
    ctx.fill()

    // Inner chrome ring
    ctx.strokeStyle = '#e2e8f0'
    ctx.lineWidth = 4
    ctx.beginPath()
    ctx.arc(128, 128, 110, 0, Math.PI * 2)
    ctx.stroke()

    // Geometric center emblem
    ctx.fillStyle = '#ffffff'
    ctx.font = 'black 36px sans-serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(brand.slice(0, 4).toUpperCase(), 128, 128)
  }

  const texture = new THREE.CanvasTexture(canvas)
  return texture
}

/** 5. High-Speed M.2 NVMe SSD Label Texture (512x128) */
export function getSsdTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 128
  const ctx = canvas.getContext('2d')

  // Matte black PCB finish
  ctx.fillStyle = '#0f172a'
  ctx.fillRect(0, 0, 512, 128)

  // Copper thermal spreader band
  const grad = ctx.createLinearGradient(0, 0, 512, 0)
  grad.addColorStop(0, '#1e293b')
  grad.addColorStop(0.6, '#0f172a')
  grad.addColorStop(0.8, '#d97706')
  grad.addColorStop(1, '#b45309')
  ctx.fillStyle = grad
  ctx.fillRect(360, 8, 140, 112)

  // Brand & Model
  ctx.fillStyle = '#ffffff'
  ctx.font = 'black 24px sans-serif'
  ctx.fillText('SAMSUNG', 24, 45)

  ctx.fillStyle = '#ef4444'
  ctx.font = 'black 24px sans-serif'
  ctx.fillText('990 PRO', 165, 45)

  ctx.fillStyle = '#94a3b8'
  ctx.font = 'bold 12px monospace'
  ctx.fillText('PCIe 4.0 NVMe M.2 2280 • 2TB', 24, 75)
  ctx.fillText('READ: 7450 MB/s • WRITE: 6900 MB/s', 24, 98)

  const texture = new THREE.CanvasTexture(canvas)
  return texture
}

/** 6. Motherboard Circuit Traces Normal/Bump Map (2048x2048 Ultra-HD) */
export function getMotherboardBumpMap() {
  const canvas = document.createElement('canvas')
  canvas.width = 2048
  canvas.height = 2048
  const ctx = canvas.getContext('2d')

  // Flat base (middle gray = height 0)
  ctx.fillStyle = '#808080'
  ctx.fillRect(0, 0, 2048, 2048)

  // Raised copper traces (lighter gray = elevated)
  ctx.strokeStyle = '#c8c8c8'
  ctx.lineWidth = 3.6
  for (let i = 0; i < 90; i++) {
    ctx.beginPath()
    const y = 440 + i * 16
    ctx.moveTo(680, y)
    ctx.lineTo(920, y)
    ctx.lineTo(1040, y + 60)
    ctx.lineTo(1520, y + 60)
    ctx.stroke()
  }

  // RAM bus differential pairs
  ctx.lineWidth = 2.5
  for (let i = 0; i < 48; i++) {
    const x = 1160 + i * 14
    ctx.beginPath()
    ctx.moveTo(x, 240)
    ctx.lineTo(x, 520)
    if (i % 3 === 0) {
      ctx.lineTo(x + 8, 540)
      ctx.lineTo(x - 8, 560)
      ctx.lineTo(x, 580)
    } else {
      ctx.lineTo(x, 580)
    }
    ctx.lineTo(x + 35, 640)
    ctx.lineTo(x + 35, 780)
    ctx.stroke()
  }

  // Raised solder pads (white = maximum height)
  ctx.fillStyle = '#ffffff'
  for (let i = 0; i < 600; i++) {
    const x = (i * 73) % 1920 + 60
    const y = (i * 97) % 1920 + 60
    ctx.fillRect(x, y, 7, 5)
    ctx.fillRect(x + 10, y, 7, 5)
  }

  // Ground vias (recessed dark rings)
  ctx.strokeStyle = '#303030'
  ctx.lineWidth = 2
  for (let i = 0; i < 400; i++) {
    const vx = (i * 89) % 1900 + 80
    const vy = (i * 113) % 1900 + 80
    ctx.beginPath()
    ctx.arc(vx, vy, 3.5, 0, Math.PI * 2)
    ctx.stroke()
  }

  const texture = new THREE.CanvasTexture(canvas)
  texture.anisotropy = 16
  return texture
}

/** 7. Brushed Aluminum Scratch Texture (1024x1024 Ultra-HD) */
export function getBrushedMetalTexture(isWhite = false) {
  const canvas = document.createElement('canvas')
  canvas.width = 1024
  canvas.height = 1024
  const ctx = canvas.getContext('2d')

  // Base metallic gray
  ctx.fillStyle = isWhite ? '#e2e8f0' : '#1e2430'
  ctx.fillRect(0, 0, 1024, 1024)

  // Horizontal fine scratch lines (directional brushed effect)
  ctx.lineWidth = 1
  for (let y = 0; y < 1024; y += 2) {
    const alpha = (Math.sin(y * 12.34) * 0.5 + 0.5) * (isWhite ? 0.18 : 0.28)
    ctx.strokeStyle = isWhite ? `rgba(255,255,255,${alpha})` : `rgba(255,255,255,${alpha * 0.75})`
    ctx.beginPath()
    ctx.moveTo(0, y)
    ctx.lineTo(1024, y)
    ctx.stroke()

    // Darker micro-hairlines
    if (y % 4 === 0) {
      ctx.strokeStyle = isWhite ? 'rgba(180,195,210,0.22)' : 'rgba(10,14,20,0.4)'
      ctx.beginPath()
      ctx.moveTo(0, y + 1)
      ctx.lineTo(1024, y + 1)
      ctx.stroke()
    }
  }

  const texture = new THREE.CanvasTexture(canvas)
  texture.wrapS = THREE.RepeatWrapping
  texture.wrapT = THREE.RepeatWrapping
  texture.repeat.set(2, 2)
  texture.anisotropy = 16
  return texture
}

/** 8. 3K Twill Carbon Weave Texture (512x512) */
export function getCarbonWeaveTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 512
  const ctx = canvas.getContext('2d')

  // Dark carbon base
  ctx.fillStyle = '#0a0d14'
  ctx.fillRect(0, 0, 512, 512)

  const size = 16
  for (let x = 0; x < 512; x += size) {
    for (let y = 0; y < 512; y += size) {
      const isAlt = ((x / size) + (y / size)) % 2 === 0
      ctx.fillStyle = isAlt ? '#181e2b' : '#0e121a'
      ctx.fillRect(x, y, size, size)

      // Weave rib
      ctx.strokeStyle = isAlt ? '#252e40' : '#141822'
      ctx.lineWidth = 1.5
      ctx.beginPath()
      if (isAlt) {
        ctx.moveTo(x, y)
        ctx.lineTo(x + size, y + size)
      } else {
        ctx.moveTo(x + size, y)
        ctx.lineTo(x, y + size)
      }
      ctx.stroke()
    }
  }

  const texture = new THREE.CanvasTexture(canvas)
  texture.wrapS = THREE.RepeatWrapping
  texture.wrapT = THREE.RepeatWrapping
  texture.repeat.set(4, 4)
  return texture
}

/** 9. High-Definition AIO Pump LCD Display Texture (512x512) */
export function getAioLcdTexture(theme, temp = 48) {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 512
  const ctx = canvas.getContext('2d')

  // Deep AMOLED true black background
  ctx.fillStyle = '#020408'
  ctx.fillRect(0, 0, 512, 512)

  // Outer tachometer dial ring
  ctx.strokeStyle = '#1e293b'
  ctx.lineWidth = 10
  ctx.beginPath()
  ctx.arc(256, 256, 210, 0, Math.PI * 2)
  ctx.stroke()

  // Glowing RGB Temperature Arc (270 degrees)
  const primaryColor = theme?.primary || '#00f0ff'
  ctx.strokeStyle = primaryColor
  ctx.lineWidth = 14
  ctx.lineCap = 'round'
  ctx.beginPath()
  ctx.arc(256, 256, 210, Math.PI * 0.75, Math.PI * 2.05)
  ctx.stroke()

  // Dial tick marks
  ctx.strokeStyle = '#64748b'
  ctx.lineWidth = 3
  for (let a = 0; a < Math.PI * 2; a += Math.PI / 16) {
    const x1 = 256 + Math.cos(a) * 192
    const y1 = 256 + Math.sin(a) * 192
    const x2 = 256 + Math.cos(a) * 182
    const y2 = 256 + Math.sin(a) * 182
    ctx.beginPath()
    ctx.moveTo(x1, y1)
    ctx.lineTo(x2, y2)
    ctx.stroke()
  }

  // Big Temperature Digits
  ctx.fillStyle = '#ffffff'
  ctx.font = 'black 110px sans-serif'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(`${temp}°C`, 256, 220)

  // Subtitle "CPU CORE TEMP"
  ctx.fillStyle = primaryColor
  ctx.font = 'bold 22px monospace'
  ctx.fillText('CPU TEMP', 256, 305)

  // Secondary stats (PUMP: 2850 RPM • FAN: 1450 RPM)
  ctx.fillStyle = '#94a3b8'
  ctx.font = 'bold 16px monospace'
  ctx.fillText('PUMP 2850 RPM • 5.4 GHz', 256, 345)

  // Mini frequency wave graph
  ctx.strokeStyle = theme?.secondary || '#ff007f'
  ctx.lineWidth = 3
  ctx.beginPath()
  for (let x = 150; x <= 360; x += 10) {
    const y = 390 + Math.sin((x - 150) * 0.15) * 12
    if (x === 150) ctx.moveTo(x, y)
    else ctx.lineTo(x, y)
  }
  ctx.stroke()

  // ASUS ROG Logo at top
  ctx.fillStyle = '#ffffff'
  ctx.font = 'bold 16px sans-serif'
  ctx.fillText('REPUBLIC OF GAMERS', 256, 120)

  const texture = new THREE.CanvasTexture(canvas)
  return texture
}

/** 10. HYTE Y70 Touch 14.1" 4K Corner LCD Touchscreen Texture (512x1536) */
export function getHyteTouchscreenTexture() {
  const canvas = document.createElement('canvas')
  canvas.width = 512
  canvas.height = 1536
  const ctx = canvas.getContext('2d')

  // Vibrant warm yellow/amber & cream theme matching BuildCores setup
  const bgGrad = ctx.createLinearGradient(0, 0, 0, 1536)
  bgGrad.addColorStop(0, '#fef08a')    // warm light yellow
  bgGrad.addColorStop(0.35, '#fde047') // bright yellow
  bgGrad.addColorStop(0.7, '#fbbf24')  // amber
  bgGrad.addColorStop(1, '#f59e0b')    // deep warm orange
  ctx.fillStyle = bgGrad
  ctx.fillRect(0, 0, 512, 1536)

  // Status Bar at Top
  ctx.fillStyle = '#1c1917'
  ctx.font = 'bold 24px monospace'
  ctx.fillText('13:09:24', 36, 60)
  ctx.textAlign = 'right'
  ctx.fillText('5G • 100% ⚡', 476, 60)
  ctx.textAlign = 'left'

  // Big Clock Widget Card
  ctx.fillStyle = 'rgba(255, 255, 255, 0.85)'
  ctx.beginPath()
  ctx.roundRect(32, 100, 448, 200, 32)
  ctx.fill()

  ctx.fillStyle = '#78350f'
  ctx.font = 'black 92px sans-serif'
  ctx.textAlign = 'center'
  ctx.fillText('13:09', 256, 220)
  ctx.font = 'bold 26px sans-serif'
  ctx.fillStyle = '#b45309'
  ctx.fillText('THURSDAY, SEP 04', 256, 268)

  // Illustration / Artwork Center Banner (BuildCores Signature retro drink & mascot)
  ctx.fillStyle = 'rgba(255, 255, 255, 0.95)'
  ctx.beginPath()
  ctx.roundRect(32, 330, 448, 520, 32)
  ctx.fill()

  // Mascot & Drink Art
  // Sun burst
  const sunGrad = ctx.createRadialGradient(256, 520, 20, 256, 520, 200)
  sunGrad.addColorStop(0, '#fef08a')
  sunGrad.addColorStop(1, '#f97316')
  ctx.fillStyle = sunGrad
  ctx.beginPath()
  ctx.arc(256, 520, 180, 0, Math.PI * 2)
  ctx.fill()

  // Cute drink cup
  ctx.fillStyle = '#ffffff'
  ctx.beginPath()
  ctx.moveTo(200, 480)
  ctx.lineTo(312, 480)
  ctx.lineTo(295, 660)
  ctx.lineTo(217, 660)
  ctx.closePath()
  ctx.fill()
  // Cup lid & straw
  ctx.fillStyle = '#fb923c'
  ctx.fillRect(190, 460, 132, 22)
  ctx.fillStyle = '#ef4444'
  ctx.fillRect(246, 390, 18, 75)
  // Boba pearls
  ctx.fillStyle = '#451a03'
  for (let p = 0; p < 7; p++) {
    ctx.beginPath()
    ctx.arc(230 + (p % 3) * 26, 610 + Math.floor(p / 3) * 22, 11, 0, Math.PI * 2)
    ctx.fill()
  }

  // Caption
  ctx.fillStyle = '#7c2d12'
  ctx.font = 'black 36px sans-serif'
  ctx.textAlign = 'center'
  ctx.fillText('BOBA TIME!', 256, 740)
  ctx.font = 'bold 22px sans-serif'
  ctx.fillStyle = '#9a3412'
  ctx.fillText('HYTE Y70 TOUCH SCREEN', 256, 790)

  // Hardware Telemetry Card 1 — CPU & GPU Temps
  ctx.fillStyle = 'rgba(255, 255, 255, 0.90)'
  ctx.beginPath()
  ctx.roundRect(32, 880, 448, 280, 32)
  ctx.fill()

  // CPU Gauge
  ctx.strokeStyle = '#ef4444'
  ctx.lineWidth = 16
  ctx.lineCap = 'round'
  ctx.beginPath()
  ctx.arc(140, 1010, 65, Math.PI * 0.75, Math.PI * 1.85)
  ctx.stroke()
  ctx.fillStyle = '#1c1917'
  ctx.font = 'black 46px sans-serif'
  ctx.fillText('55°C', 140, 1015)
  ctx.font = 'bold 20px sans-serif'
  ctx.fillStyle = '#b91c1c'
  ctx.fillText('CPU TEMP', 140, 1055)

  // GPU Gauge
  ctx.strokeStyle = '#3b82f6'
  ctx.lineWidth = 16
  ctx.lineCap = 'round'
  ctx.beginPath()
  ctx.arc(370, 1010, 65, Math.PI * 0.75, Math.PI * 1.7)
  ctx.stroke()
  ctx.fillStyle = '#1c1917'
  ctx.font = 'black 46px sans-serif'
  ctx.fillText('48°C', 370, 1015)
  ctx.font = 'bold 20px sans-serif'
  ctx.fillStyle = '#1d4ed8'
  ctx.fillText('GPU TEMP', 370, 1055)

  // Card 2 — Media Playback / Spotify Player
  ctx.fillStyle = 'rgba(255, 255, 255, 0.90)'
  ctx.beginPath()
  ctx.roundRect(32, 1190, 448, 180, 32)
  ctx.fill()

  ctx.fillStyle = '#1c1917'
  ctx.font = 'black 28px sans-serif'
  ctx.textAlign = 'left'
  ctx.fillText('Cyberpunk Edgerunners', 60, 1250)
  ctx.font = 'bold 22px sans-serif'
  ctx.fillStyle = '#64748b'
  ctx.fillText('Rosa Walton — I Really Want to Stay', 60, 1290)

  // Progress bar
  ctx.fillStyle = '#e2e8f0'
  ctx.beginPath()
  ctx.roundRect(60, 1320, 390, 12, 6)
  ctx.fill()
  ctx.fillStyle = '#f59e0b'
  ctx.beginPath()
  ctx.roundRect(60, 1320, 240, 12, 6)
  ctx.fill()

  // Bottom Navigation Dock
  ctx.fillStyle = 'rgba(28, 25, 23, 0.75)'
  ctx.beginPath()
  ctx.roundRect(50, 1410, 412, 90, 45)
  ctx.fill()

  // Dock icon dots
  const icons = ['🏠', '📊', '🎵', '⚙️']
  ctx.font = '36px sans-serif'
  ctx.textAlign = 'center'
  icons.forEach((ic, i) => {
    ctx.fillText(ic, 105 + i * 100, 1468)
  })

  const texture = new THREE.CanvasTexture(canvas)
  texture.anisotropy = 16
  return texture
}

/** 11. Tryx Panorama / Curved Ultra-Wide Panoramic AIO Screen Texture (1024x512) */
export function getPanoramicAioTexture(theme, temp = 27) {
  const canvas = document.createElement('canvas')
  canvas.width = 1024
  canvas.height = 512
  const ctx = canvas.getContext('2d')

  // Deep Cyberpunk Neon Sunset Landscape
  const sky = ctx.createLinearGradient(0, 0, 0, 512)
  sky.addColorStop(0, '#0a0928')    // deep cosmic violet
  sky.addColorStop(0.35, '#2e0854') // synthwave purple
  sky.addColorStop(0.65, '#e11d48') // neon crimson
  sky.addColorStop(0.85, '#f97316') // solar orange
  sky.addColorStop(1, '#fde047')    // horizon gold
  ctx.fillStyle = sky
  ctx.fillRect(0, 0, 1024, 512)

  // Distant glowing wireframe sun
  const sunGrad = ctx.createRadialGradient(700, 320, 20, 700, 320, 160)
  sunGrad.addColorStop(0, '#ffffff')
  sunGrad.addColorStop(0.3, '#fef08a')
  sunGrad.addColorStop(0.7, '#f97316')
  sunGrad.addColorStop(1, 'transparent')
  ctx.fillStyle = sunGrad
  ctx.beginPath()
  ctx.arc(700, 320, 160, 0, Math.PI * 2)
  ctx.fill()

  // Sun horizontal scanline bars
  ctx.fillStyle = '#0a0928'
  for (let b = 0; b < 10; b++) {
    ctx.fillRect(520, 280 + b * 14, 360, 3 + b * 0.8)
  }

  // Futuristic low-poly mountains
  ctx.fillStyle = '#16082f'
  ctx.beginPath()
  ctx.moveTo(350, 460)
  ctx.lineTo(520, 260)
  ctx.lineTo(650, 380)
  ctx.lineTo(820, 220)
  ctx.lineTo(1024, 420)
  ctx.lineTo(1024, 512)
  ctx.lineTo(350, 512)
  ctx.closePath()
  ctx.fill()

  // Mountain neon ridge lines
  ctx.strokeStyle = '#06b6d4'
  ctx.lineWidth = 3
  ctx.beginPath()
  ctx.moveTo(350, 460)
  ctx.lineTo(520, 260)
  ctx.lineTo(650, 380)
  ctx.lineTo(820, 220)
  ctx.lineTo(1024, 420)
  ctx.stroke()

  // 3D Perspective Ground Grid
  ctx.strokeStyle = 'rgba(6, 182, 212, 0.45)'
  ctx.lineWidth = 2
  for (let x = 0; x <= 1024; x += 64) {
    ctx.beginPath()
    ctx.moveTo(x, 440)
    ctx.lineTo(x + (x - 512) * 1.5, 512)
    ctx.stroke()
  }
  for (let y = 440; y <= 512; y += 18) {
    ctx.beginPath()
    ctx.moveTo(0, y)
    ctx.lineTo(1024, y)
    ctx.stroke()
  }

  // BIG TEMPERATURE OVERLAY (Left side — cleanly visible through case glass)
  ctx.fillStyle = '#ffffff'
  ctx.font = 'black 130px sans-serif'
  ctx.textAlign = 'left'
  ctx.fillText(`${temp}°`, 60, 260)

  // Subtitle "CPU TEMPERATURE"
  ctx.fillStyle = '#38bdf8'
  ctx.font = 'bold 32px sans-serif'
  ctx.fillText('CPU TEMP', 65, 330)

  ctx.fillStyle = '#f8fafc'
  ctx.font = 'bold 24px monospace'
  ctx.fillText('TRYX PANORAMA 6.5" 2K AMOLED', 65, 380)
  ctx.fillText('5.7 GHz • 45W • 2850 RPM PUMP', 65, 420)

  // Top Title Bar
  ctx.fillStyle = '#ffffff'
  ctx.font = 'black 28px sans-serif'
  ctx.fillText('LAPTOPAI • ULTRA LIQUID COOLING', 65, 80)

  const texture = new THREE.CanvasTexture(canvas)
  texture.anisotropy = 16
  return texture
}



