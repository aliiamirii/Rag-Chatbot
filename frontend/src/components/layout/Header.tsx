import { useMatches } from '@tanstack/react-router'

import { Separator } from '@/components/ui/separator'
import { SidebarTrigger } from '@/components/ui/sidebar'

import { HealthIndicator } from './HealthIndicator'
import { ThemeToggle } from './ThemeToggle'

export function Header() {
  const title = useMatches({
    select: (matches) => matches.findLast((m) => m.staticData.title)?.staticData.title,
  })

  return (
    <header className="sticky top-0 z-10 flex h-14 shrink-0 items-center gap-2 border-b bg-background/95 px-3 backdrop-blur supports-[backdrop-filter]:bg-background/80 sm:px-4">
      <SidebarTrigger aria-label="Toggle navigation" className="-ml-1" />
      <Separator orientation="vertical" className="mr-1 self-center data-[orientation=vertical]:h-4" />
      <h1 className="min-w-0 flex-1 truncate text-base font-semibold">{title ?? 'RAG Chat'}</h1>
      <HealthIndicator />
      <ThemeToggle />
    </header>
  )
}
