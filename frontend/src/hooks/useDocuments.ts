import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'

import { api, errorMessage } from '@/lib/api'
import { queryKeys } from '@/lib/queryKeys'
import type { DocumentRecord, FileType } from '@/types/api'

const POLL_MS = 1500

function hasProcessing(documents: DocumentRecord[] | undefined): boolean {
  return documents?.some((d) => d.status === 'processing') ?? false
}

/** Document list; polls only while something is still processing. */
export function useDocuments(type?: FileType) {
  return useQuery({
    queryKey: queryKeys.documents.list(type),
    queryFn: () => api.listDocuments(type),
    refetchInterval: (query) => (hasProcessing(query.state.data) ? POLL_MS : false),
  })
}

export interface UploadVariables {
  file: File
  type?: FileType
  onProgress?: (fraction: number) => void
}

export function useUploadDocument() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ file, type, onProgress }: UploadVariables) =>
      api.uploadDocuments([file], { type, onProgress }),
    onSettled: () => queryClient.invalidateQueries({ queryKey: queryKeys.documents.all }),
  })
}

export function useDeleteDocument() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (document: DocumentRecord) => api.deleteDocument(document.id),
    onSuccess: (_data, document) => {
      // Drop it from every cached list right away; the refetch confirms.
      queryClient.setQueriesData<DocumentRecord[]>({ queryKey: queryKeys.documents.all }, (old) =>
        Array.isArray(old) ? old.filter((d) => d.id !== document.id) : old,
      )
      toast.success(`Deleted “${document.original_name}”`)
    },
    onError: (error, document) => {
      toast.error(`Could not delete “${document.original_name}”`, { description: errorMessage(error) })
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: queryKeys.documents.all }),
  })
}
