import type { FileType } from '@/types/api'

export interface FileTypeInfo {
  type: FileType
  label: string
  shortLabel: string
  extensions: string[]
  accept: string
  route: '/upload/pdf' | '/upload/docx' | '/upload/text'
}

// Mirrors the backend parser registry (backend/rag/parsers/__init__.py).
export const FILE_TYPES: Record<FileType, FileTypeInfo> = {
  pdf: {
    type: 'pdf',
    label: 'PDF',
    shortLabel: 'PDF',
    extensions: ['.pdf'],
    accept: '.pdf,application/pdf',
    route: '/upload/pdf',
  },
  docx: {
    type: 'docx',
    label: 'Word',
    shortLabel: 'Word',
    extensions: ['.docx'],
    accept: '.docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    route: '/upload/docx',
  },
  text: {
    type: 'text',
    label: 'Text / Markdown',
    shortLabel: 'Text',
    extensions: ['.txt', '.md'],
    accept: '.txt,.md,text/plain,text/markdown',
    route: '/upload/text',
  },
}

export const FILE_TYPE_LIST: FileTypeInfo[] = Object.values(FILE_TYPES)

export function extensionOf(name: string): string {
  const dot = name.lastIndexOf('.')
  return dot === -1 ? '' : name.slice(dot).toLowerCase()
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  const units = ['KB', 'MB', 'GB']
  let value = bytes / 1024
  let unit = 0
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024
    unit += 1
  }
  return `${value.toFixed(value < 10 ? 1 : 0)} ${units[unit]}`
}
