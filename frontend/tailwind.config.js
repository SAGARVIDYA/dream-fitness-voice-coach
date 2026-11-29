/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        gym: {
          bg: "#0B0E14",
          card: "#121721",
          cardHover: "#192130",
          border: "#1E293B",
          gold: "#F59E0B",
          goldDark: "#D97706",
          goldLight: "#FDE68A",
          accent: "#FF6B00",
          textMain: "#F8FAFC",
          textMuted: "#94A3B8",
          darker: "#07090D",
        }
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'soundwave': 'soundwave 1.2s ease-in-out infinite',
      },
      keyframes: {
        soundwave: {
          '0%, 100%': { height: '6px' },
          '50%': { height: '24px' },
        }
      }
    },
  },
  plugins: [],
}
