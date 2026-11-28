import { Component } from 'react'
import { AlertTriangle } from 'lucide-react'

export class ErrorBoundary extends Component {
  state = { hasError: false, error: null }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, info) {
    console.error('ErrorBoundary caught:', error, info)
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-screen flex items-center justify-center bg-surface-50 p-4">
          <div className="card p-8 max-w-md text-center">
            <div className="flex h-16 w-16 mx-auto items-center justify-center rounded-2xl bg-red-50 mb-4">
              <AlertTriangle className="h-8 w-8 text-red-500" />
            </div>
            <h2 className="text-xl font-bold text-ink mb-2">Đã xảy ra lỗi không mong muốn</h2>
            <p className="text-sm text-ink-muted mb-6">{this.state.error?.message || 'Vui lòng tải lại trang.'}</p>
            <button
              className="btn btn-primary"
              onClick={() => {
                if (this.state.error?.message?.includes('URI')) {
                  try {
                    localStorage.removeItem('techshop_chat_messages')
                  } catch {}
                }
                this.setState({ hasError: false, error: null })
                window.location.href = '/'
              }}
            >
              Quay về trang chủ
            </button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
