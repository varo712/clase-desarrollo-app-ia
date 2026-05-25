export type EntityType = string

export type OcrEngine = 'auto' | 'tesseract' | 'vlm'

export type ExtractionStatus = 'idle' | 'uploading' | 'pending' | 'processing' | 'done' | 'error' | 'failed'

export interface ExtractedEntity {
  id: string
  type: string
  value: string
  context: string
  confidence: number
  pageNumber: number
}

export interface PdfExtractionJob {
  jobId: string
  filename: string
  status: ExtractionStatus
  ocrEngine: string | null
  errorMessage: string | null
  entities: ExtractedEntity[]
  pageCount: number | null
  processedAt: string | null
}
