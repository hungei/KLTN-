import { getApiBaseUrls, requestJson } from './api.js'

export async function trainChatbot(texts) {
  const { data } = await requestJson('post', '/chatbot/train', { data: { texts } })
  return data
}

export async function askChatbot(question) {
  const { data } = await requestJson('post', '/chatbot/ask', { data: { question } })
  return data
}

export async function streamChatbot(question, onChunk, { signal, sessionId, image } = {}) {
  let lastError = null

  for (const baseURL of getApiBaseUrls()) {
    try {
      const response = await fetch(`${baseURL}/chatbot/query`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(localStorage.getItem('token') ? { Authorization: `Bearer ${localStorage.getItem('token')}` } : {})
        },
        body: JSON.stringify({
          question,
          session_id: sessionId || undefined,
          image: image || undefined
        }),
        signal
      })

      if (!response.ok || !response.body) {
        if (response.status >= 400 && response.status < 500) {
          throw new Error('Không thể kết nối tới chatbot')
        }
        throw new Error('Không thể kết nối tới chatbot')
      }

      const reader = response.body.getReader()
      const decoder = new TextDecoder('utf-8')
      let done = false
      while (!done) {
        if (signal?.aborted) {
          try { reader.cancel() } catch {}
          return
        }
        const result = await reader.read()
        done = result.done
        if (result.value) {
          onChunk(decoder.decode(result.value, { stream: true }))
        }
      }
      return
    } catch (error) {
      if (error?.name === 'AbortError' || signal?.aborted) {
        // Luồng stream bị người dùng bấm Dừng chủ động
        return
      }
      lastError = error
      if (error?.response) {
        throw error
      }
    }
  }

  throw lastError || new Error('Không thể kết nối tới chatbot')
}

// ── Quản lý phiên hội thoại & Memory trên Server ──
export async function getChatSessions() {
  const { data } = await requestJson('get', '/chatbot/sessions')
  return data
}

export async function getChatSession(sessionId) {
  const { data } = await requestJson('get', `/chatbot/sessions/${sessionId}`)
  return data
}

export async function saveChatSession(sessionData) {
  const { data } = await requestJson('post', '/chatbot/sessions', { data: sessionData })
  return data
}

export async function deleteChatSession(sessionId) {
  const { data } = await requestJson('delete', `/chatbot/sessions/${sessionId}`)
  return data
}

export async function getUserMemory() {
  const { data } = await requestJson('get', '/chatbot/user-memory')
  return data
}
