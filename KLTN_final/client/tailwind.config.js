/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        slate: {
          850: '#162032',
        },
        brand: {
          50:  '#EFF6FF',
          100: '#DBEAFE',
          200: '#BFDBFE',
          300: '#93C5FD',
          400: '#60A5FA',
          500: '#3B82F6',
          DEFAULT: '#2563EB',
          600: '#2563EB',
          700: '#1D4ED8',
          800: '#1E40AF',
          900: '#1E3A8A',
        },
        surface: {
          DEFAULT: '#FFFFFF',
          50:  '#F8F9FA',
          100: '#F1F3F5',
          200: '#E9ECEF',
          300: '#DEE2E6',
        },
        ink: {
          DEFAULT: '#0F172A',
          light:   '#334155',
          muted:   '#64748B',
          faint:   '#94A3B8',
        },
        positive: {
          50:  '#F0FDF4',
          500: '#22C55E',
          700: '#15803D',
        },
        warning: {
          50:  '#FFFBEB',
          500: '#F59E0B',
          700: '#B45309',
        },
        danger: {
          50:  '#FFF1F2',
          500: '#F43F5E',
          700: '#BE123C',
        },
      },

      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'ui-sans-serif', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'Monaco', 'Consolas', 'monospace'],
      },

      borderRadius: {
        '4xl': '2rem',
        '5xl': '2.5rem',
      },

      boxShadow: {
        'card':        '0 1px 3px rgba(15,23,42,0.06), 0 1px 2px rgba(15,23,42,0.04)',
        'card-hover':  '0 20px 60px rgba(148,163,184,0.35), 0 8px 24px rgba(15,23,42,0.08)',
        'brand-glow':  '0 8px 24px rgba(79,70,229,0.20)',
        'brand-md':    '0 4px 14px rgba(79,70,229,0.18)',
        'inner-ring':  'inset 0 0 0 1px rgba(15,23,42,0.07)',
      },

      transitionTimingFunction: {
        'premium': 'cubic-bezier(0.4, 0, 0.2, 1)',
        'bounce-in': 'cubic-bezier(0.34, 1.56, 0.64, 1)',
      },

      keyframes: {
        shimmer: {
          '0%':   { backgroundPosition: '-400px 0' },
          '100%': { backgroundPosition: '400px 0'  },
        },
        breathe: {
          '0%, 100%': { transform: 'scale(1)',    opacity: '1'    },
          '50%':      { transform: 'scale(1.03)', opacity: '0.85' },
        },
        slideUpMask: {
          '0%':   { transform: 'translateY(110%)', opacity: '0' },
          '100%': { transform: 'translateY(0)',     opacity: '1' },
        },
        fadeInUp: {
          '0%':   { transform: 'translateY(20px)', opacity: '0' },
          '100%': { transform: 'translateY(0)',     opacity: '1' },
        },
        pulseRing: {
          '0%':    { transform: 'scale(1)',    opacity: '0.6' },
          '100%':  { transform: 'scale(1.5)', opacity: '0'   },
        },
        dotBounce: {
          '0%, 80%, 100%': { transform: 'scale(0.7)', opacity: '0.4' },
          '40%':           { transform: 'scale(1)',   opacity: '1'   },
        },
        odometer: {
          '0%':   { transform: 'translateY(-100%)', opacity: '0' },
          '100%': { transform: 'translateY(0)',      opacity: '1' },
        },
      },

      animation: {
        'shimmer':      'shimmer 1.5s linear infinite',
        'breathe':      'breathe 3s ease-in-out infinite',
        'slide-up-mask': 'slideUpMask 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        'fade-in-up':   'fadeInUp 0.35s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        'pulse-ring':   'pulseRing 1.5s cubic-bezier(0.215, 0.61, 0.355, 1) infinite',
        'dot-bounce':   'dotBounce 1.4s infinite ease-in-out both',
        'odometer':     'odometer 0.3s cubic-bezier(0.16, 1, 0.3, 1) forwards',
      },
    },
  },
  plugins: [],
}
