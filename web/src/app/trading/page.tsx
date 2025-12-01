'use client'

import { Dashboard } from '@/components/Dashboard'
import { getTemplate } from '@/lib/layoutTemplates'

/**
 * Page Trading automatique
 * 
 * Utilise le template "trading" avec les meilleurs composants, positions et tailles
 */
export default function TradingPage() {
  const layout = getTemplate('trading')

  if (!layout) {
    return (
      <div className="flex h-full items-center justify-center">
        <p className="text-red-400">Template non trouvé</p>
      </div>
    )
  }

  return <Dashboard layout={layout} fullScreen={true} />
}

