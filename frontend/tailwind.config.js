/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: '#1E2330', soft: '#4A5163', muted: '#717889', faint: '#A3A9B6' },
        paper: '#F6F7F9',
        line: { DEFAULT: '#E3E6EB', strong: '#CDD2DA' },
        leaf: { 50: '#EEF6F4', 100: '#D3E8E3', 200: '#A8D1C7', 500: '#1F7A70', 600: '#176358', 700: '#134E4A', 800: '#0E3A37', 900: '#0A2927' },
        haem: { 50: '#FDF0F5', 100: '#FADBE7', 500: '#BE185D', 600: '#9D174D', 700: '#831843' },
        amla: { 50: '#F3F8EA', 100: '#E2EFCB', 500: '#5B8C1A', 600: '#4A7314' },
        millet: { 50: '#FBF6EC', 100: '#F4E7C8', 500: '#B7832F', 600: '#946A25' },
        caution: { 50: '#FFF8EB', 100: '#FEEBC8', 500: '#B45309', 700: '#7C3A06' },
        danger: { 50: '#FEF2F2', 100: '#FDE0E0', 500: '#B91C1C', 700: '#7F1414' },
      },
      fontFamily: {
        display: ['"Bricolage Grotesque Variable"', '"Noto Sans Variable"', '"Noto Sans Tamil Variable"', '"Noto Sans Devanagari Variable"', '"Noto Sans Telugu Variable"', '"Noto Sans Malayalam Variable"', 'system-ui', 'sans-serif'],
        sans: ['"Noto Sans Variable"', '"Noto Sans Tamil Variable"', '"Noto Sans Devanagari Variable"', '"Noto Sans Telugu Variable"', '"Noto Sans Malayalam Variable"', 'system-ui', 'sans-serif'],
      },
      fontSize: {
        '2xs': ['0.6875rem', { lineHeight: '1rem' }],
      },
      borderRadius: { xl: '0.875rem', '2xl': '1.25rem' },
      boxShadow: {
        lift: '0 1px 2px rgb(30 35 48 / 0.06), 0 4px 16px -6px rgb(30 35 48 / 0.10)',
        pop: '0 12px 40px -12px rgb(19 78 74 / 0.28)',
      },
      keyframes: {
        grow: { from: { transform: 'scaleX(0)' }, to: { transform: 'scaleX(1)' } },
        fade: { from: { opacity: '0' }, to: { opacity: '1' } },
      },
      animation: { grow: 'grow 900ms cubic-bezier(.2,.8,.2,1) both', fade: 'fade 200ms ease-out both' },
    },
  },
  plugins: [],
};
