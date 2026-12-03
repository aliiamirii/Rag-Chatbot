import { createFileRoute, useNavigate } from '@tanstack/react-router'
import { Search } from 'lucide-react'
import { useMemo } from 'react'

import { Page } from '@/components/common/Page'
import { DocumentTable } from '@/components/documents/DocumentTable'
import { EmptyLibrary, UploadLinks } from '@/components/documents/EmptyLibrary'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { useDocuments } from '@/hooks/useDocuments'
import { FILE_TYPE_LIST, FILE_TYPES } from '@/lib/fileTypes'
import type { FileType } from '@/types/api'

type TypeFilter = FileType | 'all'

const FILTERS: { value: TypeFilter; label: string }[] = [
  { value: 'all', label: 'All' },
  ...FILE_TYPE_LIST.map((info) => ({ value: info.type, label: info.shortLabel })),
]

interface LibrarySearch {
  type?: FileType
  q?: string
}

function isFileType(value: unknown): value is FileType {
  return typeof value === 'string' && value in FILE_TYPES
}

export const Route = createFileRoute('/library')({
  staticData: { title: 'Library' },
  validateSearch: (search: Record<string, unknown>): LibrarySearch => ({
    type: isFileType(search.type) ? search.type : undefined,
    q: typeof search.q === 'string' && search.q ? search.q : undefined,
  }),
  component: LibraryPage,
})

function LibraryPage() {
  const { type, q } = Route.useSearch()
  const navigate = useNavigate({ from: Route.fullPath })
  const { data, isPending, error } = useDocuments()
  const filter: TypeFilter = type ?? 'all'

  const filtered = useMemo(() => {
    const needle = (q ?? '').trim().toLowerCase()
    return data?.filter(
      (doc) =>
        (filter === 'all' || doc.file_type === filter) &&
        (!needle || doc.original_name.toLowerCase().includes(needle)),
    )
  }, [data, filter, q])

  const counts = useMemo(() => {
    const result: Record<TypeFilter, number> = { all: data?.length ?? 0, pdf: 0, docx: 0, text: 0 }
    for (const doc of data ?? []) result[doc.file_type] += 1
    return result
  }, [data])

  const libraryEmpty = !isPending && !error && data?.length === 0

  return (
    <Page description="Every document you have added. Deleting one also removes it from the chatbot’s knowledge.">
      {libraryEmpty ? (
        <EmptyLibrary />
      ) : (
        <>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div
              role="group"
              aria-label="Filter by type"
              className="inline-flex w-full rounded-lg bg-muted p-1 sm:w-auto"
            >
              {FILTERS.map(({ value, label }) => (
                <Button
                  key={value}
                  type="button"
                  size="sm"
                  variant="ghost"
                  aria-pressed={filter === value}
                  onClick={() =>
                    void navigate({
                      search: (prev) => ({ ...prev, type: value === 'all' ? undefined : value }),
                      replace: true,
                    })
                  }
                  className="flex-1 text-foreground/75 aria-pressed:bg-background aria-pressed:text-foreground aria-pressed:shadow-sm sm:flex-none"
                >
                  {label} ({counts[value]})
                </Button>
              ))}
            </div>
            <div className="relative sm:w-64">
              <Search
                className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden
              />
              <Input
                type="search"
                placeholder="Search by name"
                aria-label="Search documents by name"
                className="pl-8"
                value={q ?? ''}
                onChange={(event) =>
                  void navigate({
                    search: (prev) => ({ ...prev, q: event.target.value || undefined }),
                    replace: true,
                  })
                }
              />
            </div>
          </div>
          <DocumentTable
            caption="All documents"
            documents={filtered}
            isLoading={isPending}
            error={error}
            empty={
              <div className="space-y-3 rounded-lg border border-dashed p-6 text-center text-sm text-muted-foreground">
                <p>No documents match this filter.</p>
                <UploadLinks />
              </div>
            }
          />
        </>
      )}
    </Page>
  )
}
