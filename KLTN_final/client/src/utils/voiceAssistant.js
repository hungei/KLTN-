/**
 * Voice Assistant Utilities (Speech-to-Text & Text-to-Speech)
 * Sử dụng Web Speech API chuẩn trình duyệt (Hỗ trợ tiếng Việt vi-VN, 100% miễn phí, không phụ thuộc bên thứ 3)
 */

export function isSpeechRecognitionSupported() {
  if (typeof window === 'undefined') return false
  return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition)
}

export function isSpeechSynthesisSupported() {
  if (typeof window === 'undefined') return false
  return Boolean(window.speechSynthesis)
}

/**
 * Khởi tạo bộ nhận diện giọng nói tiếng Việt
 */
export function createSpeechRecognizer({ onResult, onError, onEnd, onStart }) {
  if (!isSpeechRecognitionSupported()) {
    return null
  }

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
  const recognition = new SpeechRecognition()

  recognition.lang = 'vi-VN'
  recognition.interimResults = true
  recognition.continuous = false
  recognition.maxAlternatives = 1

  recognition.onstart = () => {
    if (onStart) onStart()
  }

  recognition.onresult = (event) => {
    let transcript = ''
    for (let i = event.resultIndex; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript
    }
    const isFinal = Boolean(event.results[0] && event.results[0].isFinal)
    if (onResult) {
      onResult(transcript, isFinal)
    }
  }

  recognition.onerror = (event) => {
    console.warn('[SpeechRecognition] Error:', event.error)
    if (onError) onError(event.error)
  }

  recognition.onend = () => {
    if (onEnd) onEnd()
  }

  return recognition
}

/**
 * Làm sạch văn bản Markdown trước khi chuyển sang giọng đọc
 * - Loại bỏ bảng số liệu rườm rà (|...|)
 * - Loại bỏ ký tự markdown (*, #, `)
 * - Chuyển đổi từ viết tắt thông dụng sang tiếng Việt tự nhiên
 */
export function cleanMarkdownForSpeech(markdown) {
  if (!markdown || typeof markdown !== 'string') return ''

  let text = markdown
    // Loại bỏ khối code
    .replace(/```[\s\S]*?```/g, '')
    // Loại bỏ bảng markdown
    .replace(/\|[^\n]+\|/g, '')
    // Loại bỏ hình ảnh và liên kết
    .replace(/!\[.*?\]\(.*?\)/g, '')
    .replace(/\[([^\]]+)\]\([^\)]+\)/g, '$1')
    // Loại bỏ tiêu đề markdown (###)
    .replace(/^#+\s+/gm, '')
    // Loại bỏ định dạng đậm/nghiêng/gạch
    .replace(/[\*_~`]/g, '')
    // Loại bỏ emoji
    .replace(/[\u{1F300}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/gu, '')
    // Thay thế từ viết tắt phần cứng & đơn vị tiền tệ để phát âm chuẩn
    .replace(/\bVND\b|\bVNĐ\b/gi, ' đồng')
    .replace(/\b(\d+)\s*tr\b/gi, '$1 triệu')
    .replace(/\b(\d+)\s*k\b/gi, '$1 nghìn')
    .replace(/\bCPU\b/g, 'xi-pi-u')
    .replace(/\bGPU\b|\bVGA\b/gi, 'card màn hình')
    .replace(/\bRAM\b/gi, 'ram')
    .replace(/\bSSD\b/gi, 'ổ cứng ét-ét-đê')
    .replace(/\bPSU\b/gi, 'nguồn')
    .replace(/\bPC\b/gi, 'máy tính')
    .replace(/\s+/g, ' ')
    .trim()

  // Chỉ lấy 3 câu mở đầu hoặc tóm tắt (dưới 350 từ) để bot không nói quá dài
  const sentences = text.split(/(?<=[.?!])\s+/)
  const speechText = sentences.slice(0, 4).join(' ').trim()

  return speechText || text.slice(0, 300)
}

/**
 * Đọc văn bản bằng giọng đọc tiếng Việt của hệ thống
 */
export function speakVietnamese(text, { onStart, onEnd, onError } = {}) {
  if (!isSpeechSynthesisSupported()) return false

  stopSpeaking()

  const cleanText = cleanMarkdownForSpeech(text)
  if (!cleanText) return false

  const utterance = new SpeechSynthesisUtterance(cleanText)
  utterance.lang = 'vi-VN'
  utterance.rate = 1.05
  utterance.pitch = 1.0

  // Ưu tiên chọn giọng tiếng Việt nếu hệ điều hành có sẵn
  const voices = window.speechSynthesis.getVoices()
  const viVoice = voices.find(v => v.lang.startsWith('vi') || v.lang.includes('VIE'))
  if (viVoice) {
    utterance.voice = viVoice
  }

  utterance.onstart = () => {
    if (onStart) onStart()
  }

  utterance.onend = () => {
    if (onEnd) onEnd()
  }

  utterance.onerror = (e) => {
    console.warn('[SpeechSynthesis] Error:', e)
    if (onError) onError(e)
  }

  window.speechSynthesis.speak(utterance)
  return true
}

export function stopSpeaking() {
  if (isSpeechSynthesisSupported()) {
    try {
      window.speechSynthesis.cancel()
    } catch {
      // ignore
    }
  }
}
