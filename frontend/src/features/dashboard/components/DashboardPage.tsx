import { Message } from 'primereact/message'
import { Badge } from 'primereact/badge'
import { ProgressBar } from 'primereact/progressbar'
import { useAppSelector } from '@/app/store'
import CsvUploader from './CsvUploader'
import ChartPromptInput from './ChartPromptInput'
import ChartSelector from './ChartSelector'
import DynamicChart from './DynamicChart'
import DataPreviewTable from './DataPreviewTable'

export default function DashboardPage() {
  const { dataset, chartData, error, isLoading } = useAppSelector(s => s.dashboard)

  function formatSep(sep: string) {
    if (sep === '\t') return 'TAB'
    if (sep === ',') return ','
    if (sep === ';') return ';'
    if (sep === '|') return '|'
    return sep
  }

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-800 mb-1">Dashboard CSV</h1>
        <p className="text-gray-500">Sube un CSV y genera gráficas interactivas con IA.</p>
      </div>

      <CsvUploader />

      {error && <Message severity="error" text={error} className="w-full" />}

      {dataset && (
        <div className="space-y-6">
          <div className="flex items-center gap-3 flex-wrap">
            <h2 className="text-lg font-semibold text-gray-700">{dataset.filename}</h2>
            <Badge value={`${dataset.rowCount} filas`} severity="info" />
            <Badge value={`${dataset.columns.length} columnas`} severity="secondary" />
            {dataset.detectedSeparator && (
              <Badge value={`Sep: ${formatSep(dataset.detectedSeparator)}`} severity="secondary" />
            )}
            {dataset.detectedEncoding && (
              <Badge value={`Enc: ${dataset.detectedEncoding}`} severity="secondary" />
            )}
          </div>

          {isLoading && (
            <div className="space-y-1">
              <p className="text-sm text-gray-500">Procesando con IA…</p>
              <ProgressBar mode="indeterminate" style={{ height: '4px' }} />
            </div>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ChartPromptInput />
            <ChartSelector columns={dataset.columns} />
          </div>

          {chartData && <DynamicChart chartData={chartData} />}

          <div>
            <h3 className="text-base font-semibold text-gray-700 mb-3">
              Vista previa (primeras 50 filas)
            </h3>
            <DataPreviewTable dataset={dataset} />
          </div>
        </div>
      )}
    </div>
  )
}
