import { createSlice, PayloadAction } from '@reduxjs/toolkit'
import type { ExtractionStatus, OcrEngine, PdfExtractionJob } from '@/shared/types/pdf.types'

interface PdfState {
  job: PdfExtractionJob | null
  status: ExtractionStatus
  entityFilter: string
  entityTypes: string[]
  ocrEngine: OcrEngine
  error: string | null
}

const initialState: PdfState = {
  job: null,
  status: 'idle',
  entityFilter: 'ALL',
  entityTypes: [],
  ocrEngine: 'auto',
  error: null,
}

const pdfSlice = createSlice({
  name: 'pdf',
  initialState,
  reducers: {
    setJob(state, action: PayloadAction<PdfExtractionJob>) {
      state.job = action.payload
    },
    setStatus(state, action: PayloadAction<ExtractionStatus>) {
      state.status = action.payload
    },
    setEntityFilter(state, action: PayloadAction<string>) {
      state.entityFilter = action.payload
    },
    setEntityTypes(state, action: PayloadAction<string[]>) {
      state.entityTypes = action.payload
    },
    setOcrEngine(state, action: PayloadAction<OcrEngine>) {
      state.ocrEngine = action.payload
    },
    setError(state, action: PayloadAction<string | null>) {
      state.error = action.payload
    },
    updateEntityValue(state, action: PayloadAction<{ id: string; value: string }>) {
      if (!state.job) return
      const entity = state.job.entities.find(e => e.id === action.payload.id)
      if (entity) entity.value = action.payload.value
    },
    resetPdf(state) {
      state.job = null
      state.status = 'idle'
      state.entityFilter = 'ALL'
      state.error = null
      // Keep entityTypes and ocrEngine so user doesn't have to re-enter them
    },
  },
})

export const {
  setJob,
  setStatus,
  setEntityFilter,
  setEntityTypes,
  setOcrEngine,
  setError,
  updateEntityValue,
  resetPdf,
} = pdfSlice.actions
export default pdfSlice.reducer
