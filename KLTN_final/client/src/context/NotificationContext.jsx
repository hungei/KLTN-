import React, { createContext, useState, useContext, useEffect, useCallback } from 'react'
import api from '../services/api.js'
import { useAuth } from './AuthContext.jsx'

const NotificationContext = createContext()

export const useNotification = () => {
  const ctx = useContext(NotificationContext)
  if (!ctx) {
    return {
      notifications: [],
      setNotifications: () => {},
      unreadCount: 0,
      markAllAsRead: () => {},
      markOneAsRead: () => {},
      refreshNotifications: () => {},
    }
  }
  return ctx
}

export const useNotifications = useNotification

export const NotificationProvider = ({ children }) => {
  const { user } = useAuth()
  const [notifications, setNotifications] = useState([])

  const fetchNotifications = useCallback(async (force = false) => {
    if (typeof document !== 'undefined' && document.hidden && !force) return
    try {
      // Không gửi user_id qua query param; Backend tự xác thực user từ JWT Bearer token
      const { data } = await api.get('/notifications')
      if (Array.isArray(data)) {
        const mapped = data.map((n) => ({
          ...n,
          text: n.message || n.text || '',
          unread: !n.is_read && !n.isRead,
          isRead: Boolean(n.is_read || n.isRead),
        }))
        setNotifications(mapped)
      }
    } catch {
      // ignore network error during background poll
    }
  }, [user?.id])

  useEffect(() => {
    fetchNotifications(true)
    const interval = setInterval(() => fetchNotifications(false), 30000)
    const handleRefreshEvent = () => fetchNotifications(true)
    window.addEventListener('notificationsUpdated', handleRefreshEvent)
    return () => {
      clearInterval(interval)
      window.removeEventListener('notificationsUpdated', handleRefreshEvent)
    }
  }, [fetchNotifications])

  const notificationsList = notifications || []
  const unreadCount = notificationsList.filter((n) => n.unread || !n.isRead).length

  const markAllAsRead = async () => {
    setNotifications((prev) => (prev || []).map((n) => ({ ...n, unread: false, isRead: true, is_read: true })))
    try {
      await api.put('/notifications/read-all')
    } catch {
      // ignore
    }
  }

  const markOneAsRead = async (notiId) => {
    setNotifications((prev) =>
      (prev || []).map((n) => (n.id === notiId ? { ...n, unread: false, isRead: true, is_read: true } : n))
    )
    try {
      await api.put(`/notifications/${notiId}/read`)
    } catch {
      // ignore
    }
  }

  return (
    <NotificationContext.Provider
      value={{
        notifications: notificationsList,
        setNotifications,
        unreadCount,
        markAllAsRead,
        markOneAsRead,
        refreshNotifications: fetchNotifications,
      }}
    >
      {children}
    </NotificationContext.Provider>
  )
}
