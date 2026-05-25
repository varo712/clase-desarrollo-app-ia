import { useRef } from 'react'
import { Dropdown } from 'primereact/dropdown'
import { ProgressBar } from 'primereact/progressbar'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { setParseOptions } from '../store/dashboardSlice'
import { useCsvParse } from '../hooks/useCsvParse'
import type { Encoding, QuoteChar, Separator } from '@/shared/types/dashboard.types'

const MAX_SIZE = 50 * 1024 * 1024

const SEPARATOR_OPTIONS: Array<{ label: string; value: Separator }> = [
  { label: 'Auto-detectar', value: 'auto' },
  { label: 'Coma (,)', value: ',' },
  { label: 'Punto y coma (;)', value: ';' },
  { label: 'Tabulador (\\t)', value: '\t' },
  { label: 'Pipe (|)', value: '|' },
]

const ENCODING_OPTIONS: Array<{ label: string; value: Encoding }> = [
  { label: 'Auto-detectar', value: 'auto' },
  { label: 'UTF-8', value: 'utf-8' },
  { label: 'Latin-1', value: 'latin-1' },
  { label: 'Windows-1252', value: 'windows-1252' },
  { label: 'ISO-8859-15', value: 'iso-8859-15' },
]

const QUOTE_OPTIONS: Array<{ label: string; value: QuoteChar }> = [
  { label: 'Comilla doble (")', value: '"' },
  { label: "Comilla simple (')", value: "'" },
  { label: 'Sin comillas', value: 'none' },
]

export default function CsvUploader() {
  const dispatch = useAppDispatch()
  const parseOptions = useAppSelector(s => s.dashboard.parseOptions)
  const { parse, isLoading } = useCsvParse()
  const inputRef = useRef<HTMLInputElement>(null)

  function handleFiles(files: FileList | null) {
    if (!files || files.length === 0) return
    const file = files[0]
    if (!file.name.toLowerCase().match(/\.(csv|tsv)$/)) {
      alert('Solo se aceptan archivos .csv o .tsv')
      return
    }
    if (file.size > MAX_SIZE) {
      alert('El archivo supera el límite de 50 MB.')
      return
    }
    parse(file)
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div>
          <label className="text-sm text-gray-500 block mb-1">Separador</label>
          <Dropdown
            value={parseOptions.separator}
            options={SEPARATOR_OPTIONS}
            onChange={e => dispatch(setParseOptions({ ...parseOptions, separator: e.value }))}
            className="w-full"
            disabled={isLoading}
          />
        </div>
        <div>
          <label className="text-sm text-gray-500 block mb-1">Encoding</label>
          <Dropdown
            value={parseOptions.encoding}
            options={ENCODING_OPTIONS}
            onChange={e => dispatch(setParseOptions({ ...parseOptions, encoding: e.value }))}
            className="w-full"
            disabled={isLoading}
          />
        </div>
        <div>
          <label className="text-sm text-gray-500 block mb-1">Comillas</label>
          <Dropdown
            value={parseOptions.quoteChar}
            options={QUOTE_OPTIONS}
            onChange={e => dispatch(setParseOptions({ ...parseOptions, quoteChar: e.value }))}
            className="w-full"
            disabled={isLoading}
          />
        </div>
      </div>

      <div
        className="border-2 border-dashed border-gray-300 rounded-2xl p-10 text-center cursor-pointer hover:border-blue-400 hover:bg-blue-50 transition-colors"
        onDragOver={e => e.preventDefault()}
        onDrop={e => { e.preventDefault(); handleFiles(e.dataTransfer.files) }}
        onClick={() => inputRef.current?.click()}
      >
        <i className="pi pi-file-excel text-5xl text-gray-300 mb-4 block" />
        <p className="text-gray-600 font-medium">Arrastra un CSV/TSV aquí o haz clic para seleccionar</p>
        <p className="text-sm text-gray-400 mt-1">Máximo 50 MB · .csv o .tsv</p>
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.tsv"
          className="hidden"
          onChange={e => handleFiles(e.target.files)}
        />
      </div>

      {isLoading && (
        <div className="space-y-2">
          <p className="text-sm text-gray-500">Procesando archivo…</p>
          <ProgressBar mode="indeterminate" style={{ height: '6px' }} />
        </div>
      )}
    </div>
  )
}
