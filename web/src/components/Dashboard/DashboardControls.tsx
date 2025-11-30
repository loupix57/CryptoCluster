'use client'

import { useState } from 'react'
import { AVAILABLE_WIDGETS, WIDGET_CONFIGS, RECOMMENDED_WIDGETS } from './widgetConfigs'
import type { DashboardWidgetType, DashboardLayout } from './types'

interface DashboardControlsProps {
  layout: DashboardLayout
  onAddWidget: (type: DashboardWidgetType) => void
  onSaveLayout: () => void
  onLoadLayout: (layout: DashboardLayout) => void
  onClearLayout: () => void
  onResetLayout: () => void
}

/**
 * Contrôles interactifs pour le dashboard
 */
export function DashboardControls({
  layout,
  onAddWidget,
  onSaveLayout,
  onLoadLayout,
  onClearLayout,
  onResetLayout,
}: DashboardControlsProps) {
  const [isWidgetMenuOpen, setIsWidgetMenuOpen] = useState(false)
  const [isLayoutMenuOpen, setIsLayoutMenuOpen] = useState(false)

  return (
    <>
      {/* Menu d'ajout de widgets (en haut à gauche) */}
      <div className="absolute left-4 top-0 z-50">
        <div className="relative">
          <button
            onClick={() => {
              setIsWidgetMenuOpen(!isWidgetMenuOpen)
              setIsLayoutMenuOpen(false)
            }}
            className={`
              rounded-lg px-4 py-2.5 text-sm font-semibold transition-all duration-200 border backdrop-blur-sm
              ${
                isWidgetMenuOpen
                  ? 'bg-blue-600 text-white border-blue-500 shadow-lg'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95'
              }
            `}
          >
            + Ajouter un widget
          </button>

          {isWidgetMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-40"
                onClick={() => setIsWidgetMenuOpen(false)}
              />
              <div className="absolute left-0 top-14 z-50 w-80 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl">
                <div className="p-3">
                  <div className="mb-3 border-b border-slate-700 pb-2">
                    <h3 className="text-sm font-bold text-white">Widgets disponibles</h3>
                  </div>

                  {/* Widgets recommandés */}
                  <div className="mb-3">
                    <p className="mb-2 text-xs font-semibold text-slate-400">Recommandés</p>
                    <div className="space-y-1">
                      {RECOMMENDED_WIDGETS.map((widgetType) => {
                        const config = WIDGET_CONFIGS[widgetType]
                        return (
                          <button
                            key={widgetType}
                            onClick={() => {
                              onAddWidget(widgetType)
                              setIsWidgetMenuOpen(false)
                            }}
                            className="w-full rounded-md px-3 py-2 text-left text-sm transition-colors hover:bg-slate-700"
                          >
                            <div className="flex items-center gap-2">
                              <span>{config.icon}</span>
                              <div className="flex-1">
                                <p className="font-medium text-white">{config.label}</p>
                                <p className="text-xs text-slate-400">{config.description}</p>
                              </div>
                            </div>
                          </button>
                        )
                      })}
                    </div>
                  </div>

                  <div className="my-2 border-t border-slate-700" />

                  {/* Tous les widgets */}
                  <div>
                    <p className="mb-2 text-xs font-semibold text-slate-400">Tous les widgets</p>
                    <div className="max-h-64 space-y-1 overflow-y-auto">
                      {AVAILABLE_WIDGETS.filter((w) => !RECOMMENDED_WIDGETS.includes(w)).map((widgetType) => {
                        const config = WIDGET_CONFIGS[widgetType]
                        return (
                          <button
                            key={widgetType}
                            onClick={() => {
                              onAddWidget(widgetType)
                              setIsWidgetMenuOpen(false)
                            }}
                            className="w-full rounded-md px-3 py-2 text-left text-sm transition-colors hover:bg-slate-700"
                          >
                            <div className="flex items-center gap-2">
                              <span>{config.icon}</span>
                              <div className="flex-1">
                                <p className="font-medium text-white">{config.label}</p>
                                <p className="text-xs text-slate-400">{config.description}</p>
                              </div>
                            </div>
                          </button>
                        )
                      })}
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Menu de gestion des layouts (en haut à droite) */}
      <div className="absolute right-4 top-0 z-50 flex gap-2">
        <div className="relative">
          <button
            onClick={() => {
              setIsLayoutMenuOpen(!isLayoutMenuOpen)
              setIsWidgetMenuOpen(false)
            }}
            className={`
              rounded-lg p-2.5 transition-all duration-200 border backdrop-blur-sm
              ${
                isLayoutMenuOpen
                  ? 'bg-blue-600 text-white border-blue-500 shadow-lg'
                  : 'bg-slate-800/95 text-slate-200 border-slate-700 hover:bg-slate-700/95'
              }
            `}
          >
            <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"
              />
            </svg>
          </button>

          {isLayoutMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-40"
                onClick={() => setIsLayoutMenuOpen(false)}
              />
              <div className="absolute right-0 top-14 z-50 w-56 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl">
                <div className="p-2">
                  <div className="mb-2 border-b border-slate-700 pb-2">
                    <h3 className="text-xs font-bold text-white">Layout</h3>
                  </div>

                  <button
                    onClick={() => {
                      onSaveLayout()
                      setIsLayoutMenuOpen(false)
                    }}
                    className="w-full rounded-md px-3 py-2 text-left text-xs font-medium text-slate-200 transition-colors hover:bg-slate-700 hover:text-white"
                  >
                    <span className="flex items-center gap-2">
                      <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4"
                        />
                      </svg>
                      <span>Sauvegarder le layout</span>
                    </span>
                  </button>

                  <button
                    onClick={() => {
                      onResetLayout()
                      setIsLayoutMenuOpen(false)
                    }}
                    className="w-full rounded-md px-3 py-2 text-left text-xs font-medium text-slate-200 transition-colors hover:bg-slate-700 hover:text-white"
                  >
                    <span className="flex items-center gap-2">
                      <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                        />
                      </svg>
                      <span>Réinitialiser</span>
                    </span>
                  </button>

                  <button
                    onClick={() => {
                      onClearLayout()
                      setIsLayoutMenuOpen(false)
                    }}
                    className="w-full rounded-md px-3 py-2 text-left text-xs font-medium text-red-400 transition-colors hover:bg-slate-700 hover:text-red-300"
                  >
                    <span className="flex items-center gap-2">
                      <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"
                        />
                      </svg>
                      <span>Tout supprimer</span>
                    </span>
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Compteur de widgets en haut au centre */}
      <div className="absolute left-1/2 top-0 z-50 -translate-x-1/2 transform">
        <div className="rounded-lg border border-slate-700/80 bg-slate-800/95 px-4 py-2 backdrop-blur-sm shadow-lg">
          <span className="text-sm font-semibold text-white">
            {layout.widgets.length} widget{layout.widgets.length > 1 ? 's' : ''}
          </span>
        </div>
      </div>

      {/* Indicateur d'aide pour drag & drop */}
      {layout.widgets.length > 0 && (
        <div className="absolute bottom-4 left-1/2 z-50 -translate-x-1/2 transform">
          <div className="rounded-lg border border-slate-700/50 bg-slate-800/80 px-3 py-1.5 backdrop-blur-sm opacity-0 transition-opacity duration-300 hover:opacity-100">
            <p className="text-xs text-slate-400">
              💡 Glissez-déposez les widgets par leur en-tête pour les réorganiser
            </p>
          </div>
        </div>
      )}
    </>
  )
}

