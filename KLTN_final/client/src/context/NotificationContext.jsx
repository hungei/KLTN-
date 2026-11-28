import React, { createContext, useState, useContext } from 'react';

const NotificationContext = createContext();

export const useNotification = () => {
  const ctx = useContext(NotificationContext);
  if (!ctx) {
    return {
      notifications: [],
      setNotifications: () => {},
      unreadCount: 0,
      markAllAsRead: () => {},
      pushNotification: () => {},
    };
  }
  return ctx;
};

export const useNotifications = useNotification;

export const NotificationProvider = ({ children }) => {
  const [notifications, setNotifications] = useState([
    { id: 1, text: 'Chào mừng bạn đến với LAPTOPAI!', unread: true },
    { id: 2, text: 'Khuyến mãi hè giảm đến 20% cho đơn từ 10tr (Mã: SUMMER20)', unread: true },
  ]);

  const notificationsList = notifications || [];
  const unreadCount = notificationsList.filter(n => n.unread || !n.isRead).length;

  const markAllAsRead = () => {
    setNotifications((notifications || []).map(n => ({ ...n, unread: false, isRead: true })));
  };

  return (
    <NotificationContext.Provider value={{ notifications: notificationsList, setNotifications, unreadCount, markAllAsRead }}>
      {children}
    </NotificationContext.Provider>
  );
};
