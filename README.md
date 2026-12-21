# OPEN OCR API

A high-performance API for processing images and extracting text using Large Language Models (LLMs).

## Features
- **OCR Processing**: Extract text from images, PDF, and Excel/CSV files using state-of-the-art models.
- **Multiple Upload & Batch**: Process several documents in one request, each with its own result.
- **Automatic Document Detection**: Classify the document type from the image before extraction, with manual override.
- **Field Checklist**: Choose or uncheck preset fields in the web UI, plus optional custom fields.
- **Multi-Tenant Support**: Securely manage multiple clients with unique API keys.
- **Usage Tracking**: Monitor token consumption and model usage per tenant.
- **Local & Cloud Ready**: Supports local Ollama and OpenAI-compatible cloud providers (OpenAI, Groq, OpenRouter, vLLM, LM Studio, etc.).
- **Web UI**: Built-in browser interface served at `/` (no build step required).

## Prerequisites
- Python 3.9+
- An AI provider: [Ollama](https://ollama.ai/) (local) or any OpenAI-compatible API
- A SQL database via SQLAlchemy: SQLite by default (PostgreSQL works with the appropriate driver/URL). NoSQL is not implemented yet.

## Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/hyvercode/openocr.git
   cd openocr
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Configuration
Create a `.env` file in the root directory:
```env
DATABASE_TYPE=SQL
DATABASE_URL=sqlite+aiosqlite:///./test.db

# ollama (default) or openai (also works for OpenAI-compatible APIs)
AI_PROVIDER=ollama

# Ollama settings
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3-vl:8b
OLLAMA_NUM_CTX=32768
OLLAMA_NUM_PREDICT=16384

# OpenAI / OpenAI-compatible settings
# OPENAI_BASE_URL=https://api.openai.com/v1
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4o-mini

# Admin portal key (X-Admin-Key header for /v1/admin/*)
ADMIN_API_KEY=change-me-to-a-long-random-string

# Optional overrides:
# AI_TIMEOUT_SECONDS=1800
# AI_MAX_CONCURRENCY=1
# AI_MAX_RETRIES=2
# MAX_IMAGE_MB=5
# MAX_DOCUMENT_MB=10
# MAX_PDF_PAGES=10
# PDF_RENDER_DPI=150
# MAX_SPREADSHEET_ROWS=500
# MAX_EXTRACTED_TEXT_CHARS=20000
# MAX_FILES_PER_BATCH=10
# RATE_LIMIT_PER_MINUTE=10
# CREDITS_PER_REQUEST=1
# DEFAULT_TENANT_CREDITS=100
# AI_MAX_CONCURRENCY=4
```

Never commit your `.env` file. Copy `.env.example` and set a strong `ADMIN_API_KEY`; the app logs a warning at startup when the default admin key is still in use.

## Running the Application
1. **Start the FastAPI server**:
   ```bash
   uvicorn app.main:app --reload

   or

   python3 -m uvicorn app.main:app --reload
   ```
   Tables are created automatically on startup when using SQLite.
   Open the web UI at http://localhost:8000 (API docs at http://localhost:8000/docs).
2. **Create a tenant** (prints the API key once):
   ```bash
   python scripts/create_tenant.py --name acme --credits 100
   ```
3. **Call the OCR endpoint**:
   ```bash
   curl -X POST http://localhost:8000/v1/ocr/process \
     -H "Authorization: Bearer ksEpvwoP_ov23pGsu4nCjtcCwNcNd_7UwF4IHBTN_O0" \
     -F "request_id=req_123" \
     -F "file=@invoice.png" \
     -F "target_fields=invoice_number,total_amount"
   ```
   `target_fields` also accepts a JSON array (e.g. `["invoice_number"]`). Responses use field names as JSON keys; missing fields are `null`.

Supported uploads: JPEG, PNG, WEBP, PDF, DOC, DOCX, XLSX, XLS, and CSV. PDF text is extracted directly when available; scanned PDF pages are rendered to images. Spreadsheet files are converted to sheet/table text before extraction. Files can also be sent to `/v1/ocr/detect` and `/v1/ocr/process-batch`.

### Document detection
`POST /v1/ocr/detect` accepts an image and returns the suggested `document_type`, `label`, `target_fields`, `instructions`, and `confidence`. Detection uses the configured AI provider, so it counts toward rate limits and consumes credits/tokens like OCR requests. In the web UI this runs automatically for each uploaded file; every file has its own document type selector and target field checklist that can still be changed or unchecked before processing.

### Multiple upload / batch processing
`POST /v1/ocr/process-batch` accepts repeated `files` fields. Provide per-file settings via an optional `items` JSON array (same order as `files`), where each entry can define its own `document_type`, `target_fields`, and `instructions`. Global form fields are used as fallback when an item omits them. It returns a `results` array containing each file name, request ID, document type, extracted data, model, and token usage. Limit defaults to 10 files per batch (`MAX_FILES_PER_BATCH`). Files are processed concurrently (results stay in upload order); actual parallelism is capped by `AI_MAX_CONCURRENCY` (default `1` = sequential — raise it to `2`–`4` on GPUs with enough VRAM).

### Document presets
`GET /v1/ocr/presets` lists built-in templates. Pass `document_type=<preset_id>` to `/process` or `/process-batch` to auto-use its fields and instructions (user-supplied `target_fields` override them).

- **Keuangan & Multifinance**: `ktp`, `kk`, `npwp`, `paspor`, `bpkb_stnk`, `invoice`, `kuitansi`, `reimbursement`, `mutasi_rekening`, `buku_tabungan`, `rekening_koran`
- **Operasional & Logistik**: `surat_jalan`, `label_pengiriman`, `plat_nomor`
- **Hukum, HR & Arsip**: `kontrak`, `cv`, `slip_gaji`, `sertifikat`, `formulir`, `arsip_dokumen`
- **Aksesibilitas & Media**: `teks_cetak`
- **Dokumen & File**: `pdf`, `doc`, `excel`
- **Lainnya / Other**: `other` (field kustom sesuai kebutuhan)

### Translation
`POST /v1/ocr/translate` with `{"text": "...", "target_language": "English"}` translates extracted text. In the web UI, results can be read aloud (browser TTS) and translated directly.

## AI Provider Setup

### Local Ollama (default)
1. Install Ollama and pull the model:
   ```bash
   ollama pull qwen3-vl:8b
   ```
2. Ensure `AI_PROVIDER=ollama` and `OLLAMA_BASE_URL` / `OLLAMA_MODEL` in `.env` point to your local instance.
3. Keep `OLLAMA_NUM_CTX` moderate (default `32768`) to avoid loading the model's full context window and exhausting RAM/swap; increase it only if a document needs more tokens. `OLLAMA_NUM_PREDICT` defaults to `16384` because thinking models can exhaust a smaller token budget before emitting the final response.

### OpenAI
Set in `.env`:
```env
AI_PROVIDER=openai
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

### Other OpenAI-compatible providers
Point `OPENAI_BASE_URL` to the provider's `/v1` endpoint and set its key/model:
```env
AI_PROVIDER=openai
OPENAI_BASE_URL=https://api.groq.com/openai/v1
OPENAI_API_KEY=gsk_...
OPENAI_MODEL=meta-llama/llama-4-scout-17b-16e-instruct
```
The same works with OpenRouter, vLLM, LM Studio, Together, and similar services. Set `AI_MODEL` to override the model for whichever provider is active.

## Health checks
- `GET /health` — lightweight liveness probe.
- `GET /readyz` — verifies the database connection and returns `503` when unavailable.

## Development & tests
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest
ruff check app scripts tests
```

## Admin API
Admin endpoints under `/v1/admin/*` require the `X-Admin-Key` header matching `ADMIN_API_KEY` in `.env`:
```bash
curl http://localhost:8000/v1/admin/stats -H "X-Admin-Key: change-me-to-a-long-random-string"
```
