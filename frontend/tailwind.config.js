/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        accent: {
          50:  '#f0faf4',
          100: '#dcf5e6',
          200: '#bbe9ce',
          300: '#8dd6ae',
          400: '#57bc88',
          500: '#2D6A4F',
          600: '#255c43',
          700: '#1e4d38',
          800: '#193f2e',
          900: '#143326',
        },
        surface: '#F7F6F3',
        border:  '#E4E2DD',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
