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
import { extractProductsFromMarkdown, searchProductSmart } from '../components/ChatWidget/MarkdownMessage.jsx'

function isAddToCartConfirmation(rawText) {
  const t = (rawText || '').trim().toLowerCase().replace(/[!?.~,]+$/g, '').trim()
  if (!t || t.length > 60) return false
  const exactYes = [
    'có', 'co', 'có ạ', 'có nhé', 'có nha', 'có đi', 'có luôn', 'có chứ',
    'có thêm vào giỏ', 'có thêm vào giỏ đi', 'có thêm vào giỏ hàng', 'thêm vào giỏ đi',
    'thêm vào giỏ', 'thêm vào giỏ hàng', 'thêm vào giỏ giúp tôi', 'thêm vào giỏ giúp mình',
    'thêm giúp tôi', 'thêm giúp mình', 'thêm ngay đi', 'bỏ vào giỏ đi', 'cho vào giỏ đi',
    'ok', 'oke', 'okay', 'okie', 'ok luôn', 'ok bạn', 'oke bạn', 'ok nhé',
    'ừ', 'uh', 'uhm', 'vâng', 'dạ', 'dạ có', 'đồng ý', 'được', 'được nhé',
    'yes', 'yep', 'yeah', 'sure', 'chốt', 'chốt đi', 'chốt luôn',
  ]
  if (exactYes.includes(t)) return true
  const cartPhrases = [
    'thêm vào giỏ', 'them vao gio', 'thêm giỏ', 'cho vào giỏ', 'bỏ vào giỏ',
    'thêm giúp mình', 'thêm giúp tôi', 'thêm giúp em', 'thêm đi', 'thêm hết',
    'thêm tất cả', 'mua hết', 'đặt hết', 'add vào giỏ', 'add giỏ',
  ]
  return cartPhrases.some((p) => t.includes(p))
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

  // Lắng nghe thay đổi đăng nhập / đăng xuất để xóa sạch dữ liệu chat
  useEffect(() => {
    const currentId = user?.id || null
    if (prevUserIdRef.current !== currentId) {
      clearAllChat()
      if (currentId) {
        refreshSessions()
      }
      prevUserIdRef.current = currentId
    }
  }, [user?.id, clearAllChat, refreshSessions])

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
   * Xóa một đoạn chat trong lịch sử
   */
  const removeSession = useCallback(async (sessionId) => {
    try {
      await deleteChatSession(sessionId)
    } catch {}
    setSessions(prev => prev.filter(s => s.id !== sessionId))
    if (activeSessionId === sessionId) {
      createNewSession()
    }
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

    // Kiểm tra nếu khách đồng ý thêm các sản phẩm AI vừa tư vấn vào giỏ hàng
    if (!imageBase64 && isAddToCartConfirmation(text)) {
      const lastBotMsg = [...messages].reverse().find((m) => m.role === 'bot' && m.text)
      const pendingProducts = lastBotMsg ? extractProductsFromMarkdown(lastBotMsg.text) : []
      if (pendingProducts.length > 0) {
        setLoading(true)
        setMessages((prev) => [...prev, { role: 'user', text }])
        let addedCount = 0
        try {
          for (const prod of pendingProducts) {
            const target = await searchProductSmart(prod)
            const rawN = (prod.rawName || prod.name || '').toLowerCase()
            const mQty = rawN.match(/^(?:(\d+)\s*[xX*]|\((\d+)\s*[xX*]\))/)
            const qty = prod.quantity || (mQty ? (parseInt(mQty[1] || mQty[2], 10) || 1) : 1)
            if (target && target.id) {
              addToCart(target, qty)
            } else {
              addToCart({
                id: prod.sku && prod.sku !== 'Chính hãng' ? prod.sku : prod.id,
                name: prod.name,
                sku: prod.sku,
                price: prod.price || 0,
                category: prod.category || 'linhkien',
                imageUrls: [],
              }, qty)
            }
            addedCount += qty
          }
          addToast?.(`Đã thêm ${addedCount} sản phẩm vào giỏ hàng!`, 'success')
          const confirmText =
            `Dạ mình đã thêm **${addedCount} sản phẩm** vào giỏ hàng giúp bạn rồi nhé! ` +
            `Bạn có thể nhấn [Xem giỏ hàng](/cart) hoặc [Thanh toán ngay](/checkout) bất cứ lúc nào ạ.`
          setMessages((prev) => [...prev, { role: 'bot', text: confirmText }])
        } catch (err) {
          console.warn('Conversational add-to-cart error:', err)
          setMessages((prev) => [
            ...prev,
            { role: 'bot', text: 'Dạ có chút trục trặc khi thêm giỏ hàng tự động, bạn vui lòng bấm nút **Thêm tất cả** ngay trên bảng giúp mình nhé!' },
          ])
        } finally {
          setLoading(false)
        }
        return
      }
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

          setMessages((prev) => {
            const next = [...prev]
            if (next.length > 0 && next[next.length - 1].role === 'bot') {
              next[next.length - 1] = { role: 'bot', text: safeText }
            }
            return next
          })
        },
        { signal: controller.signal, sessionId: curSessionId, image: imageBase64 }
      )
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
