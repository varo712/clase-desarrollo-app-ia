import { useRef } from 'react'
import { ProgressBar } from 'primereact/progressbar'
import { Chips } from 'primereact/chips'
import { SelectButton } from 'primereact/selectbutton'
import { usePdfExtraction } from '../hooks/usePdfExtraction'
import type { OcrEngine } from '@/shared/types/pdf.types'

const MAX_SIZE = 10 * 1024 * 1024 // 10 MB

const OCR_OPTIONS = [
  { label: 'Auto', value: 'auto' },
  { label: 'Tesseract', value: 'tesseract' },
  { label: 'VLM (IA)', value: 'vlm' },
]

export default function PdfUploader() {
  const { upload, isUploading, status, entityTypes, ocrEngine, updateEntityTypes, updateOcrEngine } =
    usePdfExtraction()
  const inputRef = useRef<HTMLInputElement>(null)

  const isActive = isUploading || status === 'pending' || status === 'processing'
  const canDrop = entityTypes.length > 0 && !isActive

  function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return
    if (entityTypes.length === 0) {
      alert('Define al menos un tipo de entidad antes de subir el PDF.')
      return
    }
    const file = files[0]
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      alert('Solo se aceptan archivos PDF.')
      return
    }
    if (file.size > MAX_SIZE) {
      alert('El archivo supera el límite de 10 MB.')
      return
    }
    upload(file)
  }

  function handleDrop(e: React.DragEvent) {
    e.preventDefault()
    if (canDrop) handleFiles(e.dataTransfer.files)
  }

  function progressMessage() {
    if (status === 'uploading') return 'Subiendo archivo…'
    if (status === 'pending' || status === 'processing') return 'Procesando PDF… (puede tardar 1–3 min)'
    return ''
  }

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <label className="text-sm font-medium text-gray-700">
          Tipos de entidad a extraer <span className="text-red-500">*</span>
        </label>
        <Chips
          value={entityTypes}
          onChange={e => updateEntityTypes(e.value ?? [])}
          placeholder="Escribe un tipo y pulsa Enter (ej: HOTEL, CIUDAD, PRECIO)"
          className="w-full"
          allowDuplicate={false}
          disabled={isActive}
        />
        <p className="text-xs text-gray-400">
          Escribe cada tipo y pulsa Enter. Ejemplos: HOTEL, RESTAURANTE, PRECIO, CIUDAD, PERSONA
        </p>
      </div>

      <div className="space-y-2">
        <label className="text-sm font-medium text-gray-700">Motor OCR</label>
        <SelectButton
          value={ocrEngine}
          options={OCR_OPTIONS}
          onChange={e => updateOcrEngine(e.value as OcrEngine)}
          disabled={isActive}
        />
        <p className="text-xs text-gray-400">
          Auto detecta si el PDF tiene texto extraíble; si no, usa Tesseract. VLM usa un modelo de visión (más lento).
        </p>
      </div>

      <div
        className={`border-2 border-dashed rounded-2xl p-10 text-center transition-colors ${
          canDrop
            ? 'border-gray-300 cursor-pointer hover:border-blue-400 hover:bg-blue-50'
            : 'border-gray-200 opacity-50 cursor-not-allowed'
        }`}
        onDragOver={e => e.preventDefault()}
        onDrop={handleDrop}
        onClick={() => canDrop && inputRef.current?.click()}
      >
        <i className="pi pi-file-pdf text-5xl text-gray-300 mb-4 block" />
        <p className="text-gray-600 font-medium">Arrastra un PDF aquí o haz clic para seleccionar</p>
        <p className="text-sm text-gray-400 mt-1">Máximo 10 MB · solo .pdf</p>
        {entityTypes.length === 0 && (
          <p className="text-sm text-amber-500 mt-2">Define los tipos de entidad primero</p>
        )}
        <input
          ref={inputRef}
          type="file"
          accept=".pdf"
          className="hidden"
          onChange={e => handleFiles(e.target.files)}
        />
      </div>

      {isActive && (
        <div className="space-y-2">
          <p className="text-sm text-gray-500">{progressMessage()}</p>
          <ProgressBar mode="indeterminate" style={{ height: '6px' }} />
        </div>
      )}
    </div>
  )
}
