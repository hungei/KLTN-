import { motion, AnimatePresence } from 'framer-motion'
import { pageVariants } from '../../utils/motion.js'

/**
 * AnimatedPage — wraps every route page with a smooth fade+slide transition.
 * Used inside AnimatePresence in App.jsx.
 */
export default function AnimatedPage({ children, className = '' }) {
  return (
    <motion.div
      variants={pageVariants}
      initial="hidden"
      animate="show"
      exit="exit"
      className={className}
    >
      {children}
    </motion.div>
  )
}

export { AnimatePresence }
