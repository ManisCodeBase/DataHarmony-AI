import type { Config } from 'tailwindcss'

const config: Config = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        jira: {
          DEFAULT: '#0052CC',
          dark: '#003D99',
          light: '#4C9AFF',
          50: '#E6EEFF',
          100: '#B3CCFF',
          200: '#80AAFF',
          300: '#4C88FF',
          400: '#1966FF',
          500: '#0052CC',
          600: '#0041A8',
          700: '#003180',
          800: '#002059',
          900: '#001033',
        },
      },
    },
  },
  plugins: [],
}

export default config
