import { useMutation } from '@tanstack/react-query'
import { useAppDispatch, useAppSelector } from '@/app/store'
import { setDataset, setError, setLoading } from '../store/dashboardSlice'
import { uploadCsv } from '../api/dashboardApi'

export function useCsvParse() {
  const dispatch = useAppDispatch()
  const parseOptions = useAppSelector(s => s.dashboard.parseOptions)

  const mutation = useMutation({
    mutationFn: (file: File) => uploadCsv(file, parseOptions),
    onSuccess: dataset => {
      dispatch(setDataset(dataset))
      dispatch(setLoading(false))
    },
    onError: (err: Error) => {
      dispatch(setError(err.message))
      dispatch(setLoading(false))
    },
  })

  function parse(file: File) {
    dispatch(setLoading(true))
    dispatch(setError(null))
    mutation.mutate(file)
  }

  return { parse, isLoading: mutation.isPending }
}
