import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import type { WorkStructure } from '@/lib/layers'

const NONE: Record<string, WorkStructure> = {}

/**
 * The layers of the works on screen, asked for together and after the list itself,
 * so a page never waits for its drawings. `ready` is false only while the answer is due.
 */
export function useStructures(ids: number[]) {
  const key = [...new Set(ids)].sort((a, b) => a - b).slice(0, 30).join(',')
  const query = useQuery({
    queryKey: ['catalog', 'structure', key],
    queryFn: async () => (await api.get<{ data: Record<string, WorkStructure> }>('/catalog/structure', { params: { ids: key } })).data.data,
    enabled: key !== '',
    staleTime: 600_000,
    retry: false,
  })
  return { shapes: query.data ?? NONE, ready: key === '' || !query.isPending }
}
