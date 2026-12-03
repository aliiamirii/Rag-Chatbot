import { useQuery } from '@tanstack/react-query'

import { api } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'

export function useHealth() {
  return useQuery({
    queryKey: queryKeys.health,
    queryFn: api.health,
    // Re-check now and then so starting Ollama or pulling a model is picked up.
    refetchInterval: (query) => (query.state.data?.ok ? 60_000 : 10_000),
    retry: false,
  })
}
