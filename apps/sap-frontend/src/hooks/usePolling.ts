import { useQuery } from '@tanstack/react-query'

export function usePollingData<T>(
  queryKey: string[],
  fetchFn: () => Promise<T>,
  intervalMs = 3000,
) {
  return useQuery<T, Error>({
    queryKey,
    queryFn: fetchFn,
    refetchInterval: intervalMs,
    staleTime: 0,
  })
}
