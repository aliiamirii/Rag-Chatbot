import type { ReactNode } from 'react'

import { useChatStream } from '@/hooks/useChatStream'

import { ChatContext } from './chat-context'

export function ChatProvider({ children }: { children: ReactNode }) {
  const chat = useChatStream()
  return <ChatContext.Provider value={chat}>{children}</ChatContext.Provider>
}
