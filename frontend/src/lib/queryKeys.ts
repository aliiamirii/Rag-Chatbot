import type { FileType } from '@/types/api'

/** Every TanStack Query key lives here so invalidation stays consistent. */
export const queryKeys = {
  health: ['health'] as const,
  documents: {
    all: ['documents'] as const,
    list: (type?: FileType) => ['documents', 'list', type ?? 'all'] as const,
    detail: (id: string) => ['documents', 'detail', id] as const,
  },
}
