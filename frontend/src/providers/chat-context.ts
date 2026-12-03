import { createContext, useContext } from 'react'

import type { ChatStream } from '@/hooks/useChatStream'

export const ChatContext = createContext<ChatStream | null>(null)

/** The current conversation; it lives at the app root so it survives navigation. */
export function useChat(): ChatStream {
  const context = useContext(ChatContext)
  if (!context) throw new Error('useChat must be used inside <ChatProvider>')
  return context
}
