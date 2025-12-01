'use client'

import Link from 'next/link'
import { AVAILABLE_TEMPLATES, getAllTemplates } from '@/lib/layoutTemplates'

/**
 * Page de sélection de templates
 * 
 * Affiche tous les templates disponibles avec leurs descriptions
 */
export default function TemplatesPage() {
  const templates = getAllTemplates()

  const templateDescriptions: Record<string, string> = {
    trading: 'Dashboard trading complet avec graphique principal, indicateurs, stratégies et prédictions ML',
    ai: 'Dashboard AI avec tous les composants d\'intelligence artificielle (prédictions, anomalies, sentiment, RL)',
    analytics: 'Dashboard analytics avec graphique large et indicateurs détaillés',
    trading_lite: 'Version allégée du trading avec seulement les composants essentiels',
    ai_focus: 'Focus sur les prédictions ML avec anomalies et sentiment',
    multi_assets: 'Comparaison de plusieurs actifs (BTC, ETH) côte à côte',
  }

  return (
    <div className="min-h-screen w-full bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 p-6">
      <div className="mx-auto max-w-7xl">
        <header className="mb-8">
          <h1 className="mb-2 text-4xl font-semibold text-white">Templates de Layouts</h1>
          <p className="text-base text-slate-300">
            Pages automatiques avec les meilleurs composants, positions et tailles pré-configurés
          </p>
        </header>

        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {AVAILABLE_TEMPLATES.map((templateId) => {
            const template = templates[templateId]
            const widgetCount = template.widgets.length

            return (
              <Link
                key={templateId}
                href={`/${templateId === 'ai' ? 'ai-dashboard' : templateId === 'trading' ? 'trading' : templateId === 'analytics' ? 'analytics' : `#${templateId}`}`}
                className="group rounded-xl border border-slate-800 bg-slate-900/50 p-6 transition-all hover:border-slate-700 hover:bg-slate-900/80 hover:shadow-lg"
              >
                <div className="mb-4 flex items-center justify-between">
                  <h2 className="text-xl font-semibold text-white">{template.name}</h2>
                  <span className="rounded-full bg-blue-600/20 px-3 py-1 text-xs font-semibold text-blue-400">
                    {widgetCount} widget{widgetCount > 1 ? 's' : ''}
                  </span>
                </div>
                <p className="mb-4 text-sm text-slate-400">
                  {templateDescriptions[templateId] || 'Template personnalisé'}
                </p>
                <div className="flex flex-wrap gap-2">
                  {template.widgets.slice(0, 4).map((widget) => (
                    <span
                      key={widget.id}
                      className="rounded-md bg-slate-800 px-2 py-1 text-xs text-slate-300"
                    >
                      {widget.type.replace('-', ' ')}
                    </span>
                  ))}
                  {template.widgets.length > 4 && (
                    <span className="rounded-md bg-slate-800 px-2 py-1 text-xs text-slate-300">
                      +{template.widgets.length - 4}
                    </span>
                  )}
                </div>
                <div className="mt-4 flex items-center gap-2 text-sm text-blue-400 group-hover:text-blue-300">
                  <span>Voir le template</span>
                  <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M9 5l7 7-7 7"
                    />
                  </svg>
                </div>
              </Link>
            )
          })}
        </div>
      </div>
    </div>
  )
}

