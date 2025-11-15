/** @type {import('next').NextConfig} */
const nextConfig = {
  // Configuration pour le développement
  reactStrictMode: true,
  
  // Variables d'environnement publiques
  env: {
    API_URL: process.env.API_URL || 'http://localhost:8000',
    WS_URL: process.env.WS_URL || 'ws://localhost:8000'
  }
}

module.exports = nextConfig

