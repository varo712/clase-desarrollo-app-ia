import { Tag } from 'primereact/tag'
import type { ExtractedEntity } from '@/shared/types/pdf.types'

interface Props {
  entity: ExtractedEntity
}

const SEVERITY_CYCLE: Array<'info' | 'success' | 'warning' | 'danger' | null> = [
  'info',
  'success',
  'warning',
  'danger',
  null,
]

function getSeverity(type: string): 'info' | 'success' | 'warning' | 'danger' | null {
  const hash = [...type].reduce((h, c) => ((h * 31 + c.charCodeAt(0)) & 0xffff), 0)
  return SEVERITY_CYCLE[hash % SEVERITY_CYCLE.length]
}

function confidenceColor(c: number) {
  if (c > 0.85) return 'text-green-600'
  if (c > 0.6) return 'text-amber-600'
  return 'text-red-600'
}

export default function EntityCard({ entity }: Props) {
  return (
    <div className="bg-white border rounded-xl p-4 shadow-sm hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-2 mb-2">
        <Tag value={entity.type} severity={getSeverity(entity.type)} />
        <span className={`text-sm font-semibold ${confidenceColor(entity.confidence)}`}>
          {Math.round(entity.confidence * 100)}%
        </span>
      </div>

      <p className="font-bold text-gray-900 mb-1">{entity.value}</p>
      <p className="text-sm text-gray-500 line-clamp-2">{entity.context}</p>
      <p className="text-xs text-gray-400 mt-2">Pág. {entity.pageNumber}</p>
    </div>
  )
}
