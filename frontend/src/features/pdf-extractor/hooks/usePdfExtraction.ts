import { useEffect } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { setJob, setStatus, setError, setEntityTypes, setOcrEngine } from '../store/pdfSlice'
import { extractEntities, getJob } from '../api/pdfApi'
import type { OcrEngine } from '@/shared/types/pdf.types'

const TERMINAL_STATUSES = new Set(['done', 'failed', 'error'])

export function usePdfExtraction() {
  const dispatch = useAppDispatch()
  const { job, status, entityFilter, entityTypes, ocrEngine, error } = useAppSelector(s => s.pdf)

  // Polling query — only active while job is in a non-terminal state
  const isPolling = !!job && !TERMINAL_STATUSES.has(status)

  const { data: polledJob } = useQuery({
    queryKey: ['pdfJob', job?.jobId],
    queryFn: () => getJob(job!.jobId),
    enabled: isPolling,
    refetchInterval: (query) => {
      const s = query.state.data?.status
      return s && TERMINAL_STATUSES.has(s) ? false : 2000
    },
  })

  useEffect(() => {
    if (!polledJob) return
    dispatch(setJob(polledJob))
    dispatch(setStatus(polledJob.status))
    if (polledJob.errorMessage) dispatch(setError(polledJob.errorMessage))
  }, [polledJob, dispatch])

  const mutation = useMutation({
    mutationFn: extractEntities,
    onMutate: () => {
      dispatch(setStatus('uploading'))
      dispatch(setError(null))
    },
    onSuccess: (data) => {
      dispatch(setJob(data))
      dispatch(setStatus(data.status))
    },
    onError: (err: Error) => {
      dispatch(setStatus('error'))
      dispatch(setError(err.message))
    },
  })

  function upload(file: File) {
    mutation.mutate({ file, entityTypes, ocrEngine })
  }

  function updateEntityTypes(types: string[]) {
    dispatch(setEntityTypes(types))
  }

  function updateOcrEngine(engine: OcrEngine) {
    dispatch(setOcrEngine(engine))
  }

  return {
    job,
    status,
    entityFilter,
    entityTypes,
    ocrEngine,
    error,
    upload,
    updateEntityTypes,
    updateOcrEngine,
    isUploading: mutation.isPending,
  }
}
