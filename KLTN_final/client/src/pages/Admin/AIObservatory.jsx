import React, { useEffect, useState, useCallback } from 'react'
import { AdminLayout } from './Dashboard.jsx'
import { ExternalLink, RefreshCw, Cpu, Database, Network, ChevronRight, Gauge, Zap, Clock, Layers } from 'lucide-react'
import api from '../../services/api.js'

export default function AIObservatory() {
  const baseObservatoryUrl = import.meta.env.VITE_AI_OBSERVATORY_URL || (import.meta.env.PROD ? '/observatory' : 'http://localhost:8000/observatory')
  const adminToken = typeof window !== 'undefined' ? (localStorage.getItem('token') || '') : ''
  const observatoryUrl = adminToken
    ? `${baseObservatoryUrl}${baseObservatoryUrl.includes('?') ? '&' : '?'}token=${encodeURIComponent(adminToken)}`
    : baseObservatoryUrl
  const [telemetry, setTelemetry] = useState(null)
  const [loadingTel, setLoadingTel] = useState(true)

  const fetchTelemetry = useCallback(async () => {
    setLoadingTel(true)
    try {
      const { data } = await api.get('/admin/ai-telemetry')
      setTelemetry(data)
    } catch {
      setTelemetry(null)
    } finally {
      setLoadingTel(false)
    }
  }, [])

  useEffect(() => {
    fetchTelemetry()
    const timer = setInterval(fetchTelemetry, 15000)
    return () => clearInterval(timer)
  }, [fetchTelemetry])

  const handleRefresh = () => {
    fetchTelemetry()
    const iframe = document.getElementById('observatory-iframe')
    if (iframe) {
      iframe.src = iframe.src
    }
  }

  const handleOpenNewTab = () => {
    window.open(observatoryUrl, '_blank')
  }

  const latest = telemetry?.latest || null
  const recentCalls = telemetry?.recentCalls || []
  const activeModels = telemetry?.activeModels || []

  return (
    <AdminLayout>
      <div className="space-y-6">
        {/* Page Header */}
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <div>
            <nav className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400 mb-1.5">
              <span>Admin</span>
              <ChevronRight className="h-3 w-3" />
              <span className="text-indigo-600 dark:text-cyan-400 font-semibold">AI Observatory</span>
            </nav>
            <h1 className="text-2xl font-black text-slate-900 dark:text-white">
              Bảng Giám Sát Phản Biện Đa Đại Lý (Multi-Agent Observatory)
            </h1>
            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
              Theo dõi trực quan đồ thị LangGraph StateGraph, thông số Inference Telemetry thật từ Groq LPU và tri thức phần cứng Neo4j
            </p>
          </div>
        </div>

        {/* Top Controls Toolbar */}
        <div className="rounded-2xl p-4 flex flex-wrap items-center justify-between gap-4 bg-white dark:bg-[#0f1626] border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="flex items-center gap-6 flex-wrap text-sm">
            <div className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-indigo-600 dark:text-cyan-400" />
              <span className="text-slate-500 dark:text-slate-400">Mô hình AI:</span>
              <span className="font-semibold text-slate-900 dark:text-white">Groq LPU (gpt-oss-120b / 20b)</span>
            </div>
            <div className="flex items-center gap-2">
              <Database className="h-4 w-4 text-emerald-500" />
              <span className="text-slate-500 dark:text-slate-400">Cơ sở dữ liệu:</span>
              <span className="font-semibold text-emerald-600 dark:text-emerald-400">Neo4j Ground Truth (Active)</span>
            </div>
            <div className="flex items-center gap-2">
              <Network className="h-4 w-4 text-violet-500" />
              <span className="text-slate-500 dark:text-slate-400">Kiến trúc:</span>
              <span className="font-semibold text-violet-600 dark:text-violet-400">LangGraph StateGraph v2.0</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleRefresh}
              className="btn btn-outline py-2 px-3 text-sm flex items-center gap-1.5"
              title="Tải lại bảng giám sát & chỉ số telemetry"
            >
              <RefreshCw className={`h-4 w-4 ${loadingTel ? 'animate-spin' : ''}`} />
              <span>Làm mới</span>
            </button>
            <button
              onClick={handleOpenNewTab}
              className="btn btn-primary py-2 px-4 text-sm flex items-center gap-1.5 shadow-sm"
            >
              <ExternalLink className="h-4 w-4" />
              <span>Mở cửa sổ riêng (Toàn màn hình)</span>
            </button>
          </div>
        </div>

        {/* Real-Time Groq LPU Inference Telemetry Panel */}
        <div className="rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-950 text-slate-100 p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2">
              <Gauge className="h-4 w-4 text-cyan-400" />
              <h2 className="text-sm font-extrabold uppercase tracking-wider text-cyan-300">
                LLM Inference Telemetry (Số liệu thực từ Groq LPU API)
              </h2>
            </div>
            <span className="text-xs font-mono text-slate-400">
              Tổng lượt suy luận ghi nhận: <b className="text-emerald-400">{telemetry?.totalCalls ?? 0}</b>
            </span>
          </div>

          {/* Model & Sampler Metadata */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs font-mono">
            {activeModels.map((m, idx) => (
              <div key={idx} className="rounded-xl bg-slate-900/90 border border-slate-800 p-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="text-[11px] text-slate-400">{m.role}</div>
                  <div className="text-sm font-bold text-white">{m.model}</div>
                </div>
                <div className="flex flex-wrap gap-2 text-[11px]">
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-cyan-300">ctx={Number(m.contextLength || 131072).toLocaleString()}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-amber-300">temp={m.temperature}</span>
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-violet-300">reasoning={m.reasoningEffort}</span>
                </div>
              </div>
            ))}
          </div>

          {/* 4 Live Throughput & Timing KPI Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 font-mono">
            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3.5">
              <div className="flex items-center gap-1.5 text-[11px] text-slate-400 mb-1">
                <Zap className="h-3.5 w-3.5 text-emerald-400" /> Generation Speed
              </div>
              <div className="text-xl font-black text-emerald-400">
                {telemetry?.avgEvalTokensPerSec ? `${telemetry.avgEvalTokensPerSec} tok/s` : '—'}
              </div>
              <div className="text-[11px] text-slate-500 mt-0.5">
                eval time TB: {telemetry?.avgEvalMs ? `${telemetry.avgEvalMs} ms` : 'chưa có lượt gọi'}
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3.5">
              <div className="flex items-center gap-1.5 text-[11px] text-slate-400 mb-1">
                <Clock className="h-3.5 w-3.5 text-cyan-400" /> Prompt Eval Time
              </div>
              <div className="text-xl font-black text-cyan-400">
                {telemetry?.avgPromptEvalMs ? `${telemetry.avgPromptEvalMs} ms` : '—'}
              </div>
              <div className="text-[11px] text-slate-500 mt-0.5">
                {telemetry?.avgPromptTokensPerSec ? `${telemetry.avgPromptTokensPerSec} tok/s` : 'chờ lượt chat mới'}
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3.5">
              <div className="flex items-center gap-1.5 text-[11px] text-slate-400 mb-1">
                <Layers className="h-3.5 w-3.5 text-amber-400" /> Tokens TB / Lượt
              </div>
              <div className="text-xl font-black text-amber-300">
                {telemetry?.totalCalls ? `${telemetry.avgPromptTokens} → ${telemetry.avgCompletionTokens}` : '—'}
              </div>
              <div className="text-[11px] text-slate-500 mt-0.5">
                prompt_tokens → completion_tokens
              </div>
            </div>

            <div className="rounded-xl bg-slate-900/80 border border-slate-800 p-3.5">
              <div className="flex items-center gap-1.5 text-[11px] text-slate-400 mb-1">
                <Cpu className="h-3.5 w-3.5 text-violet-400" /> Total Inference Time
              </div>
              <div className="text-xl font-black text-violet-300">
                {telemetry?.avgTotalMs ? `${telemetry.avgTotalMs} ms` : '—'}
              </div>
              <div className="text-[11px] text-slate-500 mt-0.5">
                {latest ? `Gần nhất: ${latest.totalMs} ms (${latest.totalTokens} tok)` : 'Gửi 1 câu chat để ghi nhận'}
              </div>
            </div>
          </div>

          {/* Recent Inference Timing Log Table */}
          {recentCalls.length > 0 && (
            <div className="overflow-x-auto rounded-xl border border-slate-800 bg-slate-900/60">
              <table className="w-full text-left text-xs font-mono">
                <thead className="bg-slate-900 text-slate-400 border-b border-slate-800">
                  <tr>
                    <th className="py-2 px-3">Thời gian</th>
                    <th className="py-2 px-3">Giai đoạn</th>
                    <th className="py-2 px-3">Model</th>
                    <th className="py-2 px-3 text-right">Prompt (tok / ms)</th>
                    <th className="py-2 px-3 text-right">Eval (tok / ms / tok/s)</th>
                    <th className="py-2 px-3 text-right">Total</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/80 text-slate-200">
                  {recentCalls.slice(0, 8).map((c, i) => (
                    <tr key={i} className="hover:bg-slate-800/40">
                      <td className="py-2 px-3 text-slate-400">{c.timestamp}</td>
                      <td className="py-2 px-3 text-cyan-300">{c.stage}</td>
                      <td className="py-2 px-3">{c.model}</td>
                      <td className="py-2 px-3 text-right">{c.promptTokens} / {c.promptEvalMs}ms</td>
                      <td className="py-2 px-3 text-right text-emerald-400 font-bold">
                        {c.completionTokens} / {c.evalMs}ms ({c.evalTokensPerSec} tok/s)
                      </td>
                      <td className="py-2 px-3 text-right text-violet-300">{c.totalMs}ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Embedded Observatory Iframe */}
        <div className="rounded-2xl overflow-hidden border border-slate-200 dark:border-slate-800 bg-white dark:bg-[#0f1626] shadow-sm" style={{ height: '820px' }}>
          <iframe
            id="observatory-iframe"
            src={observatoryUrl}
            title="Multi-Agent Observatory Dashboard"
            className="w-full h-full border-0"
            allow="clipboard-write"
          />
        </div>
      </div>
    </AdminLayout>
  )
}
