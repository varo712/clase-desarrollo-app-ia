import type { OcrEngine, PdfExtractionJob } from '@/shared/types/pdf.types'

export interface ExtractParams {
  file: File
  entityTypes: string[]
  ocrEngine: OcrEngine
}

function mapJob(data: Record<string, unknown>): PdfExtractionJob {
  return {
    jobId: data.job_id as string,
    filename: data.filename as string,
    status: data.status as PdfExtractionJob['status'],
    ocrEngine: (data.ocr_engine as string | null) ?? null,
    errorMessage: (data.error_message as string | null) ?? null,
    entities: ((data.entities as Array<Record<string, unknown>>) ?? []).map(e => ({
      id: e.id as string,
      type: e.type as string,
      value: e.value as string,
      context: e.context as string,
      confidence: e.confidence as number,
      pageNumber: e.page_number as number,
    })),
    pageCount: (data.page_count as number | null) ?? null,
    processedAt: (data.processed_at as string | null) ?? null,
  }
}

export async function extractEntities({ file, entityTypes, ocrEngine }: ExtractParams): Promise<PdfExtractionJob> {
  const formData = new FormData()
  formData.append('file', file)
  formData.append('entity_types', JSON.stringify(entityTypes))
  formData.append('ocr_engine', ocrEngine)

  const res = await fetch('/api/v1/pdf/extract', { method: 'POST', body: formData })
  if (!res.ok) throw new Error(`PDF extract error: ${res.statusText}`)
  return mapJob(await res.json())
}

export async function getJob(jobId: string): Promise<PdfExtractionJob> {
  const res = await fetch(`/api/v1/pdf/${jobId}`)
  if (!res.ok) throw new Error(`Job fetch error: ${res.statusText}`)
  return mapJob(await res.json())
}
