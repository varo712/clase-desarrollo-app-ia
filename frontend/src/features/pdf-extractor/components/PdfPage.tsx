import { Message } from 'primereact/message'
import { Badge } from 'primereact/badge'
import { Button } from 'primereact/button'
import { ProgressSpinner } from 'primereact/progressspinner'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { resetPdf } from '../store/pdfSlice'
import PdfUploader from './PdfUploader'
import EntityTable from './EntityTable'
import EntityCard from './EntityCard'

export default function PdfPage() {
  const dispatch = useAppDispatch()
  const { job, status, error } = useAppSelector(s => s.pdf)
  const isProcessing = status === 'pending' || status === 'processing'

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-800 mb-1">Extractor de Entidades PDF</h1>
        <p className="text-gray-500">Sube un PDF, define los tipos de entidad a extraer y obtén los resultados.</p>
      </div>

      <PdfUploader />

      {error && <Message severity="error" text={error} className="w-full" />}

      {isProcessing && (
        <div className="flex items-center gap-3 p-4 bg-blue-50 border border-blue-200 rounded-xl">
          <ProgressSpinner style={{ width: '32px', height: '32px' }} strokeWidth="4" />
          <div>
            <p className="font-medium text-blue-700">Procesando el PDF…</p>
            <p className="text-sm text-blue-500">El análisis puede tardar 1–3 minutos según el tamaño y el motor OCR.</p>
          </div>
        </div>
      )}

      {job && status === 'failed' && (
        <Message
          severity="error"
          text={job.errorMessage ?? 'Error desconocido durante el procesamiento del PDF.'}
          className="w-full"
        />
      )}

      {job && status === 'done' && (
        <div className="space-y-6">
          <div className="flex items-center gap-3 flex-wrap">
            <h2 className="text-lg font-semibold text-gray-700">{job.filename}</h2>
            <Badge value={`${job.entities.length} entidades`} severity="info" />
            {job.pageCount && <Badge value={`${job.pageCount} páginas`} severity="secondary" />}
            {job.ocrEngine && (
              <Badge value={`OCR: ${job.ocrEngine}`} severity="warning" />
            )}
            <Button
              label="Nueva extracción"
              icon="pi pi-refresh"
              outlined
              size="small"
              onClick={() => dispatch(resetPdf())}
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {job.entities.slice(0, 6).map(entity => (
              <EntityCard key={entity.id} entity={entity} />
            ))}
          </div>

          <div>
            <h3 className="text-base font-semibold text-gray-700 mb-3">Todas las entidades</h3>
            <EntityTable entities={job.entities} />
          </div>
        </div>
      )}
    </div>
  )
}
