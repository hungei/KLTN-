/**
 * motion.js — Shared Framer Motion constants for LAPTOPAI
 * Premium cubic-bezier: cubic-bezier(0.4, 0, 0.2, 1)
 */

// ─── Easing ────────────────────────────────────────────────────────────────
export const EASE_PREMIUM   = [0.4, 0, 0.2, 1]
export const EASE_OUT       = [0, 0, 0.2, 1]
export const EASE_BOUNCE_IN = [0.34, 1.56, 0.64, 1]

// ─── Spring Presets ─────────────────────────────────────────────────────────
export const springBounce = {
  type: 'spring',
  stiffness: 300,
  damping: 25,
}

export const springSmooth = {
  type: 'spring',
  stiffness: 200,
  damping: 30,
}

export const springSnappy = {
  type: 'spring',
  stiffness: 400,
  damping: 40,
}

// ─── Page Transition Variants ───────────────────────────────────────────────
export const pageVariants = {
  hidden: { opacity: 0, y: 16 },
  show:   { opacity: 1, y: 0, transition: { duration: 0.45, ease: EASE_PREMIUM } },
  exit:   { opacity: 0, y: -8,  transition: { duration: 0.25, ease: EASE_PREMIUM } },
}

// ─── Stagger Container ──────────────────────────────────────────────────────
export const staggerContainer = (stagger = 0.05, delayChildren = 0) => ({
  hidden: {},
  show: {
    transition: {
      staggerChildren: stagger,
      delayChildren,
    },
  },
})

// ─── Fade Slide Up (for cards, sections) ───────────────────────────────────
export const fadeSlideUp = {
  hidden: { opacity: 0, y: 24 },
  show: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.5, ease: EASE_PREMIUM },
  },
}

// ─── Fade In (for overlays, modals) ────────────────────────────────────────
export const fadeIn = {
  hidden: { opacity: 0 },
  show:   { opacity: 1, transition: { duration: 0.3, ease: EASE_PREMIUM } },
  exit:   { opacity: 0, transition: { duration: 0.2, ease: EASE_PREMIUM } },
}

// ─── Hero Text Reveal (mask slide-up) ──────────────────────────────────────
export const heroTextContainer = {
  hidden: {},
  show: {
    transition: {
      staggerChildren: 0.12,
      delayChildren: 0.1,
    },
  },
}

export const heroTextReveal = {
  hidden: { y: '110%', opacity: 0 },
  show: {
    y: '0%',
    opacity: 1,
    transition: { duration: 0.7, ease: EASE_PREMIUM },
  },
}

// ─── Button Hover ───────────────────────────────────────────────────────────
export const btnHoverProps = {
  whileHover: { scale: 1.02, transition: { duration: 0.2, ease: EASE_PREMIUM } },
  whileTap:   { scale: 0.98 },
}

// ─── Chat Bubble Animation ──────────────────────────────────────────────────
export const chatBubble = {
  hidden: { opacity: 0, scale: 0.92, y: 10 },
  show: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: { duration: 0.3, ease: EASE_PREMIUM },
  },
}

// ─── Chat Window ────────────────────────────────────────────────────────────
export const chatWindowVariants = {
  hidden: {
    opacity: 0,
    scale: 0.85,
    y: 16,
    transformOrigin: 'bottom right',
  },
  show: {
    opacity: 1,
    scale: 1,
    y: 0,
    transformOrigin: 'bottom right',
    transition: springBounce,
  },
  exit: {
    opacity: 0,
    scale: 0.88,
    y: 12,
    transition: { duration: 0.2, ease: EASE_PREMIUM },
  },
}

// ─── Slide in from Right (PC Builder steps) ─────────────────────────────────
export const slideFromRight = {
  hidden: { opacity: 0, x: 20 },
  show: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.35, ease: EASE_PREMIUM },
  },
  exit: {
    opacity: 0,
    x: -20,
    transition: { duration: 0.2, ease: EASE_PREMIUM },
  },
}

// ─── Alert Banner (spring slide down) ──────────────────────────────────────
export const alertBannerVariants = {
  hidden: { opacity: 0, y: -16, scale: 0.97 },
  show: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: springBounce,
  },
  exit: {
    opacity: 0,
    y: -12,
    transition: { duration: 0.2, ease: EASE_PREMIUM },
  },
}

// ─── Sidebar Slide In ────────────────────────────────────────────────────────
export const sidebarSlideIn = {
  hidden: { opacity: 0, x: 32 },
  show: {
    opacity: 1,
    x: 0,
    transition: { duration: 0.4, ease: EASE_PREMIUM },
  },
}

// ─── Scale Pop (modal, dialog) ──────────────────────────────────────────────
export const scalePop = {
  hidden: { opacity: 0, scale: 0.92 },
  show: {
    opacity: 1,
    scale: 1,
    transition: springBounce,
  },
  exit: {
    opacity: 0,
    scale: 0.94,
    transition: { duration: 0.18, ease: EASE_PREMIUM },
  },
}
