/**
 * Layout principal de l'application
 * 
 * Ce composant enveloppe toutes les pages et définit
 * la structure globale (header, navigation, etc.)
 */

import './globals.css'
import { Inter } from 'next/font/google'
import Providers from './providers'

const inter = Inter({ subsets: ['latin'] })

export const metadata = {
  title: 'CryptoCluster - Trading Interface',
  description: 'Interface de trading pour CryptoCluster',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="fr">
      <body className={inter.className}>
        <Providers>
        <div className="min-h-screen bg-trading-bg text-white">
          {/* Header avec navigation */}
          <header className="bg-trading-card border-b border-gray-700">
            <div className="container mx-auto px-4 py-4">
              <div className="flex items-center justify-between">
                <h1 className="text-2xl font-bold">CryptoCluster</h1>
                <nav className="flex gap-4">
                  <a href="/" className="hover:text-trading-green transition">
                    Dashboard
                  </a>
                  <a href="/chart" className="hover:text-trading-green transition">
                    Graphiques
                  </a>
                  <a href="/strategies" className="hover:text-trading-green transition">
                    Stratégies
                  </a>
                </nav>
              </div>
            </div>
          </header>

          {/* Contenu principal */}
          <main className="container mx-auto px-4 py-8">
            {children}
          </main>

          {/* Footer */}
          <footer className="bg-trading-card border-t border-gray-700 mt-auto">
            <div className="container mx-auto px-4 py-4 text-center text-sm text-gray-400">
              CryptoCluster Trading Interface v1.0.0
            </div>
          </footer>
        </div>
        </Providers>
      </body>
    </html>
  )
}

