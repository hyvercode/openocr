"""Hasil verifikasi model OCR lokal.

Diperbarui manual setelah benchmark (`/tmp/bench_ocr.py`) memakai file di
`example/` (KTP.jpg + preset ktp, KK_new.jpg + preset kk).
Status: "lolos" | "tidak_lolos" | "bersyarat".
"""

MODEL_VERIFICATION = [
    {
        "model": "qwen3-vl:8b",
        "status": "lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "KTP 14/14 field, KK 11/11 field + array anggota keluarga. ~2-3 menit/gambar.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "qwen3-vl-ocr:8b",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "KK 11/11 field + array anggota keluarga, tetapi KTP gagal JSON valid dua kali (budget 4096 dan 16384, done_reason=length).",
        "verified_at": "2026-12-21",
    },
    {
        "model": "deepseek-ocr:latest",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "Output terpotong (done_reason=length) dan berulang-ulang; hanya 3-5 field terisi.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "glm-ocr:latest",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "KTP terisi 14/14 tapi halusinasi (nama/alamat tidak masuk akal); KK error 500.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "MedAIBase/PaddleOCR-VL:0.9b",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "Ollama mengembalikan HTTP 500 untuk request gambar; model tidak menerima input vision via API.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "gemma4:12b",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "Keduanya gagal JSON valid (done_reason=length, budget 4096 habis).",
        "verified_at": "2026-12-21",
    },
    {
        "model": "gemma4-ui:12b",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "KK 11/11 tapi sangat lambat (~13 menit) dan NIK anggota keluarga terhalusinasi (berurutan). KTP gagal JSON.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "gemma4-coder:12b",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "Keduanya gagal JSON valid (done_reason=length, budget 4096 habis).",
        "verified_at": "2026-12-21",
    },
]
