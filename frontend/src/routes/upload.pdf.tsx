import { createFileRoute } from '@tanstack/react-router'

import { Page } from '@/components/common/Page'

export const Route = createFileRoute('/upload/pdf')({
  staticData: { title: 'Upload pdf' },
  component: () => <Page>Upload pdf coming soon.</Page>,
})
