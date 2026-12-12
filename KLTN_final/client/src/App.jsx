import React, { useState, useEffect, useLayoutEffect, Suspense, lazy } from 'react'
import { useLocation, Routes, Route, Navigate } from 'react-router-dom'
import Header from './components/Header/Header.jsx'
import Footer from './components/Footer/Footer.jsx'
import ChatWidget from './components/ChatWidget/ChatWidget.jsx'
import AnimatedPage from './components/AnimatedPage/AnimatedPage.jsx'
import { ErrorBoundary } from './components/ErrorBoundary/ErrorBoundary.jsx'
import CompareBar from './components/CompareBar/CompareBar.jsx'

import Home from './pages/Home.jsx'
import Login from './pages/Login.jsx'
import Register from './pages/Register.jsx'
import ProductList from './pages/ProductList.jsx'
import ProductDetail from './pages/ProductDetail.jsx'
import Cart from './pages/Cart.jsx'
import Checkout from './pages/Checkout.jsx'
import OrderHistory from './pages/OrderHistory.jsx'
import OrderSuccess from './pages/OrderSuccess.jsx'
import Chatbot from './pages/Chatbot.jsx'
const lazyWithRetry = (importer) =>
  lazy(() =>
    importer().catch((err) => {
      const msg = String(err?.message || err || '')
      if (
        (msg.includes('Failed to fetch dynamically imported module') ||
          msg.includes('Importing a module script failed') ||
          msg.includes('Loading chunk')) &&
        !sessionStorage.getItem('chunk_reload_once')
      ) {
        sessionStorage.setItem('chunk_reload_once', '1')
        window.location.reload()
        return new Promise(() => {})
      }
      sessionStorage.removeItem('chunk_reload_once')
      throw err
    })
  )

const PCBuilder = lazyWithRetry(() => import('./pages/PCBuilder.jsx'))
import Profile from './pages/Profile.jsx'
import Wishlist from './pages/Wishlist.jsx'
import Policy from './pages/Policy.jsx'
import AdminDashboard from './pages/Admin/Dashboard.jsx'
import ManageProduct from './pages/Admin/ManageProduct.jsx'
import ManageOrder from './pages/Admin/ManageOrder.jsx'
import ManageUser from './pages/Admin/ManageUser.jsx'
import ManageCoupons from './pages/Admin/ManageCoupons.jsx'
import ManagePromotions from './pages/Admin/ManagePromotions.jsx'
import ManageReviews from './pages/Admin/ManageReviews.jsx'
import ManageSupport from './pages/Admin/ManageSupport.jsx'
import ManageNotifications from './pages/Admin/ManageNotifications.jsx'
import ManageDatabase from './pages/Admin/ManageDatabase.jsx'
import Analytics from './pages/Admin/Analytics.jsx'
import AIObservatory from './pages/Admin/AIObservatory.jsx'
import Support from './pages/Support.jsx'
import Quiz from './pages/Quiz.jsx'
import Compare from './pages/Compare.jsx'
import Warranty from './pages/Warranty.jsx'
import FAQ from './pages/FAQ.jsx'
import About from './pages/About.jsx'
import Stores from './pages/Stores.jsx'
import News from './pages/News.jsx'
import NewsDetail from './pages/NewsDetail.jsx'

import SpinWheelModal from './components/SpinWheel/SpinWheelModal.jsx'
import SpecQuizModal from './components/SpecQuiz/SpecQuizModal.jsx'

import { ThemeProvider } from './context/ThemeContext.jsx'

import { AuthProvider, useAuth } from './context/AuthContext.jsx'
import { CartProvider } from './context/CartContext.jsx'
import { WishlistProvider } from './context/WishlistContext.jsx'
import { ToastProvider } from './context/ToastContext.jsx'
import { CompareProvider } from './context/CompareContext.jsx'
import { NotificationProvider } from './context/NotificationContext.jsx'
import { ChatProvider } from './context/ChatContext.jsx'

function GuestRoute({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-[#0B0F19]">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    )
  }
  if (user) {
    const fromLoc = location.state?.from
    const target = fromLoc?.pathname
      ? `${fromLoc.pathname}${fromLoc.search || ''}${fromLoc.hash || ''}`
      : (user.role === 'admin' ? '/admin' : '/')
    return <Navigate to={target} replace />
  }
  return children
}

function AdminRoute({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-[#0B0F19]">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    )
  }
  if (!user) return <Navigate to="/login" state={{ from: location }} replace />
  if (user.role !== 'admin') return <Navigate to="/" replace />
  return children
}

function PrivateRoute({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-[#0B0F19]">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    )
  }
  if (!user) return <Navigate to="/login" state={{ from: location }} replace />
  return children
}

function NotFound() {
  return (
    <div className="page-container flex flex-col items-center justify-center py-24 text-center">
      <div className="mb-6 text-8xl font-black text-brand opacity-20">404</div>
      <h1 className="text-3xl font-black text-ink">Trang không tìm thấy</h1>
      <p className="mt-3 text-ink-muted max-w-sm">Trang bạn đang tìm kiếm không tồn tại hoặc đã bị xóa.</p>
      <a href="/" className="btn btn-primary mt-8">Về trang chủ</a>
    </div>
  )
}

function AppRoutes() {
  const location = useLocation()

  useLayoutEffect(() => {
    const previous = window.history.scrollRestoration
    window.history.scrollRestoration = 'manual'
    return () => { window.history.scrollRestoration = previous }
  }, [])

  useLayoutEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' })
  }, [location.pathname])

  return (
    <Routes location={location} key={location.pathname}>
      <Route path="/" element={<AnimatedPage><Home /></AnimatedPage>} />
      <Route path="/login" element={<GuestRoute><AnimatedPage><Login /></AnimatedPage></GuestRoute>} />
      <Route path="/register" element={<GuestRoute><AnimatedPage><Register /></AnimatedPage></GuestRoute>} />
      <Route path="/products" element={<AnimatedPage><ProductList /></AnimatedPage>} />
      <Route path="/products/:id" element={<AnimatedPage><ProductDetail /></AnimatedPage>} />
      <Route path="/builder" element={
        <PrivateRoute>
          <AnimatedPage>
            <Suspense fallback={
              <div className="page-container py-20 flex flex-col items-center justify-center gap-3 text-cyan-500">
                <div className="h-10 w-10 rounded-full border-3 border-cyan-500/20 border-t-cyan-500 animate-spin" />
                <span className="text-xs font-bold uppercase tracking-wider">Đang khởi tạo Phòng máy 3D PC Builder...</span>
              </div>
            }>
              <PCBuilder />
            </Suspense>
          </AnimatedPage>
        </PrivateRoute>
      } />
      <Route path="/build-pc" element={<Navigate to="/builder" replace />} />
      <Route path="/cart" element={<AnimatedPage><Cart /></AnimatedPage>} />
      <Route path="/chatbot" element={<AnimatedPage><Chatbot /></AnimatedPage>} />
      <Route path="/tu-van" element={<Navigate to="/chatbot" replace />} />
      <Route path="/tu-van-ai" element={<Navigate to="/chatbot" replace />} />
      <Route path="/ai-advisor" element={<Navigate to="/chatbot" replace />} />
      <Route path="/advisor" element={<Navigate to="/chatbot" replace />} />
      <Route path="/wishlist" element={<AnimatedPage><Wishlist /></AnimatedPage>} />
      <Route path="/policy" element={<Navigate to="/policy/doi-tra" replace />} />
      <Route path="/returns" element={<Navigate to="/policy/doi-tra" replace />} />
      <Route path="/policy/:type" element={<AnimatedPage><Policy /></AnimatedPage>} />

      {/* Real Routes */}
      <Route path="/news" element={<AnimatedPage><News /></AnimatedPage>} />
      <Route path="/news/:slug" element={<AnimatedPage><NewsDetail /></AnimatedPage>} />
      <Route path="/blogs" element={<Navigate to="/news" replace />} />
      <Route path="/compare" element={<AnimatedPage><Compare /></AnimatedPage>} />
      <Route path="/warranty" element={<AnimatedPage><Warranty /></AnimatedPage>} />
      <Route path="/faq" element={<AnimatedPage><FAQ /></AnimatedPage>} />
      <Route path="/about" element={<AnimatedPage><About /></AnimatedPage>} />
      <Route path="/stores" element={<AnimatedPage><Stores /></AnimatedPage>} />
      <Route path="/quiz" element={<AnimatedPage><Quiz /></AnimatedPage>} />

      <Route path="/checkout" element={<PrivateRoute><AnimatedPage><Checkout /></AnimatedPage></PrivateRoute>} />
      <Route path="/orders" element={<PrivateRoute><AnimatedPage><OrderHistory /></AnimatedPage></PrivateRoute>} />
      <Route path="/order-success" element={<PrivateRoute><AnimatedPage><OrderSuccess /></AnimatedPage></PrivateRoute>} />
      <Route path="/profile" element={<PrivateRoute><AnimatedPage><Profile /></AnimatedPage></PrivateRoute>} />

      <Route path="/admin" element={<AdminRoute><AnimatedPage><AdminDashboard /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/ai-observatory" element={<AdminRoute><AnimatedPage><AIObservatory /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/analytics" element={<AdminRoute><AnimatedPage><Analytics /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/products" element={<AdminRoute><AnimatedPage><ManageProduct /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/orders" element={<AdminRoute><AnimatedPage><ManageOrder /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/users" element={<AdminRoute><AnimatedPage><ManageUser /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/coupons" element={<AdminRoute><AnimatedPage><ManageCoupons /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/promotions" element={<AdminRoute><AnimatedPage><ManagePromotions /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/reviews" element={<AdminRoute><AnimatedPage><ManageReviews /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/support" element={<AdminRoute><AnimatedPage><ManageSupport /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/notifications" element={<AdminRoute><AnimatedPage><ManageNotifications /></AnimatedPage></AdminRoute>} />
      <Route path="/admin/database" element={<AdminRoute><AnimatedPage><ManageDatabase /></AnimatedPage></AdminRoute>} />
      <Route path="/database" element={<AdminRoute><AnimatedPage><ManageDatabase /></AnimatedPage></AdminRoute>} />
      <Route path="/support" element={<AnimatedPage><Support /></AnimatedPage>} />

      <Route path="*" element={<AnimatedPage><NotFound /></AnimatedPage>} />
    </Routes>
  )
}

function AppShell({ spinOpen, setSpinOpen, quizOpen, setQuizOpen }) {
  const location = useLocation()
  const isStandaloneChat = location.pathname === '/chatbot'

  if (isStandaloneChat) {
    return (
      <div className="app-shell relative h-screen w-screen overflow-hidden bg-[#F8FAFC] dark:bg-[#0B0F19] text-slate-900 dark:text-slate-100 transition-colors duration-200">
        <AppRoutes />
      </div>
    )
  }

  return (
    <div className="app-shell relative min-h-screen bg-[#F8FAFC] dark:bg-[#0B0F19] text-slate-900 dark:text-slate-100 transition-colors duration-200">
      <Header />
      <main className="relative z-10 min-h-[calc(100vh-4rem)]">
        <AppRoutes />
      </main>
      <Footer />
      <CompareBar />
      <ChatWidget />
      <SpinWheelModal isOpen={spinOpen} onClose={() => setSpinOpen(false)} />
      <SpecQuizModal isOpen={quizOpen} onClose={() => setQuizOpen(false)} />
    </div>
  )
}

export default function App() {
  const [spinOpen, setSpinOpen] = useState(false)
  const [quizOpen, setQuizOpen] = useState(false)

  useEffect(() => {
    const handleSpin = () => setSpinOpen(true)
    const handleQuiz = () => setQuizOpen(true)
    window.addEventListener('openSpinWheel', handleSpin)
    window.addEventListener('openSpecQuiz', handleQuiz)
    return () => {
      window.removeEventListener('openSpinWheel', handleSpin)
      window.removeEventListener('openSpecQuiz', handleQuiz)
    }
  }, [])

  return (
    <ThemeProvider>
      <ErrorBoundary>
        <AuthProvider>
          <NotificationProvider>
            <CompareProvider>
              <CartProvider>
                <WishlistProvider>
                  <ToastProvider>
                    <ChatProvider>
                      <AppShell
                        spinOpen={spinOpen}
                        setSpinOpen={setSpinOpen}
                        quizOpen={quizOpen}
                        setQuizOpen={setQuizOpen}
                      />
                    </ChatProvider>
                  </ToastProvider>
                </WishlistProvider>
              </CartProvider>
            </CompareProvider>
          </NotificationProvider>
        </AuthProvider>
      </ErrorBoundary>
    </ThemeProvider>
  )
}
