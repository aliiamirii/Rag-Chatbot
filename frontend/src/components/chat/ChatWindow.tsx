import { ArrowDown, MessageSquarePlus, Sparkles } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'

import { EmptyLibrary } from '@/components/documents/EmptyLibrary'
import { HealthBanner } from '@/components/layout/HealthBanner'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useDocuments } from '@/hooks/useDocuments'
import { useChat } from '@/providers/chat-context'

import { ChatInput } from './ChatInput'
import { MessageBubble } from './MessageBubble'

const SUGGESTIONS = [
  'Summarize the main points of my documents.',
  'What are the key numbers mentioned?',
  'List any deadlines or dates.',
]

/** Keeps the list pinned to the bottom unless the user has scrolled up to read. */
function useAutoScroll(dependency: unknown) {
  const ref = useRef<HTMLDivElement>(null)
  const pinned = useRef(true)
  const [showJump, setShowJump] = useState(false)

  const onScroll = useCallback(() => {
    const el = ref.current
    if (!el) return
    const atBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 80
    pinned.current = atBottom
    setShowJump(!atBottom)
  }, [])

  const scrollToBottom = useCallback((smooth = true) => {
    const el = ref.current
    if (!el) return
    el.scrollTo({ top: el.scrollHeight, behavior: smooth ? 'smooth' : 'auto' })
    pinned.current = true
    setShowJump(false)
  }, [])

  useEffect(() => {
    if (pinned.current) ref.current?.scrollTo({ top: ref.current.scrollHeight })
  }, [dependency])

  return { ref, onScroll, showJump, scrollToBottom }
}

function Welcome({ onPick, documentCount }: { onPick: (q: string) => void; documentCount: number }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-center gap-4 py-10 text-center">
      <div className="flex size-12 items-center justify-center rounded-full bg-muted">
        <Sparkles className="size-6 text-muted-foreground" aria-hidden />
      </div>
      <div className="space-y-1">
        <h2 className="text-lg font-semibold">Ask your documents</h2>
        <p className="text-sm text-muted-foreground">
          Answers come only from your {documentCount} document{documentCount === 1 ? '' : 's'}, with sources.
        </p>
      </div>
      <div className="flex max-w-xl flex-wrap justify-center gap-2">
        {SUGGESTIONS.map((q) => (
          <Button key={q} variant="outline" size="sm" className="h-auto py-1.5 whitespace-normal" onClick={() => onPick(q)}>
            {q}
          </Button>
        ))}
      </div>
    </div>
  )
}

export function ChatWindow() {
  const { messages, isStreaming, send, stop, reset } = useChat()
  const documents = useDocuments()
  const readyCount = documents.data?.filter((d) => d.status === 'ready').length ?? 0
  const processingCount = documents.data?.filter((d) => d.status === 'processing').length ?? 0
  const libraryEmpty = documents.isSuccess && documents.data.length === 0
  const lastContent = messages.at(-1)?.content.length ?? 0
  const { ref, onScroll, showJump, scrollToBottom } = useAutoScroll(`${messages.length}:${lastContent}`)

  let body
  if (messages.length) {
    body = (
      <ol className="mx-auto w-full max-w-3xl space-y-4" aria-label="Conversation" aria-live="polite" aria-busy={isStreaming}>
        {messages.map((message) => (
          <li key={message.id}>
            <MessageBubble message={message} />
          </li>
        ))}
      </ol>
    )
  } else if (documents.isPending) {
    body = (
      <div className="mx-auto w-full max-w-3xl space-y-3" aria-busy="true" aria-label="Loading">
        <Skeleton className="h-10 w-2/3" />
        <Skeleton className="ml-auto h-10 w-1/2" />
      </div>
    )
  } else if (libraryEmpty) {
    body = (
      <div className="mx-auto w-full max-w-3xl flex-1 content-center">
        <EmptyLibrary title="Upload documents to start" description="The chatbot answers only from documents in your library, so add at least one first." />
      </div>
    )
  } else {
    body = <Welcome onPick={send} documentCount={readyCount} />
  }

  return (
    <div className="relative flex min-h-0 flex-1 flex-col">
      {messages.length > 0 && (
        <div className="flex items-center justify-end border-b px-3 py-1.5 sm:px-4">
          <Button variant="ghost" size="sm" onClick={reset}>
            <MessageSquarePlus aria-hidden />
            New chat
          </Button>
        </div>
      )}
      <div ref={ref} onScroll={onScroll} className="flex min-h-0 flex-1 flex-col overflow-y-auto px-3 py-4 sm:px-6">
        <div className="mx-auto w-full max-w-3xl">
          <HealthBanner />
        </div>
        {body}
      </div>
      {showJump && (
        <Button
          variant="outline"
          size="icon"
          className="absolute bottom-24 left-1/2 -translate-x-1/2 rounded-full shadow-md"
          onClick={() => scrollToBottom()}
          aria-label="Scroll to latest message"
        >
          <ArrowDown aria-hidden />
        </Button>
      )}
      <div className="border-t bg-background px-3 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] sm:px-6">
        <ChatInput
          onSend={send}
          onStop={stop}
          isStreaming={isStreaming}
          disabled={libraryEmpty}
          placeholder={libraryEmpty ? 'Upload a document first…' : undefined}
        />
        <p className="mx-auto mt-1.5 max-w-3xl text-center text-xs text-muted-foreground">
          {processingCount > 0
            ? `${processingCount} document${processingCount === 1 ? ' is' : 's are'} still processing and not searchable yet.`
            : 'Answers use only your documents. Check the sources for important details.'}
        </p>
      </div>
    </div>
  )
}
