import { useState } from 'react'
import { InputTextarea } from 'primereact/inputtextarea'
import { Button } from 'primereact/button'
import { Message } from 'primereact/message'
import { useAppSelector } from '@/app/store'
import { useChartGeneration } from '../hooks/useChartGeneration'

export default function ChartPromptInput() {
  const [prompt, setPrompt] = useState('')
  const { generate, isGenerating } = useChartGeneration()
  const error = useAppSelector(s => s.dashboard.error)

  function handleGenerate() {
    const trimmed = prompt.trim()
    if (!trimmed) return
    generate(trimmed)
  }

  return (
    <div className="bg-white border rounded-xl p-5 space-y-3">
      <div>
        <h3 className="font-semibold text-gray-700 mb-1">Generar gráfica con IA</h3>
        <p className="text-sm text-gray-400">
          Describe en lenguaje natural la gráfica que quieres ver.
        </p>
      </div>

      <InputTextarea
        value={prompt}
        onChange={e => setPrompt(e.target.value)}
        placeholder='Ej.: "Visitantes por ciudad como barras agrupadas por mes"'
        rows={3}
        className="w-full"
        disabled={isGenerating}
        onKeyDown={e => {
          if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) handleGenerate()
        }}
      />

      <Button
        label={isGenerating ? 'Generando…' : 'Generar gráfica con IA'}
        icon={isGenerating ? 'pi pi-spin pi-spinner' : 'pi pi-sparkles'}
        onClick={handleGenerate}
        disabled={!prompt.trim() || isGenerating}
        className="w-full"
      />

      {error && <Message severity="error" text={error} className="w-full" />}
    </div>
  )
}
