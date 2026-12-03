// Types mirroring the Django API (backend/documents/serializers.py, backend/rag/views.py).

export type FileType = 'pdf' | 'docx' | 'text'
export type DocumentStatus = 'processing' | 'ready' | 'failed'

export interface DocumentRecord {
  id: string
  original_name: string
  file_type: FileType
  size_bytes: number
  status: DocumentStatus
  error_message: string
  page_count: number | null
  chunk_count: number
  created_at: string
}

export interface Health {
  ok: boolean
  ollama_reachable: boolean
  embed_model: string
  embed_model_installed: boolean
  chat_model: string
  chat_model_installed: boolean
  detail: string
}

export type ChatRole = 'user' | 'assistant'

export interface ChatTurn {
  role: ChatRole
  content: string
}

export interface ChatRequest {
  message: string
  history: ChatTurn[]
}

export interface Source {
  document_id: string
  filename: string
  page: number | null
  snippet: string
}

export type ChatStreamEvent =
  | { type: 'token'; text: string }
  | { type: 'sources'; sources: Source[] }
  | { type: 'done' }
  | { type: 'error'; detail: string }
