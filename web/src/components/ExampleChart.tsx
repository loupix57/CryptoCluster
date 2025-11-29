'use client'

import ReactECharts from 'echarts-for-react'
import type { EChartsOption } from 'echarts'

interface ExampleChartProps {
  title: string
  description: string
  option: EChartsOption
  height?: number
  notes?: React.ReactNode
}

export const ExampleChart = ({ title, description, option, height = 500, notes }: ExampleChartProps) => {
  return (
    <article className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-6">
      <div className="space-y-2">
        <h2 className="text-xl font-semibold text-white">{title}</h2>
        <p className="text-sm text-slate-400">{description}</p>
      </div>
      <div
        className="w-full rounded-xl border border-slate-800 bg-slate-950"
        style={{ height: `${height}px` }}
      >
        <ReactECharts option={option} style={{ height: '100%', width: '100%' }} />
      </div>
      {notes && <div className="text-sm text-slate-400">{notes}</div>}
    </article>
  )
}

