import { useState, useRef, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  SendHorizontal, Sparkles, Trash2, Copy, Check,
  Cpu, ShieldCheck, Laptop, Mic, MicOff,
  Volume2, VolumeX, Square, Pencil, Plus, MessageSquare,
  Image as ImageIcon, X, Headphones, Menu, Sun, Moon,
  Box, Store, Bot, ArrowUpRight
} from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { useChat } from '../context/ChatContext.jsx'
import { useTheme } from '../context/ThemeContext.jsx'
import { motion, AnimatePresence } from 'framer-motion'
import MarkdownMessage from '../components/ChatWidget/MarkdownMessage.jsx'
import aiBuildLogo from '../assets/images/ai_build_logo.jpg'
import {
  isSpeechRecognitionSupported,
  createSpeechRecognizer,
  speakVietnamese,
  stopSpeaking
} from '../utils/voiceAssistant.js'

const QUICK_PROMPTS = [
  {
    tag: 'Gaming • 20tr',
    label: 'Tư vấn PC Gaming 20 triệu',
    desc: 'Tối ưu FPS cho GTA V, Valorant, Cyberpunk 2077',
    icon: Cpu,
    accent: 'text-cyan-600 dark:text-cyan-400 bg-cyan-50 dark:bg-cyan-950/60 border-cyan-200/70 dark:border-cyan-800/60',
    query: 'Tư vấn cấu hình PC gaming khoảng 20 triệu chơi mượt GTA V, Valorant, Cyberpunk',
  },
  {
    tag: 'Đồ họa • 30tr',
    label: 'Cấu hình Đồ họa & Render 3D',
    desc: 'Cân bằng CPU/GPU cho Blender, Premiere tầm 30 triệu',
    icon: Sparkles,
    accent: 'text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/60 border-blue-200/70 dark:border-blue-800/60',
    query: 'Tư vấn cấu hình máy tính làm thiết kế đồ họa 3D, Premiere và Blender tầm 30 triệu',
  },
  {
    tag: 'Sinh viên IT',
    label: 'Laptop lập trình dưới 18 triệu',
    desc: 'Mỏng nhẹ, RAM 16GB chạy Docker & IDE mượt mà',
    icon: Laptop,
    accent: 'text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/60 border-indigo-200/70 dark:border-indigo-800/60',
    query: 'Gợi ý laptop phù hợp cho sinh viên Công nghệ thông tin tầm giá 15 - 18 triệu',
  },
  {
    tag: 'Hỗ trợ',
    label: 'Chính sách bảo hành & 1 đổi 1',
    desc: 'Quy định bảo hành linh kiện và hỗ trợ kỹ thuật AI BUILD',
    icon: ShieldCheck,
    accent: 'text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/60 border-emerald-200/70 dark:border-emerald-800/60',
    query: 'Chính sách bảo hành và điều kiện 1 đổi 1 tại AI BUILD như thế nào?',
  },
]

function AIBuildAvatar({ pulsing = false }) {
  return (
    <div
      className={`relative flex h-8 w-8 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 text-white shadow-sm shadow-cyan-500/25 ${
        pulsing ? 'animate-pulse' : ''
      }`}
    >
      <Bot className="h-4 w-4" />
      <span className="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full border-2 border-[#F8FAFC] dark:border-[#0B0F19] bg-emerald-400" />
    </div>
  )
}

export default function Chatbot() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const { resolvedTheme, setTheme } = useTheme()
  const navigate = useNavigate()

  const {
    messages,
    loading,
    sendMessage,
    stopGenerating,
    resetChat,
    editingQuestion,
    setEditingQuestion,
    activeSessionId,
    sessions,
    createNewSession,
    switchSession,
    removeSession,
  } = useChat()

  const [question, setQuestion] = useState('')
  const [selectedImage, setSelectedImage] = useState(null)
  const [copiedIndex, setCopiedIndex] = useState(null)
  const [sidebarOpen, setSidebarOpen] = useState(() =>
    typeof window !== 'undefined' ? window.innerWidth >= 1024 : true
  )

  // Voice Assistant states
  const [isListening, setIsListening] = useState(false)
  const [speakingIndex, setSpeakingIndex] = useState(null)

  const messagesEndRef = useRef(null)
  const textareaRef = useRef(null)
  const recognitionRef = useRef(null)
  const fileInputRef = useRef(null)

  const hasUserMessages = (messages || []).some(m => m.role === 'user')
  const displayName = user?.full_name || user?.name || user?.email?.split('@')[0] || 'bạn'

  const processImageFile = (file) => {
    if (!file || !file.type.startsWith('image/')) return
    const reader = new FileReader()
    reader.onload = (event) => {
      const img = new window.Image()
      img.onload = () => {
        const canvas = document.createElement('canvas')
        let width = img.width
        let height = img.height
        const maxDim = 1024
        if (width > maxDim || height > maxDim) {
          if (width > height) {
            height = Math.round((height * maxDim) / width)
            width = maxDim
          } else {
            width = Math.round((width * maxDim) / height)
            height = maxDim
          }
        }
        canvas.width = width
        canvas.height = height
        const ctx = canvas.getContext('2d')
        ctx.drawImage(img, 0, 0, width, height)
        const compressedB64 = canvas.toDataURL('image/jpeg', 0.82)
        setSelectedImage(compressedB64)
      }
      img.src = event.target.result
    }
    reader.readAsDataURL(file)
  }

  const handlePaste = (e) => {
    const items = e.clipboardData?.items
    if (!items) return
    for (const item of items) {
      if (item.type.indexOf('image') !== -1) {
        const file = item.getAsFile()
        if (file) processImageFile(file)
      }
    }
  }

  useEffect(() => {
    if (editingQuestion) {
      setQuestion(editingQuestion)
      setEditingQuestion(null)
      setTimeout(() => textareaRef.current?.focus(), 50)
    }
  }, [editingQuestion, setEditingQuestion])

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try { recognitionRef.current.stop() } catch {}
      }
      stopSpeaking()
    }
  }, [])

  // Auto-resize textarea
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 160)}px`
  }, [question])

  const toggleListening = () => {
    if (!isSpeechRecognitionSupported()) {
      addToast('Trình duyệt chưa hỗ trợ Voice. Bạn vui lòng dùng Google Chrome hoặc Microsoft Edge nhé!', 'warning')
      return
    }
    if (isListening) {
      if (recognitionRef.current) {
        try { recognitionRef.current.stop() } catch {}
      }
      setIsListening(false)
      return
    }
    try {
      const rec = createSpeechRecognizer({
        onStart: () => {
          setIsListening(true)
          addToast('Đang lắng nghe giọng nói tiếng Việt...', 'info')
        },
        onResult: (transcript) => setQuestion(transcript),
        onError: (err) => {
          setIsListening(false)
          if (err !== 'no-speech') {
            addToast('Không nhận diện được giọng nói hoặc chưa cấp quyền Micro', 'warning')
          }
        },
        onEnd: () => setIsListening(false),
      })
      if (rec) {
        recognitionRef.current = rec
        rec.start()
      }
    } catch (err) {
      console.warn('Speech recognition start error:', err)
      setIsListening(false)
    }
  }

  const handleToggleSpeak = (text, idx) => {
    if (speakingIndex === idx) {
      stopSpeaking()
      setSpeakingIndex(null)
      return
    }
    setSpeakingIndex(idx)
    const ok = speakVietnamese(text, {
      onEnd: () => setSpeakingIndex(null),
      onError: () => setSpeakingIndex(null),
    })
    if (!ok) setSpeakingIndex(null)
  }

  const handleSend = async (queryText) => {
    if (isListening && recognitionRef.current) {
      try { recognitionRef.current.stop() } catch {}
      setIsListening(false)
    }
    stopSpeaking()
    setSpeakingIndex(null)

    const textToSend = queryText || question
    if ((!textToSend.trim() && !selectedImage) || loading) return

    const imgToSend = selectedImage
    setQuestion('')
    setSelectedImage(null)
    sendMessage(textToSend.trim(), imgToSend)
  }

  const handleStop = () => {
    stopGenerating()
    if (editingQuestion) setQuestion(editingQuestion)
  }

  const handleCopy = (text, idx) => {
    navigator.clipboard.writeText(text)
    setCopiedIndex(idx)
    addToast('Đã sao chép câu trả lời vào clipboard', 'success')
    setTimeout(() => setCopiedIndex(null), 2000)
  }

  const handleClearHistory = () => {
    resetChat()
    addToast('Đã làm mới hội thoại', 'info')
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleHandoff = () => {
    const recentUserMsgs = (messages || [])
      .filter(m => m.role === 'user' && m.text)
      .slice(-2)
      .map(m => `- ${m.text}`)
      .join('\n')
    navigate('/support?type=tu-van', {
      state: { handoffContext: recentUserMsgs },
    })
  }

  const isDark = resolvedTheme === 'dark'

  return (
    <div className="flex h-screen w-screen overflow-hidden bg-[#F8FAFC] dark:bg-[#0B0F19] text-slate-900 dark:text-slate-100 select-none">
      {/* Mobile Backdrop */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-30 bg-slate-950/50 backdrop-blur-[2px] lg:hidden"
          />
        )}
      </AnimatePresence>

      {/* =================================================================== */}
      {/* LEFT SIDEBAR — AI BUILD BRAND IDENTITY                              */}
      {/* =================================================================== */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 flex flex-col bg-white dark:bg-[#0F1624] border-r border-slate-200/80 dark:border-slate-800/80 transition-all duration-300 ease-out overflow-hidden shrink-0 ${
          sidebarOpen ? 'w-[276px] translate-x-0' : 'w-0 -translate-x-full lg:translate-x-0 lg:border-r-0'
        }`}
      >
        <div className="flex flex-col h-full w-[276px] p-3.5">
          {/* Brand Header inside Sidebar */}
          <div className="flex items-center justify-between px-1 mb-4">
            <Link to="/" className="flex items-center gap-2.5 group">
              <img
                src={aiBuildLogo}
                alt="AI BUILD"
                className="h-8 w-8 rounded-lg object-cover ring-1 ring-slate-200 dark:ring-slate-700"
              />
              <div className="leading-tight">
                <div className="text-sm font-black tracking-tight text-slate-900 dark:text-white group-hover:text-cyan-600 dark:group-hover:text-cyan-400 transition-colors">
                  AI BUILD
                </div>
                <div className="text-[10px] font-semibold uppercase tracking-wider text-cyan-600 dark:text-cyan-400">
                  PC Advisor
                </div>
              </div>
            </Link>
            <button
              onClick={() => setSidebarOpen(false)}
              className="flex h-8 w-8 items-center justify-center rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400 transition-colors cursor-pointer"
              title="Thu gọn thanh bên"
            >
              <Menu className="h-4 w-4" />
            </button>
          </div>

          {/* Primary New Chat CTA (AI BUILD Cyan-Blue Gradient) */}
          <button
            onClick={() => {
              createNewSession()
              addToast('Đã bắt đầu cuộc trò chuyện mới', 'info')
              if (window.innerWidth < 1024) setSidebarOpen(false)
            }}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 text-white text-sm font-semibold shadow-sm shadow-cyan-500/20 transition-all cursor-pointer mb-5"
          >
            <Plus className="h-4 w-4" />
            <span>Tư vấn cấu hình mới</span>
          </button>

          {/* Recent Sessions */}
          <div className="flex-1 overflow-y-auto space-y-1 pr-0.5">
            <div className="px-2.5 pb-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-400 dark:text-slate-500">
              Lịch sử tư vấn
            </div>
            {sessions.length === 0 ? (
              <p className="px-2.5 py-2 text-xs text-slate-400 dark:text-slate-500">
                Chưa có phiên tư vấn nào được lưu.
              </p>
            ) : (
              sessions.map((s) => {
                const isActive = s.id === activeSessionId
                return (
                  <div
                    key={s.id}
                    onClick={() => {
                      switchSession(s.id)
                      if (window.innerWidth < 1024) setSidebarOpen(false)
                    }}
                    className={`group flex items-center justify-between gap-2 px-3 py-2 rounded-xl cursor-pointer transition-all ${
                      isActive
                        ? 'bg-cyan-50 dark:bg-cyan-950/50 text-cyan-800 dark:text-cyan-200 border border-cyan-200/80 dark:border-cyan-800/60 font-semibold'
                        : 'text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800/70 border border-transparent'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <MessageSquare className={`h-3.5 w-3.5 shrink-0 ${isActive ? 'text-cyan-600 dark:text-cyan-400' : 'opacity-60'}`} />
                      <span className="text-[13px] truncate">
                        {s.title || 'Tư vấn phần cứng PC'}
                      </span>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        removeSession(s.id)
                      }}
                      className="opacity-0 group-hover:opacity-100 p-1 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/50 text-slate-400 hover:text-rose-500 transition-all shrink-0 cursor-pointer"
                      title="Xóa phiên này"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                )
              })
            )}
          </div>

          {/* Bottom Clean Navigation Links (No Admin RAG/Observatory clutter) */}
          <div className="pt-3 mt-2 border-t border-slate-200/80 dark:border-slate-800 space-y-1">
            <Link
              to="/builder"
              className="flex items-center justify-between px-3 py-2 rounded-xl text-[13px] font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/70 transition-colors group"
            >
              <span className="flex items-center gap-2.5">
                <Box className="h-4 w-4 text-cyan-600 dark:text-cyan-400" />
                <span>Phòng lắp ráp PC 3D</span>
              </span>
              <ArrowUpRight className="h-3.5 w-3.5 opacity-40 group-hover:opacity-100 transition-opacity" />
            </Link>

            <button
              onClick={handleHandoff}
              className="w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-[13px] font-medium text-slate-700 dark:text-slate-200 hover:bg-slate-100 dark:hover:bg-slate-800/70 transition-colors cursor-pointer text-left"
            >
              <Headphones className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
              <span>Gặp nhân viên CSKH</span>
            </button>

            <Link
              to="/"
              className="flex items-center gap-2.5 px-3 py-2 rounded-xl text-[13px] font-medium text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/70 hover:text-slate-900 dark:hover:text-white transition-colors"
            >
              <Store className="h-4 w-4" />
              <span>Quay lại cửa hàng</span>
            </Link>
          </div>
        </div>
      </aside>

      {/* =================================================================== */}
      {/* MAIN AI BUILD CHAT WORKSPACE                                        */}
      {/* =================================================================== */}
      <div className="flex-1 flex flex-col min-w-0 h-full relative">
        {/* Top Minimal Workspace Bar */}
        <header className="flex items-center justify-between px-4 sm:px-6 h-14 border-b border-slate-200/70 dark:border-slate-800/70 bg-white/80 dark:bg-[#0B0F19]/85 backdrop-blur-md shrink-0">
          <div className="flex items-center gap-2.5">
            {!sidebarOpen && (
              <button
                onClick={() => setSidebarOpen(true)}
                className="flex h-9 w-9 items-center justify-center rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 transition-colors cursor-pointer"
                title="Mở thanh lịch sử"
              >
                <Menu className="h-5 w-5" />
              </button>
            )}
            <div className="flex items-center gap-2">
              {!sidebarOpen && (
                <img
                  src={aiBuildLogo}
                  alt="AI BUILD"
                  className="h-7 w-7 rounded-lg object-cover ring-1 ring-slate-200 dark:ring-slate-700"
                />
              )}
              <span className="text-base font-bold tracking-tight text-slate-900 dark:text-white">
                Trợ lý AI BUILD
              </span>
              <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-cyan-50 dark:bg-cyan-950/60 text-cyan-700 dark:text-cyan-300 border border-cyan-200/70 dark:border-cyan-800/60">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                Tư vấn PC &amp; Linh kiện
              </span>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              onClick={() => setTheme(isDark ? 'light' : 'dark')}
              className="flex h-9 w-9 items-center justify-center rounded-xl hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 transition-colors cursor-pointer"
              title={isDark ? 'Chuyển sang giao diện Sáng' : 'Chuyển sang giao diện Tối'}
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            {hasUserMessages && (
              <button
                onClick={handleClearHistory}
                className="flex h-9 w-9 items-center justify-center rounded-xl hover:bg-rose-50 dark:hover:bg-rose-950/40 text-slate-500 dark:text-slate-400 hover:text-rose-500 transition-colors cursor-pointer"
                title="Làm mới hội thoại hiện tại"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            )}

            <Link
              to="/builder"
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-100 dark:bg-slate-800 hover:bg-cyan-50 dark:hover:bg-cyan-950/50 text-slate-700 dark:text-slate-200 hover:text-cyan-700 dark:hover:text-cyan-300 border border-slate-200/80 dark:border-slate-700 transition-colors ml-1"
            >
              <Box className="h-3.5 w-3.5 text-cyan-600 dark:text-cyan-400" />
              <span>PC 3D</span>
            </Link>

            {user ? (
              <Link
                to="/profile"
                className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-blue-600 text-white text-xs font-bold shadow-xs ml-1"
                title={user.full_name || user.email}
              >
                {(user.full_name || user.email || 'U').charAt(0).toUpperCase()}
              </Link>
            ) : (
              <Link
                to="/login"
                className="px-3.5 py-1.5 rounded-xl text-xs font-semibold bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 text-white transition-all ml-1"
              >
                Đăng nhập
              </Link>
            )}
          </div>
        </header>

        {/* ================================================================= */}
        {/* SCROLLABLE MESSAGES / WELCOME AREA                                */}
        {/* ================================================================= */}
        <div className="flex-1 overflow-y-auto px-4 sm:px-6 select-text">
          <div className="max-w-[840px] mx-auto w-full pb-8 pt-4">
            {!hasUserMessages ? (
              /* AI BUILD SIGNATURE WELCOME SCREEN */
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4 }}
                className="pt-6 sm:pt-12 pb-6 flex flex-col"
              >
                <div className="mb-8">
                  <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-50 dark:bg-cyan-950/50 border border-cyan-200/80 dark:border-cyan-800/60 text-cyan-700 dark:text-cyan-300 text-xs font-semibold mb-4">
                    <Cpu className="h-3.5 w-3.5" />
                    <span>AI BUILD • Trợ lý dựng PC &amp; kiểm tra tương thích</span>
                  </div>
                  <h1 className="text-3xl sm:text-[42px] font-black leading-tight tracking-tight text-slate-900 dark:text-white">
                    Xin chào,{' '}
                    <span className="bg-gradient-to-r from-cyan-500 to-blue-600 bg-clip-text text-transparent">
                      {displayName}
                    </span>
                  </h1>
                  <p className="text-base sm:text-lg text-slate-500 dark:text-slate-400 mt-2 max-w-2xl">
                    Hãy mô tả nhu cầu chơi game, làm việc, mức ngân sách hoặc gửi ảnh màn hình lỗi — AI BUILD sẽ gợi ý cấu hình chuẩn kho thật cho bạn.
                  </p>
                </div>

                {/* 4 Tech Hardware Suggestion Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                  {QUICK_PROMPTS.map((prompt, idx) => {
                    const PromptIcon = prompt.icon
                    return (
                      <button
                        key={idx}
                        onClick={() => handleSend(prompt.query)}
                        disabled={loading}
                        className="group flex items-start gap-3.5 text-left p-4 rounded-2xl bg-white dark:bg-[#111827] border border-slate-200/90 dark:border-slate-800 hover:border-cyan-400/80 dark:hover:border-cyan-500/60 hover:shadow-md hover:shadow-cyan-500/5 transition-all duration-200 cursor-pointer disabled:opacity-50"
                      >
                        <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border ${prompt.accent} transition-transform group-hover:scale-105`}>
                          <PromptIcon className="h-5 w-5" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-[11px] font-bold uppercase tracking-wider text-cyan-600 dark:text-cyan-400">
                              {prompt.tag}
                            </span>
                            <ArrowUpRight className="h-3.5 w-3.5 text-slate-300 dark:text-slate-600 group-hover:text-cyan-500 transition-colors" />
                          </div>
                          <p className="text-sm font-bold text-slate-900 dark:text-white mt-0.5 leading-snug">
                            {prompt.label}
                          </p>
                          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 leading-relaxed">
                            {prompt.desc}
                          </p>
                        </div>
                      </button>
                    )
                  })}
                </div>
              </motion.div>
            ) : (
              /* ACTIVE CONVERSATION THREAD */
              <div className="space-y-6 pt-2">
                {messages.map((msg, index) => {
                  const isUser = msg.role === 'user'
                  if (!isUser && index === 0 && messages.length > 1 && msg.id === 'welcome') {
                    return null
                  }
                  // Ẩn tin nhắn bot rỗng tạm thời khi đang hiển thị chỉ báo "Đang tạo câu trả lời..." để không bị lặp 2 avatar
                  if (!isUser && !msg.text && loading && index === messages.length - 1) {
                    return null
                  }
                  return (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.22 }}
                      className={isUser ? 'flex justify-end' : 'flex items-start gap-3.5'}
                    >
                      {isUser ? (
                        <div className="group/user max-w-[82%] sm:max-w-[74%] flex flex-col items-end gap-2">
                          {msg.image && (
                            <div className="max-w-[260px] overflow-hidden rounded-2xl border border-slate-200 dark:border-slate-700 shadow-xs">
                              <img
                                src={msg.image}
                                alt="Linh kiện / BSOD"
                                className="h-auto w-full object-cover max-h-[220px]"
                              />
                            </div>
                          )}
                          <div className="flex items-start gap-2">
                            <button
                              onClick={() => {
                                setQuestion(msg.text)
                                textareaRef.current?.focus()
                              }}
                              className="opacity-0 group-hover/user:opacity-100 mt-2.5 p-1.5 rounded-lg hover:bg-slate-200/70 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400 transition-all cursor-pointer"
                              title="Chỉnh sửa câu hỏi"
                            >
                              <Pencil className="h-3.5 w-3.5" />
                            </button>
                            <div className="rounded-2xl rounded-tr-sm bg-gradient-to-br from-cyan-600 to-blue-600 text-white px-4 py-3 text-[14.5px] leading-relaxed shadow-xs whitespace-pre-line">
                              {msg.text}
                            </div>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div className="mt-0.5">
                            <AIBuildAvatar />
                          </div>
                          <div className="flex-1 min-w-0">
                            <div
                              className={`text-[14.5px] leading-[1.7] ${
                                msg.isError
                                  ? 'rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/70 px-4 py-3 text-rose-700 dark:text-rose-200'
                                  : 'text-slate-800 dark:text-slate-100'
                              }`}
                            >
                              <MarkdownMessage content={msg.text} isBot={true} />
                            </div>

                            {msg.text && (
                              <div className="flex items-center gap-1 mt-2">
                                <button
                                  onClick={() => handleToggleSpeak(msg.text, index)}
                                  className={`p-1.5 rounded-lg transition-colors cursor-pointer ${
                                    speakingIndex === index
                                      ? 'bg-cyan-100 dark:bg-cyan-950 text-cyan-700 dark:text-cyan-300'
                                      : 'hover:bg-slate-200/70 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400'
                                  }`}
                                  title={speakingIndex === index ? 'Dừng phát âm thanh' : 'Nghe giọng đọc AI'}
                                >
                                  {speakingIndex === index ? (
                                    <VolumeX className="h-3.5 w-3.5" />
                                  ) : (
                                    <Volume2 className="h-3.5 w-3.5" />
                                  )}
                                </button>
                                <button
                                  onClick={() => handleCopy(msg.text, index)}
                                  className="p-1.5 rounded-lg hover:bg-slate-200/70 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400 transition-colors cursor-pointer"
                                  title="Sao chép nội dung"
                                >
                                  {copiedIndex === index ? (
                                    <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                                  ) : (
                                    <Copy className="h-3.5 w-3.5" />
                                  )}
                                </button>
                              </div>
                            )}
                          </div>
                        </>
                      )}
                    </motion.div>
                  )
                })}

                {/* Friendly AI BUILD Thinking Indicator */}
                {loading && !(messages.length > 0 && messages[messages.length - 1]?.role === 'bot' && messages[messages.length - 1]?.text) && (
                  <motion.div
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="flex items-start gap-3.5 pt-1"
                  >
                    <AIBuildAvatar pulsing />
                    <div className="flex flex-col gap-2 pt-1 flex-1 max-w-md">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold text-cyan-700 dark:text-cyan-400">
                          Đang tạo câu trả lời...
                        </span>
                        <span className="inline-flex gap-1">
                          <span className="h-1.5 w-1.5 rounded-full bg-cyan-500 animate-bounce" style={{ animationDelay: '0ms' }} />
                          <span className="h-1.5 w-1.5 rounded-full bg-cyan-500 animate-bounce" style={{ animationDelay: '150ms' }} />
                          <span className="h-1.5 w-1.5 rounded-full bg-cyan-500 animate-bounce" style={{ animationDelay: '300ms' }} />
                        </span>
                      </div>
                      <div className="h-2 w-full rounded-full bg-gradient-to-r from-cyan-500/20 via-blue-500/25 to-transparent animate-pulse" />
                      <div className="h-2 w-2/3 rounded-full bg-gradient-to-r from-cyan-500/15 via-blue-500/20 to-transparent animate-pulse" />
                    </div>
                  </motion.div>
                )}

                <div ref={messagesEndRef} />
              </div>
            )}
          </div>
        </div>

        {/* ================================================================= */}
        {/* BOTTOM INPUT DOCK — AI BUILD TECH WORKSPACE STYLE                 */}
        {/* ================================================================= */}
        <div className="shrink-0 px-4 sm:px-6 pb-4 pt-2 bg-gradient-to-t from-[#F8FAFC] via-[#F8FAFC] to-transparent dark:from-[#0B0F19] dark:via-[#0B0F19] dark:to-transparent">
          <div className="max-w-[840px] mx-auto w-full">
            {isListening && (
              <div className="flex items-center gap-2 mb-2 px-3.5 py-1.5 rounded-full bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-900 text-rose-600 dark:text-rose-400 text-xs w-fit mx-auto animate-pulse">
                <span className="h-2 w-2 rounded-full bg-rose-500" />
                <span className="font-medium">Đang lắng nghe giọng nói tiếng Việt...</span>
              </div>
            )}

            <form
              onSubmit={(e) => {
                e.preventDefault()
                handleSend()
              }}
              className="rounded-2xl bg-white dark:bg-[#111827] border border-slate-200 dark:border-slate-800 focus-within:border-cyan-500/70 dark:focus-within:border-cyan-500/70 focus-within:ring-2 focus-within:ring-cyan-500/15 transition-all px-3.5 pt-3 pb-2.5 shadow-sm"
            >
              {selectedImage && (
                <div className="relative mb-2.5 inline-flex items-center gap-2.5 p-1.5 pr-3 rounded-xl bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700">
                  <img
                    src={selectedImage}
                    alt="Preview"
                    className="h-11 w-11 object-cover rounded-lg"
                  />
                  <span className="text-xs font-medium text-slate-700 dark:text-slate-200 truncate max-w-[200px]">
                    Ảnh linh kiện / BSOD đính kèm
                  </span>
                  <button
                    type="button"
                    onClick={() => setSelectedImage(null)}
                    className="p-1 rounded-lg hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-400 hover:text-rose-500 cursor-pointer"
                    title="Xóa ảnh"
                  >
                    <X className="h-3.5 w-3.5" />
                  </button>
                </div>
              )}

              <input
                type="file"
                ref={fileInputRef}
                accept="image/*"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0]
                  if (file) processImageFile(file)
                  e.target.value = ''
                }}
              />

              <textarea
                ref={textareaRef}
                rows={1}
                value={question}
                onPaste={handlePaste}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder={
                  isListening
                    ? 'Đang thu âm giọng nói...'
                    : 'Nhập nhu cầu build PC, hỏi linh kiện hoặc gửi ảnh lỗi màn hình xanh...'
                }
                className="w-full bg-transparent border-0 outline-none focus:ring-0 resize-none text-[14.5px] text-slate-900 dark:text-slate-100 placeholder-slate-400 dark:placeholder-slate-500 px-1 py-0.5 max-h-40 leading-relaxed"
              />

              <div className="flex items-center justify-between mt-2 pt-1.5 border-t border-slate-100 dark:border-slate-800/80">
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className={`flex h-8 px-2.5 items-center gap-1.5 rounded-lg text-xs font-medium transition-colors cursor-pointer ${
                      selectedImage
                        ? 'bg-cyan-50 dark:bg-cyan-950/60 text-cyan-700 dark:text-cyan-300'
                        : 'hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400'
                    }`}
                    title="Tải ảnh linh kiện hoặc màn hình lỗi BSOD (hỗ trợ Ctrl+V)"
                  >
                    <ImageIcon className="h-4 w-4" />
                    <span className="hidden sm:inline">Gửi ảnh / BSOD</span>
                  </button>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={toggleListening}
                    className={`flex h-8 w-8 items-center justify-center rounded-lg transition-all cursor-pointer ${
                      isListening
                        ? 'bg-rose-500 text-white animate-pulse'
                        : 'hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 dark:text-slate-400'
                    }`}
                    title={isListening ? 'Dừng ghi âm' : 'Nói câu hỏi bằng giọng nói'}
                  >
                    {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                  </button>

                  {loading ? (
                    <button
                      type="button"
                      onClick={handleStop}
                      className="flex h-8 px-3 items-center gap-1.5 justify-center rounded-lg bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold transition-colors cursor-pointer"
                      title="Dừng phản hồi"
                    >
                      <Square className="h-3 w-3 fill-current" />
                      <span>Dừng</span>
                    </button>
                  ) : (
                    <button
                      type="submit"
                      disabled={!question.trim() && !selectedImage}
                      className="flex h-8 px-3.5 items-center gap-1.5 justify-center rounded-lg bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-600 hover:to-blue-700 text-white text-xs font-semibold shadow-xs disabled:opacity-35 disabled:cursor-not-allowed transition-all cursor-pointer"
                      title="Gửi câu hỏi (Enter)"
                    >
                      <span>Gửi</span>
                      <SendHorizontal className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            </form>

            <p className="text-center text-[11px] text-slate-400 dark:text-slate-500 mt-2">
              AI BUILD hỗ trợ tra cứu giá bán, tồn kho và độ tương thích linh kiện theo thời gian thực.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
