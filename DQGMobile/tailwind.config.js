/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./App.{js,jsx,ts,tsx}",
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  presets: [require("nativewind/preset")],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#7c4dff',
          light: '#b47cff',
        },
        accent: {
          cyan: '#00e5ff',
          purple: '#aa66ff',
          pink: '#ff6ec7',
          green: '#00e676',
          orange: '#ff9100',
          red: '#ff5252',
          yellow: '#ffea00',
          blue: '#448aff',
        },
        glass: {
          DEFAULT: 'rgba(255, 255, 255, 0.06)',
          mid: 'rgba(255, 255, 255, 0.10)',
          high: 'rgba(255, 255, 255, 0.14)',
          border: 'rgba(255, 255, 255, 0.12)',
        },
        dark: {
          bg: '#050510',
          card: '#0d0d1f',
          surface: '#12122a',
        },
        light: {
          bg: '#f5f5f8',
          card: '#ffffff',
          surface: '#eeeef2',
        },
      },
      borderRadius: {
        'xl': '18px',
        '2xl': '22px',
        '3xl': '30px',
      },
    },
  },
  plugins: [],
};
