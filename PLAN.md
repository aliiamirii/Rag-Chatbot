# Local RAG Chatbot: Implementation Plan

> Hand this file to the coding agent. Work **one phase at a time**, run and verify the acceptance criteria at the end of each phase, and commit before moving on. Ask me before making any decision that is not covered here.

## 1. Goal

A fully local, offline-capable web app where the user:

1. Uploads documents (PDF, Word `.docx`, `.txt`/`.md`) through a UI.
2. Chats with an LLM that answers **only from those documents**, with source citations.
3. Sees every imported document in one library and can delete any of them.

Everything runs on the user's machine (CPU only, no GPU assumed). No cloud APIs.

## 2. Tech stack

| Layer | Choice |
|---|---|
| Backend | Python 3.11+, **Django 5** + **Django REST Framework** |
| LLM / embeddings | **Ollama** (local server at `http://localhost:11434`) via the `ollama` Python package |
| Embedding model | `all-minilm` (configurable; English documents) |
| Chat model | `gemma4:e2b` (configurable; fallback `llama3.2:3b`) |
| Vector DB | **ChromaDB** (`PersistentClient`, local folder) |
| Parsers | `pypdf` (or `pymupdf`) for PDF, `python-docx` for Word, built-in for txt/md |
| Metadata DB | SQLite (Django default) |
| Frontend | **React + TypeScript + Vite** |
| UI kit | **shadcn/ui** (with Tailwind CSS) |
| Routing | **TanStack Router** (file-based routes) |
| Data fetching | **TanStack Query** (all API calls go through it) |
| Package managers | `uv` or `pip` + venv for Python, `pnpm` for the frontend |

Before installing anything, check the **current official docs** for shadcn/ui (Vite setup), TanStack Router (Vite plugin, file-based routing) and TanStack Query, because their setup commands change between versions. Do not rely on memory.

## 3. Repository structure

```
rag-chat/
├── README.md
├── PLAN.md
├── .gitignore
├── backend/
│   ├── manage.py
│   ├── pyproject.toml / requirements.txt
│   ├── .env.example
│   ├── config/                  # Django project (settings, urls, asgi/wsgi)
│   │   └── settings.py          # reads env vars, see section 6
│   ├── documents/               # Django app: upload, list, delete
│   │   ├── models.py
│   │   ├── serializers.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   ├── validators.py
│   │   ├── services.py          # create/delete document + trigger ingestion
│   │   └── tests/
│   ├── rag/                     # Django app (no models needed): the RAG engine
│   │   ├── parsers/             # one module per file type + registry
│   │   │   ├── base.py          # Parser protocol / ParsedPage dataclass
│   │   │   ├── pdf.py
│   │   │   ├── docx.py
│   │   │   ├── text.py
│   │   │   └── __init__.py      # registry: extension -> parser
│   │   ├── chunking.py
│   │   ├── embeddings.py        # Ollama embed wrapper
│   │   ├── vectorstore.py       # Chroma wrapper (add, delete by document, query)
│   │   ├── ingestion.py         # parse -> chunk -> embed -> store
│   │   ├── retrieval.py         # query + relevance threshold
│   │   ├── prompts.py
│   │   ├── chat.py              # builds prompt, streams from Ollama
│   │   ├── views.py             # chat streaming endpoint, health endpoint
│   │   ├── urls.py
│   │   └── tests/
│   └── media/ , chroma_db/      # git-ignored runtime data
└── frontend/
    ├── package.json
    ├── vite.config.ts           # dev proxy /api -> http://localhost:8000
    ├── components.json          # shadcn config
    └── src/
        ├── main.tsx
        ├── routeTree.gen.ts     # generated, do not edit
        ├── routes/              # TanStack Router file-based routes
        │   ├── __root.tsx       # app shell: sidebar + header + <Outlet/>
        │   ├── index.tsx        # redirects to /chat
        │   ├── chat.tsx
        │   ├── upload.pdf.tsx
        │   ├── upload.docx.tsx
        │   ├── upload.text.tsx
        │   └── library.tsx
        ├── components/
        │   ├── ui/              # shadcn generated components
        │   ├── layout/          # AppSidebar, Header, ThemeToggle
        │   ├── chat/            # ChatWindow, MessageBubble, ChatInput, Sources
        │   └── documents/       # UploadDropzone, DocumentTable, StatusBadge
        ├── lib/
        │   ├── api.ts           # fetch wrapper (base URL, error handling)
        │   ├── queryClient.ts
        │   └── utils.ts         # shadcn cn()
        ├── hooks/               # useDocuments, useUploadDocument, useDeleteDocument, useChatStream
        ├── providers/           # ThemeProvider
        └── types/               # shared TS types matching API
```

Keep feature code grouped by feature (`chat`, `documents`) and keep the RAG engine free of Django view logic so it can be tested alone.

## 4. Backend design

### 4.1 Data model (`documents.Document`)

| Field | Notes |
|---|---|
| `id` | UUID primary key |
| `file` | `FileField`, stored under `media/documents/` |
| `original_name` | Original filename |
| `file_type` | choices: `pdf`, `docx`, `text` |
| `size_bytes` | int |
| `sha256` | for duplicate detection (reject or warn on a duplicate upload) |
| `status` | `processing` / `ready` / `failed` |
| `error_message` | blank unless failed |
| `page_count` | nullable |
| `chunk_count` | int, default 0 |
| `created_at` | auto |

### 4.2 REST API (all under `/api/`)

| Method + path | Purpose |
|---|---|
| `GET /api/health/` | Reports whether Ollama is reachable and whether the embedding and chat models are installed |
| `GET /api/documents/?type=pdf` | List documents; optional `type` filter (`pdf`, `docx`, `text`) |
| `POST /api/documents/` | Multipart upload (`file`, can accept several files). Validates, saves, starts ingestion, returns the created records with status `processing` |
| `GET /api/documents/{id}/` | Single document (used for status polling) |
| `DELETE /api/documents/{id}/` | Delete the DB row, the file on disk **and all its chunks in Chroma** |
| `POST /api/chat/` | Body: `{ "message": str, "history": [{role, content}] }`. Streams the answer (see 4.5) |

Use consistent JSON error shapes: `{ "detail": "..." }` with proper HTTP status codes.

### 4.3 Validation (`documents/validators.py`)

- Allowed extensions: `.pdf`, `.docx`, `.txt`, `.md`. The upload endpoint for a type route must reject files of other types.
- Max size from env (default 50 MB).
- Do not trust the client's content type; check the extension and, where easy, the file signature (PDF starts with `%PDF`, `.docx` is a zip).
- Never use the user's filename as a storage path. Generate a safe name.
- Reject empty files.

### 4.4 Ingestion pipeline (`rag/ingestion.py`)

1. Pick a parser from the registry by file type. Each parser returns a list of `ParsedPage(text, page_number | None)`.
2. If total extracted text is empty (for example a scanned PDF), mark the document `failed` with a clear message: "No extractable text. Scanned PDFs are not supported yet."
3. Chunk each page: about **600 characters with 100 overlap** (the `all-minilm` input limit is about 256 tokens, so do not go larger). Prefer splitting on paragraph/sentence boundaries; a simple recursive splitter is enough.
4. Embed chunks in batches via `ollama.embed`.
5. Upsert into the Chroma collection (cosine space) with ids `"{document_id}:{n}"` and metadata `{document_id, filename, page, file_type}`.
6. Update the `Document` row: `status=ready`, `chunk_count`, `page_count`.
7. Any exception sets `status=failed` with a readable `error_message`, and removes partial chunks.

Run ingestion in a **background thread** (a small `ThreadPoolExecutor`) so the upload request returns immediately. Do not add Celery/Redis; this is a local single-user app. Make the job function idempotent and safe to call again.

New parsers must be addable by writing one module and registering it. The registry is the only place that knows about file types.

### 4.5 Chat (`rag/chat.py`, `POST /api/chat/`)

1. Embed the user's message.
2. Query Chroma for the top **K = 4** chunks (configurable).
3. **Relevance threshold:** if the best chunk's cosine distance is worse than a configurable threshold, skip the LLM and stream a fixed reply: "I couldn't find this in your documents." Make the threshold an env setting and note in the README how to tune it.
4. Otherwise build the prompt and stream from Ollama with temperature about 0.1.
5. System prompt (in `prompts.py`): answer **only** from the provided context; if the answer is not there, say you don't know; do not use outside knowledge; be concise.
6. Include the last few turns of `history` (limit to about 6 messages) so follow-up questions work. For retrieval on follow-ups, use the latest message only in v1.
7. Stream the response with **Server-Sent Events** using `StreamingHttpResponse`. Event types:
   - `token`: `{ "text": "..." }`, repeated
   - `sources`: `{ "sources": [{ "document_id", "filename", "page", "snippet" }] }`, sent once at the end (deduplicated)
   - `done`
   - `error`: `{ "detail": "..." }`
8. Run the dev server in a way that supports streaming properly (for example `uvicorn config.asgi:application --reload`, or `runserver`; verify tokens arrive incrementally and are not buffered).

### 4.6 Deleting

Deleting a document must be atomic from the user's point of view: remove its chunks from Chroma (`where={"document_id": ...}`), delete the stored file, then delete the DB row. Deleting a document that is still `processing` should cancel or safely ignore the running job.

## 5. Frontend design

### 5.1 Routes (TanStack Router, file-based)

| Route | Page |
|---|---|
| `/` | Redirect to `/chat` |
| `/chat` | Chat interface |
| `/upload/pdf` | Upload page for PDFs only |
| `/upload/docx` | Upload page for Word files only |
| `/upload/text` | Upload page for `.txt` and `.md` |
| `/library` | All documents of every type, with type filter, search, status, delete |

Add a not-found page and a route-level error component.

### 5.2 App shell

- Use the **shadcn `Sidebar`** component. Items: Chat, Upload PDF, Upload Word, Upload Text/Markdown, Library. Highlight the active route.
- On desktop the sidebar is collapsible. On mobile it becomes an off-canvas sheet opened by a hamburger button in the header (shadcn's Sidebar already supports this; use it rather than building it by hand).
- Header: sidebar trigger, page title, **theme toggle** (light / dark / system).
- Show a small Ollama health indicator (green/red) from `GET /api/health/`, with a helpful message if models are missing (for example "Run `ollama pull all-minilm`").

### 5.3 Pages

**Upload pages:** drag-and-drop zone plus a file picker, restricted to the page's type. Allow multiple files. Show per-file progress and status (uploading, processing, ready, failed) with the error message if failed. Below the dropzone, show the documents of that type (same table component as the library, filtered).

**Library page:** table (cards on narrow screens) with name, type badge, size, pages, chunks, status badge, date and a delete button. Deleting uses a shadcn `AlertDialog` confirmation. Include a type filter (All / PDF / Word / Text) and a name search. Empty state with links to the upload pages.

**Chat page:** message list with auto-scroll, markdown rendering of answers (`react-markdown`), streaming tokens as they arrive, a stop button, a "New chat" button, input that sends on Enter (Shift+Enter for a newline), and a **Sources** section under each answer (filename, page, expandable snippet). Disable sending while streaming. Show a friendly empty state ("Upload documents to start") when the library is empty, linking to the upload pages.

### 5.4 Data fetching

- **All API calls go through TanStack Query**: `useQuery` for lists and health, `useMutation` for upload and delete, with query invalidation after mutations. Query keys live in one place.
- Poll document status with `refetchInterval` only while any document is `processing`.
- The chat stream is not a normal query. Implement a `useChatStream` hook that uses `fetch` with a `ReadableStream` reader to parse SSE events (or `@microsoft/fetch-event-source`), wrapped in a `useMutation` so loading and error states work consistently.
- One typed API client in `lib/api.ts`. No `fetch` calls scattered in components.
- Use the Vite dev proxy for `/api` to avoid CORS in development; still configure `django-cors-headers` for safety.

### 5.5 Theming and responsiveness

- Dark and light mode through shadcn's recommended theme setup (class-based dark mode, persisted in `localStorage`, defaults to system, no flash of wrong theme on load).
- Mobile-first layouts. Test at 360px, 768px and 1280px widths. Tables collapse to stacked cards on small screens, the chat input stays pinned to the bottom, and nothing causes horizontal scroll.
- Respect accessibility basics: labelled buttons, keyboard navigation, visible focus states, sufficient contrast in both themes.

## 6. Configuration (`backend/.env.example`)

```
DJANGO_SECRET_KEY=change-me
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
OLLAMA_HOST=http://localhost:11434
EMBED_MODEL=all-minilm
CHAT_MODEL=gemma4:e2b
CHROMA_DIR=./chroma_db
MAX_UPLOAD_MB=50
CHUNK_SIZE=600
CHUNK_OVERLAP=100
TOP_K=4
MAX_DISTANCE=0.6
CHAT_TEMPERATURE=0.1
```

Treat `MAX_DISTANCE` as a starting guess. Tune it with real documents and document how in the README.

## 7. Implementation phases

Complete in order. Do not start a phase until the previous one meets its acceptance criteria.

### Phase 0: Scaffolding
- Create the repo structure, `.gitignore` (venv, `node_modules`, `media/`, `chroma_db/`, `.env`), and README skeleton.
- Backend: Django project, `documents` and `rag` apps, DRF, CORS, env-based settings.
- Frontend: Vite + React + TS, Tailwind, shadcn init, TanStack Router and Query.
- **Accept:** `python manage.py runserver` and `pnpm dev` both start; the frontend shows a blank shell; `GET /api/health/` works.

### Phase 1: RAG engine (no UI yet)
- Parsers (PDF, DOCX, text/md) with the registry, chunking, Ollama embedding wrapper, Chroma wrapper, ingestion, retrieval.
- Unit tests for each parser (use small fixture files), the chunker, and delete-by-document.
- A management command `python manage.py ask "question"` to test retrieval and answering from the terminal.
- **Accept:** tests pass; ingesting a sample PDF, DOCX and MD, then asking a question via the command returns a grounded answer with sources; an unrelated question gets the "couldn't find this" reply.

### Phase 2: Documents API
- Model, serializers, validators, upload (multi-file), list with filter, detail, delete, background ingestion, status updates.
- Tests: upload valid and invalid files, duplicate detection, delete removes the file and the chunks, failed ingestion sets `failed`.
- **Accept:** everything works with `curl`; a scanned or empty PDF ends in `failed` with a clear message.

### Phase 3: Chat API
- SSE streaming endpoint, history handling, sources event, threshold behaviour, error events.
- **Accept:** `curl -N` shows tokens arriving incrementally (not all at once), followed by a `sources` event and `done`.

### Phase 4: Frontend shell
- Providers (Query, Theme), root layout with the responsive sidebar and header, theme toggle, all routes with placeholder pages, 404 and error pages, health indicator.
- **Accept:** navigation works on desktop and mobile widths; theme persists across reloads without a flash; the active route is highlighted.

### Phase 5: Upload and library
- Dropzone and per-type upload pages, document table/cards, status polling, delete with confirmation, type filter, search, empty states, toasts (shadcn `sonner`) for success and errors.
- **Accept:** upload a PDF, DOCX and MD from their pages; they appear in the library with correct type and status moving from processing to ready; deleting removes them (verify the chunks are gone from Chroma); uploading the wrong type on a page is rejected with a clear message.

### Phase 6: Chat UI
- Streaming chat, markdown rendering, stop button, new chat, sources panel, empty and no-documents states.
- **Accept:** a question about an uploaded document streams an answer with correct sources; a question outside the documents gets the "couldn't find this" reply; follow-up questions use history; works on a phone-sized viewport.

### Phase 7: Polish and docs
- Loading skeletons, error boundaries, keyboard and accessibility pass, consistent spacing in both themes.
- README: prerequisites (Python, Node, pnpm, Ollama with `ollama pull all-minilm` and `ollama pull gemma4:e2b`), setup, run commands, env variables, how to tune `MAX_DISTANCE`, how to add a new file type parser, known limitations.
- Optional: a root `Makefile` or script with `make dev` that starts both servers.
- **Accept:** a fresh clone can be set up and run by following only the README.

## 8. Quality rules for the agent

- TypeScript strict mode. No `any` unless justified in a comment.
- Python: type hints, small functions, `ruff` formatting. Business logic in services, not in views.
- Do not edit generated files (`routeTree.gen.ts`) or the shadcn files under `components/ui` except to restyle via the theme.
- Handle errors visibly: no silent failures. The user should always see why something failed.
- No telemetry, no external network calls other than to the local Ollama server.
- Add tests for backend logic; for the frontend, at least type-check and lint must pass (`pnpm build`, `pnpm lint`).
- Commit at the end of each phase with a clear message.

## 9. Out of scope for v1 (do not build, but do not block)

Authentication and multi-user support, OCR for scanned PDFs, saved chat history in the database, reranking, hybrid search, additional file types (the parser registry should make these easy to add later), deployment and Docker.

## 10. Questions to ask me before starting

1. Do you prefer `uv` or plain `pip` + venv for the backend?
2. Is Ollama already running with `all-minilm` and `gemma4:e2b` pulled?
3. Should I use `pymupdf` (faster, better extraction) or `pypdf` (pure Python, simpler license)?
