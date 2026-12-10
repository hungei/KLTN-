import { useState, useRef, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { askChatbot, streamChatbot, trainChatbot } from '../services/chatbot.service.js'
import {
  Bot, SendHorizontal, Sparkles, User, Trash2, Copy, Check,
  Cpu, ShieldCheck, Laptop, HelpCircle, ChevronDown, ChevronUp, Database,
  Mic, MicOff, Volume2, VolumeX, Square, Pencil, History, Plus, Clock,
  Image as ImageIcon, X, ArrowLeft, Headphones
} from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useToast } from '../context/ToastContext.jsx'
import { useChat } from '../context/ChatContext.jsx'
import { motion, AnimatePresence } from 'framer-motion'
import { fadeSlideUp, EASE_PREMIUM } from '../utils/motion.js'
import MarkdownMessage from '../components/ChatWidget/MarkdownMessage.jsx'
import {
  isSpeechRecognitionSupported,
  createSpeechRecognizer,
  speakVietnamese,
  stopSpeaking
} from '../utils/voiceAssistant.js'

const QUICK_PROMPTS = [
  { label: 'Tư vấn PC Gaming 20 triệu', icon: Cpu, query: 'Tư vấn cấu hình PC gaming khoảng 20 triệu chơi mượt GTA V, Valorant, Cyberpunk' },
  { label: 'Laptop sinh viên IT dưới 18 triệu', icon: Laptop, query: 'Gợi ý laptop phù hợp cho sinh viên Công nghệ thông tin tầm giá 15 - 18 triệu' },
  { label: 'Chính sách bảo hành & 1 đổi 1', icon: ShieldCheck, query: 'Chính sách bảo hành và điều kiện 1 đổi 1 tại AI BUILD như thế nào?' },
  { label: 'Cấu hình đồ họa & Render 3D', icon: Sparkles, query: 'Tư vấn cấu hình máy tính làm thiết kế đồ họa 3D, Premiere và Blender tầm 30 triệu' },
]

export default function Chatbot() {
  const { user } = useAuth()
  const { addToast } = useToast()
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
  const [showHistory, setShowHistory] = useState(false)
  const [trainStatus, setTrainStatus] = useState('')
  const [trainLoading, setTrainLoading] = useState(false)

  // Voice Assistant states
  const [isListening, setIsListening] = useState(false)
  const [speakingIndex, setSpeakingIndex] = useState(null)

  const messagesEndRef = useRef(null)
  const textareaRef = useRef(null)
  const recognitionRef = useRef(null)
  const fileInputRef = useRef(null)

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
        if (file) {
          processImageFile(file)
        }
      }
    }
  }

  // Tự động điền câu hỏi vào ô input khi chọn Sửa câu hỏi hoặc Dừng
  useEffect(() => {
    if (editingQuestion) {
      setQuestion(editingQuestion)
      setEditingQuestion(null)
      setTimeout(() => {
        textareaRef.current?.focus()
      }, 50)
    }
  }, [editingQuestion, setEditingQuestion])

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }

  useEffect(() => {
    scrollToBottom()
  }, [messages, loading])

  // Dọn dẹp Voice khi unmount
  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try { recognitionRef.current.stop() } catch {}
      }
      stopSpeaking()
    }
  }, [])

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
        onResult: (transcript) => {
          setQuestion(transcript)
        },
        onError: (err) => {
          setIsListening(false)
          if (err !== 'no-speech') {
            addToast('Không nhận diện được giọng nói hoặc chưa cấp quyền Micro', 'warning')
          }
        },
        onEnd: () => {
          setIsListening(false)
        }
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
      onError: () => setSpeakingIndex(null)
    })
    if (!ok) {
      setSpeakingIndex(null)
    }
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
    if (editingQuestion) {
      setQuestion(editingQuestion)
    }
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
    const lines = training
      .split('\n')
      .map(line => line.trim())
      .filter(Boolean)
    if (lines.length === 0) return
    setTrainLoading(true)
    setTrainStatus('')
    try {
      await trainChatbot(lines)
      setTraining('')
      setTrainStatus(`Đã nạp thành công ${lines.length} đoạn kiến thức mới vào AI Vector DB!`)
      addToast('Nạp kiến thức mới vào Chatbot thành công', 'success')
    } catch (err) {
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

  return (
    <div className="page-container py-8 max-w-5xl mx-auto space-y-5">
      {/* Breadcrumb Navigation */}
      <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
        <Link to="/" className="inline-flex items-center gap-1.5 hover:text-brand dark:hover:text-cyan-400 font-medium transition-colors">
          <ArrowLeft className="h-3.5 w-3.5" /> Trang chủ
        </Link>
        <span className="opacity-40">/</span>
        <span className="text-slate-800 dark:text-slate-200 font-semibold">Tư vấn cùng Trợ lý AI</span>
      </div>

      {/* Header bar */}
      <motion.div
        initial={{ opacity: 0, y: 14 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: EASE_PREMIUM }}
        className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-2xl border border-surface-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-card transition-colors"
      >
        <div className="flex items-center gap-3.5">
          <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-cyan-500 to-brand text-white shadow-brand-md">
            <Bot className="h-6 w-6" />
            <span className="absolute -bottom-0.5 -right-0.5 h-3.5 w-3.5 rounded-full border-2 border-white dark:border-slate-900 bg-emerald-500" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-xl font-black text-ink dark:text-white">AI BUILD Copilot</h1>
              <span className="badge badge-success text-[10px]">Trực tuyến 24/7</span>
            </div>
            <p className="text-xs text-ink-muted dark:text-slate-400">Trí tuệ nhân tạo tư vấn phần cứng, tương thích và chính sách bán hàng</p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <button
            onClick={() => {
              const recentUserMsgs = (messages || [])
                .filter(m => m.role === 'user' && m.text)
                .slice(-2)
                .map(m => `- ${m.text}`)
                .join('\n')
              navigate('/support?type=tu-van', {
                state: { handoffContext: recentUserMsgs },
              })
            }}
            className="btn btn-outline btn-sm text-xs font-semibold text-emerald-600 dark:text-emerald-400 border-emerald-200 dark:border-emerald-800/70 hover:bg-emerald-50 dark:hover:bg-emerald-950/40"
            title="Chuyển tiếp hội thoại sang nhân viên CSKH hỗ trợ trực tiếp"
          >
            <Headphones className="h-3.5 w-3.5" /> Gặp nhân viên
          </button>

          <button
            onClick={() => {
              createNewSession()
              setShowHistory(false)
              addToast('Đã bắt đầu đoạn chat mới', 'info')
            }}
            className="btn btn-outline btn-sm text-xs font-semibold"
            title="Tạo đoạn chat mới"
          >
            <Plus className="h-3.5 w-3.5" /> Đoạn chat mới
          </button>

          <button
            onClick={() => setShowHistory(v => !v)}
            className={`btn btn-sm text-xs font-semibold ${showHistory ? 'btn-primary' : 'btn-outline'}`}
            title="Lịch sử các đoạn chat"
          >
            <History className="h-3.5 w-3.5" /> Lịch sử ({sessions.length})
          </button>

          {isAdmin && (
            <button
              onClick={() => setShowAdminRag(prev => !prev)}
              className={`btn btn-sm ${showAdminRag ? 'btn-primary' : 'btn-outline'} text-xs`}
            >
              <Database className="h-3.5 w-3.5" />
              <span>Nạp dữ liệu RAG</span>
              {showAdminRag ? <ChevronUp className="h-3.5 w-3.5 ml-1" /> : <ChevronDown className="h-3.5 w-3.5 ml-1" />}
            </button>
          )}

          <button
            onClick={handleClearHistory}
            className="btn btn-outline btn-sm text-xs text-ink-muted dark:text-slate-400 hover:text-red-500 dark:hover:text-red-400"
            title="Làm mới hội thoại"
          >
            <Trash2 className="h-3.5 w-3.5" /> Xóa hội thoại
          </button>
        </div>
      </motion.div>

      {/* Session History Modal / Drawer */}
      <AnimatePresence>
        {showHistory && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden rounded-2xl border border-surface-200 dark:border-slate-800 bg-white dark:bg-slate-900 p-5 shadow-card space-y-3"
          >
            <div className="flex items-center justify-between pb-2 border-b border-surface-100 dark:border-slate-800">
              <div className="flex items-center gap-2">
                <History className="h-4 w-4 text-brand dark:text-cyan-400" />
                <h3 className="text-sm font-bold text-ink dark:text-white">Lịch sử các phiên tư vấn ({sessions.length})</h3>
              </div>
              <button
                onClick={() => setShowHistory(false)}
                className="text-xs text-ink-muted dark:text-slate-400 hover:text-ink dark:hover:text-white"
              >
                Đóng
              </button>
            </div>
            {sessions.length === 0 ? (
              <p className="text-xs text-ink-muted dark:text-slate-400 py-4 text-center">
                Chưa có phiên chat nào được lưu. Khi bạn chat và đăng nhập tài khoản, toàn bộ lịch sử tư vấn sẽ xuất hiện tại đây.
              </p>
            ) : (
              <div className="grid sm:grid-cols-2 md:grid-cols-3 gap-2.5 max-h-60 overflow-y-auto">
                {sessions.map(s => {
                  const isActive = s.id === activeSessionId
                  return (
                    <div
                      key={s.id}
                      onClick={() => {
                        switchSession(s.id)
                        setShowHistory(false)
                      }}
                      className={`group p-3 rounded-xl border text-left cursor-pointer transition-all ${
                        isActive
                          ? 'border-brand bg-brand/5 dark:bg-brand-950/30 ring-1 ring-brand'
                          : 'border-surface-200 dark:border-slate-800 hover:border-brand/40 bg-surface-50 dark:bg-slate-850'
                      }`}
                    >
                      <div className="flex items-start justify-between gap-1">
                        <p className={`text-xs font-semibold truncate ${isActive ? 'text-brand dark:text-cyan-400' : 'text-ink dark:text-slate-200'}`}>
                          {s.title || 'Tư vấn phần cứng'}
                        </p>
                        <button
                          onClick={(e) => {
                            e.stopPropagation()
                            removeSession(s.id)
                          }}
                          className="opacity-0 group-hover:opacity-100 text-ink-faint hover:text-red-500 p-0.5"
                          title="Xóa phiên này"
                        >
                          <Trash2 className="h-3 w-3" />
                        </button>
                      </div>
                      <p className="text-[10px] text-ink-faint dark:text-slate-400 mt-1 flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        <span>{s.updated_at ? new Date(s.updated_at).toLocaleDateString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' }) : 'Vừa xong'}</span>
                        <span>· {s.messages?.length || 0} tin</span>
                      </p>
                    </div>
                  )
                })}
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      {/* Admin RAG Knowledge Accordion */}
      <AnimatePresence>
        {isAdmin && showAdminRag && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="overflow-hidden rounded-2xl border border-brand-200 dark:border-brand-900 bg-brand-50/30 dark:bg-brand-950/30 p-5 shadow-sm space-y-4"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 text-brand dark:text-brand-300">
                <Sparkles className="h-5 w-5" />
                <h3 className="font-bold text-sm">Quản trị viên: Nạp dữ liệu Vector RAG</h3>
              </div>
              <span className="text-[11px] text-brand-600 dark:text-brand-400 font-medium">Chỉ tài khoản Admin mới có quyền</span>
            </div>
            <p className="text-xs text-ink-muted dark:text-slate-400 leading-relaxed">
              Mỗi dòng là một đoạn tri thức mới (ví dụ: chính sách khuyến mãi tuần này, thông tin dòng CPU mới ra mắt...). Chatbot sẽ lập tức nhúng vào cơ sở tri thức để trả lời khách hàng.
            </p>
            <textarea
              className="input text-xs font-mono"
              rows={4}
              value={training}
              onChange={e => setTraining(e.target.value)}
              placeholder="VD: AI Build tặng balo chống sốc cho tất cả đơn hàng laptop Gaming từ ngày 20/10.&#10;Bảo hành pin laptop 12 tháng, thay thế miễn phí trong 30 ngày đầu."
            />
            <div className="flex items-center justify-between">
              <span className="text-xs text-positive-700 dark:text-emerald-400 font-semibold">{trainStatus}</span>
              <button
                onClick={handleTrain}
                disabled={trainLoading || !training.trim()}
                className="btn btn-primary btn-sm text-xs"
              >
                {trainLoading ? 'Đang nạp...' : 'Nạp tri thức mới'}
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Chat Conversation Box */}
      <div className="rounded-2xl border border-surface-200 dark:border-slate-800 bg-white dark:bg-slate-900 shadow-card flex flex-col min-h-[520px] max-h-[680px] transition-colors">
        {/* Messages scroll area */}
        <div className="flex-1 overflow-y-auto p-5 sm:p-6 space-y-4">
          {messages.map((msg, index) => {
            const isUser = msg.role === 'user'
            return (
              <motion.div
                key={index}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.25 }}
                className={`flex gap-3 items-start ${isUser ? 'flex-row-reverse' : 'flex-row'}`}
              >
                {/* Avatar */}
                <div
                  className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl text-xs font-bold shadow-sm ${isUser
                      ? 'bg-brand text-white'
                      : 'bg-gradient-to-br from-cyan-500 to-indigo-600 text-white'
                    }`}
                >
                  {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
                </div>

                {/* Bubble Container */}
                <div className={`flex flex-col max-w-[94%] sm:max-w-[88%] ${isUser ? 'items-end' : 'items-start'}`}>
                  <div
                    className={`rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm relative group ${isUser
                        ? 'bg-brand text-white rounded-tr-none'
                        : msg.isError
                          ? 'bg-red-50 dark:bg-red-950/60 text-red-800 dark:text-red-200 border border-red-200 dark:border-red-800 rounded-tl-none'
                          : 'bg-surface-50 dark:bg-slate-800 text-ink dark:text-slate-100 border border-surface-200/80 dark:border-slate-700 rounded-tl-none'
                      }`}
                  >
                    {isUser ? (
                      <div className="flex flex-col gap-2">
                        {msg.image && (
                          <div className="max-w-[260px] overflow-hidden rounded-xl border border-white/20 shadow-xs">
                            <img src={msg.image} alt="Linh kiện" className="h-auto w-full object-cover max-h-[220px]" />
                          </div>
                        )}
                        <div className="flex items-start justify-between gap-3 group/user-line">
                          <p className="whitespace-pre-line select-text font-normal flex-1">{msg.text}</p>
                          <button
                            onClick={() => {
                              setQuestion(msg.text)
                              textareaRef.current?.focus()
                            }}
                            className="opacity-0 group-hover/user-line:opacity-100 p-1 text-white/80 hover:text-white hover:bg-white/20 rounded transition-all cursor-pointer shrink-0"
                            title="Sửa lại câu hỏi này"
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    ) : (
                      <MarkdownMessage content={msg.text} isBot={true} />
                    )}

                    {/* Audio & Copy buttons for bot response */}
                    {!isUser && msg.text && (
                      <div className="absolute bottom-2 right-2 flex items-center gap-1 opacity-80 group-hover:opacity-100 transition-opacity">
                        <button
                          onClick={() => handleToggleSpeak(msg.text, index)}
                          className={`p-1 rounded-md transition-colors cursor-pointer ${
                            speakingIndex === index
                              ? 'bg-brand text-white animate-pulse shadow-xs'
                              : 'bg-white/80 dark:bg-slate-700/80 hover:bg-white dark:hover:bg-slate-700 text-ink-muted dark:text-slate-300 hover:text-brand dark:hover:text-cyan-400 shadow-xs'
                          }`}
                          title={speakingIndex === index ? 'Dừng phát âm thanh' : 'Nghe giọng đọc AI (Text-to-Speech)'}
                        >
                          {speakingIndex === index ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
                        </button>
                        <button
                          onClick={() => handleCopy(msg.text, index)}
                          className="p-1 rounded-md bg-white/80 dark:bg-slate-700/80 hover:bg-white dark:hover:bg-slate-700 text-ink-muted dark:text-slate-300 hover:text-brand dark:hover:text-cyan-400 shadow-xs cursor-pointer"
                          title="Sao chép nội dung"
                        >
                          {copiedIndex === index ? <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Timestamp */}
                  <span className="text-[10px] text-ink-faint dark:text-slate-400 mt-1 px-1">
                    {msg.timestamp || ''}
                  </span>
                </div>
              </motion.div>
            )
          })}

          {/* Typing Indicator */}
          {loading && (
            <motion.div
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex items-center gap-3"
            >
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-cyan-500 to-indigo-600 text-white shadow-sm">
                <Bot className="h-4 w-4" />
              </div>
              <div className="rounded-2xl rounded-tl-none bg-surface-100 dark:bg-slate-800 border border-surface-200 dark:border-slate-700 px-4 py-3">
                <div className="flex items-center gap-1.5">
                  <span className="h-2 w-2 rounded-full bg-cyan-500 animate-bounce" style={{ animationDelay: '0ms' }} />
                  <span className="h-2 w-2 rounded-full bg-cyan-500 animate-bounce" style={{ animationDelay: '150ms' }} />
                  <span className="h-2 w-2 rounded-full bg-cyan-500 animate-bounce" style={{ animationDelay: '300ms' }} />
                  <span className="text-xs text-ink-muted dark:text-slate-300 ml-2 font-medium">AI đang xử lý thông tin...</span>
                </div>
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Quick prompt suggestions */}
        <div className="px-5 py-3 border-t border-surface-100 dark:border-slate-800 bg-surface-50/50 dark:bg-slate-900/60 flex items-center gap-2 overflow-x-auto no-scrollbar">
          <span className="text-[11px] font-bold text-ink-muted dark:text-slate-400 shrink-0 flex items-center gap-1">
            <Sparkles className="h-3 w-3 text-brand dark:text-cyan-400" /> Gợi ý:
          </span>
          {QUICK_PROMPTS.map((prompt, idx) => {
            const PromptIcon = prompt.icon
            return (
              <button
                key={idx}
                onClick={() => handleSend(prompt.query)}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-full border border-surface-200 dark:border-slate-700 bg-white dark:bg-slate-800 px-3 py-1 text-xs text-ink dark:text-slate-200 font-medium hover:border-brand hover:text-brand dark:hover:border-cyan-400 dark:hover:text-cyan-400 hover:shadow-xs transition-all shrink-0 cursor-pointer disabled:opacity-50"
              >
                <PromptIcon className="h-3 w-3 text-brand dark:text-cyan-400" />
                <span>{prompt.label}</span>
              </button>
            )
          })}
        </div>

        {/* Chat input box */}
        <div className="p-4 border-t border-surface-200 dark:border-slate-800 bg-white dark:bg-slate-900">
          {selectedImage && (
            <div className="relative mb-2.5 inline-flex items-center gap-2 p-1.5 pr-3 rounded-xl bg-surface-100 dark:bg-slate-800 border border-surface-200 dark:border-slate-700">
              <img src={selectedImage} alt="Preview" className="h-11 w-11 object-cover rounded-lg border border-surface-300 dark:border-slate-600" />
              <span className="text-xs text-ink dark:text-slate-200 font-medium truncate max-w-[200px]">Ảnh linh kiện đính kèm</span>
              <button
                type="button"
                onClick={() => setSelectedImage(null)}
                className="p-1 rounded-full hover:bg-surface-200 dark:hover:bg-slate-700 text-ink-muted hover:text-rose-500 cursor-pointer"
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

          {isListening && (
            <div className="flex items-center gap-2 mb-2 px-3 py-1.5 rounded-lg bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 text-rose-600 dark:text-rose-400 text-xs animate-pulse">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-rose-500" />
              </span>
              <span className="font-medium">Đang lắng nghe giọng nói tiếng Việt của bạn... Hãy nói câu hỏi</span>
            </div>
          )}
          <form
            onSubmit={(e) => {
              e.preventDefault()
              handleSend()
            }}
            className="flex items-center gap-3 relative"
          >
            <textarea
              ref={textareaRef}
              rows={1}
              value={question}
              onPaste={handlePaste}
              onChange={e => setQuestion(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={isListening ? 'Đang thu âm giọng nói...' : 'Nhập câu hỏi, bấm micro hoặc gửi ảnh linh kiện... (Nhấn Enter để gửi)'}
              className="input pr-32 py-3 resize-none text-base sm:text-sm leading-normal max-h-32"
            />

            <div className="absolute right-2 flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className={`flex h-9 w-9 items-center justify-center rounded-xl transition-all cursor-pointer ${
                  selectedImage
                    ? 'bg-brand text-white shadow-xs'
                    : 'bg-surface-100 hover:bg-surface-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-ink-muted dark:text-slate-300 hover:text-brand dark:hover:text-cyan-400'
                }`}
                title="Gửi ảnh linh kiện để AI đọc thông số (hoặc dán Ctrl+V)"
              >
                <ImageIcon className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={toggleListening}
                className={`flex h-9 w-9 items-center justify-center rounded-xl transition-all cursor-pointer ${
                  isListening
                    ? 'bg-rose-500 text-white animate-pulse shadow-md shadow-rose-500/30 ring-2 ring-rose-400'
                    : 'bg-surface-100 hover:bg-surface-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-ink-muted dark:text-slate-300 hover:text-brand dark:hover:text-cyan-400'
                }`}
                title={isListening ? 'Đang ghi âm (bấm để dừng)' : 'Nói câu hỏi qua Micro (Speech-to-Text)'}
              >
                {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
              </button>
              {loading ? (
                <button
                  type="button"
                  onClick={handleStop}
                  className="flex h-9 px-3 items-center gap-1.5 justify-center rounded-xl bg-rose-600 text-white shadow-md hover:bg-rose-700 transition-all cursor-pointer animate-pulse"
                  title="Dừng phản hồi và sửa lại câu hỏi (Esc)"
                >
                  <Square className="h-3.5 w-3.5 fill-current" />
                  <span className="text-xs font-semibold">Dừng</span>
                </button>
              ) : (
                <button
                  type="submit"
                  disabled={!question.trim() && !selectedImage}
                  className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand text-white shadow-brand-md hover:bg-brand-700 disabled:opacity-40 disabled:hover:bg-brand transition-all cursor-pointer"
                  title="Gửi câu hỏi"
                >
                  <SendHorizontal className="h-4 w-4" />
                </button>
              )}
            </div>
          </form>
          <div className="flex items-center justify-between text-[11px] text-ink-faint dark:text-slate-400 mt-2 px-1">
            <span>Mẹo: Nhấn Enter để gửi câu hỏi, Shift + Enter để xuống dòng</span>
            <span>AI BUILD Engine v2.0</span>
          </div>
        </div>
      </div>
    </div>
  )
}
