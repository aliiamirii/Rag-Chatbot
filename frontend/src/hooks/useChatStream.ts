import { useMutation } from '@tanstack/react-query'
import { useCallback, useRef, useState } from 'react'

import { api, ApiError } from '@/lib/api'
import type { ChatTurn, Source } from '@/types/api'

/** Turns sent as context for follow-up questions (the backend trims too). */
const HISTORY_LIMIT = 6

export type MessageStatus = 'streaming' | 'done' | 'stopped' | 'error'

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  status: MessageStatus
  sources?: Source[]
  error?: string
}

interface StreamVariables {
  assistantId: string
  message: string
  history: ChatTurn[]
}

let counter = 0
const newId = () => `m${Date.now().toString(36)}${(counter++).toString(36)}`

function isAbort(error: unknown): boolean {
  return error instanceof DOMException && error.name === 'AbortError'
}

/**
 * Streaming chat state. The SSE request runs inside a `useMutation`, so pending
 * and error states behave like every other API call in the app.
 */
export function useChatStream() {
  const [messages, setMessages] = useState<ChatMessage[]>([])
  const abortRef = useRef<AbortController | null>(null)

  const update = useCallback((id: string, change: (m: ChatMessage) => Partial<ChatMessage>) => {
    setMessages((current) => current.map((m) => (m.id === id ? { ...m, ...change(m) } : m)))
  }, [])

  const mutation = useMutation({
    mutationFn: async ({ assistantId, message, history }: StreamVariables) => {
      const controller = new AbortController()
      abortRef.current = controller
      let finished = false
      for await (const event of api.streamChat({ message, history }, controller.signal)) {
        if (event.type === 'token') {
          update(assistantId, (m) => ({ content: m.content + event.text }))
        } else if (event.type === 'sources') {
          update(assistantId, () => ({ sources: event.sources }))
        } else if (event.type === 'error') {
          throw new ApiError(event.detail, 500)
        } else {
          finished = true
        }
      }
      if (!finished) throw new ApiError('The answer was cut off. Please try again.', 0)
    },
    onSuccess: (_data, { assistantId }) => update(assistantId, () => ({ status: 'done' })),
    onError: (error, { assistantId }) =>
      update(assistantId, () =>
        isAbort(error)
          ? { status: 'stopped' }
          : { status: 'error', error: error instanceof Error ? error.message : String(error) },
      ),
    onSettled: () => {
      abortRef.current = null
    },
  })

  const isStreaming = mutation.isPending

  const send = useCallback(
    (text: string) => {
      const message = text.trim()
      if (!message || isStreaming) return
      const history: ChatTurn[] = messages
        .filter((m) => m.content.trim() && m.status !== 'error')
        .slice(-HISTORY_LIMIT)
        .map(({ role, content }) => ({ role, content }))
      const assistantId = newId()
      setMessages((current) => [
        ...current,
        { id: newId(), role: 'user', content: message, status: 'done' },
        { id: assistantId, role: 'assistant', content: '', status: 'streaming' },
      ])
      mutation.mutate({ assistantId, message, history })
    },
    [isStreaming, messages, mutation],
  )

  const stop = useCallback(() => abortRef.current?.abort(), [])

  const reset = useCallback(() => {
    abortRef.current?.abort()
    setMessages([])
    mutation.reset()
  }, [mutation])

  return { messages, isStreaming, send, stop, reset }
}

export type ChatStream = ReturnType<typeof useChatStream>
