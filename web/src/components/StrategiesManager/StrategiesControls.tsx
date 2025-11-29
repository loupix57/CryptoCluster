'use client'

import { useState } from 'react'
import type { StrategyInfo } from './types'

interface StrategiesControlsProps {
  strategies: StrategyInfo[]
  onRefresh: () => void
  activeCount: number
}

/**
 * Contrôles interactifs intégrés pour le gestionnaire de stratégies
 */
export function StrategiesControls({ strategies, onRefresh, activeCount }: StrategiesControlsProps) {
  const [isMenuOpen, setIsMenuOpen] = useState(false)

  return (
    <>
      {/* Menu en haut à droite */}
      <div className="absolute right-4 top-4 z-40">
        <div className="relative">
          <button
            onClick={() => setIsMenuOpen(!isMenuOpen)}
            className={`
              rounded-lg p-2.5 transition-all duration-200 border backdrop-blur-sm
              ${
                isMenuOpen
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

          {isMenuOpen && (
            <>
              <div
                className="fixed inset-0 z-30"
                onClick={() => setIsMenuOpen(false)}
              />
              <div className="absolute right-0 top-12 z-40 w-56 rounded-lg border border-slate-600 bg-slate-800/95 backdrop-blur-sm shadow-2xl">
                <div className="p-2">
                  <div className="mb-2 border-b border-slate-700 pb-2">
                    <h3 className="text-xs font-bold text-white">Actions</h3>
                  </div>

                  <button
                    onClick={() => {
                      onRefresh()
                      setIsMenuOpen(false)
                    }}
                    className="w-full rounded-md px-3 py-2 text-left text-xs font-medium text-slate-200 transition-colors hover:bg-slate-700 hover:text-white"
                  >
                    <span className="flex items-center gap-2">
                      <svg
                        className="h-4 w-4"
                        fill="none"
                        stroke="currentColor"
                        viewBox="0 0 24 24"
                      >
                        <path
                          strokeLinecap="round"
                          strokeLinejoin="round"
                          strokeWidth={2}
                          d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
                        />
                      </svg>
                      <span>Actualiser</span>
                    </span>
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Badge stratégies actives en haut à gauche */}
      <div className="absolute left-4 top-4 z-40">
        <div className="rounded-lg border border-slate-700 bg-slate-800/95 px-4 py-2 backdrop-blur-sm">
          <div className="flex items-center gap-2">
            <div className="h-2 w-2 rounded-full bg-green-500"></div>
            <span className="text-sm font-semibold text-white">
              {activeCount} stratégie{activeCount > 1 ? 's' : ''} active{activeCount > 1 ? 's' : ''}
            </span>
          </div>
        </div>
      </div>
    </>
  )
}

