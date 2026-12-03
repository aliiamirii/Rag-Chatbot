import { createFileRoute } from '@tanstack/react-router'

import { Page } from '@/components/common/Page'

export const Route = createFileRoute('/upload/docx')({
  staticData: { title: 'Upload docx' },
  component: () => <Page>Upload docx coming soon.</Page>,
})
