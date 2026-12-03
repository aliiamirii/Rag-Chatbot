import { Link } from '@tanstack/react-router'
import { FolderOpen } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { FILE_TYPE_LIST } from '@/lib/fileTypes'

export function UploadLinks() {
  return (
    <div className="flex flex-wrap justify-center gap-2">
      {FILE_TYPE_LIST.map((info) => (
        <Button key={info.type} variant="outline" size="sm" asChild>
          <Link to={info.route}>Upload {info.label}</Link>
        </Button>
      ))}
    </div>
  )
}

export function EmptyLibrary({
  title = 'No documents yet',
  description = 'Upload documents to start chatting with them.',
}: {
  title?: string
  description?: string
}) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed px-4 py-10 text-center">
      <div className="flex size-12 items-center justify-center rounded-full bg-muted">
        <FolderOpen className="size-6 text-muted-foreground" aria-hidden />
      </div>
      <div>
        <h2 className="font-semibold">{title}</h2>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
      <UploadLinks />
    </div>
  )
}
