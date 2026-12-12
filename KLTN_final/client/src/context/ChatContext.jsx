import React, { createContext, useContext, useState, useEffect, useRef, useCallback } from 'react'
import {
  streamChatbot,
  getChatSessions,
  getChatSession,
  saveChatSession,
  deleteChatSession
} from '../services/chatbot.service.js'
import { stopSpeaking } from '../utils/voiceAssistant.js'
import { useAuth } from './AuthContext.jsx'
import { useCart } from './CartContext.jsx'
import { useToast } from './ToastContext.jsx'
import { searchProductSmart } from '../components/ChatWidget/MarkdownMessage.jsx'

const CART_ACTION_REGEX = /<<<CART_ACTION:([\s\S]*?)>>>/

function stripCartActionMarker(text) {
  if (!text) return ''
  return text.replace(/<<<CART_ACTION:[\s\S]*?(?:>>>|$)/g, '').trimEnd()
}

const ChatContext = createContext(null)

const STORAGE_KEY_MESSAGES = 'techshop_chat_messages'
const STORAGE_KEY_OPEN = 'techshop_chat_open'
const STORAGE_KEY_SESSION_ID = 'techshop_chat_session_id'

export const DEFAULT_WELCOME_MESSAGE = {
  role: 'bot',
  text: 'Xin chào! Tôi là trợ lý AI của AI Build 👋\nBạn cần tư vấn laptop, ráp cấu hình PC hay phụ kiện (chuột, phím, tai nghe, màn hình...) nào?'
}

export function ChatProvider({ children }) {
  const { user } = useAuth()
  const { add: addToCart } = useCart()
  const { addToast } = useToast()
  const prevUserIdRef = useRef(user?.id)

  // Mặc định đóng khi mới tải trang (không tự pop-up đè lên nội dung web)
  const [open, setOpen] = useState(false)

  const [activeSessionId, setActiveSessionId] = useState(() => {
    try {
      return localStorage.getItem(STORAGE_KEY_SESSION_ID) || null
    } catch {
      return null
    }
  })

  const [sessions, setSessions] = useState([])
  const [editingQuestion, setEditingQuestion] = useState(null)
  const [loading, setLoading] = useState(false)

  const isStreamingRef = useRef(false)
  const abortControllerRef = useRef(null)
  const lastQuestionRef = useRef('')

  const [messages, setMessages] = useState(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY_MESSAGES)
      if (saved) {
        let parsed = JSON.parse(saved)
        if (Array.isArray(parsed) && parsed.length > 0) {
          if (parsed[parsed.length - 1]?.role === 'bot' && !parsed[parsed.length - 1]?.text) {
            parsed = parsed.slice(0, -1)
          }
          parsed = parsed.map((m) => {
            const raw = typeof m?.text === 'string' ? m.text : String(m?.text || '')
            const safe = typeof raw.toWellFormed === 'function' ? raw.toWellFormed() : raw.replace(/[\uD800-\uDFFF]/g, '')
            return { ...m, text: safe }
          })
          return parsed.length > 0 ? parsed : [DEFAULT_WELCOME_MESSAGE]
        }
      }
    } catch (e) {
      console.warn('Cannot load saved chat history:', e)
    }
    return [DEFAULT_WELCOME_MESSAGE]
  })

  /**
   * Bấm DỪNG phản hồi ngay lập tức (Stop Generation)
   */
  const stopGenerating = useCallback(() => {
    if (abortControllerRef.current) {
      try {
        abortControllerRef.current.abort()
      } catch {}
      abortControllerRef.current = null
    }

    stopSpeaking()
    isStreamingRef.current = false
    setLoading(false)

    // Nếu vừa có câu hỏi gửi đi, cho phép đưa lại vào ô nhập liệu để sửa
    if (lastQuestionRef.current) {
      setEditingQuestion(lastQuestionRef.current)
    }
  }, [])

  /**
   * Xóa toàn bộ tin nhắn & lịch sử phiên chat (Dùng khi Đăng xuất hoặc đổi tài khoản)
   */
  const clearAllChat = useCallback(() => {
    if (abortControllerRef.current) {
      try {
        abortControllerRef.current.abort()
      } catch {}
      abortControllerRef.current = null
    }
    stopSpeaking()
    isStreamingRef.current = false
    setLoading(false)
    const fresh = [DEFAULT_WELCOME_MESSAGE]
    setMessages(fresh)
    setActiveSessionId(null)
    setSessions([])
    setEditingQuestion(null)
    lastQuestionRef.current = ''
    try {
      localStorage.removeItem(STORAGE_KEY_MESSAGES)
      localStorage.removeItem(STORAGE_KEY_SESSION_ID)
    } catch {}
  }, [])

  // Tải danh sách phiên chat nếu user đã đăng nhập
  const refreshSessions = useCallback(async () => {
    const token = localStorage.getItem('token')
    if (!token) {
      setSessions([])
      return
    }
    try {
      const list = await getChatSessions()
      if (Array.isArray(list)) {
        setSessions(list)
      } else {
        setSessions([])
      }
    } catch (e) {
      console.warn('Cannot load chat sessions:', e)
      setSessions([])
    }
  }, [])

  useEffect(() => {
    refreshSessions()
  }, [refreshSessions])

  const messagesRef = useRef(messages)
  useEffect(() => {
    messagesRef.current = messages
  }, [messages])

  // Lắng nghe thay đổi đăng nhập / đăng xuất:
  // - Đăng xuất hoặc đổi sang tài khoản khác -> xóa sạch lịch sử cũ để bảo mật
  // - Đăng nhập từ trạng thái Khách (Guest -> User) -> GIỮ NGUYÊN đoạn chat đang tư vấn và tự lưu vào tài khoản
  useEffect(() => {
    const prevId = prevUserIdRef.current || null
    const currentId = user?.id || null
    if (prevId !== currentId) {
      if (prevId && !currentId) {
        // Đăng xuất
        clearAllChat()
      } else if (prevId && currentId && prevId !== currentId) {
        // Đổi sang tài khoản khác
        clearAllChat()
        refreshSessions()
      } else if (!prevId && currentId) {
        // Khách vừa đăng nhập -> giữ nguyên đoạn chat đang có (VD: bấm Xem mô hình 3D rồi đăng nhập)
        const guestMsgs = messagesRef.current || []
        if (guestMsgs.length > 1) {
          const firstUserMsg = guestMsgs.find(m => m.role === 'user' && m.text)
          const title = firstUserMsg ? String(firstUserMsg.text).slice(0, 60) : 'Tư vấn cấu hình PC'
          saveChatSession({
            session_id: activeSessionId || undefined,
            title,
            messages: guestMsgs,
          })
            .then((saved) => {
              if (saved?.id) setActiveSessionId(saved.id)
              refreshSessions()
            })
            .catch(() => {
              refreshSessions()
            })
        } else {
          refreshSessions()
        }
      }
      prevUserIdRef.current = currentId
    }
  }, [user?.id, activeSessionId, clearAllChat, refreshSessions])

  // Lắng nghe sự kiện đăng xuất tức thời
  useEffect(() => {
    const handleLogout = () => {
      clearAllChat()
    }
    window.addEventListener('auth:logout', handleLogout)
    return () => window.removeEventListener('auth:logout', handleLogout)
  }, [clearAllChat])

  // Lưu activeSessionId vào localStorage
  useEffect(() => {
    try {
      if (activeSessionId) {
        localStorage.setItem(STORAGE_KEY_SESSION_ID, activeSessionId)
      } else {
        localStorage.removeItem(STORAGE_KEY_SESSION_ID)
      }
    } catch {}
  }, [activeSessionId])

  // Lưu lịch sử tin nhắn vào localStorage và đồng bộ lên server nếu có phiên
  useEffect(() => {
    try {
      if (messages.length > 1 || (messages[0] && messages[0].text !== DEFAULT_WELCOME_MESSAGE.text)) {
        localStorage.setItem(STORAGE_KEY_MESSAGES, JSON.stringify(messages))
      } else {
        localStorage.removeItem(STORAGE_KEY_MESSAGES)
      }
    } catch (e) {
      console.warn('Cannot persist messages to localStorage:', e)
    }

    // Tự động lưu phiên vào backend khi có phiên đang mở và người dùng đã đăng nhập
    const token = localStorage.getItem('token')
    if (token && activeSessionId && messages.length > 1) {
      const firstUserMsg = messages.find(m => m.role === 'user')
      const title = firstUserMsg ? firstUserMsg.text.slice(0, 48) : 'Tư vấn phần cứng'
      saveChatSession({
        id: activeSessionId,
        title,
        messages
      }).catch(() => {})
    }
  }, [messages, activeSessionId])

  // Lưu trạng thái đóng/mở
  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY_OPEN, String(open))
    } catch (e) {
      console.warn('Cannot persist open state to localStorage:', e)
    }
  }, [open])

  /**
   * Bắt đầu một đoạn chat mới (+ New Chat)
   */
  const createNewSession = useCallback(() => {
    stopGenerating()
    const newId = `session_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`
    setActiveSessionId(newId)
    const fresh = [DEFAULT_WELCOME_MESSAGE]
    setMessages(fresh)
    setEditingQuestion(null)
    try {
      localStorage.setItem(STORAGE_KEY_MESSAGES, JSON.stringify(fresh))
    } catch {}
  }, [stopGenerating])

  /**
   * Chuyển sang một đoạn chat cũ trong lịch sử
   */
  const switchSession = useCallback(async (sessionId) => {
    if (sessionId === activeSessionId) return
    stopGenerating()
    try {
      const session = await getChatSession(sessionId)
      if (session && Array.isArray(session.messages)) {
        setActiveSessionId(sessionId)
        setMessages(session.messages.length > 0 ? session.messages : [DEFAULT_WELCOME_MESSAGE])
        return
      }
    } catch (e) {
      console.warn('Cannot load session:', e)
    }

    // Nếu không tìm thấy trên server, tìm trong danh sách local
    const found = sessions.find(s => s.id === sessionId)
    if (found && Array.isArray(found.messages)) {
      setActiveSessionId(sessionId)
      setMessages(found.messages)
    }
  }, [activeSessionId, sessions, stopGenerating])

  /**
   * Xóa một đoạn chat trong lịch sử (Optimistic UI — phản hồi tức thì 0ms, đồng bộ xóa nền lên server)
   */
  const removeSession = useCallback((sessionId) => {
    setSessions(prev => prev.filter(s => s.id !== sessionId))
    if (activeSessionId === sessionId) {
      createNewSession()
    }
    deleteChatSession(sessionId).catch(() => {})
  }, [activeSessionId, createNewSession])

  /**
   * Gửi tin nhắn và nhận stream (hỗ trợ kèm ảnh linh kiện imageBase64)
   */
  const sendMessage = async (content, imageBase64 = null) => {
    let text = (content || '').trim()
    if (!text && !imageBase64) return
    if (loading || isStreamingRef.current) return

    if (!text && imageBase64) {
      text = 'Xem và thẩm định giúp tôi hình ảnh này'
    }

    // Đảm bảo có session_id
    let curSessionId = activeSessionId
    if (!curSessionId) {
      curSessionId = `session_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`
      setActiveSessionId(curSessionId)
    }

    lastQuestionRef.current = text
    setEditingQuestion(null)

    // Khởi tạo AbortController mới
    const controller = new AbortController()
    abortControllerRef.current = controller

    isStreamingRef.current = true
    setLoading(true)

    setMessages((prev) => [
      ...prev,
      { role: 'user', text, image: imageBase64 },
      { role: 'bot', text: '' },
    ])

    let accumulatedText = ''

    try {
      await streamChatbot(
        text,
        (chunk) => {
          accumulatedText += chunk
          const safeText = typeof accumulatedText.toWellFormed === 'function'
            ? accumulatedText.toWellFormed()
            : accumulatedText.replace(/[\uD800-\uDFFF]/g, '')
          const visibleText = stripCartActionMarker(safeText)

          setMessages((prev) => {
            const next = [...prev]
            if (next.length > 0 && next[next.length - 1].role === 'bot') {
              next[next.length - 1] = { role: 'bot', text: visibleText }
            }
            return next
          })
        },
        { signal: controller.signal, sessionId: curSessionId, image: imageBase64 }
      )

      // Thực thi Structured Action [[CART_ACTION:...]] do Backend AI trả về (tổng quát cho mọi cách nói tự nhiên)
      const actionMatch = accumulatedText.match(CART_ACTION_REGEX)
      if (actionMatch && actionMatch[1]) {
        try {
          const itemsToAdd = JSON.parse(actionMatch[1])
          if (Array.isArray(itemsToAdd) && itemsToAdd.length > 0) {
            let addedCount = 0
            for (const prod of itemsToAdd) {
              const target = await searchProductSmart(prod)
              const qty = Math.max(1, Number(prod.quantity || 1))
              if (target && target.id) {
                addToCart(target, qty)
              } else {
                addToCart({
                  id: prod.sku || `prod_${Date.now()}_${addedCount}`,
                  name: prod.name,
                  sku: prod.sku || '',
                  price: Number(prod.price || 0),
                  category: prod.category || 'linhkien',
                  imageUrls: [],
                }, qty)
              }
              addedCount += qty
            }
            if (addedCount > 0) {
              addToast?.(`Đã thêm ${addedCount} sản phẩm vào giỏ hàng!`, 'success')
            }
          }
        } catch (cartErr) {
          console.warn('Structured CART_ACTION execution error:', cartErr)
        }
      }
    } catch (error) {
      if (controller.signal.aborted) {
        // Chủ động dừng, giữ nguyên những gì đã sinh ra
        return
      }
      console.error('Chat stream error:', error)
      setMessages((prev) => {
        const next = [...prev]
        const fallbackText = accumulatedText
          ? accumulatedText + '\n\n*(Quá trình tải câu trả lời bị dừng)*'
          : 'Hiện không thể kết nối tới máy chủ AI. Bạn vui lòng thử lại nhé!'
        if (next.length > 0 && next[next.length - 1].role === 'bot') {
          next[next.length - 1] = { role: 'bot', text: fallbackText }
        }
        return next
      })
    } finally {
      isStreamingRef.current = false
      setLoading(false)
      abortControllerRef.current = null
      refreshSessions()
    }
  }

  const resetChat = () => {
    stopGenerating()
    const fresh = [DEFAULT_WELCOME_MESSAGE]
    setMessages(fresh)
    try {
      localStorage.setItem(STORAGE_KEY_MESSAGES, JSON.stringify(fresh))
    } catch {}
  }

  return (
    <ChatContext.Provider
      value={{
        open,
        setOpen,
        messages,
        setMessages,
        loading,
        sendMessage,
        stopGenerating,
        resetChat,
        clearAllChat,
        editingQuestion,
        setEditingQuestion,
        activeSessionId,
        sessions,
        refreshSessions,
        createNewSession,
        switchSession,
        removeSession,
      }}
    >
      {children}
    </ChatContext.Provider>
  )
}

export function useChat() {
  const ctx = useContext(ChatContext)
  if (!ctx) {
    throw new Error('useChat must be used within a ChatProvider')
  }
  return ctx
}
