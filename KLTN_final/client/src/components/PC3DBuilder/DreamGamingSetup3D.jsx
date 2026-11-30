/**
 * DreamGamingSetup3D.jsx
 * ----------------------
 * Không gian Phòng Gaming 3D Hoàn Thiện Chân Thực (PC Building Simulator 2 & My Dream Setup Edition)
 *
 * Kết hợp trực tiếp:
 * 1. Trọn bộ Thùng máy PC 3D chuẩn của hệ thống ({children} — chứa đầy đủ 8 linh kiện 3D
 *    khách hàng đang chọn và lắp ráp) đặt bên phải mặt bàn Gaming, xoay góc nghiêng -20°
 *    khoe trọn mặt kính cường lực và nội thất phần cứng bên trong theo đúng tỉ lệ thực tế (45cm).
 * 2. Bộ 6 mô hình 3D (.GLB PBR) thiết bị Phòng Gaming thật từ thư mục `showroom`
 *    (`/models/showroom/*.glb` đã nén tối ưu & nạp tuần tự từng bộ phận chống giật lag):
 *    - Màn hình Gaming Cong & Webcam 3D: `/models/showroom/screen.glb`
 *    - Bàn phím cơ Gaming 3D: `/models/showroom/gaming_keyboard.glb`
 *    - Chuột Gaming Ice Claw 3D: `/models/showroom/ice_claw_mouse.glb` (đầu chuột hướng vào màn hình -Z)
 *    - Thảm Lót chuột & Bàn phím XXL 3D: `/models/showroom/mouse_pad_keyboard_pad.glb`
 *    - Tai nghe Gaming 3D: `/models/showroom/gaming_headphone.glb` (treo trên Giá Đỡ T-Bar RGB)
 *    - Ghế Gaming Công thái học 3D: `/models/showroom/ghe_gaming.glb` (tỉ lệ công thái học chuẩn:
 *      kê tay cao 68cm vừa khít gầm bàn 74cm, tựa đầu vươn cao trước màn hình)
 * 3. Kiến trúc Phòng Gaming Studio chuẩn PC Building Simulator 2:
 *    - Bàn nâng hạ Secretlab Magnus Pro Carbon (Mặt bàn vát cạnh, bảng điều khiển LED 74.0cm, khay đi dây)
 *    - Cặp Loa Kiểm Âm Bookshelf Studio Monitors + Loa Soundbar RGB dưới màn hình
 *    - Vách tường Lam Gỗ Óc Chó tiêu âm (Walnut Acoustic Slat Wall) + Phào trần LED Cove + Len chân tường LED
 *    - Vách cửa sổ Cyberpunk Neon bên trái với rèm sáo ngang (Venetian Blinds) & mút tiêu âm Studio 3D
 *    - Kệ nổi gỗ Óc Chó trưng bày hộp VGA Collector, Đồng hồ LED kỹ thuật số & Khung tranh Blueprint phát sáng
 */

import { Suspense, useEffect, useMemo, useState } from 'react'
import FitGLB from './FitGLB.jsx'
import { streamPreloadModelsSequentially } from '../../utils/modelStreamLoader.js'

// Cấu hình chuẩn hóa kích thước & hướng xoay 3D thực tế của 6 mô hình từ thư mục showroom
export const SHOWROOM_3D_SPECS = {
  screen: {
    id: 'showroom_gaming_screen',
    label: 'Màn hình Gaming Ultrawide & Webcam 3D (screen.glb)',
    url: '/models/showroom/screen.glb',
    orient: [],
    fitAxis: 'x',
    fitSize: 2.38,
    anchor: 'bottomCenter',
  },
  deskpad: {
    id: 'showroom_mouse_keyboard_pad',
    label: 'Thảm Lót Chuột & Bàn Phím Gaming XXL 3D (mouse_pad_keyboard_pad.glb)',
    url: '/models/showroom/mouse_pad_keyboard_pad.glb',
    orient: [],
    fitAxis: 'x',
    fitSize: 2.18,
    anchor: 'bottomCenter',
  },
  keyboard: {
    id: 'showroom_gaming_keyboard',
    label: 'Bàn Phím Cơ Gaming RGB 3D (gaming_keyboard.glb)',
    url: '/models/showroom/gaming_keyboard.glb',
    orient: [],
    fitAxis: 'x',
    fitSize: 0.88,
    anchor: 'bottomCenter',
  },
  mouse: {
    id: 'showroom_ice_claw_mouse',
    label: 'Chuột Gaming Ice Claw RGB 3D (ice_claw_mouse.glb)',
    url: '/models/showroom/ice_claw_mouse.glb',
    // Xoay -90 độ quanh trục Y để đầu chuột (con lăn & nút bấm ở -X) hướng thẳng vào màn hình (-Z)
    orient: [['y', -90]],
    fitAxis: 'z',
    fitSize: 0.22,
    anchor: 'bottomCenter',
  },
  headphone: {
    id: 'showroom_gaming_headphone',
    label: 'Tai Nghe Gaming Pro Surround 3D (gaming_headphone.glb)',
    url: '/models/showroom/gaming_headphone.glb',
    orient: [['y', 22]],
    fitAxis: 'y',
    fitSize: 0.46,
    anchor: 'bottomCenter',
  },
  chair: {
    id: 'showroom_ghe_gaming',
    label: 'Ghế Gaming Công Thái Học Ergonomic 3D (ghe_gaming.glb)',
    url: '/models/showroom/ghe_gaming.glb',
    // Xoay 166 độ để mặt ghế hướng vào bàn (-Z) với góc xoay tự nhiên 14 độ chuẩn game Simulator
    orient: [['y', 166]],
    fitAxis: 'y',
    fitSize: 2.36,
    anchor: 'bottomCenter',
  },
}

const SHOWROOM_LOAD_ORDER = [
  'screen',
  'deskpad',
  'keyboard',
  'mouse',
  'headphone',
  'chair',
]

export default function DreamGamingSetup3D({ children }) {
  // Cao độ Công thái học chuẩn thực tế (1 đơn vị ≈ 54 cm):
  // - Sàn phòng Gaming: FLOOR_Y = -2.30
  // - Mặt trên bàn Gaming: DESK_TOP_Y = -0.95 (Chiều cao bàn = 1.35 đơn vị ≈ 73.5 cm)
  // - Ghế Gaming cao 2.36 đơn vị (≈ 127 cm): đệm ngồi ở Y = -1.42, tay vịn ở Y = -1.03 (sát mép dưới bàn -0.95),
  //   đỉnh tựa đầu vươn lên Y = +0.06 ngang tầm màn hình!
  const DESK_TOP_Y = -0.95
  const FLOOR_Y = -2.30

  // Nạp tuần tự từng mô hình 3D trong phòng Gaming (1 bộ phận / lát cắt thời gian) để chống giật lag
  const [readyGear, setReadyGear] = useState(() => new Set(['screen', 'deskpad']))

  useEffect(() => {
    let cancelled = false
    const urls = SHOWROOM_LOAD_ORDER.map((k) => SHOWROOM_3D_SPECS[k].url)

    streamPreloadModelsSequentially(urls, (_url, idx) => {
      if (cancelled) return
      setReadyGear((prev) => {
        const next = new Set(prev)
        for (let i = 0; i < idx && i < SHOWROOM_LOAD_ORDER.length; i++) {
          next.add(SHOWROOM_LOAD_ORDER[i])
        }
        return next
      })
    })

    return () => {
      cancelled = true
    }
  }, [])

  // Tổ ong Đèn Lục Giác Nanoleaf RGB liền khối trên vách tường phía trên màn hình
  const nanoleafPanels = useMemo(
    () => [
      { pos: [-1.18, 1.46, 0.11], col: '#06b6d4' },
      { pos: [-0.82, 1.66, 0.11], col: '#3b82f6' },
      { pos: [-0.46, 1.46, 0.11], col: '#8b5cf6' },
      { pos: [-0.10, 1.66, 0.11], col: '#ec4899' },
      { pos: [0.26, 1.46, 0.11], col: '#06b6d4' },
      { pos: [0.62, 1.66, 0.11], col: '#a855f7' },
      { pos: [-0.46, 1.86, 0.11], col: '#22d3ee' },
      { pos: [0.26, 1.86, 0.11], col: '#f43f5e' },
    ],
    []
  )

  return (
    <group>
      {/* ══════════════════════════════════════════════════════════════════
          1. THÙNG MÁY PC 3D CHUẨN CỦA HỆ THỐNG (Đặt bên phải mặt bàn Gaming)
          - CaseModel có đáy chân đế ở local Y = -1.275. Với scale = 0.46 (tương đương
            chiều cao thực tế 46cm đặt cạnh màn hình cong 34 inch), đáy thùng máy
            ở local Y = -1.275 * 0.46 = -0.5865.
          - Đặt group tại Y = DESK_TOP_Y + 0.5865 = -0.3635 giúp 4 chân đế cao su của
            thùng máy PC 3D tiếp xúc vừa khít 100% lên mặt bàn Gaming!
      ══════════════════════════════════════════════════════════════════ */}
      <group
        position={[1.56, DESK_TOP_Y + 0.5865, -0.14]}
        rotation={[0, -0.35, 0]}
        scale={[0.46, 0.46, 0.46]}
      >
        {children}
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          2. BỘ 6 MÔ HÌNH 3D (.GLB) THIẾT BỊ PHÒNG GAMING THẬT TỪ THƯ MỤC SHOWROOM
      ══════════════════════════════════════════════════════════════════ */}

      {/* 2.1. Màn hình Gaming Cong Ultrawide 3D thật (screen.glb) + Loa Soundbar dưới màn hình */}
      <group position={[-0.38, DESK_TOP_Y, -0.42]}>
        <Suspense fallback={null}>
          <FitGLB spec={SHOWROOM_3D_SPECS.screen} rgbThemeKey="cyberpunk" />
        </Suspense>
        {/* Loa Soundbar RGB đặt dưới gầm màn hình cong */}
        <group position={[0, 0.042, 0.06]}>
          <mesh castShadow receiveShadow>
            <boxGeometry args={[0.92, 0.068, 0.085]} />
            <meshStandardMaterial color="#0f172a" metalness={0.85} roughness={0.22} />
          </mesh>
          <mesh position={[0, -0.028, 0.044]}>
            <boxGeometry args={[0.88, 0.008, 0.004]} />
            <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.6} toneMapped={false} />
          </mesh>
        </group>
        {/* Đèn Ambilight Dual-Zone hắt sáng từ lưng màn hình lên vách gỗ tiêu âm */}
        <pointLight position={[-0.55, 0.58, -0.32]} intensity={1.6} color="#06b6d4" distance={2.8} />
        <pointLight position={[0.55, 0.58, -0.32]} intensity={1.4} color="#ec4899" distance={2.8} />
      </group>

      {/* 2.2. Cặp Loa Kiểm Âm Studio Bookshelf Speakers hai bên màn hình (Chuẩn PC Building Simulator 2) */}
      {[
        { pos: [-1.64, DESK_TOP_Y, -0.38], rotY: 0.24 },
        { pos: [0.84, DESK_TOP_Y, -0.38], rotY: -0.24 },
      ].map((sp, idx) => (
        <group key={`speaker-${idx}`} position={sp.pos} rotation={[0, sp.rotY, 0]}>
          {/* Thùng loa gỗ đen nhám */}
          <mesh position={[0, 0.19, 0]} castShadow receiveShadow>
            <boxGeometry args={[0.22, 0.38, 0.24]} />
            <meshStandardMaterial color="#111827" metalness={0.55} roughness={0.32} />
          </mesh>
          {/* Màng loa Treble phía trên */}
          <mesh position={[0, 0.28, 0.121]}>
            <circleGeometry args={[0.038, 24]} />
            <meshStandardMaterial color="#334155" metalness={0.9} roughness={0.18} />
          </mesh>
          {/* Màng loa Woofer Bass phía dưới + Viền LED Cyan */}
          <mesh position={[0, 0.13, 0.121]}>
            <circleGeometry args={[0.072, 32]} />
            <meshStandardMaterial color="#1e293b" metalness={0.85} roughness={0.22} />
          </mesh>
          <mesh position={[0, 0.13, 0.123]}>
            <ringGeometry args={[0.068, 0.076, 32]} />
            <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.2} toneMapped={false} />
          </mesh>
        </group>
      ))}

      {/* 2.3. Thảm Lót Chuột & Bàn Phím Gaming XXL 3D thật (mouse_pad_keyboard_pad.glb) */}
      <group position={[-0.38, DESK_TOP_Y + 0.003, 0.32]}>
        <Suspense fallback={null}>
          <FitGLB spec={SHOWROOM_3D_SPECS.deskpad} rgbThemeKey="cyberpunk" />
        </Suspense>
      </group>

      {/* 2.4. Bàn Phím Cơ Gaming 3D thật (gaming_keyboard.glb) đặt trên thảm lót */}
      {readyGear.has('keyboard') && (
        <group position={[-0.58, DESK_TOP_Y + 0.018, 0.34]}>
          <Suspense fallback={null}>
            <FitGLB spec={SHOWROOM_3D_SPECS.keyboard} rgbThemeKey="cyberpunk" />
          </Suspense>
        </group>
      )}

      {/* 2.5. Chuột Gaming Ice Claw 3D thật (ice_claw_mouse.glb) đặt bên phải bàn phím, hướng vào màn hình */}
      {readyGear.has('mouse') && (
        <group position={[0.26, DESK_TOP_Y + 0.018, 0.34]}>
          <Suspense fallback={null}>
            <FitGLB spec={SHOWROOM_3D_SPECS.mouse} rgbThemeKey="cyberpunk" />
          </Suspense>
        </group>
      )}

      {/* 2.6. Tai Nghe Gaming 3D thật (gaming_headphone.glb) TREO TRÊN GIÁ ĐỠ T-BAR RGB BÊN TRÁI BÀN */}
      {readyGear.has('headphone') && (
        <group position={[-1.98, DESK_TOP_Y, 0.18]}>
          {/* Đế giá đỡ tai nghe RGB */}
          <mesh position={[0, 0.015, 0]} castShadow receiveShadow>
            <cylinderGeometry args={[0.16, 0.185, 0.03, 32]} />
            <meshStandardMaterial color="#0f172a" metalness={0.88} roughness={0.2} />
          </mesh>
          <mesh position={[0, 0.031, 0]} rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[0.165, 0.006, 12, 36]} />
            <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.5} toneMapped={false} />
          </mesh>
          {/* Trụ đứng hợp kim nhôm & Thanh ngang T-Bar đỡ quai tai nghe ở đỉnh Y = 0.51 */}
          <mesh position={[0, 0.27, -0.035]} castShadow>
            <cylinderGeometry args={[0.014, 0.018, 0.50, 16]} />
            <meshStandardMaterial color="#334155" metalness={0.92} roughness={0.18} />
          </mesh>
          <mesh position={[0, 0.515, 0.01]} rotation={[Math.PI / 2, 0, 0]} castShadow>
            <cylinderGeometry args={[0.022, 0.022, 0.16, 16]} />
            <meshStandardMaterial color="#1e293b" metalness={0.75} roughness={0.3} />
          </mesh>
          {/* Mô hình Tai nghe 3D thật treo lơ lửng trên thanh ngang T-Bar (quai trên khớp tại Y = 0.52) */}
          <group position={[0, 0.075, 0.01]}>
            <Suspense fallback={null}>
              <FitGLB spec={SHOWROOM_3D_SPECS.headphone} rgbThemeKey="cyberpunk" />
            </Suspense>
          </group>
        </group>
      )}

      {/* 2.7. Ghế Gaming Công Thái Học 3D thật (ghe_gaming.glb) đặt trước bàn, tay vịn vừa khít mép bàn */}
      {readyGear.has('chair') && (
        <group position={[-0.42, FLOOR_Y + 0.012, 1.12]}>
          <Suspense fallback={null}>
            <FitGLB spec={SHOWROOM_3D_SPECS.chair} rgbThemeKey="cyberpunk" />
          </Suspense>
        </group>
      )}

      {/* ══════════════════════════════════════════════════════════════════
          3. BÀN GAMING SECRETLAB MAGNUS PRO & KIẾN TRÚC CĂN PHÒNG SIMULATOR 3D
      ══════════════════════════════════════════════════════════════════ */}
      <group position={[0, DESK_TOP_Y, 0]}>
        {/* Mặt bàn chính Carbon Fiber Matte (Rộng 4.85m x Sâu 1.95m x Dày 0.085m) */}
        <mesh position={[-0.1, -0.042, -0.05]} receiveShadow castShadow>
          <boxGeometry args={[4.85, 0.085, 1.95]} />
          <meshStandardMaterial color="#0e131f" metalness={0.62} roughness={0.28} />
        </mesh>

        {/* Bảng điều khiển độ cao bàn LED kỹ thuật số bên mép phải (74.0 cm) */}
        <group position={[1.15, -0.042, 0.928]}>
          <mesh>
            <boxGeometry args={[0.26, 0.042, 0.012]} />
            <meshStandardMaterial color="#020617" metalness={0.9} roughness={0.15} />
          </mesh>
          <mesh position={[0, 0, 0.007]}>
            <planeGeometry args={[0.12, 0.022]} />
            <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.4} toneMapped={false} />
          </mesh>
        </group>

        {/* Dải LED ARGB chạy dọc mép trước và khe hắt sáng Ambilight mép sau mặt bàn */}
        <mesh position={[-0.1, -0.042, 0.928]}>
          <boxGeometry args={[4.82, 0.018, 0.014]} />
          <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.6} toneMapped={false} />
        </mesh>
        <mesh position={[-0.1, -0.035, -1.02]}>
          <boxGeometry args={[4.82, 0.028, 0.022]} />
          <meshStandardMaterial color="#a855f7" emissive="#a855f7" emissiveIntensity={3.0} toneMapped={false} />
        </mesh>

        {/* Hệ khung chân bàn nâng hạ thép hộp đôi (Cao 1.31m chạm đúng sàn FLOOR_Y = -2.30) */}
        {[-2.15, 1.95].map((lx, idx) => (
          <group key={`leg-${idx}`} position={[lx, -0.675, -0.05]}>
            {/* Trụ đứng chính */}
            <mesh castShadow receiveShadow>
              <boxGeometry args={[0.14, 1.26, 0.20]} />
              <meshStandardMaterial color="#1e293b" metalness={0.88} roughness={0.24} />
            </mesh>
            {/* Thanh giằng ngang chạm sàn */}
            <mesh position={[0, -0.635, 0]} castShadow receiveShadow>
              <boxGeometry args={[0.20, 0.07, 1.62]} />
              <meshStandardMaterial color="#0f172a" metalness={0.92} roughness={0.2} />
            </mesh>
            {/* Đế chân cao su viền LED Cyan */}
            {[-0.68, 0.68].map((fz, fi) => (
              <mesh key={fi} position={[0, -0.67, fz]}>
                <cylinderGeometry args={[0.08, 0.095, 0.03, 20]} />
                <meshStandardMaterial color="#06b6d4" emissive="#06b6d4" emissiveIntensity={1.4} />
              </mesh>
            ))}
          </group>
        ))}

        {/* Máng giấu dây điện từ tính dưới gầm bàn (Magnetic Cable Management Raceway) */}
        <mesh position={[-0.1, -0.18, -0.78]} castShadow>
          <boxGeometry args={[3.9, 0.14, 0.28]} />
          <meshStandardMaterial color="#090d16" metalness={0.82} roughness={0.32} />
        </mesh>
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          4. VÁCH TƯỜNG TIÊU ÂM GỖ ÓC CHÓ (BACK WALL) + KỆ TRƯNG BÀY + TRANH LED
      ══════════════════════════════════════════════════════════════════ */}
      <group position={[0, 0.15, -1.36]}>
        {/* Tường nền đá Obsidian Matte */}
        <mesh receiveShadow>
          <boxGeometry args={[8.2, 5.0, 0.12]} />
          <meshStandardMaterial color="#070a12" roughness={0.78} metalness={0.12} />
        </mesh>

        {/* Phào trần hắt sáng LED Cove Lighting phía trên cùng & Len chân tường LED phía dưới */}
        <mesh position={[0, 2.38, 0.08]}>
          <boxGeometry args={[8.0, 0.08, 0.12]} />
          <meshStandardMaterial color="#0f172a" roughness={0.4} metalness={0.5} />
        </mesh>
        <mesh position={[0, 2.33, 0.09]}>
          <boxGeometry args={[7.9, 0.018, 0.02]} />
          <meshStandardMaterial color="#38bdf8" emissive="#06b6d4" emissiveIntensity={2.4} toneMapped={false} />
        </mesh>
        <mesh position={[0, -2.38, 0.08]}>
          <boxGeometry args={[8.0, 0.12, 0.06]} />
          <meshStandardMaterial color="#0f172a" roughness={0.5} metalness={0.4} />
        </mesh>
        <mesh position={[0, -2.31, 0.09]}>
          <boxGeometry args={[7.9, 0.014, 0.015]} />
          <meshStandardMaterial color="#a855f7" emissive="#a855f7" emissiveIntensity={2.2} toneMapped={false} />
        </mesh>

        {/* Hệ Lam Gỗ Óc Chó Tiêu Âm (Walnut Acoustic Wood Slats) xen kẽ vách tối chuẩn Studio */}
        {Array.from({ length: 26 }).map((_, i) => {
          const sx = -3.35 + i * 0.25
          const isWoodAccent = i >= 4 && i <= 19
          return (
            <mesh key={i} position={[sx, 0, 0.075]} receiveShadow>
              <boxGeometry args={[0.105, 4.65, 0.045]} />
              <meshStandardMaterial
                color={isWoodAccent ? '#2b1d14' : '#131b2b'}
                roughness={isWoodAccent ? 0.48 : 0.58}
                metalness={0.22}
              />
            </mesh>
          )
        })}

        {/* Tổ ong Đèn Lục Giác Nanoleaf RGB Phát Sáng trên vách lam gỗ */}
        {nanoleafPanels.map((np, idx) => (
          <group key={idx} position={[np.pos[0], np.pos[1] - 0.15, np.pos[2]]}>
            <mesh rotation={[Math.PI / 2, 0, 0]}>
              <cylinderGeometry args={[0.20, 0.20, 0.024, 6]} />
              <meshStandardMaterial
                color={np.col}
                emissive={np.col}
                emissiveIntensity={2.5}
                roughness={0.18}
                toneMapped={false}
              />
            </mesh>
          </group>
        ))}

        {/* Kệ Nổi Gỗ Óc Chó (Floating Display Shelf) + Vật phẩm trưng bày Collector */}
        <group position={[-0.38, 0.86, 0.22]}>
          {/* Tấm kệ gỗ Óc Chó */}
          <mesh castShadow receiveShadow>
            <boxGeometry args={[2.35, 0.05, 0.32]} />
            <meshStandardMaterial color="#2a1b12" metalness={0.35} roughness={0.42} />
          </mesh>
          {/* Đèn LED Warm/Cyan hắt sáng gầm kệ xuống màn hình */}
          <mesh position={[0, -0.028, 0.12]}>
            <boxGeometry args={[2.28, 0.012, 0.014]} />
            <meshStandardMaterial color="#38bdf8" emissive="#06b6d4" emissiveIntensity={2.4} toneMapped={false} />
          </mesh>
          {/* Vật phẩm 1 trên kệ: Hộp trưng bày Card Đồ Họa ROG Strix Collector Box */}
          <group position={[-0.74, 0.145, -0.02]} rotation={[0, 0.12, 0]}>
            <mesh castShadow>
              <boxGeometry args={[0.42, 0.24, 0.11]} />
              <meshStandardMaterial color="#111827" metalness={0.75} roughness={0.25} />
            </mesh>
            <mesh position={[0, 0, 0.056]}>
              <planeGeometry args={[0.38, 0.19]} />
              <meshStandardMaterial color="#ec4899" emissive="#db2777" emissiveIntensity={1.4} />
            </mesh>
          </group>
          {/* Vật phẩm 2 trên kệ: Đồng hồ LED Kỹ thuật số để kệ */}
          <group position={[0.0, 0.075, 0.02]}>
            <mesh castShadow>
              <boxGeometry args={[0.32, 0.10, 0.08]} />
              <meshStandardMaterial color="#090d16" metalness={0.88} roughness={0.18} />
            </mesh>
            <mesh position={[0, 0, 0.041]}>
              <planeGeometry args={[0.26, 0.06]} />
              <meshStandardMaterial color="#22d3ee" emissive="#06b6d4" emissiveIntensity={2.5} toneMapped={false} />
            </mesh>
          </group>
          {/* Vật phẩm 3 trên kệ: Chậu cây cảnh Mini Studio & Khối rubik công nghệ */}
          <group position={[0.76, 0.08, 0.0]}>
            <mesh castShadow>
              <cylinderGeometry args={[0.07, 0.055, 0.11, 20]} />
              <meshStandardMaterial color="#f8fafc" roughness={0.35} metalness={0.1} />
            </mesh>
            <mesh position={[0, 0.09, 0]} castShadow>
              <dodecahedronGeometry args={[0.095, 1]} />
              <meshStandardMaterial color="#10b981" roughness={0.65} metalness={0.1} />
            </mesh>
          </group>
        </group>

        {/* Khung Tranh Kỹ Thuật Hardware Blueprint Phát Sáng phía trên Thùng Máy PC */}
        <group position={[1.62, 1.12, 0.11]}>
          {/* Khung viền kim loại đen */}
          <mesh castShadow>
            <boxGeometry args={[1.15, 0.82, 0.04]} />
            <meshStandardMaterial color="#0f172a" metalness={0.85} roughness={0.22} />
          </mesh>
          {/* Mặt tranh Blueprint Cyberpunk phát sáng nhẹ */}
          <mesh position={[0, 0, 0.022]}>
            <planeGeometry args={[1.05, 0.72]} />
            <meshStandardMaterial color="#0c192c" emissive="#0284c7" emissiveIntensity={0.85} roughness={0.25} />
          </mesh>
          {/* Viền LED Backlit quanh khung tranh */}
          <mesh position={[0, 0, -0.01]}>
            <boxGeometry args={[1.18, 0.85, 0.01]} />
            <meshStandardMaterial color="#38bdf8" emissive="#06b6d4" emissiveIntensity={2.2} toneMapped={false} />
          </mesh>
        </group>
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          5. VÁCH TƯỜNG TRÁI & CỬA SỔ CYBERPUNK NEON (LEFT ARCHITECTURAL WALL)
      ══════════════════════════════════════════════════════════════════ */}
      <group position={[-3.38, 0.15, 0.45]} rotation={[0, Math.PI / 2, 0]}>
        {/* Tường bên trái tạo góc phòng ấm cúng chuẩn game Simulator */}
        <mesh receiveShadow>
          <boxGeometry args={[3.7, 5.0, 0.12]} />
          <meshStandardMaterial color="#080c16" roughness={0.78} metalness={0.12} />
        </mesh>

        {/* Khung Cửa Sổ Kính Rèm Sáo Ngang (Venetian Blinds) hắt ánh sáng Cyberpunk */}
        <group position={[0.15, 0.45, 0.07]}>
          <mesh>
            <boxGeometry args={[1.55, 1.85, 0.04]} />
            <meshStandardMaterial color="#1e293b" metalness={0.8} roughness={0.25} />
          </mesh>
          <mesh position={[0, 0, 0.01]}>
            <planeGeometry args={[1.42, 1.72]} />
            <meshStandardMaterial color="#0ea5e9" emissive="#0284c7" emissiveIntensity={1.35} toneMapped={false} />
          </mesh>
          {/* Các thanh rèm sáo ngang trên cửa sổ */}
          {Array.from({ length: 11 }).map((_, bi) => (
            <mesh key={bi} position={[0, -0.75 + bi * 0.15, 0.025]} rotation={[0.35, 0, 0]}>
              <boxGeometry args={[1.40, 0.035, 0.01]} />
              <meshStandardMaterial color="#0f172a" metalness={0.6} roughness={0.35} />
            </mesh>
          ))}
        </group>

        {/* Cụm 6 Tấm Mút Tiêu Âm Studio (Acoustic Foam Panels) góc tường */}
        {[-1.15, -0.78].map((fx, xi) =>
          [-0.25, 0.12, 0.49].map((fy, yi) => (
            <mesh key={`foam-${xi}-${yi}`} position={[fx, fy, 0.075]} castShadow>
              <boxGeometry args={[0.32, 0.32, 0.035]} />
              <meshStandardMaterial
                color={(xi + yi) % 2 === 0 ? '#1e293b' : '#0f172a'}
                roughness={0.85}
                metalness={0.1}
              />
            </mesh>
          ))
        )}
      </group>

      {/* ══════════════════════════════════════════════════════════════════
          6. SÀN PHÒNG GAMING GỖ TỐI & THẢM LÓT GHẾ GAMING RGB (FLOOR_Y = -2.30)
      ══════════════════════════════════════════════════════════════════ */}
      <group position={[0, FLOOR_Y, 0.2]}>
        {/* Mặt sàn chính */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
          <planeGeometry args={[10.5, 8.5]} />
          <meshStandardMaterial color="#080c14" roughness={0.52} metalness={0.22} />
        </mesh>
        {/* Thảm lót ghế Gaming hình bát giác/tròn viền LED Cyan dưới chân ghế */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[-0.42, 0.008, 0.92]} receiveShadow>
          <circleGeometry args={[1.48, 8]} />
          <meshStandardMaterial color="#0f172a" roughness={0.82} metalness={0.12} />
        </mesh>
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[-0.42, 0.012, 0.92]}>
          <ringGeometry args={[1.45, 1.49, 8]} />
          <meshBasicMaterial color="#06b6d4" transparent opacity={0.72} />
        </mesh>
      </group>
    </group>
  )
}
