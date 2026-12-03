import { CircleAlert } from 'lucide-react'
import type { ReactNode } from 'react'

import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { formatBytes } from '@/lib/fileTypes'
import type { DocumentRecord } from '@/types/api'

import { DeleteDocumentButton } from './DeleteDocumentButton'
import { StatusBadge } from './StatusBadge'
import { TypeBadge } from './TypeBadge'

const dateFormat = new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' })

function formatDate(iso: string): string {
  return dateFormat.format(new Date(iso))
}

function FailureNote({ document }: { document: DocumentRecord }) {
  if (document.status !== 'failed' || !document.error_message) return null
  return (
    <p className="mt-1 flex items-start gap-1 text-xs text-destructive">
      <CircleAlert className="mt-0.5 size-3 shrink-0" aria-hidden />
      <span className="break-words">{document.error_message}</span>
    </p>
  )
}

function LoadingRows() {
  return (
    <div className="space-y-2" aria-busy="true" aria-label="Loading documents">
      {Array.from({ length: 3 }, (_, i) => (
        <Skeleton key={i} className="h-14 w-full" />
      ))}
    </div>
  )
}

export interface DocumentTableProps {
  documents: DocumentRecord[] | undefined
  isLoading: boolean
  error: Error | null
  empty: ReactNode
  caption: string
}

/** Table on md+ screens, stacked cards below. */
export function DocumentTable({ documents, isLoading, error, empty, caption }: DocumentTableProps) {
  if (isLoading) return <LoadingRows />
  if (error) {
    return (
      <Alert variant="destructive">
        <CircleAlert aria-hidden />
        <AlertTitle>Could not load documents</AlertTitle>
        <AlertDescription>{error.message}</AlertDescription>
      </Alert>
    )
  }
  if (!documents?.length) return <>{empty}</>

  return (
    <>
      <div className="hidden rounded-lg border md:block">
        <Table>
          <caption className="sr-only">{caption}</caption>
          <TableHeader>
            <TableRow>
              <TableHead>Name</TableHead>
              <TableHead>Type</TableHead>
              <TableHead className="text-right">Size</TableHead>
              <TableHead className="text-right">Pages</TableHead>
              <TableHead className="text-right">Chunks</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Added</TableHead>
              <TableHead className="w-12">
                <span className="sr-only">Actions</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {documents.map((doc) => (
              <TableRow key={doc.id}>
                <TableCell className="max-w-xs whitespace-normal">
                  <span className="font-medium break-all">{doc.original_name}</span>
                  <FailureNote document={doc} />
                </TableCell>
                <TableCell>
                  <TypeBadge type={doc.file_type} />
                </TableCell>
                <TableCell className="text-right tabular-nums">{formatBytes(doc.size_bytes)}</TableCell>
                <TableCell className="text-right tabular-nums">{doc.page_count ?? '–'}</TableCell>
                <TableCell className="text-right tabular-nums">
                  {doc.status === 'ready' ? doc.chunk_count : '–'}
                </TableCell>
                <TableCell>
                  <StatusBadge status={doc.status} />
                </TableCell>
                <TableCell className="text-muted-foreground">{formatDate(doc.created_at)}</TableCell>
                <TableCell>
                  <DeleteDocumentButton document={doc} />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      <ul className="space-y-3 md:hidden" aria-label={caption}>
        {documents.map((doc) => (
          <li key={doc.id}>
            <Card className="py-3">
              <CardContent className="space-y-2 px-4">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-medium break-all">{doc.original_name}</p>
                    <FailureNote document={doc} />
                  </div>
                  <DeleteDocumentButton document={doc} />
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <TypeBadge type={doc.file_type} />
                  <StatusBadge status={doc.status} />
                </div>
                <dl className="grid grid-cols-2 gap-x-4 gap-y-1 text-xs text-muted-foreground">
                  <dt>Size</dt>
                  <dd className="text-right tabular-nums">{formatBytes(doc.size_bytes)}</dd>
                  <dt>Pages</dt>
                  <dd className="text-right tabular-nums">{doc.page_count ?? '–'}</dd>
                  <dt>Chunks</dt>
                  <dd className="text-right tabular-nums">
                    {doc.status === 'ready' ? doc.chunk_count : '–'}
                  </dd>
                  <dt>Added</dt>
                  <dd className="text-right">{formatDate(doc.created_at)}</dd>
                </dl>
              </CardContent>
            </Card>
          </li>
        ))}
      </ul>
    </>
  )
}
