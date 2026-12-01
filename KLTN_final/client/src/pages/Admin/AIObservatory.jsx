import React from 'react'
import AdminLayout from '../../components/AdminLayout/AdminLayout.jsx'
import { ExternalLink, RefreshCw, Cpu, Database, Network } from 'lucide-react'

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
    <AdminLayout 
      title="Bảng Giám Sát Phản Biện Đa Đại Lý (Multi-Agent Observatory)"
      subtitle="Theo dõi trực quan đồ thị LangGraph StateGraph, các vòng lặp phản biện và chốt chặn tri thức phần cứng Neo4j"
    >
      {/* Top Controls Toolbar */}
      <div className="card p-4 flex flex-wrap items-center justify-between gap-4 bg-surface-50 border border-surface-200">
        <div className="flex items-center gap-6 flex-wrap text-sm">
          <div className="flex items-center gap-2">
            <Cpu className="h-4 w-4 text-brand" />
            <span className="text-ink-muted">Mô hình AI:</span>
            <span className="font-semibold text-ink">Groq LPU (Qwen 2.5 32B) / Gemini 3.1</span>
          </div>
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-accent-green" />
            <span className="text-ink-muted">Cơ sở dữ liệu:</span>
            <span className="font-semibold text-accent-green">Neo4j Ground Truth (Active)</span>
          </div>
          <div className="flex items-center gap-2">
            <Network className="h-4 w-4 text-accent-purple" />
            <span className="text-ink-muted">Kiến trúc:</span>
            <span className="font-semibold text-accent-purple">LangGraph StateGraph v2.0</span>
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

      {/* Guide Note Box for Thesis Presentation */}
      <div className="bg-brand-50 border border-brand-200 rounded-xl p-4 text-xs text-brand-dark space-y-1">
        <p className="font-bold flex items-center gap-1.5">
          <span>💡 Gợi ý trình chiếu cho Giảng viên hướng dẫn (GVHD):</span>
        </p>
        <p>
          1. Trang này cung cấp <strong>Live Playground</strong> để GVHD tự nhập bất kỳ yêu cầu cấu hình nào và bấm nút <em>"Chạy Phân Tích & Phản Biện"</em>.
        </p>
        <p>
          2. GVHD sẽ nhìn thấy rõ ràng: <strong>Proposer A</strong> đề xuất tối đa hiệu năng, <strong>Proposer B</strong> đề xuất tiết kiệm ngân sách, <strong>Critic</strong> phát hiện lỗi kỹ thuật (🔴 CRITICAL: VRM Throttling, Nguồn thiếu tải), và <strong>Refiner</strong> tự động kích hoạt hoán đổi linh kiện khắc phục lỗi từ CSDL Neo4j!
        </p>
      </div>

      {/* Embedded Observatory Iframe */}
      <div className="card overflow-hidden border border-surface-200 shadow-sm" style={{ height: '820px' }}>
        <iframe
          id="observatory-iframe"
          src={observatoryUrl}
          title="Multi-Agent Observatory Dashboard"
          className="w-full h-full border-0"
          allow="clipboard-write"
        />
      </div>
    </AdminLayout>
  )
}
