import { createFileRoute } from '@tanstack/react-router'

import { UploadPage } from '@/components/documents/UploadPage'

export const Route = createFileRoute('/upload/pdf')({
  staticData: { title: 'Upload PDF' },
  component: () => <UploadPage type="pdf" />,
})
