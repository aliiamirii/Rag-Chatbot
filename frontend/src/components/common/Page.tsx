import type { ReactNode } from 'react'

import { HealthBanner } from '@/components/layout/HealthBanner'
import { cn } from '@/lib/utils'

/** Scrollable page body with consistent padding and max width. */
export function Page({
  children,
  className,
  description,
}: {
  children: ReactNode
  className?: string
  description?: ReactNode
}) {
  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      <div className={cn('mx-auto w-full max-w-5xl space-y-6 p-4 sm:p-6', className)}>
        <HealthBanner />
        {description && <p className="text-sm text-muted-foreground">{description}</p>}
        {children}
      </div>
    </div>
  )
}
