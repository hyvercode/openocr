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
        "note_en": "KTP 14/14 fields, KK 11/11 fields + family-member array. ~2-3 min/image.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "deepseek-ocr:latest",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "Output terpotong (done_reason=length) dan berulang-ulang; hanya 3-5 field terisi.",
        "note_en": "Output truncated (done_reason=length) and repetitive; only 3-5 fields filled.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "glm-ocr:latest",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "KTP terisi 14/14 tapi halusinasi (nama/alamat tidak masuk akal); KK error 500.",
        "note_en": "KTP filled 14/14 but hallucinated (nonsensical names/addresses); KK HTTP 500.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "MedAIBase/PaddleOCR-VL:0.9b",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "Ollama mengembalikan HTTP 500 untuk request gambar; model tidak menerima input vision via API.",
        "note_en": "Ollama returned HTTP 500 for image requests; model does not accept vision input via API.",
        "verified_at": "2026-12-21",
    },
    {
        "model": "gemma4:12b",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "Keduanya gagal JSON valid (done_reason=length, budget 4096 habis).",
        "note_en": "Both failed to return valid JSON (done_reason=length, 4096 budget exhausted).",
        "verified_at": "2026-12-21",
    },
    {
        "model": "minicpm-v:8b",
        "status": "tidak_lolos",
        "tested_files": ["example/KTP.jpg", "example/KK_new.jpg"],
        "note": "KTP 14/14 terisi dalam 6 detik tapi halusinasi (NIK 13 digit, nama/tanggal tidak valid). KK terpotong di 16384 token, berulang-ulang.",
        "note_en": "KTP filled 14/14 in 6 seconds but hallucinated (13-digit NIK, invalid names/dates). KK truncated at 16384 tokens, repetitive.",
        "verified_at": "2026-12-21",
    }
]
