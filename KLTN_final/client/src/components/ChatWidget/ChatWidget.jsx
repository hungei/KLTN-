import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Bot, X, SendHorizontal, Sparkles, RefreshCw, MessageSquare,
  Maximize2, Minimize2, Mic, MicOff, Volume2, VolumeX,
  Square, Pencil, History, Plus, Trash2, ArrowLeft, Clock,
  Image as ImageIcon, Headphones, ExternalLink
} from 'lucide-react'
import { useChat } from '../../context/ChatContext.jsx'
import { useToast } from '../../context/ToastContext.jsx'
import { chatWindowVariants, chatBubble, staggerContainer } from '../../utils/motion.js'
import MarkdownMessage from './MarkdownMessage.jsx'
import {
  isSpeechRecognitionSupported,
  createSpeechRecognizer,
  speakVietnamese,
  stopSpeaking
} from '../../utils/voiceAssistant.js'

/* ── 3-dot typing indicator ── */
function TypingIndicator() {
  return (
    <div className="flex items-center gap-1.5 px-4 py-3 rounded-2xl bg-surface-100 w-fit">
      <span className="h-2 w-2 rounded-full bg-ink-faint animate-dot1 inline-block" />
      <span className="h-2 w-2 rounded-full bg-ink-faint animate-dot2 inline-block" />
      <span className="h-2 w-2 rounded-full bg-ink-faint animate-dot3 inline-block" />
    </div>
  )
}

/* ── Message bubble ── */
function MessageBubble({ message, isLast, isLoading, isSpeaking, onToggleSpeak, onEdit }) {
  const isUser = message.role === 'user'
  return (
    <motion.div
      variants={chatBubble}
      initial="hidden"
      animate="show"
      className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
    >
      {!isUser && (
        <div className="h-7 w-7 flex-shrink-0 flex items-center justify-center rounded-full bg-brand mr-2 mt-0.5 shadow-xs">
          <Sparkles className="h-3.5 w-3.5 text-white" />
        </div>
      )}
      <div
        className={`relative group/bubble ${isUser ? 'max-w-[84%]' : 'max-w-[90%]'} rounded-2xl px-3.5 py-2.5 text-[13.5px] leading-relaxed break-words shadow-xs
          ${isUser
            ? 'bg-brand text-white rounded-br-sm'
            : 'bg-slate-50 dark:bg-slate-800/95 text-slate-800 dark:text-slate-100 rounded-tl-sm border border-slate-200/80 dark:border-slate-700'
          }`}
      >
        {message.image && (
          <div className="mb-2.5 max-w-[220px] overflow-hidden rounded-xl border border-white/20 shadow-xs">
            <img src={message.image} alt="Linh kiện" className="h-auto w-full object-cover max-h-[180px]" />
          </div>
        )}
        {!isUser && message.text && !isLoading && (
          <button
            onClick={() => onToggleSpeak(message)}
            className={`absolute top-2.5 right-2.5 p-1 rounded-md transition-colors cursor-pointer ${
              isSpeaking
                ? 'bg-brand/10 text-brand ring-1 ring-brand/30 animate-pulse'
                : 'text-ink-faint hover:text-brand hover:bg-surface-100 opacity-60 hover:opacity-100'
            }`}
            title={isSpeaking ? 'Dừng phát âm thanh' : 'Nghe trợ lý đọc nội dung (Text-to-Speech)'}
          >
            {isSpeaking ? <VolumeX className="h-3.5 w-3.5 text-brand" /> : <Volume2 className="h-3.5 w-3.5" />}
          </button>
        )}
        {isLast && isLoading && !message.text ? (
          <TypingIndicator />
        ) : !message.text && !isLoading ? (
          <span className="text-amber-600 text-xs italic">
            ⚠️ Câu trả lời bị gián đoạn do chuyển trang. Bạn vui lòng gửi lại câu hỏi nhé!
          </span>
        ) : isUser ? (
          <div className="flex items-start justify-between gap-2 group/user-line">
            <span className="whitespace-pre-wrap break-words flex-1">{message.text}</span>
            {onEdit && (
              <button
                onClick={() => onEdit(message.text)}
                className="opacity-0 group-hover/user-line:opacity-100 p-1 text-white/80 hover:text-white hover:bg-white/20 rounded transition-all cursor-pointer shrink-0"
                title="Sửa lại câu hỏi này"
              >
                <Pencil className="h-3 w-3" />
              </button>
            )}
          </div>
        ) : (
          <div className="pr-4">
            <MarkdownMessage content={message.text} isBot={true} />
          </div>
        )}
      </div>
    </motion.div>
  )
}

const QUICK_PROMPTS = [
  'Laptop văn phòng dưới 15 triệu',
  'Build PC gaming 20 triệu',
  'So sánh i5 vs Ryzen 5',
]

export default function ChatWidget() {
  const location = useLocation()
  const navigate = useNavigate()
  const {
    open,
    setOpen,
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
    refreshSessions,
  } = useChat()
  const { addToast } = useToast()

  const [question, setQuestion] = useState('')
  const [selectedImage, setSelectedImage] = useState(null)
  const [showCallout, setShowCallout] = useState(() => {
    try {
      return sessionStorage.getItem('techshop_chat_callout_dismissed') !== 'true'
    } catch {
      return false
    }
  })
  const [isExpanded, setIsExpanded] = useState(false)
  const [isListening, setIsListening] = useState(false)
  const [speakingMsgId, setSpeakingMsgId] = useState(null)
  const [showHistory, setShowHistory] = useState(false)
  const [isMobileViewport, setIsMobileViewport] = useState(() => (typeof window !== 'undefined' ? window.innerWidth < 640 : false))
  const [visualViewportHeight, setVisualViewportHeight] = useState(null)
  const [visualViewportTop, setVisualViewportTop] = useState(0)

  const bottomRef = useRef(null)
  const lastMsgRef = useRef(null)
  const prevMsgCountRef = useRef(0)
  const inputRef = useRef(null)
  const scrollRef = useRef(null)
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

  // Tự động điền câu hỏi vào ô nhập liệu khi người dùng chọn Sửa hoặc Dừng
  useEffect(() => {
    if (editingQuestion) {
      setQuestion(editingQuestion)
      setEditingQuestion(null)
      setTimeout(() => {
        if (inputRef.current) {
          inputRef.current.focus()
          inputRef.current.style.height = 'auto'
          inputRef.current.style.height = `${Math.min(inputRef.current.scrollHeight, 112)}px`
        }
      }, 50)
    }
  }, [editingQuestion, setEditingQuestion])

  /* ── Smart auto-scroll: cuộn tới đầu câu trả lời mới của AI thay vì kéo tuột xuống đáy ── */
  useEffect(() => {
    if (!scrollRef.current) return
    const count = messages.length
    const lastMsg = count > 0 ? messages[count - 1] : null
    const isNewMessage = count !== prevMsgCountRef.current
    prevMsgCountRef.current = count

    if (isNewMessage && lastMsg?.role !== 'user' && lastMsgRef.current) {
      lastMsgRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' })
    } else if ((isNewMessage && lastMsg?.role === 'user') || (loading && lastMsg?.role === 'user')) {
      scrollRef.current.scrollTo({
        top: scrollRef.current.scrollHeight,
        behavior: 'smooth',
      })
    }
  }, [messages, loading])

  /* ── Focus input when opened (chỉ auto-focus trên desktop có chuột, tránh tự bật bàn phím ảo trên mobile) ── */
  useEffect(() => {
    if (!open) return
    const isDesktop = typeof window !== 'undefined'
      && window.matchMedia('(hover: hover) and (pointer: fine)').matches
      && window.innerWidth >= 768
    if (isDesktop) {
      const timer = setTimeout(() => inputRef.current?.focus(), 350)
      return () => clearTimeout(timer)
    }
  }, [open])

  /* ── Đồng bộ khung chat theo visualViewport trên mobile để không bị nhảy khung khi mở bàn phím ── */
  useEffect(() => {
    if (typeof window === 'undefined') return
    const updateViewport = () => {
      const mobile = window.innerWidth < 640
      setIsMobileViewport(mobile)
      if (mobile && open && window.visualViewport) {
        setVisualViewportHeight(Math.round(window.visualViewport.height))
        setVisualViewportTop(Math.round(window.visualViewport.offsetTop || 0))
      } else {
        setVisualViewportHeight(null)
        setVisualViewportTop(0)
      }
    }

    updateViewport()
    window.addEventListener('resize', updateViewport)
    const vv = window.visualViewport
    if (vv) {
      vv.addEventListener('resize', updateViewport)
      vv.addEventListener('scroll', updateViewport)
    }
    return () => {
      window.removeEventListener('resize', updateViewport)
      if (vv) {
        vv.removeEventListener('resize', updateViewport)
        vv.removeEventListener('scroll', updateViewport)
      }
    }
  }, [open])

  /* ── Khóa cuộn nền khi mở khung chat toàn màn hình trên mobile ── */
  useEffect(() => {
    if (!open || !isMobileViewport || typeof document === 'undefined') return
    const prevOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = prevOverflow
    }
  }, [open, isMobileViewport])

  /* ── Tự ẩn lời nhắc nổi sau 6 giây & hỗ trợ phím Esc để đóng cửa sổ chat ── */
  useEffect(() => {
    if (!showCallout || open) return
    const timer = setTimeout(() => {
      setShowCallout(false)
      try { sessionStorage.setItem('techshop_chat_callout_dismissed', 'true') } catch {}
    }, 6000)
    return () => clearTimeout(timer)
  }, [showCallout, open])

  useEffect(() => {
    if (!open) return
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setOpen(false)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [open, setOpen])

  /* ── Listen to external trigger ── */
  useEffect(() => {
    const handleOpenChat = () => setOpen(true)
    const handleCloseChat = () => setOpen(false)
    window.addEventListener('open-chat-widget', handleOpenChat)
    window.addEventListener('close-chat-widget', handleCloseChat)
    return () => {
      window.removeEventListener('open-chat-widget', handleOpenChat)
      window.removeEventListener('close-chat-widget', handleCloseChat)
    }
  }, [setOpen])

  // Tự động dừng thu âm và đọc thoại khi đóng hoặc unmount
  useEffect(() => {
    return () => {
      if (recognitionRef.current) {
        try { recognitionRef.current.stop() } catch {}
      }
      stopSpeaking()
    }
  }, [])

  // Ẩn popup chat widget khi người dùng đang ở trang chatbot toàn màn hình (chỉ return sau khi đã gọi toàn bộ hooks)
  const isFullChatPage = ['/chatbot', '/tu-van', '/tu-van-ai', '/ai-advisor', '/advisor'].includes(location.pathname)
  if (isFullChatPage) {
    return null
  }

  const toggleListening = () => {
    if (!isSpeechRecognitionSupported()) {
      addToast('Trình duyệt của bạn chưa hỗ trợ Voice. Bạn vui lòng sử dụng Google Chrome hoặc Microsoft Edge nhé!', 'warning')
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
          if (inputRef.current) {
            inputRef.current.style.height = 'auto'
            inputRef.current.style.height = `${Math.min(inputRef.current.scrollHeight, 112)}px`
          }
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

  const handleToggleSpeak = (msg) => {
    const msgId = msg.id || msg.text
    if (speakingMsgId === msgId) {
      stopSpeaking()
      setSpeakingMsgId(null)
      return
    }

    setSpeakingMsgId(msgId)
    const ok = speakVietnamese(msg.text, {
      onEnd: () => setSpeakingMsgId(null),
      onError: () => setSpeakingMsgId(null)
    })
    if (!ok) {
      setSpeakingMsgId(null)
    }
  }

  const handleSend = (text) => {
    if (isListening && recognitionRef.current) {
      try { recognitionRef.current.stop() } catch {}
      setIsListening(false)
    }
    stopSpeaking()
    setSpeakingMsgId(null)

    const content = (text || question).trim()
    if (!content && !selectedImage) return
    const imgToSend = selectedImage
    setQuestion('')
    setSelectedImage(null)
    if (inputRef.current) {
      inputRef.current.style.height = 'auto'
    }
    sendMessage(content, imgToSend)
  }

  const handleReset = () => {
    stopSpeaking()
    setSpeakingMsgId(null)
    resetChat()
  }

  return (
    <div
      className={
        open && isMobileViewport
          ? 'fixed inset-x-0 z-50 flex flex-col items-center px-2 py-2'
          : 'fixed bottom-3 right-3 sm:bottom-5 sm:right-5 z-50 flex flex-col items-end gap-2.5'
      }
      style={
        open && isMobileViewport
          ? {
              top: `${visualViewportTop}px`,
              height: visualViewportHeight ? `${visualViewportHeight}px` : '100dvh',
            }
          : undefined
      }
    >

      {/* ── Chat Window ── */}
      <AnimatePresence>
        {open && (
          <motion.div
            key="chat-window"
            id="chat-widget-window"
            variants={chatWindowVariants}
            initial="hidden"
            animate="show"
            exit="exit"
            className={`${
              isMobileViewport
                ? 'w-full h-full'
                : isExpanded
                  ? 'w-[min(94vw,780px)]'
                  : 'w-[min(94vw,460px)]'
            } overflow-hidden rounded-2xl bg-white dark:bg-slate-900
                       border border-surface-200/90 dark:border-slate-700/80 shadow-[0_20px_60px_-15px_rgba(15,23,42,0.32)] flex flex-col transition-all duration-200`}
            style={
              isMobileViewport
                ? { transformOrigin: 'bottom center' }
                : {
                    height: isExpanded ? 'min(calc(100dvh - 40px), 760px)' : 'min(calc(100dvh - 40px), 640px)',
                    maxHeight: 'calc(100dvh - 40px)',
                    transformOrigin: 'bottom right'
                  }
            }
          >
            {/* Header */}
            <div className="flex items-center justify-between px-4 py-3 border-b border-surface-100 dark:border-slate-800 bg-gradient-to-r from-surface-50 to-white dark:from-slate-900 dark:to-slate-900/95">
              <div className="flex items-center gap-2.5 min-w-0">
                <div className="relative flex-shrink-0">
                  <div className="h-8 w-8 flex items-center justify-center rounded-xl bg-brand shadow-sm">
                    <Bot className="h-4 w-4 text-white" />
                  </div>
                  <span className="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full bg-emerald-500 border-2 border-white dark:border-slate-900" />
                </div>
                <div className="min-w-0">
                  <p className="text-sm font-semibold text-ink truncate">Trợ lý AI Build</p>
                  <p className="text-[11px] text-ink-faint truncate">Tư vấn PC & linh kiện · Trực tuyến</p>
                </div>
              </div>
              <div className="flex items-center gap-1 flex-shrink-0">
                <button
                  onClick={() => {
                    const recentUserMsgs = (messages || [])
                      .filter(m => m.role === 'user' && m.text)
                      .slice(-2)
                      .map(m => `- ${m.text}`)
                      .join('\n')
                    setOpen(false)
                    navigate('/support?type=tu-van', {
                      state: { handoffContext: recentUserMsgs },
                    })
                  }}
                  className="inline-flex items-center gap-1 px-2 py-1.5 rounded-lg text-xs font-medium text-emerald-600 dark:text-emerald-400 hover:bg-emerald-50 dark:hover:bg-emerald-950/40 transition-colors"
                  title="Chuyển tiếp yêu cầu cho nhân viên hỗ trợ (Human Handoff)"
                >
                  <Headphones className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">Nhân viên</span>
                </button>
                <button
                  onClick={() => {
                    createNewSession()
                    setShowHistory(false)
                    addToast('Đã bắt đầu đoạn chat mới', 'info')
                  }}
                  className="inline-flex items-center gap-1 px-2 py-1.5 rounded-lg text-xs font-medium text-ink-muted hover:bg-surface-100 dark:hover:bg-slate-800 hover:text-brand transition-colors"
                  title="Tạo cuộc trò chuyện mới"
                >
                  <Plus className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">Mới</span>
                </button>
                <button
                  onClick={() => setShowHistory(v => !v)}
                  className={`p-1.5 rounded-lg transition-colors ${
                    showHistory
                      ? 'bg-brand/10 text-brand ring-1 ring-brand/30'
                      : 'text-ink-faint hover:bg-surface-100 dark:hover:bg-slate-800 hover:text-ink'
                  }`}
                  title={showHistory ? 'Trở lại cuộc trò chuyện' : 'Lịch sử chat'}
                >
                  <History className="h-4 w-4" />
                </button>
                {!isMobileViewport && (
                  <button
                    onClick={() => setIsExpanded(prev => !prev)}
                    className="p-1.5 rounded-lg text-ink-faint hover:bg-surface-100 dark:hover:bg-slate-800 hover:text-ink transition-colors"
                    title={isExpanded ? 'Thu nhỏ cửa sổ' : 'Mở rộng cửa sổ'}
                  >
                    {isExpanded ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
                  </button>
                )}
                <button
                  onClick={() => {
                    setOpen(false)
                    navigate('/chatbot')
                  }}
                  className="p-1.5 rounded-lg text-brand dark:text-cyan-400 hover:bg-brand/10 dark:hover:bg-cyan-950/40 transition-colors"
                  title="Mở trang Chat AI toàn màn hình (kiểu Gemini)"
                >
                  <ExternalLink className="h-4 w-4" />
                </button>
                <div className="w-px h-4 bg-surface-200 dark:bg-slate-700 mx-0.5" />
                <button
                  onClick={() => setOpen(false)}
                  className="p-1.5 rounded-lg text-ink-faint hover:bg-rose-50 dark:hover:bg-rose-950/40 hover:text-rose-600 transition-colors"
                  title="Đóng (Esc)"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>

            {/* Khung hiển thị Lịch sử phiên chat (Session History Drawer) */}
            {showHistory ? (
              <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-surface-50/50 dark:bg-slate-900/95">
                <div className="flex items-center justify-between pb-2 border-b border-surface-200 dark:border-slate-800">
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setShowHistory(false)}
                      className="p-1 rounded-md text-ink-muted hover:text-ink hover:bg-surface-100"
                      title="Quay lại chat"
                    >
                      <ArrowLeft className="h-4 w-4" />
                    </button>
                    <span className="text-xs font-bold text-ink uppercase tracking-wider">
                      Lịch sử tư vấn ({sessions.length})
                    </span>
                  </div>
                  <button
                    onClick={() => {
                      createNewSession()
                      setShowHistory(false)
                    }}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand text-white text-xs font-medium hover:bg-brand-700 transition-colors shadow-xs"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    <span>Đoạn chat mới</span>
                  </button>
                </div>

                {sessions.length === 0 ? (
                  <div className="py-12 text-center text-ink-muted text-xs space-y-2">
                    <Clock className="h-8 w-8 mx-auto text-ink-faint stroke-1" />
                    <p className="font-semibold text-ink">Chưa có phiên chat nào được lưu</p>
                    <p className="text-[11px] max-w-xs mx-auto text-ink-faint">
                      Đăng nhập tài khoản để tự động lưu lại các phiên tư vấn cấu hình và câu hỏi của bạn.
                    </p>
                  </div>
                ) : (
                  <div className="space-y-2">
                    {sessions.map((s) => {
                      const isActive = s.id === activeSessionId
                      return (
                        <div
                          key={s.id}
                          onClick={() => {
                            switchSession(s.id)
                            setShowHistory(false)
                          }}
                          className={`group/session flex items-center justify-between p-3 rounded-xl border transition-all cursor-pointer ${
                            isActive
                              ? 'bg-brand/5 dark:bg-brand/15 border-brand ring-1 ring-brand/20 shadow-xs'
                              : 'bg-white dark:bg-slate-800/90 border-surface-200 dark:border-slate-700 hover:border-brand/40 dark:hover:border-brand/60 hover:shadow-xs'
                          }`}
                        >
                          <div className="min-w-0 flex-1 pr-2">
                            <div className="flex items-center gap-2">
                              <p className={`text-xs font-semibold truncate ${isActive ? 'text-brand' : 'text-ink'}`}>
                                {s.title || 'Tư vấn phần cứng'}
                              </p>
                              {isActive && (
                                <span className="px-1.5 py-0.2 rounded text-[10px] bg-brand text-white font-medium shrink-0">
                                  Đang mở
                                </span>
                              )}
                            </div>
                            <p className="text-[10px] text-ink-faint mt-1 flex items-center gap-1">
                              <Clock className="h-3 w-3" />
                              <span>{s.updated_at ? new Date(s.updated_at).toLocaleDateString('vi-VN', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' }) : 'Vừa xong'}</span>
                              <span>· {s.messages?.length || 0} tin nhắn</span>
                            </p>
                          </div>
                          <button
                            onClick={(e) => {
                              e.stopPropagation()
                              removeSession(s.id)
                            }}
                            className="opacity-0 group-hover/session:opacity-100 p-1.5 text-ink-faint hover:text-red-600 hover:bg-red-50 rounded-lg transition-all"
                            title="Xóa đoạn chat này"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            ) : (
              /* Messages */
              <div
                ref={scrollRef}
                className="flex-1 overflow-y-auto px-4 py-4 space-y-3 scroll-smooth"
              >
                {messages.map((msg, i) => {
                  const isLast = i === messages.length - 1
                  return (
                    <div key={i} ref={isLast ? lastMsgRef : null}>
                      <MessageBubble
                        message={msg}
                        isLast={isLast}
                        isLoading={loading}
                        isSpeaking={speakingMsgId === (msg.id || msg.text)}
                        onToggleSpeak={handleToggleSpeak}
                        onEdit={(txt) => {
                          setQuestion(txt)
                          inputRef.current?.focus()
                        }}
                      />
                    </div>
                  )
                })}
                <div ref={bottomRef} />
              </div>
            )}

            {/* Quick prompts (shown only at start) */}
            {!showHistory && messages.length <= 1 && (
              <div className="px-4 pb-2 flex flex-wrap gap-1.5">
                {QUICK_PROMPTS.map((p) => (
                  <button
                    key={p}
                    onClick={() => handleSend(p)}
                    className="text-[11px] px-2.5 py-1 rounded-full bg-brand-50 text-brand
                               border border-brand-100 hover:bg-brand-100 transition-colors cursor-pointer"
                  >
                    {p}
                  </button>
                ))}
              </div>
            )}

            {/* Input */}
            <form
              onSubmit={(e) => { e.preventDefault(); handleSend() }}
              className="border-t border-surface-100 p-3"
            >
              {isListening && (
                <div className="flex items-center gap-2 mb-2 px-3 py-1.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-600 text-xs animate-pulse">
                  <span className="relative flex h-2 w-2">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-rose-400 opacity-75" />
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-rose-500" />
                  </span>
                  <span className="font-medium">Đang lắng nghe giọng nói tiếng Việt... Hãy nói câu hỏi của bạn</span>
                </div>
              )}
              {selectedImage && (
                <div className="relative mb-2 inline-flex items-center gap-2 p-1.5 pr-3 rounded-xl bg-surface-100 border border-surface-200">
                  <img src={selectedImage} alt="Preview" className="h-10 w-10 object-cover rounded-lg border border-surface-300" />
                  <span className="text-xs text-ink font-medium truncate max-w-[150px]">Ảnh linh kiện</span>
                  <button
                    type="button"
                    onClick={() => setSelectedImage(null)}
                    className="p-1 rounded-full hover:bg-surface-200 text-ink-muted hover:text-rose-500 cursor-pointer"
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
              <div className="flex items-end gap-2 rounded-xl border border-slate-200 dark:border-slate-700
                              bg-slate-50 dark:bg-slate-800 px-3 py-2 focus-within:border-brand focus-within:ring-2
                              focus-within:ring-brand-100 transition-all duration-200">
                <textarea
                  ref={inputRef}
                  rows={1}
                  onPaste={handlePaste}
                  className="min-w-0 flex-1 bg-transparent text-base sm:text-sm text-ink outline-none
                             placeholder:text-ink-faint resize-none max-h-28 overflow-y-auto leading-relaxed py-0.5"
                  value={question}
                  onChange={(e) => {
                    setQuestion(e.target.value)
                    e.target.style.height = 'auto'
                    e.target.style.height = `${Math.min(e.target.scrollHeight, 112)}px`
                  }}
                  placeholder={isListening ? 'Đang thu âm giọng nói...' : 'Nhập câu hỏi, bấm micro hoặc gửi ảnh linh kiện...'}
                  disabled={loading}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault()
                      handleSend()
                    }
                  }}
                />
                <motion.button
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className={`flex h-8 w-8 items-center justify-center rounded-lg transition-all flex-shrink-0 mb-0.5 cursor-pointer ${
                    selectedImage
                      ? 'bg-brand text-white shadow-xs'
                      : 'bg-surface-200/70 dark:bg-slate-700/80 text-ink-muted hover:bg-surface-200 dark:hover:bg-slate-700 hover:text-brand'
                  }`}
                  title="Gửi ảnh linh kiện để AI đọc thông số (hoặc bấm Ctrl+V)"
                >
                  <ImageIcon className="h-4 w-4" />
                </motion.button>
                <motion.button
                  whileHover={{ scale: 1.05 }}
                  whileTap={{ scale: 0.95 }}
                  type="button"
                  onClick={toggleListening}
                  className={`flex h-8 w-8 items-center justify-center rounded-lg transition-all flex-shrink-0 mb-0.5 cursor-pointer ${
                    isListening
                      ? 'bg-rose-500 text-white animate-pulse shadow-md shadow-rose-500/30 ring-2 ring-rose-400'
                      : 'bg-surface-200/70 dark:bg-slate-700/80 text-ink-muted hover:bg-surface-200 dark:hover:bg-slate-700 hover:text-brand'
                  }`}
                  title={isListening ? 'Đang ghi âm (bấm để dừng)' : 'Nói câu hỏi qua Micro (Speech-to-Text)'}
                >
                  {isListening ? <MicOff className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                </motion.button>
                {loading ? (
                  <motion.button
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                    type="button"
                    onClick={stopGenerating}
                    className="flex h-8 px-2.5 items-center gap-1 justify-center rounded-lg bg-rose-600
                               text-white transition-all hover:bg-rose-700 flex-shrink-0 mb-0.5 cursor-pointer shadow-sm animate-pulse"
                    title="Dừng phản hồi và sửa lại câu hỏi"
                  >
                    <Square className="h-3 w-3 fill-current" />
                    <span className="text-[11px] font-semibold">Dừng</span>
                  </motion.button>
                ) : (
                  <motion.button
                    whileHover={{ scale: 1.05 }}
                    whileTap={{  scale: 0.95 }}
                    type="submit"
                    disabled={!question.trim() && !selectedImage}
                    className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand
                               text-white transition-all disabled:opacity-40 disabled:cursor-not-allowed
                               hover:bg-brand-700 flex-shrink-0 mb-0.5 cursor-pointer"
                    title="Gửi tin nhắn"
                  >
                    <SendHorizontal className="h-3.5 w-3.5" />
                  </motion.button>
                )}
              </div>
            </form>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Callout Badge gọn nhẹ (tự ẩn sau 6s & nhớ trong phiên) ── */}
      <AnimatePresence>
        {!open && showCallout && (
          <motion.div
            initial={{ opacity: 0, y: 10, scale: 0.94 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.92 }}
            transition={{ duration: 0.2 }}
            onClick={() => {
              setOpen(true)
              setShowCallout(false)
              try { sessionStorage.setItem('techshop_chat_callout_dismissed', 'true') } catch {}
            }}
            className="flex items-center gap-2.5 px-3.5 py-2 rounded-full bg-white dark:bg-slate-900
                       border border-surface-200 dark:border-slate-700 shadow-lg hover:border-brand/50
                       transition-all cursor-pointer max-w-[260px] select-none"
          >
            <span className="h-2 w-2 rounded-full bg-emerald-500 flex-shrink-0" />
            <span className="text-xs text-ink font-medium truncate">
              Cần tư vấn PC? Chat AI ngay!
            </span>
            <button
              onClick={(e) => {
                e.stopPropagation()
                setShowCallout(false)
                try { sessionStorage.setItem('techshop_chat_callout_dismissed', 'true') } catch {}
              }}
              className="p-0.5 rounded-full text-ink-faint hover:text-ink hover:bg-surface-100 transition-colors flex-shrink-0"
              title="Đóng lời nhắc"
            >
              <X className="h-3 w-3" />
            </button>
          </motion.div>
        )}
      </AnimatePresence>

      {/* ── Launcher Button (chỉ hiện khi cửa sổ chat đang đóng để không chiếm chỗ dưới đáy) ── */}
      {!open && (
      <div className="relative group">
        <motion.button
          type="button"
          onClick={() => {
            setOpen(true)
            setShowCallout(false)
            try { sessionStorage.setItem('techshop_chat_callout_dismissed', 'true') } catch {}
          }}
          whileHover={{ scale: 1.06 }}
          whileTap={{ scale: 0.94 }}
          className="relative z-10 flex h-12 w-12 sm:h-14 sm:w-14 items-center justify-center rounded-full
                     bg-gradient-to-tr from-brand-700 via-brand to-brand-500 text-white shadow-xl shadow-brand/35
                     transition-shadow hover:shadow-2xl hover:shadow-brand/50 cursor-pointer"
          title="Mở trợ lý tư vấn AI"
          aria-label="Mở chat AI"
          aria-expanded={false}
        >
          <Bot className="h-6 w-6" />
        </motion.button>
      </div>
      )}
    </div>
  )
}