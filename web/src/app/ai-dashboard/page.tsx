'use client'

import { Dashboard } from '@/components/Dashboard'
import { getTemplate } from '@/lib/layoutTemplates'

/**
 * Page AI Dashboard automatique
 * 
 * Utilise le template "ai" avec tous les composants AI optimisés
 */
export default function AIDashboardPage() {
  const layout = getTemplate('ai')

  if (!layout) {
    return (
      <div className="flex h-full items-center justify-center">
        <p className="text-red-400">Template non trouvé</p>
      </div>
    )
  }

  return <Dashboard layout={layout} fullScreen={true} />
}

