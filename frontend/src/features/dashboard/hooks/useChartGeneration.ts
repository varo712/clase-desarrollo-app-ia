import { useMutation } from '@tanstack/react-query'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { setChartData, setChartSpec, setError, setLoading } from '../store/dashboardSlice'
import { computeChart, generateChart } from '../api/dashboardApi'
import type { ChartSpec } from '@/shared/types/dashboard.types'

export function useChartGeneration() {
  const dispatch = useAppDispatch()
  const dataset = useAppSelector(s => s.dashboard.dataset)

  const generateMutation = useMutation({
    mutationFn: ({ datasetId, prompt }: { datasetId: string; prompt: string }) =>
      generateChart(datasetId, prompt),
    onSuccess: data => {
      dispatch(setChartSpec(data.spec))
      dispatch(setChartData(data))
      dispatch(setLoading(false))
    },
    onError: (err: Error) => {
      dispatch(setError(err.message))
      dispatch(setLoading(false))
    },
  })

  const recomputeMutation = useMutation({
    mutationFn: ({ datasetId, spec }: { datasetId: string; spec: ChartSpec }) =>
      computeChart(datasetId, spec),
    onSuccess: data => {
      dispatch(setChartData(data))
      dispatch(setLoading(false))
    },
    onError: (err: Error) => {
      dispatch(setError(err.message))
      dispatch(setLoading(false))
    },
  })

  function generate(prompt: string) {
    if (!dataset) return
    dispatch(setLoading(true))
    dispatch(setError(null))
    generateMutation.mutate({ datasetId: dataset.id, prompt })
  }

  function recompute(spec: ChartSpec) {
    if (!dataset) return
    dispatch(setLoading(true))
    dispatch(setError(null))
    recomputeMutation.mutate({ datasetId: dataset.id, spec })
  }

  return {
    generate,
    recompute,
    isGenerating: generateMutation.isPending,
    isRecomputing: recomputeMutation.isPending,
    isLoading: generateMutation.isPending || recomputeMutation.isPending,
  }
}
