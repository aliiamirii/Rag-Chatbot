import { ArrowUp, Square } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'

import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'

export function ChatInput({
  onSend,
  onStop,
  isStreaming,
  disabled,
  placeholder,
}: {
  onSend: (text: string) => void
  onStop: () => void
  isStreaming: boolean
  disabled?: boolean
  placeholder?: string
}) {
  const [text, setText] = useState('')
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const canSend = !disabled && !isStreaming && text.trim().length > 0

  // Re-focus the box when an answer finishes so the next question can be typed.
  useEffect(() => {
    if (!isStreaming && !disabled) textareaRef.current?.focus()
  }, [isStreaming, disabled])

  const submit = (event?: FormEvent) => {
    event?.preventDefault()
    if (!canSend) return
    onSend(text)
    setText('')
  }

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    // Enter sends, Shift+Enter adds a newline; ignore Enter while an IME is composing.
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      submit()
    }
  }

  return (
    <form onSubmit={submit} className="relative mx-auto w-full max-w-3xl">
      <label htmlFor="chat-input" className="sr-only">
        Ask a question about your documents
      </label>
      <Textarea
        id="chat-input"
        ref={textareaRef}
        value={text}
        onChange={(event) => setText(event.target.value)}
        onKeyDown={onKeyDown}
        disabled={disabled}
        placeholder={placeholder ?? 'Ask about your documents…'}
        rows={1}
        className="max-h-48 min-h-12 resize-none rounded-2xl py-3 pr-14 text-base shadow-sm field-sizing-content sm:text-sm"
        aria-describedby="chat-input-hint"
      />
      <p id="chat-input-hint" className="sr-only">
        Press Enter to send and Shift+Enter for a new line.
      </p>
      <div className="absolute right-2 bottom-2">
        {isStreaming ? (
          <Button type="button" size="icon" variant="secondary" onClick={onStop} aria-label="Stop generating">
            <Square className="fill-current" aria-hidden />
          </Button>
        ) : (
          <Button type="submit" size="icon" disabled={!canSend} aria-label="Send message">
            <ArrowUp aria-hidden />
          </Button>
        )}
      </div>
    </form>
  )
}
