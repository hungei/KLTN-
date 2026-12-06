import axios from 'axios'

const primaryBaseURL = import.meta.env.VITE_API_URL || (import.meta.env.PROD ? '/api' : 'http://localhost:5000/api')
const baseUrls = [primaryBaseURL]

const api = axios.create({
  baseURL: primaryBaseURL,
  timeout: 60000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    if (config.headers && typeof config.headers.set === 'function') {
      config.headers.set('Authorization', `Bearer ${token}`)
    } else {
      config.headers = config.headers || {}
      config.headers.Authorization = `Bearer ${token}`
    }
  } else if (config.headers) {
    if (typeof config.headers.delete === 'function') {
      config.headers.delete('Authorization')
    } else {
      delete config.headers.Authorization
      delete config.headers.authorization
    }
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('techshop_user_cache')
      localStorage.removeItem('techshop_chat_messages')
      localStorage.removeItem('techshop_chat_session_id')
      window.dispatchEvent(new CustomEvent('auth:logout'))
    }
    return Promise.reject(error)
  }
)

function authHeaders(extraHeaders = {}) {
  const headers = { ...extraHeaders }
  const token = localStorage.getItem('token')
  if (token) headers.Authorization = `Bearer ${token}`
  return headers
}

export function getApiBaseUrls() {
  return baseUrls
}

export async function requestJson(method, url, { data, params, headers, responseType = 'json' } = {}) {
  let lastError = null

  // Đảm bảo các tham số params không chứa lone surrogate gây lỗi URI malformed
  const safeParams = params
    ? Object.fromEntries(
        Object.entries(params).map(([k, v]) => [
          k,
          typeof v === 'string'
            ? (typeof v.toWellFormed === 'function' ? v.toWellFormed() : v.replace(/[\uD800-\uDFFF]/g, ''))
            : v,
        ])
      )
    : params

  for (const baseURL of baseUrls) {
    try {
      const response = await axios.request({
        baseURL,
        url,
        method,
        data,
        params: safeParams,
        headers: authHeaders(headers),
        responseType,
        timeout: 60000,
      })
      return response
    } catch (error) {
      lastError = error
      if (error?.response) {
        throw error
      }
    }
  }

  throw lastError
}

export default api
