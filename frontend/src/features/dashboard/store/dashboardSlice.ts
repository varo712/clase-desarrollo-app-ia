import { createSlice, PayloadAction } from '@reduxjs/toolkit'
import type {
  ChartDataResponse,
  ChartSpec,
  CsvDataset,
  CsvParseOptions,
} from '@/shared/types/dashboard.types'

interface DashboardState {
  dataset: CsvDataset | null
  parseOptions: CsvParseOptions
  chartSpec: ChartSpec | null
  chartData: ChartDataResponse | null
  userPrompt: string
  isLoading: boolean
  error: string | null
}

const initialState: DashboardState = {
  dataset: null,
  parseOptions: { separator: 'auto', encoding: 'auto', quoteChar: '"' },
  chartSpec: null,
  chartData: null,
  userPrompt: '',
  isLoading: false,
  error: null,
}

const dashboardSlice = createSlice({
  name: 'dashboard',
  initialState,
  reducers: {
    setDataset(state, action: PayloadAction<CsvDataset>) {
      state.dataset = action.payload
      state.chartSpec = null
      state.chartData = null
      state.error = null
    },
    setParseOptions(state, action: PayloadAction<CsvParseOptions>) {
      state.parseOptions = action.payload
    },
    setChartSpec(state, action: PayloadAction<ChartSpec>) {
      state.chartSpec = action.payload
    },
    setChartData(state, action: PayloadAction<ChartDataResponse>) {
      state.chartData = action.payload
    },
    setUserPrompt(state, action: PayloadAction<string>) {
      state.userPrompt = action.payload
    },
    setLoading(state, action: PayloadAction<boolean>) {
      state.isLoading = action.payload
    },
    setError(state, action: PayloadAction<string | null>) {
      state.error = action.payload
    },
    resetDashboard(state) {
      state.dataset = null
      state.chartSpec = null
      state.chartData = null
      state.userPrompt = ''
      state.isLoading = false
      state.error = null
    },
  },
})

export const {
  setDataset,
  setParseOptions,
  setChartSpec,
  setChartData,
  setUserPrompt,
  setLoading,
  setError,
  resetDashboard,
} = dashboardSlice.actions
export default dashboardSlice.reducer
