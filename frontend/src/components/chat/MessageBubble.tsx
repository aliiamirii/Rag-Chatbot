import { CircleAlert, CircleStop } from 'lucide-react'
import { memo } from 'react'
import ReactMarkdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'

import type { ChatMessage } from '@/hooks/useChatStream'
import { cn } from '@/lib/utils'

import { Sources } from './Sources'

const markdownComponents: Components = {
  a: ({ node: _node, ...props }) => <a {...props} target="_blank" rel="noreferrer noopener" />,
}

const Markdown = memo(function Markdown({ text }: { text: string }) {
  return (
    <div className="markdown">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
        {text}
      </ReactMarkdown>
    </div>
  )
})

function TypingDots() {
  return (
    <span className="inline-flex gap-1 py-1" role="status" aria-label="Thinking">
      {[0, 150, 300].map((delay) => (
        <span
          key={delay}
          className="size-1.5 animate-bounce rounded-full bg-muted-foreground motion-reduce:animate-none"
          style={{ animationDelay: `${delay}ms` }}
        />
      ))}
    </span>
  )
}

export function MessageBubble({ message }: { message: ChatMessage }) {
  if (message.role === 'user') {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-primary px-4 py-2.5 text-sm whitespace-pre-wrap text-primary-foreground sm:max-w-[75%]">
          <span className="sr-only">You said: </span>
          {message.content}
        </div>
      </div>
    )
  }

  const waiting = message.status === 'streaming' && !message.content
  return (
    <div className="flex justify-start">
      <div
        className={cn(
          'w-full max-w-[95%] rounded-2xl rounded-bl-sm border bg-card px-4 py-3 text-sm sm:max-w-[85%]',
          message.status === 'error' && 'border-destructive/40',
        )}
      >
        <span className="sr-only">Assistant: </span>
        {waiting ? <TypingDots /> : message.content && <Markdown text={message.content} />}
        {message.status === 'streaming' && message.content && (
          <span className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-foreground/60 align-text-bottom motion-reduce:animate-none" aria-hidden />
        )}
        {message.status === 'stopped' && (
          <p className="mt-2 flex items-center gap-1 text-xs text-muted-foreground">
            <CircleStop className="size-3" aria-hidden /> Stopped
          </p>
        )}
        {message.status === 'error' && (
          <p className="mt-2 flex items-start gap-1.5 text-xs text-destructive" role="alert">
            <CircleAlert className="mt-0.5 size-3.5 shrink-0" aria-hidden />
            <span className="break-words">{message.error}</span>
          </p>
        )}
        {message.sources && <Sources sources={message.sources} />}
      </div>
    </div>
  )
}
