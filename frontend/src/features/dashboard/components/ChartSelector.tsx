import { useEffect, useState } from 'react'
import { Dropdown } from 'primereact/dropdown'
import { InputText } from 'primereact/inputtext'
import { Button } from 'primereact/button'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { setChartSpec } from '../store/dashboardSlice'
import { useChartGeneration } from '../hooks/useChartGeneration'
import type {
  Aggregation,
  ChartFilter,
  ChartSpec,
  ChartType,
  CsvColumn,
  FilterOp,
} from '@/shared/types/dashboard.types'

const CHART_TYPES: Array<{ value: ChartType; label: string; icon: string }> = [
  { value: 'bar', label: 'Barras', icon: 'pi-chart-bar' },
  { value: 'line', label: 'Líneas', icon: 'pi-chart-line' },
  { value: 'pie', label: 'Pastel', icon: 'pi-chart-pie' },
  { value: 'scatter', label: 'Dispersión', icon: 'pi-circle' },
  { value: 'area', label: 'Área', icon: 'pi-chart-line' },
]

const AGGREGATION_OPTIONS: Array<{ label: string; value: Aggregation }> = [
  { label: 'Suma', value: 'sum' },
  { label: 'Media', value: 'avg' },
  { label: 'Recuento', value: 'count' },
  { label: 'Mínimo', value: 'min' },
  { label: 'Máximo', value: 'max' },
  { label: 'Sin agregar', value: 'none' },
]

const FILTER_OPERATORS: Array<{ label: string; value: FilterOp }> = [
  { label: '= igual a', value: 'equals' },
  { label: '≠ distinto de', value: 'not_equals' },
  { label: '> mayor que', value: 'gt' },
  { label: '< menor que', value: 'lt' },
  { label: '≥ mayor o igual', value: 'gte' },
  { label: '≤ menor o igual', value: 'lte' },
  { label: 'entre', value: 'between' },
  { label: 'contiene', value: 'contains' },
]

interface Props {
  columns: CsvColumn[]
}

export default function ChartSelector({ columns }: Props) {
  const dispatch = useAppDispatch()
  const chartSpec = useAppSelector(s => s.dashboard.chartSpec)
  const { recompute, isRecomputing } = useChartGeneration()

  const [chartType, setChartType] = useState<ChartType>('bar')
  const [xAxis, setXAxis] = useState(columns[0]?.name ?? '')
  const [yAxis, setYAxis] = useState(columns.find(c => c.type === 'numeric')?.name ?? '')
  const [groupBy, setGroupBy] = useState<string | null>(null)
  const [aggregation, setAggregation] = useState<Aggregation>('sum')
  const [title, setTitle] = useState('')
  const [filters, setFilters] = useState<ChartFilter[]>([])

  // Pre-fill local state when LLM generates a spec
  useEffect(() => {
    if (!chartSpec) return
    setChartType(chartSpec.type)
    setXAxis(chartSpec.xAxis)
    setYAxis(chartSpec.yAxis)
    setGroupBy(chartSpec.groupBy)
    setAggregation(chartSpec.aggregation)
    setTitle(chartSpec.title)
    setFilters(chartSpec.filters)
  }, [chartSpec])

  const columnOptions = columns.map(c => ({ label: `${c.name} (${c.type})`, value: c.name }))
  const nullableOptions = [{ label: 'Ninguno', value: null }, ...columnOptions]

  function buildSpec(): ChartSpec {
    return { type: chartType, xAxis, yAxis, groupBy, aggregation, filters, title }
  }

  function generate() {
    if (!xAxis || !yAxis) return
    const spec = buildSpec()
    dispatch(setChartSpec(spec))
    recompute(spec)
  }

  function addFilter() {
    setFilters(prev => [
      ...prev,
      { column: columns[0]?.name ?? '', operator: 'equals', value: '' },
    ])
  }

  function removeFilter(idx: number) {
    setFilters(prev => prev.filter((_, i) => i !== idx))
  }

  function updateFilter(idx: number, patch: Partial<ChartFilter>) {
    setFilters(prev => prev.map((f, i) => (i === idx ? { ...f, ...patch } : f)))
  }

  return (
    <div className="bg-white border rounded-xl p-5 space-y-4">
      <h3 className="font-semibold text-gray-700">Configurar gráfica manualmente</h3>

      <div>
        <label className="text-sm text-gray-500 block mb-2">Tipo de gráfica</label>
        <div className="flex gap-2 flex-wrap">
          {CHART_TYPES.map(ct => (
            <button
              key={ct.value}
              onClick={() => setChartType(ct.value)}
              className={`flex items-center gap-1.5 px-3 py-2 rounded-lg border text-sm transition-colors ${
                chartType === ct.value
                  ? 'border-blue-500 bg-blue-50 text-blue-700'
                  : 'border-gray-200 text-gray-600 hover:border-blue-300'
              }`}
            >
              <i className={`pi ${ct.icon}`} />
              {ct.label}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div>
          <label className="text-sm text-gray-500 block mb-1">Eje X</label>
          <Dropdown value={xAxis} options={columnOptions} onChange={e => setXAxis(e.value)} className="w-full" />
        </div>
        <div>
          <label className="text-sm text-gray-500 block mb-1">Eje Y</label>
          <Dropdown value={yAxis} options={columnOptions} onChange={e => setYAxis(e.value)} className="w-full" />
        </div>
        <div>
          <label className="text-sm text-gray-500 block mb-1">Agrupar por</label>
          <Dropdown value={groupBy} options={nullableOptions} onChange={e => setGroupBy(e.value)} className="w-full" />
        </div>
        <div>
          <label className="text-sm text-gray-500 block mb-1">Agregación</label>
          <Dropdown value={aggregation} options={AGGREGATION_OPTIONS} onChange={e => setAggregation(e.value)} className="w-full" />
        </div>
      </div>

      <div>
        <label className="text-sm text-gray-500 block mb-1">Título</label>
        <InputText
          value={title}
          onChange={e => setTitle(e.target.value)}
          placeholder="Título de la gráfica"
          className="w-full"
        />
      </div>

      {/* Filters */}
      <div className="space-y-2">
        <div className="flex items-center justify-between">
          <label className="text-sm text-gray-500">Filtros</label>
          <Button
            label="+ Filtro"
            size="small"
            text
            onClick={addFilter}
          />
        </div>

        {filters.map((f, idx) => (
          <div key={idx} className="flex gap-2 items-start flex-wrap">
            <Dropdown
              value={f.column}
              options={columnOptions}
              onChange={e => updateFilter(idx, { column: e.value })}
              className="flex-1 min-w-[120px]"
            />
            <Dropdown
              value={f.operator}
              options={FILTER_OPERATORS}
              onChange={e => updateFilter(idx, { operator: e.value, value: '' })}
              className="flex-1 min-w-[130px]"
            />
            {f.operator === 'between' ? (
              <div className="flex gap-1 flex-1 min-w-[160px]">
                <InputText
                  value={Array.isArray(f.value) ? String(f.value[0] ?? '') : ''}
                  onChange={e => updateFilter(idx, { value: [e.target.value, Array.isArray(f.value) ? String(f.value[1] ?? '') : ''] })}
                  placeholder="Min"
                  className="w-1/2"
                />
                <InputText
                  value={Array.isArray(f.value) ? String(f.value[1] ?? '') : ''}
                  onChange={e => updateFilter(idx, { value: [Array.isArray(f.value) ? String(f.value[0] ?? '') : '', e.target.value] })}
                  placeholder="Max"
                  className="w-1/2"
                />
              </div>
            ) : (
              <InputText
                value={String(f.value)}
                onChange={e => updateFilter(idx, { value: e.target.value })}
                placeholder="Valor"
                className="flex-1 min-w-[100px]"
              />
            )}
            <Button
              icon="pi pi-times"
              text
              severity="danger"
              size="small"
              onClick={() => removeFilter(idx)}
            />
          </div>
        ))}
      </div>

      <Button
        label={isRecomputing ? 'Calculando…' : 'Generar gráfica'}
        icon={isRecomputing ? 'pi pi-spin pi-spinner' : 'pi pi-chart-bar'}
        onClick={generate}
        disabled={!xAxis || !yAxis || isRecomputing}
        className="w-full"
      />
    </div>
  )
}
