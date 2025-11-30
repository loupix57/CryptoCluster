'use client'

import { useState, useRef, useEffect } from 'react'
import { WidgetRenderer } from './WidgetRenderer'
import { WIDGET_CONFIGS } from './widgetConfigs'
import type { DashboardWidget } from './types'

interface WidgetCardProps {
  widget: DashboardWidget
  onRemove: (widgetId: string) => void
  onMinimize: (widgetId: string) => void
  onConfigChange: (widgetId: string, config: Record<string, any>) => void
  onResize?: (widgetId: string, w: number, h: number) => void
  onMove?: (widgetId: string, x: number, y: number) => void
  columns: number
  rowHeight: number
  gap: number
}

/**
 * Carte d'affichage d'un widget dans le dashboard
 * Avec drag & drop et snap-to-grid
 */
export function WidgetCard({
  widget,
  onRemove,
  onMinimize,
  onConfigChange,
  onResize,
  onMove,
  columns,
  rowHeight,
  gap,
}: WidgetCardProps) {
  const [isResizing, setIsResizing] = useState(false)
  const [isDragging, setIsDragging] = useState(false)
  const [dragOffset, setDragOffset] = useState({ x: 0, y: 0 })
  const [dragPosition, setDragPosition] = useState({ x: 0, y: 0 })
  const cardRef = useRef<HTMLDivElement>(null)
  const headerRef = useRef<HTMLDivElement>(null)
  const config = WIDGET_CONFIGS[widget.type]

  if (!config) {
    return null
  }

  // Obtenir la largeur d'une cellule
  const getCellWidth = () => {
    if (!cardRef.current?.parentElement) return 0
    const parentWidth = cardRef.current.parentElement.clientWidth
    const totalGaps = (columns - 1) * gap
    return (parentWidth - totalGaps - gap * 2) / columns
  }

  // Calculer la position en pixels depuis la grille
  const getPixelPosition = (gridX: number, gridY: number) => {
    const cellWidth = getCellWidth()
    return {
      x: gridX * (cellWidth + gap) + gap,
      y: gridY * (rowHeight + gap) + gap,
    }
  }

  // Convertir position pixels en grille (snap-to-grid)
  const getGridPosition = (pixelX: number, pixelY: number) => {
    const cellWidth = getCellWidth()
    if (cellWidth === 0) return { x: widget.x, y: widget.y }
    const gridX = Math.max(0, Math.min(columns - widget.w, Math.round((pixelX - gap) / (cellWidth + gap))))
    const gridY = Math.max(0, Math.round((pixelY - gap) / (rowHeight + gap)))
    return { x: gridX, y: gridY }
  }

  // Gérer le début du drag
  const handleDragStart = (e: React.MouseEvent) => {
    if (e.button !== 0) return // Seulement clic gauche
    if (widget.minimized) return // Pas de drag si minimisé
    if ((e.target as HTMLElement).closest('button')) return // Ignorer les boutons

    e.preventDefault()
    
    const rect = cardRef.current?.getBoundingClientRect()
    if (!rect) return

    const startX = e.clientX
    const startY = e.clientY
    const startGridX = widget.x
    const startGridY = widget.y

    const startPixelPos = getPixelPosition(startGridX, startGridY)
    const offsetX = startX - startPixelPos.x
    const offsetY = startY - startPixelPos.y

    setIsDragging(true)
    setDragOffset({ x: offsetX, y: offsetY })
    setDragPosition({ x: startPixelPos.x, y: startPixelPos.y })

    // Afficher la grille
    const gridOverlay = document.getElementById('grid-overlay')
    if (gridOverlay) {
      gridOverlay.style.opacity = '1'
    }

    let currentGridPos = { x: startGridX, y: startGridY }

    const handleMouseMove = (e: MouseEvent) => {
      const newPixelX = e.clientX - offsetX
      const newPixelY = e.clientY - offsetY

      // Snap to grid
      const gridPos = getGridPosition(newPixelX, newPixelY)
      const snappedPixelPos = getPixelPosition(gridPos.x, gridPos.y)

      currentGridPos = gridPos
      setDragPosition({
        x: snappedPixelPos.x,
        y: snappedPixelPos.y,
      })
    }

    const handleMouseUp = () => {
      onMove?.(widget.id, currentGridPos.x, currentGridPos.y)
      
      setIsDragging(false)
      setDragPosition({ x: 0, y: 0 })
      setDragOffset({ x: 0, y: 0 })
      
      // Cacher la grille
      const gridOverlay = document.getElementById('grid-overlay')
      if (gridOverlay) {
        gridOverlay.style.opacity = '0'
      }
      
      document.removeEventListener('mousemove', handleMouseMove)
      document.removeEventListener('mouseup', handleMouseUp)
    }

    document.addEventListener('mousemove', handleMouseMove)
    document.addEventListener('mouseup', handleMouseUp)
  }

  // Gérer le redimensionnement
  const handleResizeStart = (e: React.MouseEvent) => {
    if (e.button !== 0) return
    e.stopPropagation()
    setIsResizing(true)

    const startX = e.clientX
    const startY = e.clientY
    const startW = widget.w
    const startH = widget.h

    const handleMouseMove = (e: MouseEvent) => {
      const deltaX = e.clientX - startX
      const deltaY = e.clientY - startY

      const cellWidth = getCellWidth()
      if (cellWidth === 0) return

      // Snap to grid pour le redimensionnement
      const deltaW = Math.round(deltaX / (cellWidth + gap))
      const deltaH = Math.round(deltaY / (rowHeight + gap))

      const newW = Math.max(
        config.minWidth,
        Math.min(config.maxWidth || 12, startW + deltaW)
      )
      const newH = Math.max(
        config.minHeight,
        Math.min(config.maxHeight || 12, startH + deltaH)
      )

      onResize?.(widget.id, newW, newH)
    }

    const handleMouseUp = () => {
      setIsResizing(false)
      document.removeEventListener('mousemove', handleMouseMove)
      document.removeEventListener('mouseup', handleMouseUp)
    }

    document.addEventListener('mousemove', handleMouseMove)
    document.addEventListener('mouseup', handleMouseUp)
  }

  // Calculer la largeur du widget en pixels
  const getWidgetWidth = () => {
    const cellWidth = getCellWidth()
    return cellWidth * widget.w + gap * (widget.w - 1)
  }

  // Style dynamique selon l'état
  const cardStyle: React.CSSProperties = isDragging
    ? {
        position: 'fixed',
        left: `${dragPosition.x}px`,
        top: `${dragPosition.y}px`,
        width: `${getWidgetWidth()}px`,
        zIndex: 1000,
        pointerEvents: 'none',
        transform: 'rotate(1deg)',
        boxShadow: '0 20px 60px rgba(0, 0, 0, 0.5)',
      }
    : {
        gridColumn: `span ${widget.w}`,
        gridRow: `span ${widget.h}`,
      }

  return (
    <>
      {/* Widget en position normale */}
      <div
        ref={cardRef}
        className={`
          group relative rounded-xl border transition-all duration-300 ease-out
          ${
            widget.minimized
              ? 'border-slate-700 bg-slate-800/50'
              : 'border-slate-800/80 bg-slate-900/90 backdrop-blur-sm shadow-lg hover:shadow-xl hover:border-slate-700'
          }
          ${isDragging ? 'opacity-0 scale-95' : 'opacity-100 scale-100'}
          ${isResizing ? 'cursor-nwse-resize' : ''}
        `}
        style={!isDragging ? cardStyle : undefined}
      >
        {/* En-tête du widget - zone de drag */}
        <div
          ref={headerRef}
          onMouseDown={handleDragStart}
          className={`
            flex items-center justify-between border-b border-slate-800/50 bg-gradient-to-r from-slate-800/80 to-slate-800/60 px-4 py-2.5
            ${widget.minimized ? 'cursor-pointer' : 'cursor-move'}
            ${isDragging ? 'cursor-grabbing' : 'cursor-grab'}
            transition-colors hover:from-slate-700/80 hover:to-slate-700/60
          `}
          onClick={() => widget.minimized && onMinimize(widget.id)}
        >
          <div className="flex items-center gap-2.5">
            <span className="text-xl">{config.icon}</span>
            <span className="text-sm font-semibold text-white">{widget.title || config.label}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <button
              onClick={(e) => {
                e.stopPropagation()
                onMinimize(widget.id)
              }}
              className="rounded-md p-1.5 text-slate-400 transition-all hover:bg-slate-700/50 hover:text-white active:scale-95"
              title={widget.minimized ? 'Agrandir' : 'Réduire'}
            >
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d={widget.minimized ? 'M4 8V4m0 0h4M4 4l5 5m11-1V4m0 0h-4m4 0l-5 5M4 16v4m0 0h4m-4 0l5-5m11 5l-5-5m5 5v-4m0 4h-4' : 'M20 12H4'}
                />
              </svg>
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation()
                onRemove(widget.id)
              }}
              className="rounded-md p-1.5 text-slate-400 transition-all hover:bg-red-500/20 hover:text-red-400 active:scale-95"
              title="Supprimer"
            >
              <svg className="h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          </div>
        </div>

        {/* Contenu du widget */}
        {!widget.minimized && (
          <div className="relative h-[calc(100%-48px)] overflow-hidden rounded-b-xl">
            <WidgetRenderer widget={widget} onConfigChange={onConfigChange} />

            {/* Poignée de redimensionnement */}
            <div
              className="absolute bottom-0 right-0 z-10 cursor-nwse-resize p-2 opacity-0 transition-opacity group-hover:opacity-100"
              onMouseDown={handleResizeStart}
            >
              <div className="h-5 w-5 rounded-md border-2 border-slate-600 bg-slate-800/80 shadow-lg backdrop-blur-sm">
                <div className="absolute bottom-0.5 right-0.5 h-2 w-2 rounded-sm bg-slate-500"></div>
              </div>
            </div>
          </div>
        )}

        {/* Indicateur de drag (ligne de couleur) */}
        {!widget.minimized && (
          <div
            className="absolute left-0 top-0 h-1 rounded-t-xl transition-all"
            style={{
              background: `linear-gradient(90deg, ${config.color}40, ${config.color}80)`,
              width: isDragging ? '100%' : '0%',
            }}
          />
        )}
      </div>

      {/* Widget fantôme pendant le drag */}
      {isDragging && (() => {
        const gridPos = getGridPosition(dragPosition.x, dragPosition.y)
        return (
          <div
            className="pointer-events-none fixed z-[999] rounded-xl border-2 border-dashed border-blue-500/60 bg-slate-900/40 backdrop-blur-md transition-all duration-150"
            style={{
              left: `${dragPosition.x}px`,
              top: `${dragPosition.y}px`,
              width: `${getWidgetWidth()}px`,
              height: `${widget.h * rowHeight + (widget.h - 1) * gap}px`,
              boxShadow: '0 0 0 2px rgba(59, 130, 246, 0.4), 0 8px 32px rgba(0, 0, 0, 0.4)',
              transform: 'scale(1.02)',
            }}
          >
            <div className="flex h-full items-center justify-center">
              <div className="text-center">
                <p className="text-2xl mb-1 animate-pulse">{config.icon}</p>
                <p className="text-xs font-semibold text-blue-400">{widget.title || config.label}</p>
                <p className="text-[10px] text-blue-500/70 mt-1">Position: ({gridPos.x}, {gridPos.y})</p>
              </div>
            </div>
          </div>
        )
      })()}
    </>
  )
}
