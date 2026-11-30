/**
 * DreamGamingSetup3D.jsx
 * ----------------------
 * Không gian Góc Gaming 3D Hoàn Chỉnh (Dream Setup 3D Battlestation)
 *
 * Khi người dùng bấm nút "Dream Setup 3D", toàn bộ khung cảnh chuyển sang
 * một góc Gaming 3D đầy đủ gồm:
 * 1. Bàn Gaming Carbon Fiber chữ Z có viền LED RGB, khay đi dây và thảm sàn góc Gaming.
 * 2. Trọn bộ Thùng máy PC 3D (chứa đúng 8 linh kiện 3D khách đang chọn!) đặt bên phải mặt bàn,
 *    xoay góc 18° hướng về người ngồi để khoe trọn nội thất linh kiện bên trong.
 * 3. Cụm Màn hình Gaming 3D Kép:
 *    - Màn hình chính 34-inch Ultrawide Curved OLED (hiển thị Dashboard Cyberpunk 3D sống động + Ambilight)
 *    - Màn hình phụ 27-inch xoay dọc 90° bên trái (hiển thị System Telemetry, Discord & FPS Graph)
 *    - Tay nâng màn hình đôi (Dual Monitor Arm) & Đèn treo màn hình (Monitor Lightbar).
 * 4. Bàn phím cơ Custom 75% Aluminum 3D (có keycaps phân màu & núm xoay CNC) +
 *    Chuột Gaming Wireless Superlight 3D + Lót chuột XXL viền LED RGB.
 * 5. Cặp Loa Studio Bookshelf 3D hai bên + Tai nghe Gaming treo trên Giá đỡ RGB + Micro thu âm Boom Arm.
 * 6. Ghế Gaming Công thái học 3D (Ergonomic Gaming Chair) đặt phía trước bàn.
 * 7. Vách tường Acoustic Slat Wall phía sau + Đèn lục giác Nanoleaf 3D + Bảng Pegboard treo Tay cầm Gamepad.
 */

import { useMemo } from 'react'
import * as THREE from 'three'

function createMainScreenTexture() {
  if (typeof document === 'undefined') return null
  const canvas = document.createElement('canvas')
  canvas.width = 1024
  canvas.height = 440
  const ctx = canvas.getContext('2d')

  // Background Cyberpunk Gradient
  const grad = ctx.createLinearGradient(0, 0, 1024, 440)
  grad.addColorStop(0, '#040814')
  grad.addColorStop(0.45, '#0f172a')
  grad.addColorStop(0.8, '#1e1b4b')
  grad.addColorStop(1, '#061224')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 1024, 440)

  // Glowing Neon Grid Horizon
  ctx.strokeStyle = 'rgba(34, 211, 238, 0.22)'
  ctx.lineWidth = 1.5
  for (let x = 0; x <= 1024; x += 64) {
    ctx.beginPath()
    ctx.moveTo(x, 240)
    ctx.lineTo((x - 512) * 1.8 + 512, 440)
    ctx.stroke()
  }
  for (let y = 240; y <= 440; y += 28) {
    ctx.beginPath()
    ctx.moveTo(0, y)
    ctx.lineTo(1024, y)
    ctx.stroke()
  }

  // Center Neon Sun / Cyber Core
  const sunGrad = ctx.createRadialGradient(512, 185, 10, 512, 185, 135)
  sunGrad.addColorStop(0, '#38bdf8')
  sunGrad.addColorStop(0.45, '#a855f7')
  sunGrad.addColorStop(1, 'rgba(168, 85, 247, 0)')
  ctx.fillStyle = sunGrad
  ctx.beginPath()
  ctx.arc(512, 185, 135, 0, Math.PI * 2)
  ctx.fill()

  // HUD Top Header Bar
  ctx.fillStyle = 'rgba(15, 23, 42, 0.85)'
  ctx.fillRect(28, 22, 968, 46)
  ctx.strokeStyle = '#22d3ee'
  ctx.lineWidth = 2
  ctx.strokeRect(28, 22, 968, 46)

  ctx.fillStyle = '#38bdf8'
  ctx.font = 'bold 20px sans-serif'
  ctx.fillText('LAPTOPAI DREAM BATTLESTATION 3D • 4K 240HZ OLED', 48, 52)

  ctx.fillStyle = '#4ade80'
  ctx.font = 'bold 18px monospace'
  ctx.fillText('RTX 4090 • 198 FPS • GPU 56°C • CPU 44°C', 610, 51)

  // Left & Right Glass HUD Widgets
  ctx.fillStyle = 'rgba(15, 23, 42, 0.78)'
  ctx.fillRect(36, 95, 250, 210)
  ctx.strokeStyle = 'rgba(56, 189, 248, 0.5)'
  ctx.strokeRect(36, 95, 250, 210)

  ctx.fillStyle = '#e2e8f0'
  ctx.font = 'bold 16px sans-serif'
  ctx.fillText('HIỆU NĂNG THỜI GIAN THỰC', 52, 125)
  ctx.fillStyle = '#38bdf8'
  ctx.font = 'bold 28px monospace'
  ctx.fillText('34,850 PTS', 52, 165)
  ctx.fillStyle = '#94a3b8'
  ctx.font = '14px monospace'
  ctx.fillText('3DMark Time Spy Extreme', 52, 190)
  ctx.fillStyle = '#22c55e'
  ctx.fillText('• Ray Tracing Ultra: ON', 52, 225)
  ctx.fillText('• DLSS 3.5 Frame Gen: ON', 52, 250)
  ctx.fillText('• G-SYNC Ultimate: 240Hz', 52, 275)

  // Right Widget
  ctx.fillStyle = 'rgba(15, 23, 42, 0.78)'
  ctx.fillRect(738, 95, 250, 210)
  ctx.strokeStyle = 'rgba(168, 85, 247, 0.5)'
  ctx.strokeRect(738, 95, 250, 210)
  ctx.fillStyle = '#f8fafc'
  ctx.font = 'bold 16px sans-serif'
  ctx.fillText('CẤU HÌNH ĐANG CHẠY', 754, 125)
  ctx.fillStyle = '#c084fc'
  ctx.font = '14px monospace'
  ctx.fillText('CPU: Core i9 / Ryzen 7 X3D', 754, 160)
  ctx.fillText('GPU: ROG Strix GeForce RTX', 754, 188)
  ctx.fillText('RAM: 32GB DDR5 6400MHz', 754, 216)
  ctx.fillText('AIO: 360mm Liquid Cooler', 754, 244)
  ctx.fillText('SSD: 2TB PCIe 4.0 NVMe', 754, 272)

  // Bottom Dock Bar
  ctx.fillStyle = 'rgba(15, 23, 42, 0.9)'
  ctx.fillRect(280, 382, 464, 40)
  ctx.strokeStyle = '#38bdf8'
  ctx.strokeRect(280, 382, 464, 40)
  const icons = ['#38bdf8', '#a855f7', '#22c55e', '#f59e0b', '#ec4899', '#60a5fa', '#34d399']
  icons.forEach((col, i) => {
    ctx.fillStyle = col
    ctx.fillRect(306 + i * 62, 391, 24, 22)
  })

  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  tex.needsUpdate = true
  return tex
}

function createVerticalScreenTexture() {
  if (typeof document === 'undefined') return null
  const canvas = document.createElement('canvas')
  canvas.width = 360
  canvas.height = 640
  const ctx = canvas.getContext('2d')

  ctx.fillStyle = '#090d16'
  ctx.fillRect(0, 0, 360, 640)

  // Top Telemetry Header
  ctx.fillStyle = '#1e293b'
  ctx.fillRect(16, 18, 328, 52)
  ctx.fillStyle = '#38bdf8'
  ctx.font = 'bold 18px monospace'
  ctx.fillText('SYSTEM TELEMETRY & CHAT', 32, 50)

  // CPU & GPU Gauges
  const cards = [
    { y: 90, label: 'CPU LOAD & TEMP', val: '38%  |  45°C', col: '#38bdf8' },
    { y: 185, label: 'GPU CORE & VRAM', val: '96%  |  58°C', col: '#a855f7' },
    { y: 280, label: 'DDR5 MEMORY', val: '14.2 / 32.0 GB', col: '#22c55e' },
    { y: 375, label: 'FAN & PUMP RPM', val: '1,650 / 2,800 RPM', col: '#f59e0b' },
  ]
  cards.forEach((c) => {
    ctx.fillStyle = '#111827'
    ctx.fillRect(20, c.y, 320, 78)
    ctx.strokeStyle = c.col
    ctx.lineWidth = 2
    ctx.strokeRect(20, c.y, 320, 78)
    ctx.fillStyle = '#94a3b8'
    ctx.font = 'bold 13px sans-serif'
    ctx.fillText(c.label, 34, c.y + 26)
    ctx.fillStyle = c.col
    ctx.font = 'bold 22px monospace'
    ctx.fillText(c.val, 34, c.y + 58)
  })

  // Equalizer Bars at bottom
  ctx.fillStyle = '#111827'
  ctx.fillRect(20, 480, 320, 135)
  for (let i = 0; i < 16; i++) {
    const h = 25 + ((i * 37) % 80)
    ctx.fillStyle = i % 2 === 0 ? '#22d3ee' : '#a855f7'
    ctx.fillRect(34 + i * 18, 595 - h, 11, h)
  }

  const tex = new THREE.CanvasTexture(canvas)
  tex.colorSpace = THREE.SRGBColorSpace
  tex.needsUpdate = true
  return tex
}

export default function DreamGamingSetup3D({ children }) {
  const mainScreenTex = useMemo(() => createMainScreenTexture(), [])
  const vertScreenTex = useMemo(() => createVerticalScreenTexture(), [])

  // Mặt bàn Gaming nằm ở cao độ Y = -1.25
  const DESK_Y = -1.25
  const FLOOR_Y = -3.15

  // Tạo lưới phím cơ 75% (5 hàng x 14 cột)
  const keycaps = useMemo(() => {
    const arr = []
    for (let r = 0; r < 5; r++) {
      for (let c = 0; c < 14; c++) {
        const isEsc = r === 0 && c === 0
        const isEnter = r === 2 && c === 13
        const isSpace = r === 4 && c >= 4 && c <= 8
        if (r === 4 && c > 4 && c <= 8) continue
        const w = isSpace ? 0.36 : 0.068
        const x = -0.52 + c * 0.078 + (isSpace ? 0.14 : 0)
        const z = -0.14 + r * 0.072
        const color = isEsc
          ? '#ef4444'
          : isEnter || isSpace
          ? '#0284c7'
          : r === 0 || c === 0 || c === 13
          ? '#1e293b'
          : '#334155'
        arr.push({ key: `${r}-${c}`, x, z, w, color })
      }
    }
    return arr
  }, [])

  // Cụm đèn lục giác Nanoleaf trên bức tường sau màn hình
  const nanoleafPanels = useMemo(
    () => [
      { pos: [-1.45, 1.35, -1.62], col: '#06b6d4' },
      { pos: [-1.02, 1.58, -1.62], col: '#3b82f6' },
      { pos: [-0.58, 1.35, -1.62], col: '#8b5cf6' },
      { pos: [-0.14, 1.58, -1.62], col: '#ec4899' },
      { pos: [0.30, 1.35, -1.62], col: '#06b6d4' },
      { pos: [0.74, 1.58, -1.62], col: '#a855f7' },
      { pos: [-0.58, 1.82, -1.62], col: '#22d3ee' },
    ],
    []
  )

  return (
    <group>
      {/* ══════════════════════════════════════════════════════════════════
          1. THÙNG MÁY PC 3D ĐANG LẮP RÁP (Đặt bên phải mặt bàn Gaming, xoay nghiêng 18°)
      ══════════════════════════════════════════════════════════════════ */}
      <group position={[1.95, -0.35, -0.12]} rotation={[0, -0.34, 0]} scale={[0.72, 0.72, 0.72]}>
        {children}
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          2. BÀN GAMING CARBON ERGONOMIC CHỮ Z & THẢM SÀN GÓC GAMING
      ══════════════════════════════════════════════════════════════════ */}
      <group position={[0, DESK_Y, 0]}>
        {/* Mặt bàn chính Carbon Fiber (Rộng 6.2m x Sâu 2.4m x Dày 0.11m) */}
        <mesh position={[0, -0.055, -0.1]} receiveShadow castShadow>
          <boxGeometry args={[6.2, 0.11, 2.45]} />
          <meshStandardMaterial color="#0f141f" metalness={0.65} roughness={0.28} />
        </mesh>

        {/* Dải LED ARGB viền cạnh trước và cạnh sau mặt bàn */}
        <mesh position={[0, -0.055, 1.13]}>
          <boxGeometry args={[6.18, 0.025, 0.02]} />
          <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.8} toneMapped={false} />
        </mesh>
        <mesh position={[0, -0.055, -1.33]}>
          <boxGeometry args={[6.18, 0.035, 0.025]} />
          <meshStandardMaterial color="#a855f7" emissive="#a855f7" emissiveIntensity={3.2} toneMapped={false} />
        </mesh>

        {/* Chân bàn khung thép chữ Z bên trái & bên phải */}
        {[-2.65, 2.65].map((lx, idx) => (
          <group key={`leg-${idx}`} position={[lx, -0.95, -0.1]}>
            {/* Trụ đứng chính */}
            <mesh castShadow receiveShadow>
              <boxGeometry args={[0.16, 1.8, 0.22]} />
              <meshStandardMaterial color="#1e293b" metalness={0.85} roughness={0.25} />
            </mesh>
            {/* Thanh đế chân bàn */}
            <mesh position={[0, -0.88, 0]} castShadow receiveShadow>
              <boxGeometry args={[0.24, 0.08, 1.85]} />
              <meshStandardMaterial color="#0f172a" metalness={0.9} roughness={0.2} />
            </mesh>
            {/* Đế cao su chống trượt */}
            {[-0.78, 0.78].map((fz, fi) => (
              <mesh key={fi} position={[0, -0.93, fz]}>
                <cylinderGeometry args={[0.1, 0.12, 0.04, 24]} />
                <meshStandardMaterial color="#06b6d4" emissive="#06b6d4" emissiveIntensity={1.5} />
              </mesh>
            ))}
          </group>
        ))}

        {/* Khay giấu dây điện dưới gầm bàn (Cable Management Tray) & Ổ cắm */}
        <mesh position={[0, -0.24, -0.95]} castShadow>
          <boxGeometry args={[4.4, 0.14, 0.32]} />
          <meshStandardMaterial color="#0b0f19" metalness={0.8} roughness={0.35} />
        </mesh>

        {/* Lót chuột Gaming XXL (Desk Mat) kèm viền LED Cyan */}
        <group position={[-0.45, 0.006, 0.35]}>
          <mesh receiveShadow>
            <boxGeometry args={[2.75, 0.014, 1.15]} />
            <meshStandardMaterial color="#111827" roughness={0.85} metalness={0.08} />
          </mesh>
          <mesh position={[0, 0.002, 0.575]}>
            <boxGeometry args={[2.76, 0.016, 0.015]} />
            <meshStandardMaterial color="#06b6d4" emissive="#06b6d4" emissiveIntensity={2.2} toneMapped={false} />
          </mesh>
          <mesh position={[0, 0.002, -0.575]}>
            <boxGeometry args={[2.76, 0.016, 0.015]} />
            <meshStandardMaterial color="#06b6d4" emissive="#06b6d4" emissiveIntensity={2.2} toneMapped={false} />
          </mesh>
        </group>
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          3. HỆ THỐNG MÀN HÌNH GAMING KÉP (34" ULTRAWIDE + 27" VERTICAL) & ARM
      ══════════════════════════════════════════════════════════════════ */}
      <group position={[-0.45, DESK_Y, -0.58]}>
        {/* Chân kẹp bàn & Tay nâng màn hình thủy lực đôi (Dual Monitor Arm) */}
        <mesh position={[0, 0.18, -0.35]} castShadow>
          <cylinderGeometry args={[0.07, 0.09, 0.36, 32]} />
          <meshStandardMaterial color="#1e293b" metalness={0.9} roughness={0.2} />
        </mesh>
        <mesh position={[0, 0.55, -0.35]} castShadow>
          <cylinderGeometry args={[0.045, 0.045, 0.85, 24]} />
          <meshStandardMaterial color="#334155" metalness={0.9} roughness={0.18} />
        </mesh>
        {/* Cánh tay đỡ màn hình chính & màn hình dọc */}
        <mesh position={[0, 0.92, -0.18]} rotation={[0.25, 0, 0]} castShadow>
          <boxGeometry args={[0.08, 0.08, 0.42]} />
          <meshStandardMaterial color="#1e293b" metalness={0.85} roughness={0.22} />
        </mesh>
        <mesh position={[-0.85, 0.95, -0.22]} rotation={[0, 0.35, 0]} castShadow>
          <boxGeometry args={[1.65, 0.07, 0.07]} />
          <meshStandardMaterial color="#1e293b" metalness={0.85} roughness={0.22} />
        </mesh>

        {/* ── MÀN HÌNH CHÍNH 34-INCH ULTRAWIDE OLED (Chính giữa) ── */}
        <group position={[0, 1.06, 0]}>
          {/* Vỏ khung lưng màn hình Ultrawide */}
          <mesh castShadow receiveShadow>
            <boxGeometry args={[2.52, 1.12, 0.065]} />
            <meshStandardMaterial color="#0b0f17" metalness={0.82} roughness={0.22} />
          </mesh>
          {/* Vòng LED Ambilight RGB sau lưng màn hình */}
          <mesh position={[0, 0, -0.036]}>
            <boxGeometry args={[2.15, 0.82, 0.01]} />
            <meshStandardMaterial color="#06b6d4" emissive="#06b6d4" emissiveIntensity={2.5} toneMapped={false} />
          </mesh>
          {/* Tấm nền hiển thị OLED 21:9 phát sáng */}
          <mesh position={[0, 0.01, 0.035]}>
            <planeGeometry args={[2.44, 1.04]} />
            <meshStandardMaterial
              map={mainScreenTex}
              emissive="#ffffff"
              emissiveMap={mainScreenTex}
              emissiveIntensity={1.05}
              roughness={0.12}
              metalness={0.05}
              toneMapped={false}
            />
          </mesh>
          {/* Cạnh dưới màn hình + đèn báo nguồn */}
          <mesh position={[0, -0.54, 0.036]}>
            <boxGeometry args={[2.52, 0.035, 0.015]} />
            <meshStandardMaterial color="#1e293b" metalness={0.9} roughness={0.2} />
          </mesh>
          {/* Đèn treo màn hình (Monitor Lightbar) gắn trên đỉnh màn hình */}
          <group position={[0, 0.60, 0.06]}>
            <mesh rotation={[0, 0, Math.PI / 2]}>
              <cylinderGeometry args={[0.018, 0.018, 1.35, 24]} />
              <meshStandardMaterial color="#1e293b" metalness={0.9} roughness={0.2} />
            </mesh>
            <mesh position={[0, -0.018, 0.01]}>
              <boxGeometry args={[1.28, 0.01, 0.02]} />
              <meshStandardMaterial color="#fef08a" emissive="#fef08a" emissiveIntensity={3.0} toneMapped={false} />
            </mesh>
          </group>
        </group>

        {/* ── MÀN HÌNH PHỤ 27-INCH XOAY DỌC 90° (Bên trái, nghiêng góc 22° hướng vào người ngồi) ── */}
        <group position={[-1.74, 1.06, 0.24]} rotation={[0, 0.38, 0]}>
          <mesh castShadow receiveShadow>
            <boxGeometry args={[0.84, 1.48, 0.055]} />
            <meshStandardMaterial color="#0b0f17" metalness={0.82} roughness={0.22} />
          </mesh>
          <mesh position={[0, 0, 0.03]}>
            <planeGeometry args={[0.78, 1.40]} />
            <meshStandardMaterial
              map={vertScreenTex}
              emissive="#ffffff"
              emissiveMap={vertScreenTex}
              emissiveIntensity={0.95}
              roughness={0.15}
              metalness={0.05}
              toneMapped={false}
            />
          </mesh>
        </group>
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          4. BÀN PHÍM CƠ CUSTOM 75% 3D + CHUỘT GAMING SUPERLIGHT 3D
      ══════════════════════════════════════════════════════════════════ */}
      {/* Bàn phím cơ Custom 75% Aluminum */}
      <group position={[-0.62, DESK_Y + 0.035, 0.38]} rotation={[0.06, 0, 0]}>
        {/* Khung nhôm CNC (Case bàn phím) */}
        <mesh castShadow receiveShadow>
          <boxGeometry args={[1.18, 0.048, 0.46]} />
          <meshStandardMaterial color="#0f172a" metalness={0.88} roughness={0.2} />
        </mesh>
        {/* Viền Underglow RGB quanh bàn phím */}
        <mesh position={[0, -0.018, 0]}>
          <boxGeometry args={[1.20, 0.012, 0.48]} />
          <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.4} toneMapped={false} />
        </mesh>
        {/* Các hàng phím Keycaps 3D */}
        {keycaps.map((k) => (
          <mesh key={k.key} position={[k.x, 0.032, k.z]} castShadow>
            <boxGeometry args={[k.w, 0.026, 0.062]} />
            <meshStandardMaterial color={k.color} roughness={0.35} metalness={0.15} />
          </mesh>
        ))}
        {/* Núm xoay âm lượng kim loại CNC góc trên phải */}
        <mesh position={[0.50, 0.038, -0.15]} castShadow>
          <cylinderGeometry args={[0.032, 0.032, 0.032, 24]} />
          <meshStandardMaterial color="#38bdf8" metalness={0.95} roughness={0.12} />
        </mesh>
        {/* Kê tay bàn phím (Wrist Rest) */}
        <mesh position={[0, -0.008, 0.33]} receiveShadow>
          <boxGeometry args={[1.18, 0.032, 0.16]} />
          <meshStandardMaterial color="#1e293b" roughness={0.65} metalness={0.1} />
        </mesh>
      </group>

      {/* Chuột Gaming Không Dây Superlight 3D */}
      <group position={[0.38, DESK_Y + 0.02, 0.36]} rotation={[0, -0.08, 0]}>
        {/* Thân chuột bo cong */}
        <mesh position={[0, 0.025, 0]} scale={[1, 0.65, 1.55]} castShadow>
          <sphereGeometry args={[0.11, 28, 20]} />
          <meshStandardMaterial color="#f8fafc" metalness={0.25} roughness={0.22} />
        </mesh>
        {/* Con lăn chuột (Scroll Wheel) phát sáng */}
        <mesh position={[0, 0.082, -0.075]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.022, 0.022, 0.018, 20]} />
          <meshStandardMaterial color="#06b6d4" emissive="#06b6d4" emissiveIntensity={2.5} toneMapped={false} />
        </mesh>
        {/* Dải LED RGB đuôi chuột */}
        <mesh position={[0, 0.018, 0.13]}>
          <boxGeometry args={[0.11, 0.012, 0.02]} />
          <meshStandardMaterial color="#a855f7" emissive="#a855f7" emissiveIntensity={2.8} toneMapped={false} />
        </mesh>
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          5. CẶP LOA STUDIO BOOKSHELF + TAI NGHE GAMING TRÊN GIÁ ĐỠ RGB + MICRO
      ══════════════════════════════════════════════════════════════════ */}
      {/* Cặp Loa Studio Monitors (Trái & Phải dưới màn hình) */}
      {[
        [-1.38, DESK_Y + 0.24, -0.32, 0.22],
        [0.58, DESK_Y + 0.24, -0.32, -0.22],
      ].map(([sx, sy, sz, rotY], idx) => (
        <group key={`speaker-${idx}`} position={[sx, sy, sz]} rotation={[0, rotY, 0]}>
          <mesh castShadow receiveShadow>
            <boxGeometry args={[0.28, 0.44, 0.32]} />
            <meshStandardMaterial color="#111827" metalness={0.75} roughness={0.28} />
          </mesh>
          {/* Màng loa Bass Kevlar & Vòng LED */}
          <mesh position={[0, -0.05, 0.162]} rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.095, 0.075, 0.01, 32]} />
            <meshStandardMaterial color="#f59e0b" metalness={0.6} roughness={0.3} />
          </mesh>
          <mesh position={[0, -0.05, 0.165]}>
            <torusGeometry args={[0.102, 0.007, 16, 36]} />
            <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.4} toneMapped={false} />
          </mesh>
          {/* Loa Tweeter phía trên */}
          <mesh position={[0, 0.11, 0.162]} rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[0.042, 0.042, 0.01, 24]} />
            <meshStandardMaterial color="#334155" metalness={0.9} roughness={0.15} />
          </mesh>
        </group>
      ))}

      {/* Giá treo Tai nghe RGB (Headset Stand) & Tai nghe Gaming Wireless 3D (Góc trái bàn) */}
      <group position={[-2.42, DESK_Y, 0.32]} rotation={[0, 0.42, 0]}>
        {/* Đế giá treo RGB */}
        <mesh position={[0, 0.02, 0]} castShadow>
          <cylinderGeometry args={[0.18, 0.2, 0.04, 32]} />
          <meshStandardMaterial color="#0f172a" metalness={0.85} roughness={0.2} />
        </mesh>
        <mesh position={[0, 0.042, 0]} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.185, 0.008, 16, 36]} />
          <meshStandardMaterial color="#a855f7" emissive="#a855f7" emissiveIntensity={2.8} toneMapped={false} />
        </mesh>
        {/* Trụ giá treo */}
        <mesh position={[0, 0.34, 0]} castShadow>
          <cylinderGeometry args={[0.02, 0.025, 0.64, 20]} />
          <meshStandardMaterial color="#334155" metalness={0.9} roughness={0.18} />
        </mesh>
        {/* Quai tai nghe (Headband) */}
        <mesh position={[0, 0.56, 0]}>
          <torusGeometry args={[0.16, 0.022, 16, 32, Math.PI]} />
          <meshStandardMaterial color="#1e293b" metalness={0.7} roughness={0.3} />
        </mesh>
        {/* Hai củ tai nghe (Earcups) có vòng LED */}
        {[-0.16, 0.16].map((ex, ei) => (
          <group key={ei} position={[ex, 0.42, 0]}>
            <mesh rotation={[0, 0, Math.PI / 2]} castShadow>
              <cylinderGeometry args={[0.11, 0.11, 0.075, 28]} />
              <meshStandardMaterial color="#0f172a" metalness={0.8} roughness={0.25} />
            </mesh>
            <mesh position={[ei === 0 ? -0.04 : 0.04, 0, 0]} rotation={[0, Math.PI / 2, 0]}>
              <torusGeometry args={[0.088, 0.007, 12, 28]} />
              <meshStandardMaterial color="#06b6d4" emissive="#06b6d4" emissiveIntensity={2.6} toneMapped={false} />
            </mesh>
          </group>
        ))}
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          6. GHẾ GAMING CÔNG THÁI HỌC 3D (ERGONOMIC GAMING CHAIR)
      ══════════════════════════════════════════════════════════════════ */}
      <group position={[-0.48, DESK_Y - 0.55, 1.82]} rotation={[0, Math.PI, 0]}>
        {/* Đệm ngồi (Seat Base) */}
        <mesh position={[0, -0.15, 0]} castShadow receiveShadow>
          <boxGeometry args={[0.92, 0.14, 0.88]} />
          <meshStandardMaterial color="#0f172a" roughness={0.45} metalness={0.25} />
        </mesh>
        {/* Hai mép ôm đùi ghế Gaming */}
        {[-0.44, 0.44].map((sx, si) => (
          <mesh key={si} position={[sx, -0.08, 0]} rotation={[0, 0, si === 0 ? -0.25 : 0.25]} castShadow>
            <boxGeometry args={[0.12, 0.14, 0.86]} />
            <meshStandardMaterial color="#0284c7" roughness={0.4} metalness={0.3} />
          </mesh>
        ))}
        {/* Lưng ghế cao (High Backrest) + Gối tựa đầu & Gối lưng */}
        <group position={[0, 0.68, -0.38]} rotation={[-0.08, 0, 0]}>
          <mesh castShadow receiveShadow>
            <boxGeometry args={[0.82, 1.58, 0.14]} />
            <meshStandardMaterial color="#0f172a" roughness={0.45} metalness={0.25} />
          </mesh>
          {/* Viền xanh Cyan hai bên cánh lưng ghế */}
          {[-0.41, 0.41].map((bx, bi) => (
            <mesh key={bi} position={[bx, 0, 0.04]} castShadow>
              <boxGeometry args={[0.10, 1.48, 0.14]} />
              <meshStandardMaterial color="#0284c7" roughness={0.4} metalness={0.3} />
            </mesh>
          ))}
          {/* Gối tựa cổ (Headrest Pillow) */}
          <mesh position={[0, 0.56, 0.10]} castShadow>
            <boxGeometry args={[0.44, 0.22, 0.10]} />
            <meshStandardMaterial color="#1e293b" roughness={0.5} />
          </mesh>
          {/* Gối tựa cột sống (Lumbar Pillow) */}
          <mesh position={[0, -0.36, 0.10]} castShadow>
            <boxGeometry args={[0.52, 0.26, 0.11]} />
            <meshStandardMaterial color="#1e293b" roughness={0.5} />
          </mesh>
        </group>

        {/* Tay vịn 4D hai bên (4D Armrests) */}
        {[-0.52, 0.52].map((ax, ai) => (
          <group key={ai} position={[ax, 0.14, 0]}>
            <mesh position={[0, -0.14, 0]} castShadow>
              <cylinderGeometry args={[0.035, 0.035, 0.34, 16]} />
              <meshStandardMaterial color="#1e293b" metalness={0.85} roughness={0.2} />
            </mesh>
            <mesh position={[0, 0.04, 0.04]} castShadow>
              <boxGeometry args={[0.14, 0.05, 0.46]} />
              <meshStandardMaterial color="#0f172a" roughness={0.35} />
            </mesh>
          </group>
        ))}

        {/* Trụ thủy lực (Gas Lift Cylinder) & Chân sao 5 cánh */}
        <mesh position={[0, -0.68, 0]} castShadow>
          <cylinderGeometry args={[0.055, 0.065, 0.92, 24]} />
          <meshStandardMaterial color="#1e293b" metalness={0.92} roughness={0.15} />
        </mesh>
        {[0, 1, 2, 3, 4].map((i) => {
          const ang = (i * Math.PI * 2) / 5
          return (
            <group key={i} position={[0, -1.12, 0]} rotation={[0, ang, 0]}>
              <mesh position={[0, 0, 0.34]} rotation={[0.1, 0, 0]} castShadow>
                <boxGeometry args={[0.075, 0.06, 0.68]} />
                <meshStandardMaterial color="#0f172a" metalness={0.88} roughness={0.2} />
              </mesh>
              <mesh position={[0, -0.09, 0.64]}>
                <sphereGeometry args={[0.055, 16, 16]} />
                <meshStandardMaterial color="#334155" metalness={0.8} roughness={0.3} />
              </mesh>
            </group>
          )
        })}
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          7. VÁCH TƯỜNG ACOUSTIC SLAT WALL, ĐÈN NANOLEAF & SÀN GÓC GAMING
      ══════════════════════════════════════════════════════════════════ */}
      {/* Vách tường tiêu âm phía sau bàn (Acoustic Backdrop Wall) */}
      <group position={[0, 0.35, -1.72]}>
        <mesh receiveShadow>
          <boxGeometry args={[8.4, 6.8, 0.12]} />
          <meshStandardMaterial color="#070a12" roughness={0.75} metalness={0.15} />
        </mesh>
        {/* Hệ lam gỗ tiêu âm dọc (Vertical Wood/Carbon Acoustic Slats) */}
        {Array.from({ length: 28 }).map((_, i) => {
          const sx = -3.9 + i * 0.29
          return (
            <mesh key={i} position={[sx, 0, 0.075]} receiveShadow>
              <boxGeometry args={[0.12, 6.6, 0.04]} />
              <meshStandardMaterial color="#161f30" roughness={0.55} metalness={0.25} />
            </mesh>
          )
        })}

        {/* Cụm Đèn Lục Giác Nanoleaf RGB Phát Sáng trên tường */}
        {nanoleafPanels.map((np, idx) => (
          <group key={idx} position={[np.pos[0], np.pos[1] - 0.35, 0.11]}>
            <mesh rotation={[Math.PI / 2, 0, 0]}>
              <cylinderGeometry args={[0.22, 0.22, 0.025, 6]} />
              <meshStandardMaterial
                color={np.col}
                emissive={np.col}
                emissiveIntensity={2.6}
                roughness={0.18}
                toneMapped={false}
              />
            </mesh>
          </group>
        ))}

        {/* Kệ trưng bày & Bảng Pegboard bên phải tường phía trên thùng PC */}
        <group position={[2.15, 1.35, 0.12]}>
          <mesh castShadow>
            <boxGeometry args={[1.65, 0.06, 0.34]} />
            <meshStandardMaterial color="#1e293b" metalness={0.75} roughness={0.25} />
          </mesh>
          <mesh position={[0, -0.035, 0.16]}>
            <boxGeometry args={[1.62, 0.015, 0.015]} />
            <meshStandardMaterial color="#38bdf8" emissive="#06b6d4" emissiveIntensity={2.5} toneMapped={false} />
          </mesh>
        </group>
      </group>

      {/* Sàn phòng Gaming & Thảm trải sàn tròn phát sáng dưới ghế */}
      <group position={[0, FLOOR_Y, 0.2]}>
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
          <planeGeometry args={[12, 10]} />
          <meshStandardMaterial color="#050811" roughness={0.65} metalness={0.2} />
        </mesh>
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[-0.45, 0.01, 1.15]} receiveShadow>
          <circleGeometry args={[1.75, 64]} />
          <meshStandardMaterial color="#0f172a" roughness={0.85} metalness={0.1} />
        </mesh>
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[-0.45, 0.015, 1.15]}>
          <ringGeometry args={[1.72, 1.76, 64]} />
          <meshBasicMaterial color="#06b6d4" transparent opacity={0.65} />
        </mesh>
      </group>
    </group>
  )
}
