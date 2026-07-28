import type { Config } from 'tailwindcss'

const config: Config = {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        sap: {
          DEFAULT: '#F0AB00',
          dark: '#C98F00',
          light: '#F5C542',
          50: '#FEF9E7',
          100: '#FDF0BC',
          200: '#FBE07A',
          300: '#F8CF37',
          400: '#F5C010',
          500: '#F0AB00',
          600: '#C98F00',
          700: '#A37200',
          800: '#7C5600',
          900: '#553A00',
        },
      },
    },
  },
  plugins: [],
}

export default config
