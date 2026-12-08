import React from 'react'
import { AdminLayout } from './Dashboard.jsx'
import { ExternalLink, RefreshCw, Cpu, Database, Network, ChevronRight } from 'lucide-react'

export default function AIObservatory() {
  const observatoryUrl = import.meta.env.VITE_AI_OBSERVATORY_URL || (import.meta.env.PROD ? '/observatory' : 'http://localhost:8000/observatory')

  const handleRefresh = () => {
    const iframe = document.getElementById('observatory-iframe')
    if (iframe) {
      iframe.src = iframe.src
    }
  }

  const handleOpenNewTab = () => {
    window.open(observatoryUrl, '_blank')
  }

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
              Theo dõi trực quan đồ thị LangGraph StateGraph, các vòng lặp phản biện 4 Agent và chốt chặn tri thức phần cứng Neo4j
            </p>
          </div>
        </div>

        {/* Top Controls Toolbar */}
        <div className="rounded-2xl p-4 flex flex-wrap items-center justify-between gap-4 bg-white dark:bg-[#0f1626] border border-slate-200 dark:border-slate-800 shadow-sm">
          <div className="flex items-center gap-6 flex-wrap text-sm">
            <div className="flex items-center gap-2">
              <Cpu className="h-4 w-4 text-indigo-600 dark:text-cyan-400" />
              <span className="text-slate-500 dark:text-slate-400">Mô hình AI:</span>
              <span className="font-semibold text-slate-900 dark:text-white">Groq LPU (gpt-oss-120b) / Gemini 3.1</span>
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
              title="Tải lại bảng giám sát"
            >
              <RefreshCw className="h-4 w-4" />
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
