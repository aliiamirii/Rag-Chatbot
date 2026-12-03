import { UploadCloud } from 'lucide-react'
import { useId, useRef, useState, type DragEvent } from 'react'

import { Button } from '@/components/ui/button'
import type { FileTypeInfo } from '@/lib/fileTypes'
import { cn } from '@/lib/utils'

export function UploadDropzone({
  info,
  onFiles,
}: {
  info: FileTypeInfo
  onFiles: (files: File[]) => void
}) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [dragging, setDragging] = useState(false)
  const hintId = useId()

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setDragging(false)
    const files = Array.from(event.dataTransfer.files)
    if (files.length) onFiles(files)
  }

  return (
    <div
      onDragOver={(event) => {
        event.preventDefault()
        event.dataTransfer.dropEffect = 'copy'
        setDragging(true)
      }}
      onDragLeave={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDragging(false)
      }}
      onDrop={handleDrop}
      className={cn(
        'flex flex-col items-center gap-3 rounded-xl border-2 border-dashed px-4 py-10 text-center transition-colors',
        dragging ? 'border-primary bg-primary/5' : 'border-border bg-muted/30',
      )}
    >
      <div className="flex size-12 items-center justify-center rounded-full bg-background shadow-sm">
        <UploadCloud className="size-6 text-muted-foreground" aria-hidden />
      </div>
      <div className="space-y-1">
        <p className="font-medium">
          Drag and drop {info.label} files here
        </p>
        <p id={hintId} className="text-sm text-muted-foreground">
          Accepted: {info.extensions.join(', ')} · several files at once is fine
        </p>
      </div>
      <Button type="button" onClick={() => inputRef.current?.click()} aria-describedby={hintId}>
        Choose files
      </Button>
      <input
        ref={inputRef}
        type="file"
        multiple
        accept={info.accept}
        className="sr-only"
        tabIndex={-1}
        aria-hidden
        onChange={(event) => {
          const files = Array.from(event.target.files ?? [])
          event.target.value = '' // allow choosing the same file again
          if (files.length) onFiles(files)
        }}
      />
    </div>
  )
}
