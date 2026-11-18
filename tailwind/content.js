// Everything that can contain a Tailwind class: templates, Python that builds HTML, static JS.
module.exports = [
  './quiz/templates/**/*.html',
  './qastudio/templates/**/*.html',
  './quiz/**/*.py',
  './qastudio/**/*.py',
  './quiz/static/quiz/**/*.js',
  '!./quiz/static/quiz/vendor/**',
];
