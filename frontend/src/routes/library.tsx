import { createFileRoute } from '@tanstack/react-router'

import { Page } from '@/components/common/Page'

export const Route = createFileRoute('/library')({
  staticData: { title: 'Library' },
  component: () => <Page>Library coming soon.</Page>,
})
