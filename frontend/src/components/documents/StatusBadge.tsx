import { CircleAlert, CircleCheck, LoaderCircle, Upload } from 'lucide-react'

import { Badge } from '@/components/ui/badge'
import { cn } from '@/lib/utils'
import type { DocumentStatus } from '@/types/api'

export type DisplayStatus = DocumentStatus | 'uploading'

const CONFIG: Record<DisplayStatus, { label: string; icon: typeof Upload; className: string }> = {
  uploading: {
    label: 'Uploading',
    icon: Upload,
    className: 'border-sky-500/30 bg-sky-500/10 text-sky-700 dark:text-sky-300',
  },
  processing: {
    label: 'Processing',
    icon: LoaderCircle,
    className: 'border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-300',
  },
  ready: {
    label: 'Ready',
    icon: CircleCheck,
    className: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300',
  },
  failed: {
    label: 'Failed',
    icon: CircleAlert,
    className: 'border-destructive/30 bg-destructive/10 text-destructive',
  },
}

export function StatusBadge({ status }: { status: DisplayStatus }) {
  const { label, icon: Icon, className } = CONFIG[status]
  const spinning = status === 'processing'
  return (
    <Badge variant="outline" className={cn('gap-1', className)}>
      <Icon className={cn('size-3', spinning && 'animate-spin motion-reduce:animate-none')} aria-hidden />
      {label}
    </Badge>
  )
}
