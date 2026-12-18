import base64
import csv
import datetime as dt
import io
import os
import shutil
import subprocess
import tempfile
import zipfile
from dataclasses import dataclass, field
from typing import List, Optional

import fitz
import xlrd
from docx import Document
from openpyxl import load_workbook

from app.core.config import settings
from app.services.image_guard import (
    ImageValidationError,
    validate_and_process_image,
)

ALLOWED_DOCUMENT_EXTENSIONS = (
    ".pdf",
    ".docx",
    ".doc",
    ".xlsx",
    ".xlsm",
    ".xls",
    ".csv",
)
_IMAGE_MAGIC = (
    b"\xff\xd8\xff",
    b"\x89PNG\r\n\x1a\n",
)
_PDF_HEADER = b"%PDF-"
_ZIP_MAGIC = b"PK\x03\x04"
_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


class DocumentValidationError(Exception):
    pass


@dataclass
class ProcessedDocument:
    kind: str
    images_base64: List[str] = field(default_factory=list)
    text: Optional[str] = None


def _cell_to_text(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    return str(value)


def _truncate_text(text: str) -> str:
    limit = settings.MAX_EXTRACTED_TEXT_CHARS
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...[content truncated]"


def _looks_like_image(content: bytes) -> bool:
    if content.startswith(_IMAGE_MAGIC):
        return True
    return content.startswith(b"RIFF") and content[8:12] == b"WEBP"


def _looks_like_pdf(content: bytes) -> bool:
    return _PDF_HEADER in content[:1024]


def _looks_like_csv(filename: str, content_type: str) -> bool:
    lowered = filename.lower()
    mime = content_type.split(";")[0].strip().lower()
    return lowered.endswith(".csv") or mime in ("text/csv", "application/csv")


def _looks_like_zip_word(content: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            return "word/document.xml" in archive.namelist()
    except (zipfile.BadZipFile, OSError):
        return False


def _load_docx(content: bytes) -> ProcessedDocument:
    if len(content) > settings.max_document_bytes:
        raise DocumentValidationError(
            f"File size exceeds {settings.MAX_DOCUMENT_MB:g}MB limit."
        )

    try:
        document = Document(io.BytesIO(content))
    except Exception as exc:
        raise DocumentValidationError(
            "Unsupported or corrupt Word document."
        ) from exc

    parts: List[str] = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    for table in document.tables:
        for row in table.rows:
            values = [cell.text.strip() for cell in row.cells]
            if any(values):
                parts.append("\t".join(values))

    text = _truncate_text("\n".join(parts).strip())
    if not text:
        raise DocumentValidationError("Word document contains no text.")
    return ProcessedDocument(kind="document", text=text)


def _load_doc(content: bytes) -> ProcessedDocument:
    if len(content) > settings.max_document_bytes:
        raise DocumentValidationError(
            f"File size exceeds {settings.MAX_DOCUMENT_MB:g}MB limit."
        )

    if not shutil.which("antiword"):
        raise DocumentValidationError(
            "Legacy .doc support requires antiword (installed in Docker). "
            "Please save the file as .docx or PDF."
        )

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=".doc", delete=False) as temp:
            temp.write(content)
            temp_path = temp.name
        result = subprocess.run(
            ["antiword", temp_path],
            capture_output=True,
            timeout=30,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise DocumentValidationError(
            "Unsupported or corrupt legacy Word document."
        ) from exc
    finally:
        if temp_path:
            try:
                os.unlink(temp_path)
            except OSError:
                pass

    if result.returncode != 0:
        raise DocumentValidationError(
            "Unsupported or corrupt legacy Word document."
        )

    try:
        text = result.stdout.decode("utf-8")
    except UnicodeDecodeError:
        text = result.stdout.decode("latin-1", errors="replace")
    text = _truncate_text(text.strip())
    if not text:
        raise DocumentValidationError("Word document contains no text.")
    return ProcessedDocument(kind="document", text=text)


def _load_pdf(content: bytes) -> ProcessedDocument:
    if len(content) > settings.max_document_bytes:
        raise DocumentValidationError(
            f"File size exceeds {settings.MAX_DOCUMENT_MB:g}MB limit."
        )

    try:
        document = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise DocumentValidationError("Unsupported or corrupt PDF file.") from exc

    try:
        if document.needs_pass:
            raise DocumentValidationError(
                "Password-protected PDFs are not supported."
            )
        if document.page_count == 0:
            raise DocumentValidationError("PDF has no pages.")
        if document.page_count > settings.MAX_PDF_PAGES:
            raise DocumentValidationError(
                f"PDF has too many pages ({document.page_count}). "
                f"Maximum is {settings.MAX_PDF_PAGES}."
            )

        text_parts: List[str] = []
        images: List[str] = []
        for index, page in enumerate(document, start=1):
            page_text = page.get_text("text").strip()
            if len(page_text) >= 40:
                if document.page_count > 1:
                    text_parts.append(f"--- Page {index} ---\n{page_text}")
                else:
                    text_parts.append(page_text)
                continue

            pixmap = page.get_pixmap(
                dpi=settings.PDF_RENDER_DPI,
                alpha=False,
            )
            image_bytes = pixmap.tobytes("jpeg", jpg_quality=85)
            images.append(base64.b64encode(image_bytes).decode("ascii"))

        if not text_parts and not images:
            raise DocumentValidationError("PDF contains no extractable content.")

        text = _truncate_text("\n\n".join(text_parts)) if text_parts else None
        return ProcessedDocument(kind="pdf", images_base64=images, text=text)
    finally:
        document.close()


def _load_xlsx(content: bytes) -> ProcessedDocument:
    if len(content) > settings.max_document_bytes:
        raise DocumentValidationError(
            f"File size exceeds {settings.MAX_DOCUMENT_MB:g}MB limit."
        )

    try:
        workbook = load_workbook(
            io.BytesIO(content),
            read_only=True,
            data_only=True,
        )
    except Exception as exc:
        raise DocumentValidationError(
            "Unsupported or corrupt Excel file."
        ) from exc

    lines: List[str] = []
    try:
        for sheet in workbook.worksheets:
            lines.append(f"Sheet: {sheet.title}")
            row_count = 0
            for row in sheet.iter_rows(values_only=True):
                if row_count >= settings.MAX_SPREADSHEET_ROWS:
                    lines.append("[sheet truncated]")
                    break
                row_count += 1
                if not any(
                    value is not None and str(value).strip() for value in row
                ):
                    continue
                lines.append("\t".join(_cell_to_text(value) for value in row))
    finally:
        workbook.close()

    text = _truncate_text("\n".join(lines).strip())
    if not text:
        raise DocumentValidationError("Excel file contains no data.")
    return ProcessedDocument(kind="spreadsheet", text=text)


def _load_xls(content: bytes) -> ProcessedDocument:
    if len(content) > settings.max_document_bytes:
        raise DocumentValidationError(
            f"File size exceeds {settings.MAX_DOCUMENT_MB:g}MB limit."
        )

    try:
        book = xlrd.open_workbook(file_contents=content)
    except Exception as exc:
        raise DocumentValidationError("Unsupported or corrupt Excel file.") from exc

    lines: List[str] = []
    for sheet in book.sheets():
        lines.append(f"Sheet: {sheet.name}")
        row_limit = min(sheet.nrows, settings.MAX_SPREADSHEET_ROWS)
        for row_index in range(row_limit):
            values: List[str] = []
            for col_index in range(sheet.ncols):
                cell = sheet.cell(row_index, col_index)
                if cell.ctype == xlrd.XL_CELL_DATE:
                    try:
                        value = xlrd.xldate_as_datetime(
                            cell.value, book.datemode
                        )
                        values.append(value.isoformat())
                    except (ValueError, TypeError):
                        values.append(str(cell.value))
                else:
                    values.append(_cell_to_text(cell.value))
            if any(value.strip() for value in values):
                lines.append("\t".join(values))
        if sheet.nrows > settings.MAX_SPREADSHEET_ROWS:
            lines.append("[sheet truncated]")

    text = _truncate_text("\n".join(lines).strip())
    if not text:
        raise DocumentValidationError("Excel file contains no data.")
    return ProcessedDocument(kind="spreadsheet", text=text)


def _load_csv(content: bytes) -> ProcessedDocument:
    if len(content) > settings.max_document_bytes:
        raise DocumentValidationError(
            f"File size exceeds {settings.MAX_DOCUMENT_MB:g}MB limit."
        )

    try:
        decoded = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        decoded = content.decode("latin-1", errors="replace")

    lines: List[str] = []
    reader = csv.reader(io.StringIO(decoded))
    for index, row in enumerate(reader):
        if index >= settings.MAX_SPREADSHEET_ROWS:
            lines.append("[file truncated]")
            break
        if any(cell.strip() for cell in row):
            lines.append("\t".join(row))

    text = _truncate_text("\n".join(lines).strip())
    if not text:
        raise DocumentValidationError("CSV file contains no data.")
    return ProcessedDocument(kind="spreadsheet", text=text)


def load_document(
    file_content: bytes,
    filename: Optional[str] = None,
    content_type: Optional[str] = None,
) -> ProcessedDocument:
    if not file_content:
        raise DocumentValidationError("Empty file.")

    safe_filename = filename or "file"
    mime = content_type or ""

    if _looks_like_image(file_content):
        try:
            image_base64 = validate_and_process_image(file_content)
        except ImageValidationError as exc:
            raise DocumentValidationError(str(exc)) from exc
        return ProcessedDocument(kind="image", images_base64=[image_base64])

    if _looks_like_pdf(file_content):
        return _load_pdf(file_content)

    lowered = safe_filename.lower()
    if lowered.endswith(".doc"):
        return _load_doc(file_content)
    if lowered.endswith(".docx") or (
        file_content.startswith(_ZIP_MAGIC)
        and _looks_like_zip_word(file_content)
    ):
        return _load_docx(file_content)

    if file_content.startswith(_ZIP_MAGIC) or lowered.endswith((".xlsx", ".xlsm")):
        return _load_xlsx(file_content)

    if file_content.startswith(_OLE_MAGIC) or lowered.endswith(".xls"):
        return _load_xls(file_content)

    if _looks_like_csv(safe_filename, mime):
        return _load_csv(file_content)

    raise DocumentValidationError(
        "Unsupported file format. Allowed: JPEG, PNG, WEBP, PDF, DOC, DOCX, "
        "XLSX, XLS, CSV."
    )
