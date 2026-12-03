import { createFileRoute } from '@tanstack/react-router'

import { Page } from '@/components/common/Page'

export const Route = createFileRoute('/upload/text')({
  staticData: { title: 'Upload text' },
  component: () => <Page>Upload text coming soon.</Page>,
})
