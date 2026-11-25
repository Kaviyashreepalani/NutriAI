/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50:  '#F0FDF4',
          100: '#DCFCE7',
          200: '#BBF7D0',
          300: '#86EFAC',
          400: '#4ADE80',
          500: '#22C55E',
          600: '#166534',  // deep nature forest green
          700: '#14532D',
          800: '#0F3E21',
          900: '#052E16',
          DEFAULT: '#166534',
        },
        sage: {
          50:  '#F4F7F4',
          100: '#E7EFE8',
          200: '#CFDFD2',
          300: '#A7C4AC',
          400: '#7FA886',
          500: '#5C8C64',
          600: '#466D4C',
          DEFAULT: '#E7EFE8',
        },
        secondary: {
          50:  '#F0FDFB',
          100: '#CCFBF1',
          200: '#99F6E4',
          300: '#5EEAD4',
          400: '#2DD4BF',
          500: '#14B8A6',
          600: '#0D9488',  // clinical teal accent
          700: '#0F766E',
          800: '#115E59',
          900: '#134E4A',
          DEFAULT: '#0D9488',
        },
        background: {
          DEFAULT: '#FFFFFF',
          subtle: '#F8FAF8',
          card: '#FFFFFF',
          warm: '#FBFDFB',
        },
        charcoal: {
          50:  '#F8FAFC',
          100: '#F1F5F9',
          200: '#E2E8F0',
          300: '#CBD5E1',
          400: '#94A3B8',
          500: '#64748B',
          600: '#475569',
          700: '#334155',
          800: '#1E293B',
          900: '#0F172A',
          DEFAULT: '#0F172A',
        },
        warning: {
          DEFAULT: '#D97706',
          light: '#FEF3C7',
          dark: '#B45309',
        },
        danger: {
          DEFAULT: '#DC2626',
          light: '#FEE2E2',
          dark: '#B91C1C',
        },
      },
      fontFamily: {
        sans: ['"Noto Sans"', 'system-ui', '-apple-system', 'sans-serif'],
        tamil: ['"Noto Sans Tamil"', '"Noto Sans"', 'sans-serif'],
        hindi: ['"Noto Sans Devanagari"', '"Noto Sans"', 'sans-serif'],
        telugu: ['"Noto Sans Telugu"', '"Noto Sans"', 'sans-serif'],
        malayalam: ['"Noto Sans Malayalam"', '"Noto Sans"', 'sans-serif'],
      },
      spacing: {
        '4.5': '1.125rem',
        '13': '3.25rem',
        '15': '3.75rem',
        '18': '4.5rem',
      },
      borderRadius: {
        'card': '16px',
        'btn': '10px',
        'xl': '14px',
        '2xl': '18px',
        '3xl': '24px',
      },
      minHeight: {
        'touch': '44px',
      },
      minWidth: {
        'touch': '44px',
      },
      boxShadow: {
        'xs': '0 1px 2px 0 rgb(0 0 0 / 0.04)',
        'card': '0 1px 3px 0 rgb(0 0 0 / 0.05), 0 1px 2px -1px rgb(0 0 0 / 0.03)',
        'soft': '0 4px 20px -2px rgb(20 83 45 / 0.06)',
        'elevated': '0 10px 30px -4px rgb(20 83 45 / 0.08)',
      },
    },
  },
  plugins: [],
};
