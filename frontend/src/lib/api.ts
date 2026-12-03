import { readSseEvents, toChatEvent } from '@/lib/sse'
import type {
  ChatRequest,
  ChatStreamEvent,
  DocumentRecord,
  FileType,
  Health,
} from '@/types/api'

const BASE_URL: string = import.meta.env.VITE_API_BASE_URL ?? '/api'

export class ApiError extends Error {
  readonly status: number

  constructor(message: string, status: number) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

function detailFrom(body: unknown, fallback: string): string {
  if (body && typeof body === 'object' && 'detail' in body) {
    return String((body as { detail: unknown }).detail)
  }
  return fallback
}

async function errorFromResponse(response: Response): Promise<ApiError> {
  const fallback = `Request failed (${response.status} ${response.statusText})`
  try {
    return new ApiError(detailFrom(await response.json(), fallback), response.status)
  } catch {
    return new ApiError(fallback, response.status)
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}${path}`, init)
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause
    throw new ApiError('Cannot reach the backend. Is the Django server running on port 8000?', 0)
  }
  if (!response.ok) throw await errorFromResponse(response)
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export interface UploadOptions {
  type?: FileType
  onProgress?: (fraction: number) => void
  signal?: AbortSignal
}

/** Multipart upload via XHR, because fetch cannot report upload progress. */
function uploadDocuments(files: File[], options: UploadOptions = {}): Promise<DocumentRecord[]> {
  const form = new FormData()
  for (const file of files) form.append('file', file)
  if (options.type) form.append('type', options.type)

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', `${BASE_URL}/documents/`)
    xhr.responseType = 'json'
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) options.onProgress?.(event.loaded / event.total)
    }
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(xhr.response as DocumentRecord[])
      } else {
        const fallback = `Upload failed (${xhr.status})`
        reject(new ApiError(detailFrom(xhr.response, fallback), xhr.status))
      }
    }
    xhr.onerror = () =>
      reject(new ApiError('Cannot reach the backend. Is the Django server running?', 0))
    xhr.onabort = () => reject(new DOMException('Upload cancelled', 'AbortError'))
    options.signal?.addEventListener('abort', () => xhr.abort())
    xhr.send(form)
  })
}

/** POST /chat/ and yield typed SSE events as they arrive. */
async function* streamChat(body: ChatRequest, signal: AbortSignal): AsyncGenerator<ChatStreamEvent> {
  let response: Response
  try {
    response = await fetch(`${BASE_URL}/chat/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify(body),
      signal,
    })
  } catch (cause) {
    if (cause instanceof DOMException && cause.name === 'AbortError') throw cause
    throw new ApiError('Cannot reach the backend. Is the Django server running?', 0)
  }
  if (!response.ok) throw await errorFromResponse(response)
  if (!response.body) throw new ApiError('The server returned an empty stream.', response.status)

  for await (const raw of readSseEvents(response.body)) {
    const event = toChatEvent(raw)
    if (event) yield event
  }
}

export const api = {
  health: () => request<Health>('/health/'),
  listDocuments: (type?: FileType) =>
    request<DocumentRecord[]>(type ? `/documents/?type=${type}` : '/documents/'),
  getDocument: (id: string) => request<DocumentRecord>(`/documents/${id}/`),
  deleteDocument: (id: string) => request<void>(`/documents/${id}/`, { method: 'DELETE' }),
  uploadDocuments,
  streamChat,
}

export function errorMessage(error: unknown): string {
  if (error instanceof Error) return error.message
  return 'Something went wrong.'
}
