/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Official GIKI institutional navy primary
        navy: {
          50: '#eef3f9',
          100: '#d5e1f0',
          200: '#b0c6e2',
          300: '#82a3cf',
          400: '#537cb5',
          500: '#2d5b97',
          600: '#1c447a',
          700: '#143563',
          800: '#0e284d',
          900: '#091f3d',
          950: '#061730',
        },
        // GIKI royal blue accent. `sky` is mapped to the same scale.
        accent: {
          50: '#eef4fb',
          100: '#d8e6f7',
          200: '#b3cef0',
          300: '#82aee5',
          400: '#4e89d4',
          500: '#2768b8',
          600: '#185199',
          700: '#12407c',
          800: '#0e3365',
          900: '#0b284f',
        },
        sky: {
          50: '#eef4fb',
          100: '#d8e6f7',
          200: '#b3cef0',
          300: '#82aee5',
          400: '#4e89d4',
          500: '#2768b8',
          600: '#185199',
          700: '#12407c',
          800: '#0e3365',
          900: '#0b284f',
        },
        // GIKI prestige gold accent
        gold: {
          50: '#fbf7eb',
          100: '#f5eccf',
          200: '#ebd79e',
          300: '#dfbe67',
          400: '#d2a53b',
          500: '#c08e26',
          600: '#a3711c',
          700: '#835619',
          800: '#6c451b',
          900: '#5a391b',
        },
        // Clean crisp campus off-white background
        paper: '#f6f8fb',
        // Restrained teal accent
        teal: {
          50: '#f0fdfa',
          100: '#ccfbf1',
          200: '#99f6e4',
          300: '#5eead4',
          400: '#2dd4bf',
          500: '#14b8a6',
          600: '#0d9488',
          700: '#0f766e',
          800: '#115e59',
          900: '#134e4a',
        },
        // Warm surface colors
        surface: {
          50: '#fafaf9',
          100: '#f5f5f4',
          200: '#e7e5e4',
          300: '#d6d3d1',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'sans-serif'],
        display: ['"Source Serif 4"', 'Georgia', 'serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      fontSize: {
        'xs': ['0.75rem', { lineHeight: '1rem' }],
        'sm': ['0.875rem', { lineHeight: '1.25rem' }],
        'base': ['1rem', { lineHeight: '1.5rem' }],
        'lg': ['1.125rem', { lineHeight: '1.75rem' }],
        'xl': ['1.25rem', { lineHeight: '1.75rem' }],
        '2xl': ['1.5rem', { lineHeight: '2rem' }],
        '3xl': ['1.875rem', { lineHeight: '2.25rem' }],
        '4xl': ['2.25rem', { lineHeight: '2.5rem' }],
      },
      boxShadow: {
        'card': '0 1px 3px 0 rgba(0, 0, 0, 0.06), 0 1px 2px -1px rgba(0, 0, 0, 0.06)',
        'card-hover': '0 4px 6px -1px rgba(0, 0, 0, 0.08), 0 2px 4px -2px rgba(0, 0, 0, 0.05)',
        'sidebar': '2px 0 8px -2px rgba(0, 0, 0, 0.08)',
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-in': 'slideIn 0.3s ease-out',
        'slide-up': 'slideUp 0.3s ease-out',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideIn: {
          '0%': { opacity: '0', transform: 'translateX(-8px)' },
          '100%': { opacity: '1', transform: 'translateX(0)' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}
