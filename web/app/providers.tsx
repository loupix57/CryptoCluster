/**
 * Providers pour React Query
 * 
 * Enveloppe l'application avec les providers nécessaires
 * pour React Query (gestion des données API)
 */

'use client'

import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { useState } from 'react'

export default function Providers({ children }: { children: React.ReactNode }) {
  // Créer un QueryClient avec configuration par défaut
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            // Temps de cache par défaut
            staleTime: 60 * 1000, // 1 minute
            // Réessayer en cas d'erreur
            retry: 1,
          },
        },
      })
  )

  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  )
}

