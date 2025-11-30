'use client'

import { useState, useCallback, useMemo, useEffect, useRef } from 'react'
import { WidgetCard } from './WidgetCard'
import { DashboardControls } from './DashboardControls'
import { WIDGET_CONFIGS, RECOMMENDED_WIDGETS } from './widgetConfigs'
import type { DashboardProps, DashboardLayout, DashboardWidget, DashboardWidgetType } from './types'

const STORAGE_KEY = 'dashboard_layout_current'

/**
 * Composant Dashboard modulaire
 * 
 * Permet de combiner plusieurs composants sur une page fullscreen
 * avec système de grille, redimensionnement et réorganisation
 */
export function Dashboard({
  layout: initialLayout,
  onLayoutChange,
  fullScreen = true,
  className = '',
}: DashboardProps) {
  const [layout, setLayout] = useState<DashboardLayout>(
    initialLayout || {
      id: 'default',
      name: 'Dashboard par défaut',
      widgets: [],
      columns: 12,
      rowHeight: 50,
    }
  )
  const [isLoading, setIsLoading] = useState(true)
  const hasLoadedRef = useRef(false)

  // Charger le layout depuis localStorage au démarrage
  useEffect(() => {
    if (hasLoadedRef.current) return
    hasLoadedRef.current = true

    try {
      const savedLayout = localStorage.getItem(STORAGE_KEY)
      if (savedLayout) {
        const parsedLayout = JSON.parse(savedLayout) as DashboardLayout
        // Simuler un délai pour le spinner
        setTimeout(() => {
          setLayout(parsedLayout)
          setIsLoading(false)
        }, 500)
      } else {
        setIsLoading(false)
      }
    } catch (error) {
      console.error('Erreur lors du chargement du layout:', error)
      setIsLoading(false)
    }
  }, [])

  // Sauvegarder automatiquement le layout à chaque changement
  useEffect(() => {
    if (!hasLoadedRef.current) return // Ne pas sauvegarder pendant le chargement initial

    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(layout))
    } catch (error) {
      console.error('Erreur lors de la sauvegarde du layout:', error)
    }
  }, [layout])

  // Trouver la prochaine position disponible pour un nouveau widget
  const findNextPosition = useCallback((): { x: number; y: number } => {
    if (layout.widgets.length === 0) {
      return { x: 0, y: 0 }
    }

    // Trouver la position la plus basse
    const maxY = Math.max(...layout.widgets.map((w) => w.y + w.h))
    return { x: 0, y: maxY }
  }, [layout.widgets])

  // Ajouter un widget
  const handleAddWidget = useCallback(
    (type: DashboardWidgetType) => {
      const config = WIDGET_CONFIGS[type]
      const position = findNextPosition()

      const newWidget: DashboardWidget = {
        id: `${type}_${Date.now()}`,
        type,
        title: config.label,
        x: position.x,
        y: position.y,
        w: config.defaultWidth,
        h: config.defaultHeight,
        config: {},
        minimized: false,
      }

      const newLayout: DashboardLayout = {
        ...layout,
        widgets: [...layout.widgets, newWidget],
      }

      setLayout(newLayout)
      onLayoutChange?.(newLayout)
    },
    [layout, findNextPosition, onLayoutChange]
  )

  // Supprimer un widget
  const handleRemoveWidget = useCallback(
    (widgetId: string) => {
      const newLayout: DashboardLayout = {
        ...layout,
        widgets: layout.widgets.filter((w) => w.id !== widgetId),
      }
      setLayout(newLayout)
      onLayoutChange?.(newLayout)
    },
    [layout, onLayoutChange]
  )

  // Minimiser/agrandir un widget
  const handleMinimizeWidget = useCallback(
    (widgetId: string) => {
      const newLayout: DashboardLayout = {
        ...layout,
        widgets: layout.widgets.map((w) =>
          w.id === widgetId ? { ...w, minimized: !w.minimized } : w
        ),
      }
      setLayout(newLayout)
      onLayoutChange?.(newLayout)
    },
    [layout, onLayoutChange]
  )

  // Déplacer un widget
  const handleMoveWidget = useCallback(
    (widgetId: string, x: number, y: number) => {
      // Vérifier les collisions
      const widget = layout.widgets.find((w) => w.id === widgetId)
      if (!widget) return

      // Vérifier que la nouvelle position est valide
      if (x < 0 || y < 0 || x + widget.w > layout.columns) {
        return
      }

      // Vérifier les collisions avec les autres widgets
      const hasCollision = layout.widgets.some((w) => {
        if (w.id === widgetId) return false
        return !(
          x + widget.w <= w.x ||
          x >= w.x + w.w ||
          y + widget.h <= w.y ||
          y >= w.y + w.h
        )
      })

      if (hasCollision) {
        // Essayer de trouver une position proche sans collision
        let found = false
        for (let offsetY = 0; offsetY < 20 && !found; offsetY++) {
          for (let offsetX = -2; offsetX <= 2 && !found; offsetX++) {
            const testX = x + offsetX
            const testY = y + offsetY
            if (testX < 0 || testY < 0 || testX + widget.w > layout.columns) continue

            const testCollision = layout.widgets.some((w) => {
              if (w.id === widgetId) return false
              return !(
                testX + widget.w <= w.x ||
                testX >= w.x + w.w ||
                testY + widget.h <= w.y ||
                testY >= w.y + w.h
              )
            })

            if (!testCollision) {
              x = testX
              y = testY
              found = true
            }
          }
        }
      }

      const newLayout: DashboardLayout = {
        ...layout,
        widgets: layout.widgets.map((w) => (w.id === widgetId ? { ...w, x, y } : w)),
      }
      setLayout(newLayout)
      onLayoutChange?.(newLayout)
    },
    [layout, onLayoutChange]
  )

  // Redimensionner un widget
  const handleResizeWidget = useCallback(
    (widgetId: string, w: number, h: number) => {
      const widget = layout.widgets.find((w) => w.id === widgetId)
      if (!widget) return

      const config = WIDGET_CONFIGS[widget.type]
      const newW = Math.max(config.minWidth, Math.min(config.maxWidth || 12, w))
      const newH = Math.max(config.minHeight, Math.min(config.maxHeight || 12, h))

      // Vérifier les collisions après redimensionnement
      const hasCollision = layout.widgets.some((w) => {
        if (w.id === widgetId) return false
        return !(
          widget.x + newW <= w.x ||
          widget.x >= w.x + w.w ||
          widget.y + newH <= w.y ||
          widget.y >= w.y + w.h
        )
      })

      if (hasCollision) {
        return // Ne pas redimensionner si collision
      }

      const newLayout: DashboardLayout = {
        ...layout,
        widgets: layout.widgets.map((w) => (w.id === widgetId ? { ...w, w: newW, h: newH } : w)),
      }
      setLayout(newLayout)
      onLayoutChange?.(newLayout)
    },
    [layout, onLayoutChange]
  )

  // Mettre à jour la config d'un widget
  const handleConfigChange = useCallback(
    (widgetId: string, config: Record<string, any>) => {
      const newLayout: DashboardLayout = {
        ...layout,
        widgets: layout.widgets.map((w) =>
          w.id === widgetId ? { ...w, config: { ...w.config, ...config } } : w
        ),
      }
      setLayout(newLayout)
      onLayoutChange?.(newLayout)
    },
    [layout, onLayoutChange]
  )

  // Sauvegarder le layout (pour les sauvegardes multiples)
  const handleSaveLayout = useCallback(() => {
    try {
      const savedLayouts = JSON.parse(localStorage.getItem('dashboard_layouts') || '[]')
      savedLayouts.push({ ...layout, id: `layout_${Date.now()}` })
      localStorage.setItem('dashboard_layouts', JSON.stringify(savedLayouts))
      alert('Layout sauvegardé !')
    } catch (error) {
      console.error('Erreur lors de la sauvegarde:', error)
    }
  }, [layout])

  // Réinitialiser le layout
  const handleResetLayout = useCallback(() => {
    const defaultLayout: DashboardLayout = {
      id: 'default',
      name: 'Dashboard par défaut',
      widgets: RECOMMENDED_WIDGETS.map((type, index) => {
        const config = WIDGET_CONFIGS[type]
        return {
          id: `${type}_${Date.now()}_${index}`,
          type,
          title: config.label,
          x: (index % 2) * 6,
          y: Math.floor(index / 2) * 8,
          w: config.defaultWidth,
          h: config.defaultHeight,
          config: {},
          minimized: false,
        }
      }),
      columns: 12,
      rowHeight: 50,
    }
    setLayout(defaultLayout)
    onLayoutChange?.(defaultLayout)
  }, [onLayoutChange])

  // Vider le layout
  const handleClearLayout = useCallback(() => {
    if (confirm('Supprimer tous les widgets ?')) {
      const newLayout: DashboardLayout = {
        ...layout,
        widgets: [],
      }
      setLayout(newLayout)
      onLayoutChange?.(newLayout)
    }
  }, [layout, onLayoutChange])

  // Calculer la hauteur totale nécessaire
  const totalHeight = useMemo(() => {
    if (layout.widgets.length === 0) return 400
    const maxY = Math.max(...layout.widgets.map((w) => w.y + w.h))
    return maxY * layout.rowHeight + 100
  }, [layout.widgets, layout.rowHeight])

  const containerClass = fullScreen
    ? 'fixed inset-0 w-full h-full bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 overflow-auto'
    : `relative w-full bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 rounded-lg overflow-auto ${className}`

  // Spinner de chargement
  if (isLoading) {
    return (
      <div className={containerClass}>
        <div className="flex h-full items-center justify-center">
          <div className="text-center">
            <div className="mb-4 inline-block h-12 w-12 animate-spin rounded-full border-4 border-solid border-blue-500 border-r-transparent"></div>
            <p className="text-sm font-semibold text-slate-300">Chargement du dashboard...</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className={containerClass}>
      {/* Contrôles avec marge en haut */}
      <div className="pt-4">
        <DashboardControls
          layout={layout}
          onAddWidget={handleAddWidget}
          onSaveLayout={handleSaveLayout}
          onLoadLayout={(l) => {
            setLayout(l)
            onLayoutChange?.(l)
          }}
          onClearLayout={handleClearLayout}
          onResetLayout={handleResetLayout}
        />
      </div>

      {/* Grille de widgets avec guide visuel */}
      <div className="relative mt-20">
        {/* Guide de grille (visible au hover ou pendant le drag) */}
        <div
          className="absolute inset-0 pointer-events-none opacity-0 transition-opacity duration-300 group-hover:opacity-100"
          style={{
            backgroundImage: `
              linear-gradient(to right, rgba(59, 130, 246, 0.08) 1px, transparent 1px),
              linear-gradient(to bottom, rgba(59, 130, 246, 0.08) 1px, transparent 1px)
            `,
            backgroundSize: `${100 / layout.columns}% ${layout.rowHeight + 16}px`,
            padding: '16px',
          }}
        />

        {/* Grille de widgets */}
        <div
          className="relative p-4"
          style={{
            display: 'grid',
            gridTemplateColumns: `repeat(${layout.columns}, 1fr)`,
            gridAutoRows: `${layout.rowHeight}px`,
            gap: '16px',
            minHeight: `${totalHeight}px`,
          }}
        >
          {/* Overlay de grille visible pendant le drag */}
          <div
            className="absolute inset-0 pointer-events-none opacity-0 transition-opacity duration-200"
            id="grid-overlay"
            style={{
              backgroundImage: `
                linear-gradient(to right, rgba(59, 130, 246, 0.12) 1px, transparent 1px),
                linear-gradient(to bottom, rgba(59, 130, 246, 0.12) 1px, transparent 1px)
              `,
              backgroundSize: `${100 / layout.columns}% ${layout.rowHeight + 16}px`,
              padding: '16px',
            }}
          />
          {layout.widgets.map((widget) => (
            <WidgetCard
              key={widget.id}
              widget={widget}
              onRemove={handleRemoveWidget}
              onMinimize={handleMinimizeWidget}
              onConfigChange={handleConfigChange}
              onResize={handleResizeWidget}
              onMove={handleMoveWidget}
              columns={layout.columns}
              rowHeight={layout.rowHeight}
              gap={16}
            />
          ))}

          {/* Message si aucun widget */}
          {layout.widgets.length === 0 && (
            <div className="col-span-full flex items-center justify-center py-20">
              <div className="text-center">
                <p className="mb-4 text-4xl">📊</p>
                <p className="text-xl font-semibold text-white">Dashboard vide</p>
                <p className="mt-2 text-sm text-slate-400">
                  Cliquez sur "+ Ajouter un widget" pour commencer
                </p>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

