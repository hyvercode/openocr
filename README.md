# Saas OCR API

A high-performance API for processing images and extracting text using Large Language Models (LLMs).

## Features
- **OCR Processing**: Extract text from images using state-of-the-art models.
- **Multi-Tenant Support**: Securely manage multiple clients with unique API keys.
- **Usage Tracking**: Monitor token consumption and model usage per tenant.
- **Local & Cloud Ready**: Supports local Ollama integration for privacy-focused processing.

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
OLLAMA_MODEL=llama3
SECRET_KEY=your_secret_key_here
```

## Running the Application
1. **Start the FastAPI server**:
   ```bash
   uvicorn app.main:app --reload
   ```
2. **Run migrations** (if applicable):
   ```bash
   # Add migration command here
   ```
3. **Create a tenant**:
   ```bash
   python scripts/create_tenant.py
   ```

## Local Ollama Setup
To run models locally for testing:
1. Install Ollama and run:
   ```bash
   ollama run llama3
   ```
2. Ensure the `OLLAMA_BASE_URL` and  `OLLAMA_MODEL` in `.env` points to your local instance.
