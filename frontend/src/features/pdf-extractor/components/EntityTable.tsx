import { useMemo, useRef, useState } from 'react'
import { DataTable } from 'primereact/datatable'
import { Column } from 'primereact/column'
import { Tag } from 'primereact/tag'
import { InputText } from 'primereact/inputtext'
import { Dropdown } from 'primereact/dropdown'
import { Button } from 'primereact/button'
import type { ExtractedEntity } from '@/shared/types/pdf.types'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { setEntityFilter, updateEntityValue } from '../store/pdfSlice'

interface Props {
  entities: ExtractedEntity[]
}

export default function EntityTable({ entities }: Props) {
  const dispatch = useAppDispatch()
  const entityFilter = useAppSelector(s => s.pdf.entityFilter)
  const [globalFilter, setGlobalFilter] = useState('')
  const [editingId, setEditingId] = useState<string | null>(null)
  const [editingValue, setEditingValue] = useState('')
  const dtRef = useRef<DataTable<ExtractedEntity[]>>(null)

  const availableTypes = useMemo(() => {
    const types = [...new Set(entities.map(e => e.type))].sort()
    return ['ALL', ...types]
  }, [entities])

  const filtered = entities.filter(
    e =>
      (entityFilter === 'ALL' || e.type === entityFilter) &&
      (globalFilter === '' ||
        e.value.toLowerCase().includes(globalFilter.toLowerCase()) ||
        e.context.toLowerCase().includes(globalFilter.toLowerCase())),
  )

  function confirmEdit(id: string) {
    dispatch(updateEntityValue({ id, value: editingValue }))
    setEditingId(null)
  }

  const typeBody = (e: ExtractedEntity) => <Tag value={e.type} />

  const valueBody = (e: ExtractedEntity) => {
    if (editingId === e.id) {
      return (
        <div className="flex gap-1 items-center">
          <InputText
            value={editingValue}
            onChange={ev => setEditingValue(ev.target.value)}
            autoFocus
            className="text-sm"
            onKeyDown={ev => {
              if (ev.key === 'Enter') confirmEdit(e.id)
              if (ev.key === 'Escape') setEditingId(null)
            }}
          />
          <Button
            icon="pi pi-check"
            rounded
            text
            severity="success"
            onClick={() => confirmEdit(e.id)}
            aria-label="Confirmar"
          />
          <Button
            icon="pi pi-times"
            rounded
            text
            severity="secondary"
            onClick={() => setEditingId(null)}
            aria-label="Cancelar"
          />
        </div>
      )
    }
    return (
      <div className="flex items-center gap-2 group">
        <span>{e.value}</span>
        <Button
          icon="pi pi-pencil"
          rounded
          text
          size="small"
          className="opacity-0 group-hover:opacity-100 transition-opacity p-0"
          onClick={() => {
            setEditingId(e.id)
            setEditingValue(e.value)
          }}
          aria-label="Editar"
        />
      </div>
    )
  }

  const confidenceBody = (e: ExtractedEntity) => {
    const pct = Math.round(e.confidence * 100)
    const color = e.confidence > 0.85 ? '#22c55e' : e.confidence > 0.6 ? '#f59e0b' : '#ef4444'
    return <span style={{ color, fontWeight: 600 }}>{pct}%</span>
  }

  return (
    <div>
      <div className="flex gap-2 mb-3 flex-wrap">
        <InputText
          value={globalFilter}
          onChange={e => setGlobalFilter(e.target.value)}
          placeholder="Buscar…"
          className="flex-1"
        />
        <Dropdown
          value={entityFilter}
          options={availableTypes.map(t => ({ label: t === 'ALL' ? 'Todos' : t, value: t }))}
          onChange={e => dispatch(setEntityFilter(e.value))}
          className="w-44"
        />
        <Button icon="pi pi-download" label="CSV" outlined onClick={() => dtRef.current?.exportCSV()} />
      </div>

      <DataTable
        ref={dtRef}
        value={filtered}
        paginator
        rows={10}
        rowsPerPageOptions={[10, 25, 50]}
        emptyMessage="No se encontraron entidades."
        size="small"
        exportFilename="entidades"
      >
        <Column field="type" header="Tipo" body={typeBody} sortable style={{ width: '130px' }} />
        <Column field="value" header="Valor" body={valueBody} sortable />
        <Column field="pageNumber" header="Pág." sortable style={{ width: '80px' }} />
        <Column field="confidence" header="Confianza" body={confidenceBody} sortable style={{ width: '110px' }} />
      </DataTable>
    </div>
  )
}
