# Saas OCR API

A high-performance API for processing images and extracting text using Large Language Models (LLMs).

## Features
- **OCR Processing**: Extract text from images using state-of-the-art models.
- **Multi-Tenant Support**: Securely manage multiple clients with unique API keys.
- **Usage Tracking**: Monitor token consumption and model usage per tenant.
- **Local & Cloud Ready**: Supports local Ollama integration for privacy-focused processing.
- **Web UI**: Built-in browser interface served at `/` (no build step required).

## Prerequisites
- Python 3.10+
- [Ollama](https://ollama.ai/) (for local LLM execution)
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
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen3-vl-ocr:8b
# Optional tuning:
# OLLAMA_TIMEOUT_SECONDS=60
# OLLAMA_MAX_CONCURRENCY=4
# OLLAMA_MAX_RETRIES=2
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

## Local Ollama Setup
1. Install Ollama and pull the model:
   ```bash
   ollama pull qwen3-vl-ocr:8b
   ```
2. Ensure `OLLAMA_BASE_URL` and `OLLAMA_MODEL` in `.env` point to your local instance.
