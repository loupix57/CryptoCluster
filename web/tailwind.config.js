/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // Couleurs pour le trading
        // Vert pour les gains, rouge pour les pertes
        'trading-green': '#10b981',
        'trading-red': '#ef4444',
        'trading-bg': '#0f172a', // Fond sombre
        'trading-card': '#1e293b', // Cartes
      },
    },
  },
  plugins: [],
}

