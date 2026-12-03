import { createFileRoute } from '@tanstack/react-router'

import { UploadPage } from '@/components/documents/UploadPage'

export const Route = createFileRoute('/upload/docx')({
  staticData: { title: 'Upload Word' },
  component: () => <UploadPage type="docx" />,
})
