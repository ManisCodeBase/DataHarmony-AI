import type { Config } from 'tailwindcss'

const config: Config = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        workday: {
          DEFAULT: '#FA4616',
          dark: '#C73710',
          light: '#FB7A55',
          50: '#FFF1EE',
          100: '#FFD9CF',
          200: '#FDB39F',
          300: '#FB8D6F',
          400: '#FA6840',
          500: '#FA4616',
          600: '#C73710',
          700: '#95290C',
          800: '#631B08',
          900: '#320E04',
        },
      },
    },
  },
  plugins: [],
}

export default config
