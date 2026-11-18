// Theme of the public landing pages (was inline in quiz/templates/quiz/base_landing.html).
module.exports = {
  content: require('./content.js'),
  theme: {
    extend: {
      colors: {
        brand:  { DEFAULT: '#F97316', dark: '#EA580C', light: '#FFF7ED' },
        coral:  { DEFAULT: '#EF4444', dark: '#DC2626', light: '#FEF2F2' },
        teal:   { DEFAULT: '#0EA5E9', dark: '#0284C7', light: '#E0F2FE' },
        lime:   { DEFAULT: '#84CC16', dark: '#65A30D', light: '#F7FEE7' },
        amber:  { DEFAULT: '#F59E0B', dark: '#D97706', light: '#FFFBEB' },
        ink:    '#1C1018',
        soft:   '#FFF8F0',
      },
      fontFamily: {
        sans:    ['Nunito', 'system-ui', 'sans-serif'],
        display: ['"Baloo 2"', 'Nunito', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        card: '0 8px 24px rgba(28, 16, 24, 0.08)',
        warm: '0 12px 40px rgba(249, 115, 22, 0.18)',
      },
      animation: { 'float': 'float 3s ease-in-out infinite' },
      keyframes: { float: { '0%,100%': {transform:'translateY(0)'}, '50%': {transform:'translateY(-10px)'} } },
    },
  },
};
