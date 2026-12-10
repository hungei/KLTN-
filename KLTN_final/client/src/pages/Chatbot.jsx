import { useState, useRef, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { trainChatbot } from '../services/chatbot.service.js'
import {
  SendHorizontal, Sparkles, User, Trash2, Copy, Check,
  Cpu, ShieldCheck, Laptop, Database, Mic, MicOff,
  Volume2, VolumeX, Square, Pencil, Plus, MessageSquare,
  Image as ImageIcon, X, Headphones, Menu, Sun, Moon,
  Box, Store, Activity
} from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { useChat } from '../context/ChatContext.jsx'
import { useTheme } from '../context/ThemeContext.jsx'
import { motion, AnimatePresence } from 'framer-motion'
import MarkdownMessage from '../components/ChatWidget/MarkdownMessage.jsx'
import {
  isSpeechRecognitionSupported,
  createSpeechRecognizer,
  speakVietnamese,
  stopSpeaking
} from '../utils/voiceAssistant.js'

const QUICK_PROMPTS = [
  {
    label: 'Tư vấn PC Gaming 20 triệu',
    desc: 'Tối ưu FPS cho GTA V, Valorant, Cyberpunk 2077',
    icon: Cpu,
    query: 'Tư vấn cấu hình PC gaming khoảng 20 triệu chơi mượt GTA V, Valorant, Cyberpunk',
  },
  {
    label: 'Cấu hình đồ họa & Render 3D',
    desc: 'Cân bằng CPU/GPU cho Blender, Premiere tầm 30 triệu',
    icon: Sparkles,
    query: 'Tư vấn cấu hình máy tính làm thiết kế đồ họa 3D, Premiere và Blender tầm 30 triệu',
  },
  {
    label: 'Laptop sinh viên IT dưới 18 triệu',
    desc: 'Mỏng nhẹ, RAM 16GB chạy Docker & lập trình mượt',
    icon: Laptop,
    query: 'Gợi ý laptop phù hợp cho sinh viên Công nghệ thông tin tầm giá 15 - 18 triệu',
  },
  {
    label: 'Chính sách bảo hành & 1 đổi 1',
    desc: 'Quy định bảo hành linh kiện và hỗ trợ kỹ thuật AI BUILD',
    icon: ShieldCheck,
    query: 'Chính sách bảo hành và điều kiện 1 đổi 1 tại AI BUILD như thế nào?',
  },
]

function GeminiSparkle({ className = 'h-6 w-6', spinning = false }) {
  return (
    <svg
      viewBox="0 0 28 28"
      fill="none"
      className={`${className} ${spinning ? 'animate-spin' : ''}`}
      style={spinning ? { animationDuration: '2.6s' } : undefined}
    >
      <defs>
        <linearGradient id="geminiGrad" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="#4285F4" />
          <stop offset="50%" stopColor="#9B72CB" />
          <stop offset="100%" stopColor="#D96570" />
        </linearGradient>
      </defs>
      <path
        d="M14 1.5C14.7 8.8 19.2 13.3 26.5 14C19.2 14.7 14.7 19.2 14 26.5C13.3 19.2 8.8 14.7 1.5 14C8.8 13.3 13.3 8.8 14 1.5Z"
        fill="url(#geminiGrad)"
      />
    </svg>
  )
}

export default function Chatbot() {
  const { user } = useAuth()
  const { addToast } = useToast()
  const { resolvedTheme, setTheme } = useTheme()
  const navigate = useNavigate()
  const isAdmin = user?.role === 'admin'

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
  const [training, setTraining] = useState('')
  const [copiedIndex, setCopiedIndex] = useState(null)
  const [showAdminRag, setShowAdminRag] = useState(false)
  const [sidebarOpen, setSidebarOpen] = useState(() =>
    typeof window !== 'undefined' ? window.innerWidth >= 1024 : true
  )
  const [trainStatus, setTrainStatus] = useState('')
  const [trainLoading, setTrainLoading] = useState(false)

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

  // Auto-resize textarea like Gemini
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

  const handleTrain = async () => {
    const lines = training.split('\n').map(l => l.trim()).filter(Boolean)
    if (lines.length === 0) return
    setTrainLoading(true)
    setTrainStatus('')
    try {
      await trainChatbot(lines)
      setTraining('')
      setTrainStatus(`Đã nạp thành công ${lines.length} đoạn kiến thức mới vào AI Vector DB!`)
      addToast('Nạp kiến thức mới vào Chatbot thành công', 'success')
    } catch {
      setTrainStatus('Không thể nạp dữ liệu. Vui lòng kiểm tra quyền Admin hoặc kết nối server.')
      addToast('Lỗi nạp kiến thức', 'error')
    } finally {
      setTrainLoading(false)
    }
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
    <div className="flex h-screen w-screen overflow-hidden bg-white dark:bg-[#131314] text-[#1F1F1F] dark:text-[#E3E3E3] select-none">
      {/* Mobile Backdrop */}
      <AnimatePresence>
        {sidebarOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setSidebarOpen(false)}
            className="fixed inset-0 z-30 bg-black/40 lg:hidden"
          />
        )}
      </AnimatePresence>

      {/* =================================================================== */}
      {/* LEFT SIDEBAR (Gemini Style: #F0F4F9 light / #1E1F20 dark)           */}
      {/* =================================================================== */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 flex flex-col bg-[#F0F4F9] dark:bg-[#1E1F20] transition-all duration-300 ease-out overflow-hidden shrink-0 ${
          sidebarOpen ? 'w-[280px] translate-x-0' : 'w-0 -translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="flex flex-col h-full w-[280px] p-3">
          {/* Top row: Hamburger + Brand */}
          <div className="flex items-center justify-between px-1.5 py-1.5 mb-3">
            <button
              onClick={() => setSidebarOpen(false)}
              className="flex h-10 w-10 items-center justify-center rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-[#444746] dark:text-[#C4C7C5] transition-colors cursor-pointer"
              title="Thu gọn thanh bên"
            >
              <Menu className="h-5 w-5" />
            </button>
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#444746] dark:text-[#C4C7C5] hover:text-[#1F1F1F] dark:hover:text-white px-2.5 py-1.5 rounded-full hover:bg-black/5 dark:hover:bg-white/10 transition-colors"
            >
              <Store className="h-3.5 w-3.5" /> Về cửa hàng
            </Link>
          </div>

          {/* New Chat Pill Button (Signature Gemini) */}
          <button
            onClick={() => {
              createNewSession()
              addToast('Đã bắt đầu cuộc trò chuyện mới', 'info')
              if (window.innerWidth < 1024) setSidebarOpen(false)
            }}
            className="inline-flex items-center gap-3 px-4 py-2.5 rounded-full bg-[#DDE3EA] dark:bg-[#282A2C] hover:bg-[#D2DAE3] dark:hover:bg-[#333537] text-sm font-medium text-[#1F1F1F] dark:text-[#E3E3E3] transition-colors cursor-pointer mb-5 w-fit"
          >
            <Plus className="h-4 w-4" />
            <span>Cuộc trò chuyện mới</span>
          </button>

          {/* Recent Sessions */}
          <div className="flex-1 overflow-y-auto px-1 space-y-1">
            <div className="px-3 pb-2 text-xs font-semibold text-[#444746] dark:text-[#C4C7C5]">
              Gần đây
            </div>
            {sessions.length === 0 ? (
              <p className="px-3 py-2 text-xs text-[#747775] dark:text-[#8E918F]">
                Chưa có cuộc trò chuyện nào được lưu.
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
                    className={`group flex items-center justify-between gap-2 px-3 py-2 rounded-full cursor-pointer transition-colors ${
                      isActive
                        ? 'bg-[#D3E3FD] dark:bg-[#004A77] text-[#041E49] dark:text-[#C2E7FF] font-semibold'
                        : 'text-[#1F1F1F] dark:text-[#E3E3E3] hover:bg-black/5 dark:hover:bg-white/10'
                    }`}
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <MessageSquare className="h-4 w-4 shrink-0 opacity-75" />
                      <span className="text-[13px] truncate">
                        {s.title || 'Tư vấn phần cứng PC'}
                      </span>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        removeSession(s.id)
                      }}
                      className="opacity-0 group-hover:opacity-100 p-1 rounded-full hover:bg-black/10 dark:hover:bg-white/15 text-[#444746] dark:text-[#C4C7C5] hover:text-rose-500 transition-all shrink-0 cursor-pointer"
                      title="Xóa cuộc trò chuyện"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                )
              })
            )}
          </div>

          {/* Bottom Sidebar Navigation */}
          <div className="pt-3 mt-2 border-t border-black/10 dark:border-white/10 space-y-1">
            <Link
              to="/builder"
              className="flex items-center gap-3 px-3 py-2 rounded-full text-[13px] font-medium text-[#1F1F1F] dark:text-[#E3E3E3] hover:bg-black/5 dark:hover:bg-white/10 transition-colors"
            >
              <Box className="h-4 w-4 text-[#1A73E8] dark:text-[#8AB4F8]" />
              <span>Phòng lắp ráp PC 3D</span>
            </Link>

            <button
              onClick={handleHandoff}
              className="w-full flex items-center gap-3 px-3 py-2 rounded-full text-[13px] font-medium text-[#1F1F1F] dark:text-[#E3E3E3] hover:bg-black/5 dark:hover:bg-white/10 transition-colors cursor-pointer text-left"
            >
              <Headphones className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
              <span>Gặp nhân viên CSKH</span>
            </button>

            {isAdmin && (
              <>
                <Link
                  to="/admin/ai-observatory"
                  className="flex items-center gap-3 px-3 py-2 rounded-full text-[13px] font-medium text-[#1F1F1F] dark:text-[#E3E3E3] hover:bg-black/5 dark:hover:bg-white/10 transition-colors"
                >
                  <Activity className="h-4 w-4 text-purple-600 dark:text-purple-400" />
                  <span>AI Observatory (4 Agent)</span>
                </Link>
                <button
                  onClick={() => setShowAdminRag(true)}
                  className="w-full flex items-center gap-3 px-3 py-2 rounded-full text-[13px] font-medium text-[#1F1F1F] dark:text-[#E3E3E3] hover:bg-black/5 dark:hover:bg-white/10 transition-colors cursor-pointer text-left"
                >
                  <Database className="h-4 w-4 text-amber-600 dark:text-amber-400" />
                  <span>Nạp dữ liệu Vector RAG</span>
                </button>
              </>
            )}
          </div>
        </div>
      </aside>

      {/* =================================================================== */}
      {/* MAIN GEMINI WORKSPACE                                               */}
      {/* =================================================================== */}
      <div className="flex-1 flex flex-col min-w-0 h-full relative">
        {/* Top Minimal Header */}
        <header className="flex items-center justify-between px-4 sm:px-6 h-16 shrink-0">
          <div className="flex items-center gap-2.5">
            {!sidebarOpen && (
              <button
                onClick={() => setSidebarOpen(true)}
                className="flex h-10 w-10 items-center justify-center rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-[#444746] dark:text-[#C4C7C5] transition-colors cursor-pointer"
                title="Mở lịch sử trò chuyện"
              >
                <Menu className="h-5 w-5" />
              </button>
            )}
            <div className="flex items-center gap-2">
              <span className="text-[19px] font-semibold tracking-tight text-[#1F1F1F] dark:text-[#E3E3E3]">
                AI BUILD
              </span>
              <span className="hidden sm:inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-[#F0F4F9] dark:bg-[#1E1F20] text-[#444746] dark:text-[#C4C7C5] border border-black/5 dark:border-white/10">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                2.0 Multi-Agent • GraphRAG
              </span>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            <button
              onClick={() => setTheme(isDark ? 'light' : 'dark')}
              className="flex h-9 w-9 items-center justify-center rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-[#444746] dark:text-[#C4C7C5] transition-colors cursor-pointer"
              title={isDark ? 'Chuyển sang giao diện Sáng' : 'Chuyển sang giao diện Tối (Gemini Dark)'}
            >
              {isDark ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            {hasUserMessages && (
              <button
                onClick={handleClearHistory}
                className="flex h-9 w-9 items-center justify-center rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-[#444746] dark:text-[#C4C7C5] hover:text-rose-500 transition-colors cursor-pointer"
                title="Làm mới hội thoại hiện tại"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            )}

            <Link
              to="/"
              className="hidden sm:inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-full text-xs font-medium bg-[#F0F4F9] dark:bg-[#1E1F20] hover:bg-[#E2E8F0] dark:hover:bg-[#2C2D2F] text-[#1F1F1F] dark:text-[#E3E3E3] transition-colors ml-1"
            >
              <Store className="h-3.5 w-3.5" />
              <span>Cửa hàng</span>
            </Link>

            {user ? (
              <Link
                to="/profile"
                className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-[#4285F4] to-[#9B72CB] text-white text-xs font-bold shadow-xs ml-1"
                title={user.full_name || user.email}
              >
                {(user.full_name || user.email || 'U').charAt(0).toUpperCase()}
              </Link>
            ) : (
              <Link
                to="/login"
                className="px-3.5 py-1.5 rounded-full text-xs font-semibold bg-[#1A73E8] hover:bg-[#1557B0] text-white transition-colors ml-1"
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
          <div className="max-w-[820px] mx-auto w-full pb-8 pt-2">
            {!hasUserMessages ? (
              /* GEMINI WELCOME HERO SCREEN */
              <motion.div
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45 }}
                className="pt-8 sm:pt-14 pb-6 flex flex-col"
              >
                <div className="mb-8 sm:mb-10">
                  <h1 className="text-4xl sm:text-[52px] font-semibold leading-tight tracking-tight bg-gradient-to-r from-[#4285F4] via-[#9B72CB] to-[#D96570] bg-clip-text text-transparent">
                    Xin chào, {displayName}
                  </h1>
                  <p className="text-2xl sm:text-[36px] font-medium leading-snug text-[#C4C7C5] dark:text-[#444746] mt-1">
                    Hôm nay bạn muốn dựng bộ PC hay tìm linh kiện gì?
                  </p>
                </div>

                {/* 4 Gemini-style Suggestion Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
                  {QUICK_PROMPTS.map((prompt, idx) => {
                    const PromptIcon = prompt.icon
                    return (
                      <button
                        key={idx}
                        onClick={() => handleSend(prompt.query)}
                        disabled={loading}
                        className="group relative flex flex-col justify-between text-left p-4 h-[156px] rounded-2xl bg-[#F0F4F9] dark:bg-[#1E1F20] hover:bg-[#E2E8F0] dark:hover:bg-[#282A2C] transition-all duration-200 cursor-pointer disabled:opacity-50"
                      >
                        <div>
                          <p className="text-[13.5px] font-medium text-[#1F1F1F] dark:text-[#E3E3E3] leading-snug">
                            {prompt.label}
                          </p>
                          <p className="text-[11.5px] text-[#5F6368] dark:text-[#9AA0A6] mt-1.5 leading-relaxed line-clamp-2">
                            {prompt.desc}
                          </p>
                        </div>
                        <div className="self-end flex h-9 w-9 items-center justify-center rounded-full bg-white dark:bg-[#131314] text-[#1F1F1F] dark:text-[#E3E3E3] shadow-xs group-hover:scale-105 transition-transform">
                          <PromptIcon className="h-4 w-4 text-[#4285F4] dark:text-[#8AB4F8]" />
                        </div>
                      </button>
                    )
                  })}
                </div>
              </motion.div>
            ) : (
              /* ACTIVE GEMINI CONVERSATION THREAD */
              <div className="space-y-7 pt-4">
                {messages.map((msg, index) => {
                  const isUser = msg.role === 'user'
                  // Skip initial default greeting bubble if user already started chatting cleanly
                  if (!isUser && index === 0 && messages.length > 1 && msg.id === 'welcome') {
                    return null
                  }
                  return (
                    <motion.div
                      key={index}
                      initial={{ opacity: 0, y: 8 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.25 }}
                      className={isUser ? 'flex justify-end' : 'flex items-start gap-4'}
                    >
                      {isUser ? (
                        <div className="group/user max-w-[82%] sm:max-w-[74%] flex flex-col items-end gap-2">
                          {msg.image && (
                            <div className="max-w-[260px] overflow-hidden rounded-2xl border border-black/10 dark:border-white/10 shadow-xs">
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
                              className="opacity-0 group-hover/user:opacity-100 mt-2.5 p-1.5 rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-[#5F6368] dark:text-[#9AA0A6] transition-all cursor-pointer"
                              title="Chỉnh sửa câu hỏi"
                            >
                              <Pencil className="h-3.5 w-3.5" />
                            </button>
                            <div className="rounded-[24px] rounded-tr-md bg-[#E9EEF6] dark:bg-[#282A2C] px-5 py-3 text-[15px] leading-relaxed text-[#1F1F1F] dark:text-[#E3E3E3] whitespace-pre-line">
                              {msg.text}
                            </div>
                          </div>
                        </div>
                      ) : (
                        <>
                          <div className="shrink-0 mt-0.5">
                            <GeminiSparkle className="h-7 w-7" />
                          </div>
                          <div className="flex-1 min-w-0">
                            <div
                              className={`text-[15px] leading-[1.7] ${
                                msg.isError
                                  ? 'rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-800/70 px-4 py-3 text-rose-700 dark:text-rose-200'
                                  : 'text-[#1F1F1F] dark:text-[#E3E3E3]'
                              }`}
                            >
                              <MarkdownMessage content={msg.text} isBot={true} />
                            </div>

                            {/* Clean Gemini-style Action Bar below AI response */}
                            {msg.text && (
                              <div className="flex items-center gap-1 mt-2.5">
                                <button
                                  onClick={() => handleToggleSpeak(msg.text, index)}
                                  className={`p-2 rounded-full transition-colors cursor-pointer ${
                                    speakingIndex === index
                                      ? 'bg-[#D3E3FD] dark:bg-[#004A77] text-[#041E49] dark:text-[#C2E7FF]'
                                      : 'hover:bg-black/5 dark:hover:bg-white/10 text-[#5F6368] dark:text-[#9AA0A6]'
                                  }`}
                                  title={speakingIndex === index ? 'Dừng phát âm thanh' : 'Nghe giọng đọc AI'}
                                >
                                  {speakingIndex === index ? (
                                    <VolumeX className="h-4 w-4" />
                                  ) : (
                                    <Volume2 className="h-4 w-4" />
                                  )}
                                </button>
                                <button
                                  onClick={() => handleCopy(msg.text, index)}
                                  className="p-2 rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-[#5F6368] dark:text-[#9AA0A6] transition-colors cursor-pointer"
                                  title="Sao chép nội dung"
                                >
                                  {copiedIndex === index ? (
                                    <Check className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                                  ) : (
                                    <Copy className="h-4 w-4" />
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

                {/* Gemini Thinking / Streaming Indicator */}
                {loading && (
                  <motion.div
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="flex items-center gap-4 pt-1"
                  >
                    <GeminiSparkle className="h-7 w-7" spinning />
                    <div className="flex flex-col gap-1.5 flex-1 max-w-md">
                      <span className="text-xs font-medium text-[#5F6368] dark:text-[#9AA0A6]">
                        Hội đồng 4 Agent &amp; Neo4j GraphRAG đang phân tích...
                      </span>
                      <div className="h-2.5 w-full rounded-full bg-gradient-to-r from-[#4285F4]/25 via-[#9B72CB]/35 to-[#D96570]/25 animate-pulse" />
                      <div className="h-2.5 w-3/4 rounded-full bg-gradient-to-r from-[#4285F4]/15 via-[#9B72CB]/25 to-transparent animate-pulse" />
                    </div>
                  </motion.div>
                )}

                <div ref={messagesEndRef} />
              </div>
            )}
          </div>
        </div>

        {/* ================================================================= */}
        {/* BOTTOM FLOATING GEMINI INPUT PILL                                 */}
        {/* ================================================================= */}
        <div className="shrink-0 px-4 sm:px-6 pb-4 pt-2 bg-gradient-to-t from-white via-white to-transparent dark:from-[#131314] dark:via-[#131314] dark:to-transparent">
          <div className="max-w-[820px] mx-auto w-full">
            {isListening && (
              <div className="flex items-center gap-2 mb-2 px-4 py-2 rounded-full bg-rose-50 dark:bg-rose-950/50 border border-rose-200 dark:border-rose-900 text-rose-600 dark:text-rose-400 text-xs w-fit mx-auto animate-pulse">
                <span className="h-2 w-2 rounded-full bg-rose-500" />
                <span className="font-medium">Đang lắng nghe giọng nói tiếng Việt...</span>
              </div>
            )}

            <form
              onSubmit={(e) => {
                e.preventDefault()
                handleSend()
              }}
              className="rounded-[28px] bg-[#F0F4F9] dark:bg-[#1E1F20] border border-transparent focus-within:border-[#C4C7C5] dark:focus-within:border-[#444746] focus-within:bg-[#E9EEF6]/70 dark:focus-within:bg-[#232426] transition-all px-4 pt-3 pb-2.5 shadow-sm"
            >
              {/* Attached Image Preview inside Pill */}
              {selectedImage && (
                <div className="relative mb-2.5 inline-flex items-center gap-2.5 p-1.5 pr-3 rounded-2xl bg-white dark:bg-[#131314] border border-black/10 dark:border-white/10">
                  <img
                    src={selectedImage}
                    alt="Preview"
                    className="h-12 w-12 object-cover rounded-xl"
                  />
                  <span className="text-xs font-medium text-[#1F1F1F] dark:text-[#E3E3E3] truncate max-w-[200px]">
                    Ảnh linh kiện / BSOD đính kèm
                  </span>
                  <button
                    type="button"
                    onClick={() => setSelectedImage(null)}
                    className="p-1 rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-[#5F6368] hover:text-rose-500 cursor-pointer"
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

              {/* Auto-expanding Textarea */}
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
                    : 'Hỏi AI BUILD về cấu hình PC, linh kiện hoặc gửi ảnh lỗi BSOD...'
                }
                className="w-full bg-transparent border-0 outline-none focus:ring-0 resize-none text-[15px] text-[#1F1F1F] dark:text-[#E3E3E3] placeholder-[#5F6368] dark:placeholder-[#9AA0A6] px-1.5 py-1 max-h-40 leading-relaxed"
              />

              {/* Bottom Action Bar inside Pill */}
              <div className="flex items-center justify-between mt-1.5 pt-1">
                <div className="flex items-center gap-1">
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className={`flex h-9 px-3 items-center gap-1.5 rounded-full text-xs font-medium transition-colors cursor-pointer ${
                      selectedImage
                        ? 'bg-[#D3E3FD] dark:bg-[#004A77] text-[#041E49] dark:text-[#C2E7FF]'
                        : 'hover:bg-black/5 dark:hover:bg-white/10 text-[#444746] dark:text-[#C4C7C5]'
                    }`}
                    title="Tải ảnh linh kiện hoặc màn hình xanh BSOD (hoặc dán Ctrl+V)"
                  >
                    <ImageIcon className="h-4 w-4" />
                    <span className="hidden sm:inline">Ảnh / BSOD</span>
                  </button>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={toggleListening}
                    className={`flex h-9 w-9 items-center justify-center rounded-full transition-all cursor-pointer ${
                      isListening
                        ? 'bg-rose-500 text-white animate-pulse'
                        : 'hover:bg-black/5 dark:hover:bg-white/10 text-[#444746] dark:text-[#C4C7C5]'
                    }`}
                    title={isListening ? 'Dừng ghi âm' : 'Nói câu hỏi bằng giọng nói'}
                  >
                    {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                  </button>

                  {loading ? (
                    <button
                      type="button"
                      onClick={handleStop}
                      className="flex h-9 w-9 items-center justify-center rounded-full bg-[#1F1F1F] dark:bg-[#E3E3E3] text-white dark:text-[#131314] hover:opacity-85 transition-opacity cursor-pointer"
                      title="Dừng phản hồi"
                    >
                      <Square className="h-3.5 w-3.5 fill-current" />
                    </button>
                  ) : (
                    <button
                      type="submit"
                      disabled={!question.trim() && !selectedImage}
                      className="flex h-9 w-9 items-center justify-center rounded-full bg-[#1A73E8] dark:bg-[#8AB4F8] text-white dark:text-[#041E49] hover:opacity-90 disabled:opacity-30 disabled:cursor-not-allowed transition-all cursor-pointer"
                      title="Gửi câu hỏi (Enter)"
                    >
                      <SendHorizontal className="h-4 w-4" />
                    </button>
                  )}
                </div>
              </div>
            </form>

            <p className="text-center text-[11px] text-[#5F6368] dark:text-[#8E918F] mt-2">
              AI BUILD Multi-Agent truy xuất trực tiếp giá bán &amp; tồn kho thật từ Đồ thị tri thức Neo4j 5 Aura.
            </p>
          </div>
        </div>
      </div>

      {/* =================================================================== */}
      {/* ADMIN RAG KNOWLEDGE MODAL                                           */}
      {/* =================================================================== */}
      <AnimatePresence>
        {isAdmin && showAdminRag && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4"
            onClick={() => setShowAdminRag(false)}
          >
            <motion.div
              initial={{ scale: 0.96, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.96, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
              className="w-full max-w-lg rounded-3xl bg-white dark:bg-[#1E1F20] border border-black/10 dark:border-white/10 p-6 shadow-2xl space-y-4"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5">
                  <Database className="h-5 w-5 text-[#1A73E8] dark:text-[#8AB4F8]" />
                  <h3 className="font-semibold text-base text-[#1F1F1F] dark:text-[#E3E3E3]">
                    Admin: Nạp dữ liệu Vector RAG
                  </h3>
                </div>
                <button
                  onClick={() => setShowAdminRag(false)}
                  className="p-1.5 rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-[#5F6368] cursor-pointer"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <p className="text-xs text-[#5F6368] dark:text-[#9AA0A6] leading-relaxed">
                Mỗi dòng là một đoạn tri thức mới (khuyến mãi, chính sách, dòng CPU/GPU mới...). Hệ thống sẽ lập tức nhúng vào cơ sở tri thức AI.
              </p>
              <textarea
                className="w-full rounded-2xl bg-[#F0F4F9] dark:bg-[#131314] border border-black/10 dark:border-white/10 p-3 text-xs font-mono text-[#1F1F1F] dark:text-[#E3E3E3] outline-none focus:border-[#1A73E8]"
                rows={5}
                value={training}
                onChange={(e) => setTraining(e.target.value)}
                placeholder="VD: AI Build tặng balo chống sốc cho tất cả đơn hàng laptop Gaming..."
              />
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs text-emerald-600 dark:text-emerald-400 font-medium">
                  {trainStatus}
                </span>
                <button
                  onClick={handleTrain}
                  disabled={trainLoading || !training.trim()}
                  className="px-4 py-2 rounded-full bg-[#1A73E8] hover:bg-[#1557B0] text-white text-xs font-semibold disabled:opacity-40 transition-colors cursor-pointer"
                >
                  {trainLoading ? 'Đang nạp...' : 'Nạp tri thức mới'}
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
