export type ColumnType = 'numeric' | 'categorical' | 'date'
export type ChartType = 'bar' | 'line' | 'pie' | 'scatter' | 'area'
export type Separator = ',' | ';' | '\t' | '|' | 'auto'
export type Encoding = 'utf-8' | 'latin-1' | 'windows-1252' | 'iso-8859-15' | 'auto'
export type QuoteChar = '"' | "'" | 'none'
export type FilterOp = 'equals' | 'not_equals' | 'gt' | 'lt' | 'gte' | 'lte' | 'between' | 'contains'
export type Aggregation = 'sum' | 'avg' | 'count' | 'min' | 'max' | 'none'

export interface CsvParseOptions {
  separator: Separator
  encoding: Encoding
  quoteChar: QuoteChar
}

export interface CsvColumn {
  name: string
  type: ColumnType
  sampleValues: string[]
}

export interface CsvDataset {
  id: string
  filename: string
  rowCount: number
  columns: CsvColumn[]
  previewRows: Record<string, unknown>[]
  detectedSeparator: string | null
  detectedEncoding: string | null
}

export interface ChartFilter {
  column: string
  operator: FilterOp
  value: string | number | (string | number)[]
}

export interface ChartSpec {
  type: ChartType
  xAxis: string
  yAxis: string
  groupBy: string | null
  aggregation: Aggregation
  filters: ChartFilter[]
  title: string
}

export interface ChartDataResponse {
  spec: ChartSpec
  labels: string[]
  datasets: Array<{ label: string; data: number[] }>
  rowsAfterFilter: number
}
