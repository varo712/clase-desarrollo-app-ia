import { useRef } from 'react'
import { Chart } from 'primereact/chart'
import { Button } from 'primereact/button'
import type { ChartDataResponse } from '@/shared/types/dashboard.types'

interface Props {
  chartData: ChartDataResponse
}

const PALETTE = [
  '#3b82f6', '#ef4444', '#22c55e', '#f59e0b', '#8b5cf6',
  '#ec4899', '#14b8a6', '#f97316', '#06b6d4', '#84cc16',
]

export default function DynamicChart({ chartData }: Props) {
  const chartRef = useRef<Chart>(null)
  const { spec, labels, datasets } = chartData

  const chartType = spec.type === 'area' ? 'line' : spec.type

  const data = {
    labels,
    datasets: datasets.map((ds, idx) => ({
      label: ds.label,
      data: ds.data,
      backgroundColor: chartType === 'pie' ? PALETTE : PALETTE[idx % PALETTE.length],
      borderColor: PALETTE[idx % PALETTE.length],
      fill: spec.type === 'area',
      tension: 0.4,
    })),
  }

  const options = {
    responsive: true,
    maintainAspectRatio: true,
    plugins: {
      legend: { position: 'top' as const },
      title: { display: !!spec.title, text: spec.title },
    },
  }

  function downloadPng() {
    const canvas = (
      chartRef.current as unknown as { getChart?: () => { toBase64Image: () => string } }
    )?.getChart?.()
    if (!canvas) return
    const link = document.createElement('a')
    link.download = `${spec.title || 'grafica'}.png`
    link.href = canvas.toBase64Image()
    link.click()
  }

  return (
    <div className="bg-white border rounded-xl p-5 space-y-3">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="font-semibold text-gray-700">
            {spec.title || `${spec.yAxis} por ${spec.xAxis}`}
          </h3>
          <p className="text-xs text-gray-400 mt-0.5">{chartData.rowsAfterFilter} filas</p>
        </div>
        <Button icon="pi pi-download" label="PNG" text onClick={downloadPng} />
      </div>
      <Chart ref={chartRef} type={chartType} data={data} options={options} />
    </div>
  )
}
