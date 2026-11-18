// Theme of the child/parent app (was inline in quiz/templates/partials/head_assets.html).
module.exports = {
  content: require('./content.js'),
  theme: {
    extend: {
      colors: {
        brand:  { DEFAULT: '#F97316', dark: '#EA580C', light: '#FFF7ED' },
        coral:  { DEFAULT: '#EF4444', dark: '#DC2626', light: '#FEF2F2' },
        teal:   { DEFAULT: '#0EA5E9', dark: '#0284C7', light: '#E0F2FE' },
        lime:   { DEFAULT: '#84CC16', dark: '#65A30D', light: '#F7FEE7' },
        pink:   { DEFAULT: '#EC4899', dark: '#DB2777', light: '#FCE7F3' },
        amber:  { DEFAULT: '#F59E0B', dark: '#D97706', light: '#FFFBEB' },
        ink:    '#1C1018',
        soft:   '#FFF8F0',
      },
      fontFamily: {
        sans:    ['Nunito', 'system-ui', 'sans-serif'],
        display: ['"Baloo 2"', 'Nunito', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        soft:   '0 8px 32px rgba(15, 23, 42, 0.08)',
        card:   '0 2px 12px rgba(15, 23, 42, 0.07)',
        glow:   '0 0 20px rgba(249, 115, 22, 0.28)',
        warm:   '0 6px 24px rgba(249, 115, 22, 0.20)',
      },
      animation: {
        'slide-up': 'slideUp .35s ease',
        'pop':      'pop .3s ease',
        'bounce-in':'bounceIn .4s cubic-bezier(.36,.07,.19,.97)',
        'float':    'float 3s ease-in-out infinite',
      },
      keyframes: {
        slideUp:   { from: { opacity:'0', transform:'translateY(16px)' }, to: { opacity:'1', transform:'translateY(0)' } },
        pop:       { from: { opacity:'0', transform:'scale(.94)' },        to: { opacity:'1', transform:'scale(1)' } },
        bounceIn:  { '0%': {transform:'scale(.8)',opacity:'0'}, '60%': {transform:'scale(1.05)'}, '100%': {transform:'scale(1)',opacity:'1'} },
        float:     { '0%,100%': {transform:'translateY(0)'}, '50%': {transform:'translateY(-8px)'} },
      },
    },
  },
};
