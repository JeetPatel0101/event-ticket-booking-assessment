/** Palette: ink (text/nav), cobalt (primary), marigold (price stub / highlights), paper (background). */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'system-ui', 'sans-serif'],
        sans: ['"DM Sans"', 'system-ui', 'sans-serif'],
      },
      colors: {
        ink: { 900: '#171A3A', 800: '#20244D', 700: '#33386B', 500: '#6A6F9C', 300: '#B7BAD6' },
        cobalt: { 50: '#EEF0FF', 100: '#DDE1FF', 500: '#3B4BFF', 600: '#2D3BE0', 700: '#222EB8' },
        marigold: { 100: '#FFF1CF', 400: '#FFC247', 500: '#FFB320' },
        paper: '#F3F5FA',
      },
      boxShadow: { ticket: '0 1px 2px rgba(23,26,58,.06), 0 8px 24px -12px rgba(23,26,58,.22)' },
    },
  },
  plugins: [],
};
