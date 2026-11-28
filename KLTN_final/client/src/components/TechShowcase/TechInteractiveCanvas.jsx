import { useEffect, useRef } from 'react'
import { useTheme } from '../../context/ThemeContext.jsx'

/**
 * TechInteractiveCanvas — High-Visibility Adaptive Kinetic Field
 * Hoạt động rõ nét, sắc sảo trên TẤT CẢ các màu nền (Nền Sáng, Nền Tối, Thẻ Card mờ):
 * - Tự động nhận diện Light / Dark mode để đổi gam màu có độ tương phản cao (High Contrast Pigments)
 * - Nền Sáng: Hạt và mạng lưới tơ vi mạch Sapphire / Cobalt / Indigo đậm nét (alpha 0.55 - 0.85), nhìn cực kỳ rõ ràng
 * - Nền Tối: Hạt phát sáng Neon Cyan / Electric Indigo / Mint Emerald (alpha 0.70 - 0.95)
 * - Tương tác chuột chân thực: Quầng hào quang động bám theo con trỏ chuột, hạt bị đẩy dạt mềm mại khi di chuột qua
 * - Sóng xung kích kép (Double Concentric Shockwave) lan tỏa rực rỡ khi nhấp chuột
 * - Không cản trở click, tối ưu 60 FPS
 */
export default function TechInteractiveCanvas({ isGlobal = true, className = '' }) {
  const canvasRef = useRef(null)
  const { theme } = useTheme()
  const mouseRef = useRef({ x: -1000, y: -1000, active: false })
  const ripplesRef = useRef([])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d', { alpha: true })
    let animationFrameId

    let width = 0
    let height = 0
    const dpr = Math.min(window.devicePixelRatio || 1, 2)

    const resize = () => {
      width = isGlobal ? window.innerWidth : (canvas.parentElement?.offsetWidth || window.innerWidth)
      height = isGlobal ? window.innerHeight : (canvas.parentElement?.offsetHeight || window.innerHeight)
      canvas.width = width * dpr
      canvas.height = height * dpr
      ctx.setTransform(1, 0, 0, 1, 0, 0)
      ctx.scale(dpr, dpr)
    }

    resize()
    window.addEventListener('resize', resize)

    const isDark = document.documentElement.classList.contains('dark') || theme === 'dark'

    // Node count calibrated for crisp visibility across the whole screen
    const nodeCount = isGlobal
      ? Math.min(85, Math.max(50, Math.floor((width * height) / 15000)))
      : Math.min(55, Math.max(35, Math.floor((width * height) / 14000)))

    // High-Contrast Adaptive Color Palettes
    // Light Mode: Saturated, rich deep cobalt/indigo/cyan pigments that POP clearly on white and light gray surfaces
    // Dark Mode: Luminous electric neon wavelengths that glow on deep dark backgrounds
    const paletteDark = [
      { r: 56, g: 189, b: 248, hex: '#38bdf8' }, // Electric Cyan
      { r: 129, g: 140, b: 248, hex: '#818cf8' }, // Luminous Indigo
      { r: 52, g: 211, b: 153, hex: '#34d399' }, // Mint Emerald
      { r: 192, g: 132, b: 252, hex: '#c084fc' }, // Bright Violet
      { r: 34, g: 211, b: 238, hex: '#22d3ee' }, // Vivid Sky Teal
    ]

    const paletteLight = [
      { r: 30, g: 64, b: 175, hex: '#1e40af' }, // Deep Royal Blue
      { r: 67, g: 56, b: 202, hex: '#4338ca' }, // Strong Tech Indigo
      { r: 3, g: 105, b: 161, hex: '#0369a1' }, // Deep Cobalt Sky
      { r: 15, g: 118, b: 110, hex: '#0f766e' }, // Dark Circuit Teal
      { r: 126, g: 34, b: 206, hex: '#7e22ce' }, // Rich Deep Purple
    ]

    const particles = []
    for (let i = 0; i < nodeCount; i++) {
      particles.push({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.55,
        vy: (Math.random() - 0.5) * 0.55,
        radius: Math.random() * 2.5 + 1.8,
        colorIndex: Math.floor(Math.random() * 5),
        baseAlpha: Math.random() * 0.25 + 0.70, // Ultra-high baseline visibility
        pulseSpeed: Math.random() * 0.025 + 0.015,
        pulsePhase: Math.random() * Math.PI * 2,
      })
    }

    const handleMouseMove = (e) => {
      mouseRef.current.x = e.clientX
      mouseRef.current.y = e.clientY
      mouseRef.current.active = true
    }

    const handleMouseLeave = () => {
      mouseRef.current.active = false
      mouseRef.current.x = -1000
      mouseRef.current.y = -1000
    }

    const handleClick = (e) => {
      ripplesRef.current.push({
        x: e.clientX,
        y: e.clientY,
        radius: 3,
        maxRadius: Math.min(width, height) * 0.5,
        alpha: 0.95,
        colorIndex: Math.floor(Math.random() * 5),
      })
    }

    window.addEventListener('mousemove', handleMouseMove, { passive: true })
    window.addEventListener('mouseleave', handleMouseLeave, { passive: true })
    window.addEventListener('click', handleClick, { passive: true })

    // Animation Loop
    let tick = 0
    const render = () => {
      ctx.clearRect(0, 0, width, height)
      tick += 1

      const currentDark = document.documentElement.classList.contains('dark') || theme === 'dark'
      const activePalette = currentDark ? paletteDark : paletteLight
      const mouse = mouseRef.current
      const maxConnectDist = 140
      const mouseInfluenceRadius = 200

      // 1. Mouse Interactive Energy Aura (High Contrast in both Light & Dark)
      if (mouse.active && mouse.x >= 0 && mouse.y >= 0) {
        ctx.save()
        const halo = ctx.createRadialGradient(mouse.x, mouse.y, 0, mouse.x, mouse.y, mouseInfluenceRadius)
        if (currentDark) {
          halo.addColorStop(0, 'rgba(56, 189, 248, 0.25)')
          halo.addColorStop(0.4, 'rgba(129, 140, 248, 0.12)')
          halo.addColorStop(1, 'rgba(0, 0, 0, 0)')
        } else {
          // In Light Mode: Vivid Blue-Indigo aura that clearly highlights the cursor position
          halo.addColorStop(0, 'rgba(29, 78, 216, 0.20)')
          halo.addColorStop(0.4, 'rgba(67, 56, 202, 0.10)')
          halo.addColorStop(1, 'rgba(255, 255, 255, 0)')
        }
        ctx.fillStyle = halo
        ctx.beginPath()
        ctx.arc(mouse.x, mouse.y, mouseInfluenceRadius, 0, Math.PI * 2)
        ctx.fill()

        // Core Pulse Ring
        const ringPulse = Math.sin(tick * 0.08) * 3
        ctx.beginPath()
        ctx.arc(mouse.x, mouse.y, 14 + ringPulse, 0, Math.PI * 2)
        ctx.strokeStyle = currentDark ? 'rgba(56, 189, 248, 0.7)' : 'rgba(29, 78, 216, 0.65)'
        ctx.lineWidth = 1.6
        ctx.setLineDash([4, 4])
        ctx.stroke()
        ctx.restore()
      }

      // 2. Ripple Waves on Click (High Visibility Concentric Rings)
      for (let rIdx = ripplesRef.current.length - 1; rIdx >= 0; rIdx--) {
        const rip = ripplesRef.current[rIdx]
        rip.radius += 6.5
        rip.alpha -= 0.014
        if (rip.alpha <= 0 || rip.radius >= rip.maxRadius) {
          ripplesRef.current.splice(rIdx, 1)
          continue
        }
        const ripColor = activePalette[rip.colorIndex % activePalette.length]
        ctx.save()
        // Primary shockwave
        ctx.beginPath()
        ctx.arc(rip.x, rip.y, rip.radius, 0, Math.PI * 2)
        ctx.strokeStyle = `rgba(${ripColor.r}, ${ripColor.g}, ${ripColor.b}, ${Math.max(0, rip.alpha)})`
        ctx.lineWidth = 2.2
        ctx.stroke()

        // Secondary inner shockwave
        if (rip.radius > 20) {
          ctx.beginPath()
          ctx.arc(rip.x, rip.y, rip.radius - 18, 0, Math.PI * 2)
          ctx.strokeStyle = `rgba(${ripColor.r}, ${ripColor.g}, ${ripColor.b}, ${Math.max(0, rip.alpha * 0.65)})`
          ctx.lineWidth = 1.4
          ctx.stroke()
        }
        ctx.restore()
      }

      // 3. Update & Draw Particles & Micro-Circuits
      for (let i = 0; i < particles.length; i++) {
        const p = particles[i]
        const pColor = activePalette[p.colorIndex % activePalette.length]

        // Kinetic Elastic Reaction to Mouse Cursor
        if (mouse.active) {
          const dx = mouse.x - p.x
          const dy = mouse.y - p.y
          const dist = Math.sqrt(dx * dx + dy * dy)
          if (dist < mouseInfluenceRadius && dist > 1) {
            // Elastic pull & drift
            const force = (1 - dist / mouseInfluenceRadius) * 0.65
            p.x += (dx / dist) * force
            p.y += (dy / dist) * force
          }
        }

        p.x += p.vx
        p.y += p.vy

        if (p.x < 0) { p.x = 0; p.vx *= -1 }
        if (p.x > width) { p.x = width; p.vx *= -1 }
        if (p.y < 0) { p.y = 0; p.vy *= -1 }
        if (p.y > height) { p.y = height; p.vy *= -1 }

        const pulse = Math.sin(tick * p.pulseSpeed + p.pulsePhase)
        // High visibility alpha: 0.65 to 0.98 in Light, 0.70 to 1.0 in Dark
        const currentAlpha = currentDark
          ? Math.max(0.65, Math.min(1.0, p.baseAlpha + pulse * 0.2))
          : Math.max(0.60, Math.min(0.98, p.baseAlpha + pulse * 0.2))

        // Draw particle dot with crisp definition
        ctx.save()
        ctx.beginPath()
        ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2)
        ctx.fillStyle = `rgba(${pColor.r}, ${pColor.g}, ${pColor.b}, ${currentAlpha})`
        ctx.fill()
        ctx.restore()

        // Draw Interconnecting Filaments (Crisp, Clearly Visible Lines)
        for (let j = i + 1; j < particles.length; j++) {
          const p2 = particles[j]
          const dx = p.x - p2.x
          const dy = p.y - p2.y
          const dist = Math.sqrt(dx * dx + dy * dy)

          if (dist < maxConnectDist) {
            // Line Alpha: Saturated and easily visible on BOTH light & dark backgrounds
            const lineAlpha = (1 - dist / maxConnectDist) * (currentDark ? 0.48 : 0.45)
            ctx.save()
            ctx.strokeStyle = `rgba(${pColor.r}, ${pColor.g}, ${pColor.b}, ${lineAlpha})`
            ctx.lineWidth = 1.2
            ctx.beginPath()
            ctx.moveTo(p.x, p.y)

            // PCB 90-degree trace path every alternate pair for authentic tech feel
            if (dist > 70 && (i + j) % 3 === 0) {
              ctx.lineTo(p.x, p2.y)
            }
            ctx.lineTo(p2.x, p2.y)
            ctx.stroke()
            ctx.restore()
          }
        }

        // Electric Arc Rays Connecting Cursor to Nearby Particles
        if (mouse.active) {
          const dx = mouse.x - p.x
          const dy = mouse.y - p.y
          const dist = Math.sqrt(dx * dx + dy * dy)
          if (dist < 150) {
            const beamAlpha = (1 - dist / 150) * (currentDark ? 0.80 : 0.70)
            ctx.save()
            ctx.strokeStyle = currentDark
              ? `rgba(56, 189, 248, ${beamAlpha})`
              : `rgba(30, 64, 175, ${beamAlpha})`
            ctx.lineWidth = 1.5
            ctx.beginPath()
            ctx.moveTo(mouse.x, mouse.y)
            ctx.lineTo(p.x, p.y)
            ctx.stroke()
            ctx.restore()
          }
        }
      }

      animationFrameId = requestAnimationFrame(render)
    }

    render()

    return () => {
      cancelAnimationFrame(animationFrameId)
      window.removeEventListener('resize', resize)
      window.removeEventListener('mousemove', handleMouseMove)
      window.removeEventListener('mouseleave', handleMouseLeave)
      window.removeEventListener('click', handleClick)
    }
  }, [theme, isGlobal])

  return (
    <canvas
      ref={canvasRef}
      className={`fixed inset-0 w-full h-full pointer-events-none z-0 ${className}`}
      aria-hidden="true"
    />
  )
}
