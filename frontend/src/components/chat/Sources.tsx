import { ChevronRight, FileText } from 'lucide-react'

import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'
import type { Source } from '@/types/api'

function SourceItem({ source }: { source: Source }) {
  const where = source.page ? `page ${source.page}` : null
  return (
    <li>
      <Collapsible className="rounded-md border bg-background/60">
        <CollapsibleTrigger className="group flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-left text-xs hover:bg-muted focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">
          <FileText className="size-3.5 shrink-0 text-muted-foreground" aria-hidden />
          <span className="min-w-0 flex-1 truncate font-medium">{source.filename}</span>
          {where && <span className="shrink-0 text-muted-foreground">{where}</span>}
          <ChevronRight
            className="size-3.5 shrink-0 text-muted-foreground transition-transform group-data-[state=open]:rotate-90"
            aria-hidden
          />
          <span className="sr-only">Show excerpt</span>
        </CollapsibleTrigger>
        <CollapsibleContent>
          <blockquote className="border-t px-3 py-2 text-xs leading-relaxed whitespace-pre-wrap text-muted-foreground">
            {source.snippet}
          </blockquote>
        </CollapsibleContent>
      </Collapsible>
    </li>
  )
}

export function Sources({ sources }: { sources: Source[] }) {
  if (!sources.length) return null
  return (
    <section aria-label="Sources" className="mt-3 space-y-1.5">
      <h3 className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">
        Sources
      </h3>
      <ul className="space-y-1.5">
        {sources.map((source) => (
          <SourceItem key={`${source.document_id}:${source.page ?? ''}`} source={source} />
        ))}
      </ul>
    </section>
  )
}
