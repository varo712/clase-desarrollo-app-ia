import type {
  Aggregation,
  ChartDataResponse,
  ChartFilter,
  ChartSpec,
  ChartType,
  CsvDataset,
  CsvParseOptions,
  FilterOp,
} from '@/shared/types/dashboard.types'

// ---------------------------------------------------------------------------
// Mappers (snake_case → camelCase)
// ---------------------------------------------------------------------------

function mapDataset(data: Record<string, unknown>): CsvDataset {
  return {
    id: data.dataset_id as string,
    filename: data.filename as string,
    rowCount: data.row_count as number,
    columns: ((data.columns as Array<Record<string, unknown>>) ?? []).map(c => ({
      name: c.name as string,
      type: c.type as CsvDataset['columns'][number]['type'],
      sampleValues: c.sample_values as string[],
    })),
    previewRows: (data.preview_rows as Record<string, unknown>[]) ?? [],
    detectedSeparator: (data.detected_separator as string | null) ?? null,
    detectedEncoding: (data.detected_encoding as string | null) ?? null,
  }
}

function mapChartData(data: Record<string, unknown>): ChartDataResponse {
  const spec = data.spec as Record<string, unknown>
  return {
    spec: {
      type: spec.type as ChartType,
      xAxis: spec.x_axis as string,
      yAxis: spec.y_axis as string,
      groupBy: spec.group_by as string | null,
      aggregation: spec.aggregation as Aggregation,
      filters: ((spec.filters as Array<Record<string, unknown>>) ?? []).map(f => ({
        column: f.column as string,
        operator: f.operator as FilterOp,
        value: f.value as string | number | (string | number)[],
      })),
      title: spec.title as string,
    },
    labels: data.labels as string[],
    datasets: data.datasets as Array<{ label: string; data: number[] }>,
    rowsAfterFilter: data.rows_after_filter as number,
  }
}

function specToSnake(spec: ChartSpec): Record<string, unknown> {
  return {
    type: spec.type,
    x_axis: spec.xAxis,
    y_axis: spec.yAxis,
    group_by: spec.groupBy,
    aggregation: spec.aggregation,
    filters: spec.filters.map((f: ChartFilter) => ({
      column: f.column,
      operator: f.operator,
      value: f.value,
    })),
    title: spec.title,
  }
}

// ---------------------------------------------------------------------------
// API calls
// ---------------------------------------------------------------------------

export async function uploadCsv(file: File, options: CsvParseOptions): Promise<CsvDataset> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('separator', options.separator)
  formData.append('encoding', options.encoding)
  formData.append('quote_char', options.quoteChar)

  const res = await fetch('/api/v1/dashboard/parse', { method: 'POST', body: formData })
  if (!res.ok) {
    const detail = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(detail.detail ?? res.statusText)
  }
  return mapDataset(await res.json())
}

export async function fetchDataset(datasetId: string): Promise<CsvDataset> {
  const res = await fetch(`/api/v1/dashboard/datasets/${datasetId}`)
  if (!res.ok) throw new Error(`Dataset fetch error: ${res.statusText}`)
  return mapDataset(await res.json())
}

export async function generateChart(
  datasetId: string,
  prompt: string,
): Promise<ChartDataResponse> {
  const res = await fetch('/api/v1/dashboard/generate-chart', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ dataset_id: datasetId, prompt }),
  })
  if (!res.ok) {
    const detail = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(detail.detail ?? res.statusText)
  }
  return mapChartData(await res.json())
}

export async function computeChart(
  datasetId: string,
  spec: ChartSpec,
): Promise<ChartDataResponse> {
  const res = await fetch('/api/v1/dashboard/chart-data', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ dataset_id: datasetId, spec: specToSnake(spec) }),
  })
  if (!res.ok) {
    const detail = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(detail.detail ?? res.statusText)
  }
  return mapChartData(await res.json())
}
