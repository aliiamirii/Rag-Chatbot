import { X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { toast } from 'sonner'

import { Page } from '@/components/common/Page'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { useDocuments, useUploadDocument } from '@/hooks/useDocuments'
import { errorMessage } from '@/lib/api'
import { extensionOf, FILE_TYPES, formatBytes, type FileTypeInfo } from '@/lib/fileTypes'
import type { DocumentRecord, FileType } from '@/types/api'

import { DocumentTable } from './DocumentTable'
import { StatusBadge, type DisplayStatus } from './StatusBadge'
import { UploadDropzone } from './UploadDropzone'

interface UploadItem {
  key: string
  name: string
  size: number
  phase: 'uploading' | 'uploaded' | 'rejected'
  progress: number
  error?: string
  documentId?: string
}

let nextKey = 0

function itemStatus(item: UploadItem, document: DocumentRecord | undefined): {
  status: DisplayStatus
  error?: string
} {
  if (item.phase === 'rejected') return { status: 'failed', error: item.error }
  if (item.phase === 'uploading') return { status: 'uploading' }
  if (!document) return { status: 'processing' }
  return { status: document.status, error: document.error_message || undefined }
}

function UploadQueue({
  items,
  documents,
  onDismiss,
}: {
  items: UploadItem[]
  documents: DocumentRecord[] | undefined
  onDismiss: (key: string) => void
}) {
  if (!items.length) return null
  return (
    <section aria-labelledby="queue-heading" className="space-y-2">
      <h2 id="queue-heading" className="text-sm font-semibold">
        This session’s uploads
      </h2>
      <ul className="divide-y rounded-lg border" aria-live="polite">
        {items.map((item) => {
          const document = documents?.find((d) => d.id === item.documentId)
          const { status, error } = itemStatus(item, document)
          return (
            <li key={item.key} className="flex items-start gap-3 p-3">
              <div className="min-w-0 flex-1 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="truncate text-sm font-medium">{item.name}</span>
                  <span className="text-xs text-muted-foreground">{formatBytes(item.size)}</span>
                </div>
                {status === 'uploading' && (
                  <Progress
                    value={Math.round(item.progress * 100)}
                    aria-label={`Uploading ${item.name}`}
                    className="h-1.5"
                  />
                )}
                {error && <p className="text-xs break-words text-destructive">{error}</p>}
              </div>
              <StatusBadge status={status} />
              <Button
                variant="ghost"
                size="icon"
                className="size-7"
                aria-label={`Dismiss ${item.name} from this list`}
                onClick={() => onDismiss(item.key)}
                disabled={status === 'uploading'}
              >
                <X aria-hidden />
              </Button>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

/** Toast once when an upload from this session finishes processing. */
function useCompletionToasts(items: UploadItem[], documents: DocumentRecord[] | undefined) {
  const announced = useRef(new Set<string>())
  useEffect(() => {
    for (const item of items) {
      const document = documents?.find((d) => d.id === item.documentId)
      if (!document || document.status === 'processing' || announced.current.has(document.id)) {
        continue
      }
      announced.current.add(document.id)
      if (document.status === 'ready') {
        toast.success(`“${document.original_name}” is ready`, {
          description: `${document.chunk_count} chunks indexed. You can ask about it in Chat.`,
        })
      } else {
        toast.error(`“${document.original_name}” could not be processed`, {
          description: document.error_message,
        })
      }
    }
  }, [items, documents])
}

export function UploadPage({ type }: { type: FileType }) {
  const info: FileTypeInfo = FILE_TYPES[type]
  const documentsQuery = useDocuments(type)
  const upload = useUploadDocument()
  const [items, setItems] = useState<UploadItem[]>([])
  useCompletionToasts(items, documentsQuery.data)

  const patch = (key: string, changes: Partial<UploadItem>) =>
    setItems((current) => current.map((it) => (it.key === key ? { ...it, ...changes } : it)))

  const handleFiles = async (files: File[]) => {
    const fresh: UploadItem[] = files.map((file) => ({
      key: `u${nextKey++}`,
      name: file.name,
      size: file.size,
      phase: 'uploading',
      progress: 0,
    }))
    // Reject wrong types right away; the server checks again.
    fresh.forEach((item, i) => {
      if (!info.extensions.includes(extensionOf(files[i].name))) {
        item.phase = 'rejected'
        item.error = `This page only accepts ${info.label} files (${info.extensions.join(', ')}).`
        toast.error(`“${item.name}” was not uploaded`, { description: item.error })
      }
    })
    setItems((current) => [...fresh, ...current])

    for (const [i, item] of fresh.entries()) {
      if (item.phase === 'rejected') continue
      try {
        const [document] = await upload.mutateAsync({
          file: files[i],
          type,
          onProgress: (progress) => patch(item.key, { progress }),
        })
        patch(item.key, { phase: 'uploaded', progress: 1, documentId: document?.id })
        toast.info(`“${item.name}” uploaded`, { description: 'Processing in the background…' })
      } catch (error) {
        const message = errorMessage(error)
        patch(item.key, { phase: 'rejected', error: message })
        toast.error(`“${item.name}” was not uploaded`, { description: message })
      }
    }
  }

  return (
    <Page
      description={`Add ${info.label} files to your library. They are processed locally and then available in Chat.`}
    >
      <UploadDropzone info={info} onFiles={(files) => void handleFiles(files)} />
      <UploadQueue
        items={items}
        documents={documentsQuery.data}
        onDismiss={(key) => setItems((current) => current.filter((it) => it.key !== key))}
      />
      <section aria-labelledby="existing-heading" className="space-y-3">
        <h2 id="existing-heading" className="text-sm font-semibold">
          {info.label} documents in your library
        </h2>
        <DocumentTable
          caption={`${info.label} documents`}
          documents={documentsQuery.data}
          isLoading={documentsQuery.isPending}
          error={documentsQuery.error}
          empty={
            <p className="rounded-lg border border-dashed p-6 text-center text-sm text-muted-foreground">
              No {info.label} documents yet. Drop some above.
            </p>
          }
        />
      </section>
    </Page>
  )
}
