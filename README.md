# Saas OCR API

A high-performance API for processing images and extracting text using Large Language Models (LLMs).

## Features
- **OCR Processing**: Extract text from images using state-of-the-art models.
- **Multi-Tenant Support**: Securely manage multiple clients with unique API keys.
- **Usage Tracking**: Monitor token consumption and model usage per tenant.
- **Local & Cloud Ready**: Supports local Ollama and OpenAI-compatible cloud providers (OpenAI, Groq, OpenRouter, vLLM, LM Studio, etc.).
- **Web UI**: Built-in browser interface served at `/` (no build step required).

## Prerequisites
- Python 3.10+
- An AI provider: [Ollama](https://ollama.ai/) (local) or any OpenAI-compatible API
- SQLite (default database) or PostgreSQL/MongoDB

## Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/anomalyco/saas-ocr-api.git
   cd saas-ocr-api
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
OLLAMA_MODEL=qwen3-vl-ocr:8b

# OpenAI / OpenAI-compatible settings
# OPENAI_BASE_URL=https://api.openai.com/v1
# OPENAI_API_KEY=sk-...
# OPENAI_MODEL=gpt-4o-mini

# Optional overrides:
# AI_MODEL=
# AI_TIMEOUT_SECONDS=60
# AI_MAX_CONCURRENCY=4
# AI_MAX_RETRIES=2
# MAX_IMAGE_MB=5
# RATE_LIMIT_PER_MINUTE=10
# CREDITS_PER_REQUEST=1
# DEFAULT_TENANT_CREDITS=100
```

## Running the Application
1. **Start the FastAPI server**:
   ```bash
   uvicorn app.main:app --reload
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

### Document presets
`GET /v1/ocr/presets` lists built-in templates. Pass `document_type=<preset_id>` to `/process` to auto-use its fields and instructions (user-supplied `target_fields` override them).

- **Keuangan & Multifinance**: `ktp`, `npwp`, `paspor`, `bpkb_stnk`, `invoice`, `kuitansi`, `mutasi_rekening`
- **Operasional & Logistik**: `surat_jalan`, `label_pengiriman`, `plat_nomor`
- **Hukum, HR & Arsip**: `kontrak`, `cv`, `sertifikat`, `formulir`, `arsip_dokumen`
- **Aksesibilitas & Media**: `teks_cetak`

### Translation
`POST /v1/ocr/translate` with `{"text": "...", "target_language": "English"}` translates extracted text. In the web UI, results can be read aloud (browser TTS) and translated directly.

## AI Provider Setup

### Local Ollama (default)
1. Install Ollama and pull the model:
   ```bash
   ollama pull qwen3-vl-ocr:8b
   ```
2. Ensure `AI_PROVIDER=ollama` and `OLLAMA_BASE_URL` / `OLLAMA_MODEL` in `.env` point to your local instance.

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
