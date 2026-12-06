# InfoVault API

FastAPI backend for **InfoVault** — a multi-tenant private document vault with fine-grained access control, background document ingestion (extract → chunk → embed), and RAG-backed document Q&A.

In the product UI a tenant is called a **workspace**. The API and database use `tenant_id`.

Interactive OpenAPI docs: [http://localhost:8000/docs](http://localhost:8000/docs) when the server is running.

---

## Stack

| Concern | Technology |
| --- | --- |
| HTTP API | FastAPI, Uvicorn |
| ORM / DB | SQLAlchemy 2.x, PostgreSQL 16, **pgvector** (`VECTOR(768)`) |
| Validation | Pydantic v2 (`app/types/`) |
| Auth | PyJWT (HS256), access + refresh tokens; refresh rows stored hashed |
| File storage | Cloudinary signed upload URLs |
| OCR / extraction | indra-ocr, mdclense |
| Chunking | LlamaIndex `SentenceSplitter` (512 tokens, 64 overlap) |
| Embeddings & chat | llama.cpp server (`/v1/embeddings`, `/v1/chat/completions`) via httpx |
| Background work | FastAPI `BackgroundTasks` (no Celery/Redis) |

---

## Architecture

Layered layout: **routes → services → repositories → models**, plus **helpers** and **tasks** for permissions and async pipelines.

```
backend/
├── app/
│   ├── main.py                 # App, CORS, router mounts, schema bootstrap, /health
│   ├── core/
│   │   ├── database.py         # Engine, SessionLocal, get_db, Base
│   │   ├── auth.py             # Bearer JWT → User; require_current_tenant
│   │   ├── security.py         # Password hashing, JWT create/decode
│   │   ├── tenant.py           # Tenant existence checks
│   │   └── cloudinary.py       # Signed upload URL generation
│   ├── routes/                 # HTTP endpoints
│   ├── services/               # Business logic, orchestration, RAG streaming
│   ├── repositories/           # SQLAlchemy queries (tenant-scoped, soft-delete aware)
│   ├── models/                 # ORM tables
│   ├── types/                  # Pydantic request/response DTOs
│   ├── helpers/
│   │   ├── PermissionEvaluator.py
│   │   ├── chunking.py
│   │   └── document_download.py
│   └── tasks/
│       ├── TenantTasks.py      # bootstrap_tenant
│       └── DocumentChangeTask.py  # extract → chunk → embed
├── Dockerfile
├── requirements.txt
└── .env.example
```

**Layer roles**

- **Routes** — path params, auth/permission deps, status codes
- **Services** — rules, transactions, background enqueue, external APIs
- **Repositories** — CRUD, permission-filtered lists, vector similarity
- **Models** — tables; shared `BaseModel` (UUID v7 `id`, timestamps, soft `deleted_at`)
- **Types** — API contracts only
- **Tasks** — own DB session; update `jobs` (`QUEUED` → `PROCESSING` → `COMPLETED` / `FAILED`)

On startup, `main.py` enables the `vector` extension, runs `create_all`, and applies light schema fixes (`permissions.resource_id`, `chats.source`).

---

## Multi-tenancy and auth

Almost all APIs live under `/api/v1/tenants/{tenant_id}/...`.

- Every tenant-owned row carries `tenant_id`.
- `require_current_tenant` ensures the tenant exists and the JWT `tenant_id` matches the path.
- Repositories filter by `tenant_id` and `deleted_at IS NULL`.

**Auth flow**

1. `POST .../auth/login` with email + password (email unique per tenant).
2. Returns access JWT (`ACCESS_TOKEN_EXPIRE_MINUTES`) and refresh JWT (`REFRESH_TOKEN_EXPIRE_DAYS`). Claims: `sub`, `tenant_id`, `token_type`, `jti`, `exp`.
3. `POST .../auth/refresh` rotates the refresh token (old DB row deleted).
4. `POST .../auth/logout` revokes the refresh row.
5. `GET .../auth/me` returns the current user (Bearer access token).

**Public (no Bearer):** create tenant, provisioning poll, login / refresh / logout, `/`, `/health`.

Protected routes expect:

```http
Authorization: Bearer <access_token>
```

---

## Permissions

URI shape: `/{tenant_id}/{resource_type}/{resource_id}/{allowed_actions}`

| Grant | Example URI |
| --- | --- |
| Workspace admin | `/{tenant_id}/*/*/*` |
| Manage people | `/{tenant_id}/user/*/*` |
| Manage access | `/{tenant_id}/permissions/*/*` |
| All documents | `/{tenant_id}/documents/*/*` |
| Document view | `/{tenant_id}/documents/{doc_id}/read` |
| Document edit / owner | `/{tenant_id}/documents/{doc_id}/write` or `.../*` |

- **`permissions`** — catalog of grant definitions (`permission_uri` unique).
- **`user_permissions`** — URIs assigned to users.
- Route checks use `PermissionEvaluator` (exact URI match against known patterns).
- Document list and vector search join `user_permissions` with wildcard / per-document URI parsing.
- On upload, the uploader receives `/{tenant_id}/documents/{document_id}/*` (ownership via grant, not a column on `documents`).
- Bootstrap admin receives `/{tenant_id}/*/*/*` and `/{tenant_id}/user/*/*`.

---

## Document ingestion pipeline

```
Client → POST /documents/signed-url → upload bytes to Cloudinary
      → POST /documents (metadata) → jobs row (document_change, QUEUED)
      → BackgroundTasks: DocumentChangeTask
            → download source_uri
            → indra-ocr + mdclense (per-page text)
            → SentenceSplitter chunks → document_chunks
            → batch embeddings via llama-server → VECTOR(768)
```

- Duplicate content in a workspace is rejected (`checksum` unique per tenant while active).
- Replacing a file (PATCH with new checksum) re-runs the same job; old chunks are soft-deleted first.
- Job statuses: `QUEUED`, `PROCESSING`, `COMPLETED`, `FAILED` (details in `additional_data`). There is no public jobs poll endpoint yet.

---

## Conversations and RAG Q&A

- **`conversations`** — per user + tenant, ordered by `sequence_number`.
- **`chats`** — messages; `source` is `user` or `system` (assistant).

**Streaming Q&A:** `POST /api/v1/tenants/{tenant_id}/documents/query`  
Body: `{ "query", "conversation_id" }`  
Response: `application/x-ndjson` stream.

Pipeline:

1. Persist the user message.
2. Emit events: `started`, `status`, `expansion`, `matches`, `token`, `answer`, `error`, `done`.
3. Expand the query via chat completion.
4. Embed queries; retrieve similar chunks the user may access (permission join + cosine distance).
5. Stream the answer; persist the assistant message as `source=system`.

CRUD for conversations and nested chats is under `/conversations` and `/conversations/{id}/chats`.

---

## Tenant provisioning

1. `POST /api/v1/tenants` → pre-assign `tenant_id` (UUID v7), insert `tenant_provisioning` (`queued`), return **202**.
2. Background `bootstrap_tenant` creates `Tenant`, admin `User`, seed permissions / grants.
3. Status becomes `ready` or `failed`.
4. Poll: `GET /api/v1/tenants/{tenant_id}/provisioning` (no auth).

Body includes `name`, `label`, optional `preference`, and `admin` (email, password, names).

---

## Data model

Domain models (except `TenantProvisioning`) extend **`BaseModel`**: UUID v7 `id`, `created_at`, `updated_at`, soft `deleted_at`. Integrity is by UUID + query filters (no heavy ORM `relationship()` graph).

| Model | Role |
| --- | --- |
| `Tenant` | Workspace (`name`, `label`, `preference`) |
| `User` | Member of one tenant |
| `RefreshToken` | Hashed refresh sessions |
| `Permission` / `UserPermission` | Grant catalog and assignments |
| `Document` | File metadata; unique active `(tenant_id, checksum)` |
| `DocumentChunk` | Page text + embedding vector |
| `Jobs` | Background work tracker |
| `Conversation` / `Chat` | Q&A threads |
| `TenantProvisioning` | Async setup status (`tenant_id` PK) |

---

## API overview

Base: `/api/v1`. Tenant-scoped routes add `/tenants/{tenant_id}`.

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| GET | `/` | No | Welcome + DB health |
| GET | `/health` | No | Health check |
| POST | `/tenants` | No | Create workspace (async) |
| GET | `/tenants` | Bearer | List own workspace |
| GET | `/tenants/{tenant_id}` | Tenant | Get workspace |
| PATCH | `/tenants/{tenant_id}` | Tenant + admin | Update workspace |
| DELETE | `/tenants/{tenant_id}` | Tenant + admin | Soft-delete workspace |
| GET | `/tenants/{tenant_id}/provisioning` | No | Provisioning status |
| POST | `/tenants/{tenant_id}/auth/login` | No | Login |
| POST | `/tenants/{tenant_id}/auth/refresh` | No | Refresh tokens |
| POST | `/tenants/{tenant_id}/auth/logout` | No | Revoke refresh |
| GET | `/tenants/{tenant_id}/auth/me` | Tenant | Current user |
| CRUD | `/tenants/{tenant_id}/users` | Tenant (+ mgmt for writes) | People |
| CRUD | `/tenants/{tenant_id}/permissions` | Tenant (+ mgmt for writes) | Access catalog |
| POST | `/tenants/{tenant_id}/permissions/check` | Tenant | Check URIs for self |
| POST | `/tenants/{tenant_id}/permissions/check/{user_id}` | Tenant | Check URIs for user |
| PATCH | `/tenants/{tenant_id}/permissions/assignment` | Tenant + perm mgmt | Bulk assign grants |
| POST | `/tenants/{tenant_id}/documents/signed-url` | Tenant + doc write | Cloudinary signed URL |
| POST | `/tenants/{tenant_id}/documents/query` | Tenant | RAG chat (NDJSON) |
| CRUD | `/tenants/{tenant_id}/documents` | Tenant (+ doc perms) | Documents |
| CRUD | `/tenants/{tenant_id}/conversations` | Tenant | Conversations |
| CRUD | `/tenants/{tenant_id}/conversations/{id}/chats` | Tenant | Chat messages |

Full request/response schemas are in `/docs`.

---

## Configuration

Copy `.env.example` to `.env` and fill in secrets:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | PostgreSQL URL (Compose overrides this for the backend service) |
| `JWT_SECRET_KEY` | JWT signing secret |
| `JWT_ALGORITHM` | Default `HS256` |
| `PASSWORD_HASH_ALGORITHM` | Default `pbkdf2_sha256` |
| `PASSWORD_HASH_ITERATIONS` | Default `600000` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token TTL |
| `CLOUDINARY_CLOUD_NAME` / `API_KEY` / `API_SECRET` / `UPLOAD_PRESET` | Signed uploads |
| `LLAMA_SERVER_URL` | Dedicated embedding server base URL |
| `CHAT_SERVER_URL` | Chat completions base URL |
| `EMBEDDING_MODEL` | Dedicated embed model id (e.g. `Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0`) |
| `CHAT_MODEL` | Chat model id for `/v1/chat/completions` |
| `CHUNK_TOKENIZER_MODEL` | HF tokenizer id used by Docling HybridChunker |
| `EMBEDDING_DIMENSIONS` | Vector size (`768`, MRL width for Qwen3-Embedding) |
| `EMBEDDING_BATCH_SIZE` | Ingestion batch size |
| `RETRIEVAL_CANDIDATE_LIMIT` | OpenSearch candidate pool per channel (`30`) |
| `FILE_DOWNLOAD_PATH` | Local download dir for ingestion |
| `EMBEDDING_ALLOW_FALLBACK` | Hash fallback if embedding server is down |

---

## Running

### Docker Compose (recommended)

From the repo root (`docker-compose.yml` starts backend, Postgres+pgvector, llama-server, and frontend):

```bash
cp backend/.env.example backend/.env
# set JWT_SECRET_KEY and Cloudinary credentials

docker compose up --build
```

| Service | URL |
| --- | --- |
| API | http://localhost:8000 |
| OpenAPI | http://localhost:8000/docs |
| Postgres | localhost:5432 (`admin` / `admin` / `info_vault`) |
| llama-embed (embeddings) | http://localhost:8081 |
| llama-chat | http://localhost:8080 |
| Frontend | http://localhost:4200 |

### Manual (local)

Prerequisites: PostgreSQL with `CREATE EXTENSION vector`, llama-server with embeddings, Cloudinary credentials.

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # edit DATABASE_URL, JWT, Cloudinary, LLAMA_SERVER_URL

# Prefer this so uvicorn always uses .venv (avoids system Python ModuleNotFoundError):
./run.sh
# or: .venv/bin/python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Example llama.cpp servers (matches Compose — keep embed and chat separate):

```bash
# Embeddings (dedicated model — do not use a chat LLM here)
llama-server \
  -hf Qwen/Qwen3-Embedding-0.6B-GGUF:Q8_0 \
  --host 127.0.0.1 \
  --port 8081 \
  -c 8192 --embedding --pooling last

# Chat / query expansion
llama-server \
  -hf Qwen/Qwen3-1.7B-GGUF:Q8_0 \
  --host 127.0.0.1 \
  --port 8080 \
  -c 16384
```

After changing the embedding model, **reindex all documents** (old chat-LLM vectors are incompatible). Delete/recreate the OpenSearch `document_chunks` index if needed, then re-run document change jobs so chunks are embedded with Qwen3-Embedding.

### Docker image only

```bash
docker build -t info-vault-backend ./backend
docker run --env-file backend/.env -p 8000:8000 info-vault-backend
```

The image runs Python 3.14-slim with `uvicorn app.main:app` on port 8000.

---

## Related docs

- Product / UI design brief: [`UI_DESIGN_BRIEF.md`](./UI_DESIGN_BRIEF.md)
- Live contract: `/docs` once the API is up


## Future changes in system

- Apply reranking over the hybrid search for better results
- (Optional) Change the chat LLM to a stronger model