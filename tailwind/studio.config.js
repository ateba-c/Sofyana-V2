// Theme of the QA Studio (was inline in qastudio/templates/qastudio/studio.html).
module.exports = {
  content: require('./content.js'),
  theme: { extend: {
    colors: { brand: { DEFAULT: '#F97316', dark: '#EA580C', light: '#FFF7ED' }, ink: '#1C1018' },
    fontFamily: { sans: ['Nunito', 'system-ui', 'sans-serif'], display: ['"Baloo 2"', 'Nunito', 'sans-serif'] },
  } },
};
