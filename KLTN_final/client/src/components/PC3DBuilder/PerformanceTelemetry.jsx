/**
 * PerformanceTelemetry.jsx — Live Performance & Telemetry Gauges (VinFast VF3 Inspired)
 *
 * Provides 3 visual interactive gauges:
 * 1. Power Consumption (TDP) Circular Arc Gauge
 * 2. Gaming Performance (3DMark & FPS) Curve
 * 3. Operating Temperatures & Thermal Bar
 */
import { useMemo } from 'react'
import { Zap, Trophy, Wind, Activity, CheckCircle2, AlertTriangle } from 'lucide-react'

export default function PerformanceTelemetry({
  report = null,
  totalPrice = 0,
  cpu = null,
  gpu = null,
  psu = null,
  cooler = null,
}) {
  /* 1. Calculate Estimated TDP */
  const estimatedTdp = report?.estimatedTdp || (cpu ? 120 : 65) + (gpu ? 320 : 75) + 65
  const psuWattage = useMemo(() => {
    if (psu?.specs?.wattage) return Number(psu.specs.wattage)
    const m = (psu?.name || '').match(/(\d{3,4})W/i)
    if (m) return Number(m[1])
    return 750 // default standard
  }, [psu])

  const loadPercent = Math.min(100, Math.round((estimatedTdp / psuWattage) * 100))
  const isPowerSafe = loadPercent <= 85

  /* 2. Calculate Benchmark & FPS */
  const { benchmarkScore, gamingFps } = useMemo(() => {
    let score = 4500
    let fps = 60

    const gpuName = (gpu?.name || '').toUpperCase()
    if (gpuName.includes('4090')) { score += 29000; fps = 155 }
    else if (gpuName.includes('4080') || gpuName.includes('7900')) { score += 21500; fps = 125 }
    else if (gpuName.includes('4070') || gpuName.includes('7800')) { score += 15500; fps = 95 }
    else if (gpuName.includes('4060') || gpuName.includes('7600')) { score += 9500; fps = 75 }
    else if (gpu) { score += 6000; fps = 65 }

    const cpuName = (cpu?.name || '').toUpperCase()
    if (cpuName.includes('9') || cpuName.includes('I9') || cpuName.includes('7800X3D')) score += 5500
    else if (cpuName.includes('7') || cpuName.includes('I7')) score += 4200
    else if (cpuName.includes('5') || cpuName.includes('I5')) score += 2800

    return { benchmarkScore: score, gamingFps: fps }
  }, [cpu, gpu])

  /* 3. Estimated Operating Temperatures */
  const { cpuTemp, gpuTemp, acousticDb } = useMemo(() => {
    const isAio = (cooler?.name || '').toLowerCase().includes('nước') ||
                  (cooler?.specs?.coolerType || '').toLowerCase() === 'aio'
    const cpuT = isAio ? 42 : 55
    const gpuT = gpu ? 58 : 38
    const db = isAio ? 27 : 33
    return { cpuTemp: cpuT, gpuTemp: gpuT, acousticDb: db }
  }, [cooler, gpu])

  /* Arc calculation for Gauge 1 */
  const radius = 38
  const strokeWidth = 8
  const circumference = 2 * Math.PI * radius
  const arcLength = circumference * 0.75 // 270 degree arc
  const strokeDashoffset = arcLength - (arcLength * (loadPercent / 100))

  return (
    <div className="space-y-3">
      {/* ── GAUGE 1: CÔNG SUẤT TIÊU THỤ (TDP) (VinFast Max Power Style) ── */}
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/90 p-3.5 shadow-xs transition-colors">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <span className="flex h-2 w-2 rounded-full bg-amber-500 animate-pulse" />
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              CÔNG SUẤT ĐIỆN (TDP)
            </span>
          </div>
          <span className="text-[10px] font-semibold text-slate-400">
            Nguồn: {psuWattage}W
          </span>
        </div>

        <div className="mt-2 flex items-center justify-between gap-3">
          <div>
            <div className="flex items-baseline gap-1">
              <span className="text-2xl font-black text-slate-900 dark:text-white font-mono tracking-tight">
                {estimatedTdp}
              </span>
              <span className="text-xs font-bold text-amber-500">W</span>
            </div>
            <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
              ~{loadPercent}% công suất PSU
            </p>
            <div className="mt-1 flex items-center gap-1">
              {isPowerSafe ? (
                <>
                  <CheckCircle2 className="h-3 w-3 text-emerald-500" />
                  <span className="text-[10px] font-bold text-emerald-600 dark:text-emerald-400">Tải vàng lý tưởng</span>
                </>
              ) : (
                <>
                  <AlertTriangle className="h-3 w-3 text-amber-500" />
                  <span className="text-[10px] font-bold text-amber-600 dark:text-amber-400">Cân nhắc nâng nguồn</span>
                </>
              )}
            </div>
          </div>

          {/* Circular SVG Gauge Dial */}
          <div className="relative flex items-center justify-center">
            <svg className="w-20 h-20 -rotate-135" viewBox="0 0 100 100">
              {/* Background Track */}
              <circle
                cx="50"
                cy="50"
                r={radius}
                fill="none"
                stroke="currentColor"
                strokeWidth={strokeWidth}
                strokeDasharray={`${arcLength} ${circumference}`}
                strokeLinecap="round"
                className="text-slate-100 dark:text-slate-800"
              />
              {/* Active Progress */}
              <circle
                cx="50"
                cy="50"
                r={radius}
                fill="none"
                stroke={isPowerSafe ? '#06b6d4' : '#f59e0b'}
                strokeWidth={strokeWidth}
                strokeDasharray={`${arcLength} ${circumference}`}
                strokeDashoffset={strokeDashoffset}
                strokeLinecap="round"
                className="transition-all duration-700 ease-out"
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <Zap className="h-4 w-4 text-amber-500" />
              <span className="text-[11px] font-bold font-mono text-slate-900 dark:text-white mt-0.5">
                {loadPercent}%
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* ── GAUGE 2: HIỆU NĂNG GAMING & AI (VinFast Torque Curve Style) ── */}
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/90 p-3.5 shadow-xs transition-colors">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <Activity className="h-3 w-3 text-cyan-500" />
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              HIỆU NĂNG GAMING & 3D
            </span>
          </div>
          <span className="text-[10px] font-bold font-mono text-cyan-600 dark:text-cyan-400">
            3DMark ~{benchmarkScore.toLocaleString()}
          </span>
        </div>

        <div className="mt-2 flex items-center justify-between gap-3">
          <div>
            <div className="flex items-baseline gap-1">
              <span className="text-2xl font-black text-slate-900 dark:text-white font-mono tracking-tight">
                {gamingFps}
              </span>
              <span className="text-xs font-bold text-cyan-500">FPS</span>
            </div>
            <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
              Thiết lập 4K Ultra Max Settings
            </p>
            <span className="inline-block mt-1 text-[10px] font-bold text-indigo-600 dark:text-indigo-400">
              Bứt tốc đồ họa tức thì
            </span>
          </div>

          {/* Mini Performance Curve Graphic */}
          <div className="w-24 h-12 flex items-end">
            <svg viewBox="0 0 100 50" className="w-full h-full overflow-visible">
              <defs>
                <linearGradient id="perfGrad" x1="0" y1="0" x2="1" y2="0">
                  <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.4" />
                  <stop offset="100%" stopColor="#6366f1" stopOpacity="1" />
                </linearGradient>
              </defs>
              <path
                d="M 5,45 Q 35,42 60,20 T 95,8"
                fill="none"
                stroke="url(#perfGrad)"
                strokeWidth="4"
                strokeLinecap="round"
              />
              <circle cx="95" cy="8" r="4" fill="#6366f1" className="animate-ping opacity-75" />
              <circle cx="95" cy="8" r="3.5" fill="#6366f1" />
            </svg>
          </div>
        </div>
      </div>

      {/* ── GAUGE 3: NHIỆT ĐỘ & LUỒNG KHÍ (VinFast Range / Thermal Style) ── */}
      <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900/90 p-3.5 shadow-xs transition-colors">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <Wind className="h-3 w-3 text-emerald-500" />
            <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
              NHIỆT ĐỘ VẬN HÀNH ƯỚC TÍNH
            </span>
          </div>
          <span className="text-[10px] font-semibold text-slate-400 font-mono">
            ~{acousticDb} dB Êm ái
          </span>
        </div>

        <div className="mt-2.5 space-y-2">
          {/* CPU Bar */}
          <div>
            <div className="flex justify-between text-[11px] mb-1">
              <span className="font-semibold text-slate-600 dark:text-slate-300">CPU Socket</span>
              <span className="font-mono font-bold text-cyan-600 dark:text-cyan-400">{cpuTemp}°C (Mát mẻ)</span>
            </div>
            <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-cyan-500 to-emerald-400 transition-all duration-500"
                style={{ width: `${(cpuTemp / 100) * 100}%` }}
              />
            </div>
          </div>

          {/* GPU Bar */}
          <div>
            <div className="flex justify-between text-[11px] mb-1">
              <span className="font-semibold text-slate-600 dark:text-slate-300">Card Đồ Họa VGA</span>
              <span className="font-mono font-bold text-emerald-600 dark:text-emerald-400">{gpuTemp}°C (Tối ưu)</span>
            </div>
            <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-emerald-400 to-indigo-500 transition-all duration-500"
                style={{ width: `${(gpuTemp / 100) * 100}%` }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
