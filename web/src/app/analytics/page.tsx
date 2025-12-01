'use client'

import { Dashboard } from '@/components/Dashboard'
import { getTemplate } from '@/lib/layoutTemplates'

/**
 * Page Analytics automatique
 * 
 * Utilise le template "analytics" pour l'analyse de données
 */
export default function AnalyticsPage() {
  const layout = getTemplate('analytics')

  if (!layout) {
    return (
      <div className="flex h-full items-center justify-center">
        <p className="text-red-400">Template non trouvé</p>
      </div>
    )
  }

  return <Dashboard layout={layout} fullScreen={true} />
}

