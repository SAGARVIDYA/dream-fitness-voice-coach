/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        display: ['"Bebas Neue"', 'sans-serif'],
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        tamil: ['"Mukta Malar"', '"Inter"', 'sans-serif'],
      },
      colors: {
        df: {
          bg: "#050505",
          alt: "#0A0A0A",
          card: "#0E0E0E",
          cardHover: "#161616",
          border: "#222222",
          crimson: "#E10600",
          crimsonHover: "#FF1A1A",
          crimsonDark: "#990000",
          crimsonGlow: "rgba(225, 6, 0, 0.4)",
          textMuted: "#888888",
          textDim: "#555555",
        }
      },
      boxShadow: {
        'crimson-glow': '0 0 20px rgba(225, 6, 0, 0.4)',
        'crimson-sm': '0 0 10px rgba(225, 6, 0, 0.25)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'soundwave': 'soundwave 1.2s ease-in-out infinite',
      },
      keyframes: {
        soundwave: {
          '0%, 100%': { height: '4px' },
          '50%': { height: '24px' },
        }
      }
    },
  },
  plugins: [],
}
