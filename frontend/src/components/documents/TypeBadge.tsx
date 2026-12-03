import { Badge } from '@/components/ui/badge'
import { FILE_TYPES } from '@/lib/fileTypes'
import { cn } from '@/lib/utils'
import type { FileType } from '@/types/api'

const COLORS: Record<FileType, string> = {
  pdf: 'border-red-500/30 text-red-700 dark:text-red-300',
  docx: 'border-blue-500/30 text-blue-700 dark:text-blue-300',
  text: 'border-violet-500/30 text-violet-700 dark:text-violet-300',
}

export function TypeBadge({ type }: { type: FileType }) {
  return (
    <Badge variant="outline" className={cn('font-mono uppercase', COLORS[type])}>
      {FILE_TYPES[type].shortLabel}
    </Badge>
  )
}
