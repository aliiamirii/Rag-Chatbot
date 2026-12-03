import type { ChatStreamEvent, Source } from '@/types/api'

interface RawEvent {
  event: string
  data: string
}

/** Split an SSE byte stream into `{event, data}` records (per the WHATWG format). */
export async function* readSseEvents(body: ReadableStream<Uint8Array>): AsyncGenerator<RawEvent> {
  const reader = body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    for (;;) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true }).replace(/\r\n?/g, '\n')
      let boundary = buffer.indexOf('\n\n')
      while (boundary !== -1) {
        const block = buffer.slice(0, boundary)
        buffer = buffer.slice(boundary + 2)
        const parsed = parseBlock(block)
        if (parsed) yield parsed
        boundary = buffer.indexOf('\n\n')
      }
    }
    const tail = parseBlock(buffer)
    if (tail) yield tail
  } finally {
    reader.releaseLock()
  }
}

function parseBlock(block: string): RawEvent | null {
  let event = 'message'
  const data: string[] = []
  for (const line of block.split('\n')) {
    if (!line || line.startsWith(':')) continue
    const colon = line.indexOf(':')
    const field = colon === -1 ? line : line.slice(0, colon)
    const value = colon === -1 ? '' : line.slice(colon + 1).replace(/^ /, '')
    if (field === 'event') event = value
    else if (field === 'data') data.push(value)
  }
  return data.length ? { event, data: data.join('\n') } : null
}

/** Turn a raw SSE record into a typed chat event; unknown events are ignored. */
export function toChatEvent(raw: RawEvent): ChatStreamEvent | null {
  const payload: unknown = JSON.parse(raw.data)
  const obj = (payload ?? {}) as Record<string, unknown>
  switch (raw.event) {
    case 'token':
      return { type: 'token', text: String(obj.text ?? '') }
    case 'sources':
      return { type: 'sources', sources: (obj.sources as Source[] | undefined) ?? [] }
    case 'done':
      return { type: 'done' }
    case 'error':
      return { type: 'error', detail: String(obj.detail ?? 'Unknown error') }
    default:
      return null
  }
}
