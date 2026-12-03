# Local RAG Chatbot

Upload PDF, Word (`.docx`) and text/Markdown documents, then chat with a local LLM that answers **only from those documents** and cites its sources. Everything runs on your machine through [Ollama](https://ollama.com): no cloud APIs and no telemetry. It works on CPU only.

- **Backend:** Django 5 + Django REST Framework, ChromaDB (vector store), SQLite (metadata)
- **Frontend:** React + TypeScript + Vite, shadcn/ui, TanStack Router and TanStack Query
- **Models:** `all-minilm` for embeddings and `gemma4:e2b` for chat (both configurable)

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| [uv](https://docs.astral.sh/uv/) | recent | Installs Python 3.13+ for you if it is missing |
| Node.js | 20.19+ (22 or 24 recommended) | |
| pnpm | 10 | Run `corepack enable` once. The version is pinned in `frontend/package.json` |
| [Ollama](https://ollama.com/download) | recent | Must be running (`ollama serve`, or the desktop app) |

Download the models once (the chat model is about 4.5 GB):

```bash
ollama pull all-minilm
ollama pull gemma4:e2b      # fallback if this does not run well: ollama pull llama3.2:3b
```

## Setup

```bash
git clone <this repo> rag-chat && cd rag-chat
make setup
```

`make setup` does the following. You can also run the steps by hand:

```bash
cd backend
uv sync                              # create .venv and install Python dependencies
cp .env.example .env                 # then edit if needed
uv run python manage.py migrate      # create the SQLite database
cd ../frontend
pnpm install
```

## Run

```bash
make dev
```

Then open **http://localhost:5173**. The header turns green when Ollama and both models are available. `make dev` starts both servers, and Ctrl+C stops both. To run them separately:

```bash
# terminal 1: API on http://localhost:8000
cd backend && uv run uvicorn config.asgi:application --reload --port 8000

# terminal 2: UI on http://localhost:5173 (proxies /api to port 8000)
cd frontend && pnpm dev
```

`python manage.py runserver` works too, and the chat endpoint streams correctly under both servers. Run `make help` to see every command.

### Command-line tools

```bash
cd backend
uv run python manage.py ingest path/to/file.pdf notes.md   # add files without the UI
uv run python manage.py ask "How long is the warranty?"     # answer + sources in the terminal
uv run python manage.py ask --no-answer --show-distances "..."  # retrieval only (for tuning)
```

### Checks

```bash
make test    # backend tests (fake embeddings, no Ollama needed)
make lint    # ruff + oxlint
make build   # TypeScript type-check + production build
```

## Using the app

- **Upload pages** (`/upload/pdf`, `/upload/docx`, `/upload/text`) accept only their own file type. You can drag and drop several files at once. Each file shows its progress, then *processing* → *ready* (or *failed* with the reason). Processing runs in the background.
- **Library** (`/library`) lists every document. You can filter by type, search by name, and delete. Deleting removes the database row, the stored file and every indexed chunk.
- **Chat** (`/chat`) streams answers with Markdown formatting and a **Sources** list (file, page and an expandable excerpt). Press Enter to send and Shift+Enter for a new line. You can stop generation or start a new chat. The last few turns go along as context, so follow-up questions work. If nothing relevant is found, the app replies *"I couldn't find this in your documents."* without calling the LLM.

## Configuration

Settings come from `backend/.env` (see `backend/.env.example`). Environment variables override the file.

| Variable | Default | What it does |
|---|---|---|
| `DJANGO_SECRET_KEY` | `dev-insecure-change-me` | Django secret key |
| `DJANGO_DEBUG` | `true` | Debug mode |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Comma-separated host names |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama server URL |
| `EMBED_MODEL` | `all-minilm` | Embedding model (English) |
| `CHAT_MODEL` | `gemma4:e2b` | Chat model |
| `CHROMA_DIR` | `./chroma_db` | Vector store folder (relative to `backend/`) |
| `MAX_UPLOAD_MB` | `50` | Upload size limit per file |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | `600` / `100` | Characters per chunk / overlap. `all-minilm` reads about 256 tokens, so do not go much larger |
| `TOP_K` | `4` | Chunks retrieved per question |
| `MAX_DISTANCE` | `0.6` | Relevance threshold (cosine distance), see below |
| `CHAT_TEMPERATURE` | `0.1` | Sampling temperature |
| `CHAT_HISTORY_MESSAGES` | `6` | Previous messages sent with a question |
| `EMBED_TIMEOUT` / `CHAT_TIMEOUT` | `120` / `300` | Seconds before an Ollama call is given up |
| `INGESTION_WORKERS` | `2` | Background ingestion threads |
| `EMBED_BATCH_SIZE` | `32` | Chunks embedded per Ollama request |
| `CORS_ALLOWED_ORIGINS` | `http://localhost:5173,...` | Only needed if the UI is not served through the Vite proxy |

After changing chunking settings, re-index the existing documents: delete and re-upload them.

### Tuning `MAX_DISTANCE`

Chroma returns a **cosine distance** for each chunk: 0 means identical, and higher means less related. If the *best* chunk is further away than `MAX_DISTANCE`, the app answers "I couldn't find this in your documents" without calling the LLM. Weaker chunks are also left out of the prompt and the sources.

1. Upload a few real documents.
2. Ask questions you **know** are answered in them, and questions that are clearly **unrelated**:
   ```bash
   cd backend
   uv run python manage.py ask --no-answer "When does the contract end?"
   uv run python manage.py ask --no-answer "What is the capital of France?"
   ```
   Each command prints the top chunks with their distances and whether they are *kept* or *dropped*.
3. Set `MAX_DISTANCE` between the two groups. With `all-minilm`, good matches are usually around 0.2–0.5 and unrelated questions around 0.7–1.0.
   - Too many "couldn't find" replies to real questions → **raise** it (for example 0.7).
   - Answers built from unrelated text → **lower** it (for example 0.5).
4. Restart the backend after you edit `.env`.

## Adding a new file type

Parsers live in `backend/rag/parsers/`. The registry in `rag/parsers/__init__.py` is the only place that knows which file types exist, and upload validation, the model's choices and ingestion all read from it.

1. Create `backend/rag/parsers/<name>.py` with a class like this:
   ```python
   class HtmlParser:
       file_type = "html"            # stored in the database, used in ?type= filters
       label = "HTML"
       extensions = (".html", ".htm")

       def signature_ok(self, head: bytes) -> bool:      # first 1 KB of the upload
           return b"\x00" not in head

       def parse(self, path: Path) -> list[ParsedPage]:   # raise ParserError on bad input
           return [ParsedPage(text=..., page_number=None)]
   ```
2. Add an instance to `PARSERS` in `rag/parsers/__init__.py`.
3. Run `uv run python manage.py makemigrations documents && uv run python manage.py migrate`, because the `file_type` choices changed.
4. Add a fixture and a test in `rag/tests/test_parsers.py`.
5. Frontend: add the type to `FileType` in `src/types/api.ts` and to `FILE_TYPES` in `src/lib/fileTypes.ts`, then add an upload route file in `src/routes/` and a link in `AppSidebar.tsx`.

## API

All endpoints live under `/api/`. Errors are always JSON in the form `{"detail": "..."}`.

| Method + path | Purpose |
|---|---|
| `GET /api/health/` | Is Ollama reachable, and are the models installed |
| `GET /api/documents/?type=pdf\|docx\|text` | List documents, newest first |
| `POST /api/documents/` | Multipart upload: one or more `file` fields, plus optional `type` to restrict the type. 201 with the new records (`status: "processing"`), 400 if invalid, 409 if a duplicate |
| `GET /api/documents/{id}/` | One document (for status polling) |
| `DELETE /api/documents/{id}/` | Delete the row, the file and its chunks |
| `POST /api/chat/` | `{"message": str, "history": [{"role", "content"}]}` returns a Server-Sent Events stream of `token`, then `sources`, then `done` events, or an `error` event |

```bash
curl -F file=@report.pdf -F type=pdf http://localhost:8000/api/documents/
curl -N -X POST -H 'Content-Type: application/json' \
     -d '{"message":"Summarize the report"}' http://localhost:8000/api/chat/
```

## Project layout

```
backend/
  config/        settings (env-driven), urls, JSON error handler
  documents/     Document model, upload validation, services (create / ingest / delete), API views
  rag/           RAG engine, independent of the views: parsers/, chunking, embeddings,
                 vectorstore (Chroma), ingestion, retrieval, prompts, chat, sse, management commands
frontend/src/
  routes/        file-based routes (/chat, /library, /upload/*); routeTree.gen.ts is generated
  components/    layout/ (sidebar, header), chat/, documents/, common/, ui/ (shadcn, generated)
  hooks/         useDocuments, useUploadDocument, useDeleteDocument, useHealth, useChatStream
  lib/           api.ts (the only place that talks to the backend), sse.ts, queryKeys.ts
  providers/     theme and chat state
```

Runtime data is git-ignored: `backend/db.sqlite3`, `backend/media/` (uploaded files, stored under random names) and `backend/chroma_db/`. To start over, stop the server and delete all three, then run `uv run python manage.py migrate`.

## Known limitations

- **No OCR.** Scanned or image-only PDFs fail with "No extractable text. Scanned PDFs are not supported yet."
- **English-oriented embeddings.** `all-minilm` works best with English text. For other languages, switch `EMBED_MODEL` to a multilingual model (for example `nomic-embed-text` or `bge-m3`), then re-upload your documents.
- **Retrieval uses only the latest message.** Follow-ups that depend on earlier turns ("and what about the second one?") may retrieve weaker context.
- **Word files have no page numbers**, so their sources show only the file name.
- **Single user, no login.** Chat history lives only in the browser tab and is not saved.
- Ingestion runs in background threads in the web server process. Documents interrupted by a restart are picked up again automatically the next time the document list loads.
- CPU-only speed depends on your machine. The first answer after starting Ollama is slower because the model has to load.
