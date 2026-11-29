/** Tailwind build config — run ./build-css.sh after changing classes in index.html */
module.exports = {
  content: ['./index.html'],
  theme: {
    extend: {
      colors: {
        ivory: '#FAF8F5',
        charcoal: '#1A1A1A',
        gold: '#C5A059',
        cinema: '#141414',
      },
      fontFamily: {
        display: ['"Playfair Display"', 'serif'],
        serif: ['"Cormorant Garamond"', 'serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      letterSpacing: { widest2: '0.35em' },
    },
  },
};
