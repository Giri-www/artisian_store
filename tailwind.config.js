/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './templates/**/*.html',
    './static/**/*.js',
    './apps/**/*.py',
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#E8592A',
          dark: '#C44820',
          light: '#FCEEE8',
          50: '#fef4ef',
          100: '#fde8da',
          200: '#fbcdb4',
          300: '#f8a981',
          400: '#f47a4d',
          500: '#E8592A',
          600: '#C44820',
          700: '#a33a1c',
          800: '#83301e',
          900: '#6b2b1c',
        },
        secondary: {
          DEFAULT: '#1A6B3C',
          light: '#E8F5EE',
          50: '#f0faf4',
          100: '#dbf4e7',
          200: '#b9e8d0',
          300: '#84d5ae',
          400: '#4aba84',
          500: '#27a068',
          600: '#1A6B3C',
          700: '#155733',
          800: '#12452a',
          900: '#0f3923',
        },
        accent: {
          DEFAULT: '#C9941A',
          light: '#FDF4E3',
          50: '#fefbf0',
          100: '#fdf4e3',
          200: '#fae5bd',
          300: '#f6ce86',
          400: '#f0b044',
          500: '#C9941A',
          600: '#b07c14',
          700: '#8e6012',
          800: '#754d15',
          900: '#614015',
        },
        brand: {
          bg: '#FAF8F5',
          dark: '#1C1917',
          border: '#E5E1DB',
          'border-strong': '#C9C4BC',
          muted: '#6B7280',
          light: '#9CA3AF',
        },
      },
      fontFamily: {
        display: ['Playfair Display', 'Georgia', 'serif'],
        body: ['Inter', 'system-ui', 'sans-serif'],
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-in-out',
        'slide-up': 'slideUp 0.4s ease-out',
        'slide-down': 'slideDown 0.3s ease-out',
        'slide-left': 'slideLeft 0.3s ease-out',
        'shimmer': 'shimmer 1.5s infinite',
        'bounce-sm': 'bounceSm 0.5s ease-in-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(16px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideDown: {
          '0%': { opacity: '0', transform: 'translateY(-16px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideLeft: {
          '0%': { opacity: '0', transform: 'translateX(16px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        bounceSm: {
          '0%, 100%': { transform: 'scale(1)' },
          '50%': { transform: 'scale(1.1)' },
        },
      },
      boxShadow: {
        'card': '0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)',
        'card-hover': '0 16px 40px rgba(0,0,0,0.12)',
        'dropdown': '0 10px 30px rgba(0,0,0,0.10), 0 4px 8px rgba(0,0,0,0.06)',
      },
      backgroundImage: {
        'indian-pattern': "url(\"data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%23E8592A' fill-opacity='0.05'%3E%3Cpath d='M36 34v-4h-2v4h-4v2h4v4h2v-4h4v-2h-4zm0-30V0h-2v4h-4v2h4v4h2V6h4V4h-4zM6 34v-4H4v4H0v2h4v4h2v-4h4v-2H6zM6 4V0H4v4H0v2h4v4h2V6h4V4H6z'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E\")",
      },
      aspectRatio: {
        '4/5': '4 / 5',
        '3/4': '3 / 4',
      },
    },
  },
  plugins: [
    require('@tailwindcss/line-clamp') || {},
  ],
};
