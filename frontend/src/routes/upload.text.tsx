import { createFileRoute } from '@tanstack/react-router'

import { UploadPage } from '@/components/documents/UploadPage'

export const Route = createFileRoute('/upload/text')({
  staticData: { title: 'Upload Text / Markdown' },
  component: () => <UploadPage type="text" />,
})
