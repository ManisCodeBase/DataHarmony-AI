import type { Config } from 'tailwindcss'

const config: Config = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        salesforce: {
          DEFAULT: '#00A1E0',
          dark: '#0070A8',
          light: '#4DC3F0',
          50: '#E5F5FC',
          100: '#BFEAF8',
          200: '#7FD4F1',
          300: '#3FBFEA',
          400: '#00A9E2',
          500: '#00A1E0',
          600: '#0081B3',
          700: '#006186',
          800: '#004159',
          900: '#00202C',
        },
      },
    },
  },
  plugins: [],
}

export default config
