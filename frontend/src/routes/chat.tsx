import { createFileRoute } from '@tanstack/react-router'

import { Page } from '@/components/common/Page'

export const Route = createFileRoute('/chat')({
  staticData: { title: 'Chat' },
  component: () => <Page>Chat coming soon.</Page>,
})
