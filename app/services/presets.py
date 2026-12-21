from dataclasses import asdict, dataclass
from typing import Dict, List, Optional

KEUANGAN = "Keuangan & Multifinance"
LOGISTIK = "Operasional & Logistik"
HUKUM_HR = "Hukum, HR & Arsip"
AKSESIBILITAS = "Aksesibilitas & Media"
LAINNYA = "Lainnya / Other"
DOKUMEN_FILE = "Dokumen & File"


@dataclass(frozen=True)
class OcrPreset:
    id: str
    label: str
    category: str
    description: str
    target_fields: List[str]
    instructions: str

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


PRESETS: Dict[str, OcrPreset] = {
    "ktp": OcrPreset(
        id="ktp",
        label="KTP (e-KYC)",
        category=KEUANGAN,
        description="Kartu Tanda Penduduk Indonesia untuk onboarding / e-KYC.",
        target_fields=[
            "nik",
            "nama",
            "tempat_lahir",
            "tanggal_lahir",
            "jenis_kelamin",
            "alamat",
            "rt_rw",
            "kelurahan",
            "kecamatan",
            "agama",
            "status_perkawinan",
            "pekerjaan",
            "kewarganegaraan",
            "berlaku_hingga",
        ],
        instructions=(
            "The document is an Indonesian ID card (KTP). Copy the 16-digit NIK "
            "exactly. Use YYYY-MM-DD for dates. Preserve names and addresses as "
            "printed."
        ),
    ),
    "kk": OcrPreset(
        id="kk",
        label="KK (Kartu Keluarga)",
        category=KEUANGAN,
        description="Kartu Keluarga Indonesia untuk verifikasi data kependudukan dan anggota keluarga.",
        target_fields=[
            "nomor_kk",
            "nama_kepala_keluarga",
            "alamat",
            "rt_rw",
            "kelurahan",
            "kecamatan",
            "kabupaten_kota",
            "provinsi",
            "kode_pos",
            "tanggal_terbit",
            "anggota_keluarga",
        ],
        instructions=(
            "The document is an Indonesian Kartu Keluarga (KK). Copy the 16-digit "
            "nomor_kk exactly. Return anggota_keluarga as an array of objects with "
            "keys nik, nama, jenis_kelamin, tanggal_lahir, agama, pendidikan, "
            "pekerjaan, status_perkawinan, and status_hubungan_keluarga. Copy each "
            "16-digit NIK exactly and use YYYY-MM-DD for dates."
        ),
    ),
    "npwp": OcrPreset(
        id="npwp",
        label="NPWP",
        category=KEUANGAN,
        description="Nomor Pokok Wajib Pajak untuk verifikasi identitas pajak.",
        target_fields=["npwp", "nama", "alamat", "tanggal_daftar"],
        instructions=(
            "The document is an Indonesian NPWP card. Copy the 15-digit NPWP "
            "number exactly and preserve the registered name and address."
        ),
    ),
    "paspor": OcrPreset(
        id="paspor",
        label="Paspor",
        category=KEUANGAN,
        description="Halaman biodata paspor untuk verifikasi identitas.",
        target_fields=[
            "passport_number",
            "full_name",
            "nationality",
            "birth_place",
            "birth_date",
            "gender",
            "issue_date",
            "expiry_date",
        ],
        instructions=(
            "The document is a passport biodata page. Read the machine-readable "
            "zone if present to cross-check the passport number and dates. Use "
            "YYYY-MM-DD for dates."
        ),
    ),
    "bpkb_stnk": OcrPreset(
        id="bpkb_stnk",
        label="BPKB / STNK",
        category=KEUANGAN,
        description="Dokumen kendaraan BPKB atau STNK untuk verifikasi aset.",
        target_fields=[
            "plate_number",
            "chassis_number",
            "engine_number",
            "brand",
            "model",
            "manufacture_year",
            "color",
            "owner_name",
            "owner_address",
            "bpkb_number",
            "stnk_expiry_date",
        ],
        instructions=(
            "The document is an Indonesian vehicle document (BPKB or STNK). "
            "Copy chassis and engine numbers exactly and preserve the owner name. "
            "Use YYYY-MM-DD for dates."
        ),
    ),
    "invoice": OcrPreset(
        id="invoice",
        label="Invoice / Faktur",
        category=KEUANGAN,
        description="Ekstraksi invoice untuk AP/AR dan otomasi pembukuan.",
        target_fields=[
            "invoice_number",
            "invoice_date",
            "due_date",
            "seller_name",
            "buyer_name",
            "currency",
            "subtotal",
            "tax_amount",
            "total_amount",
        ],
        instructions=(
            "Extract invoice header data. Return monetary amounts as numbers "
            "without thousands separators, keeping the decimal separator. Use "
            "YYYY-MM-DD for dates."
        ),
    ),
    "kuitansi": OcrPreset(
        id="kuitansi",
        label="Kuitansi / Receipt",
        category=KEUANGAN,
        description="Kuitansi atau struk pembayaran untuk rekonsiliasi.",
        target_fields=[
            "receipt_number",
            "date",
            "payer",
            "payee",
            "amount",
            "payment_method",
            "description",
        ],
        instructions=(
            "Extract payment receipt data. Return the total amount as a number "
            "without currency symbols or thousands separators. Use YYYY-MM-DD "
            "for dates."
        ),
    ),
    "reimbursement": OcrPreset(
        id="reimbursement",
        label="Form Reimbursement",
        category=KEUANGAN,
        description="Form klaim penggantian biaya karyawan untuk "
        "rekonsiliasi dan persetujuan finance.",
        target_fields=[
            "form_number",
            "employee_name",
            "employee_id",
            "department",
            "position",
            "submission_date",
            "purpose",
            "expenses",
            "total_amount",
            "payment_method",
            "approved_by",
        ],
        instructions=(
            "The document is an employee expense reimbursement form. Return "
            "expenses as an array of objects with keys date, description and "
            "amount. total_amount is the claimed total. Return monetary "
            "amounts as numbers without thousands separators, keeping the "
            "decimal separator. Use YYYY-MM-DD for dates."
        ),
    ),
    "mutasi_rekening": OcrPreset(
        id="mutasi_rekening",
        label="Mutasi Rekening",
        category=KEUANGAN,
        description="Mutasi rekening untuk rekonsiliasi transaksi.",
        target_fields=[
            "bank_name",
            "account_holder",
            "account_number",
            "statement_period",
            "opening_balance",
            "closing_balance",
            "transactions",
        ],
        instructions=(
            "Extract the bank account mutation statement. Return transactions as "
            "an array of objects with keys date, description, debit, credit, "
            "balance. Use YYYY-MM-DD for dates and plain numbers for amounts."
        ),
    ),
    "buku_tabungan": OcrPreset(
        id="buku_tabungan",
        label="Buku Tabungan Bank",
        category=KEUANGAN,
        description="Halaman buku tabungan bank untuk mencatat saldo dan riwayat transaksi.",
        target_fields=[
            "bank_name",
            "branch",
            "account_holder",
            "account_number",
            "account_type",
            "currency",
            "page_number",
            "period",
            "opening_balance",
            "closing_balance",
            "transactions",
        ],
        instructions=(
            "The document is an Indonesian bank passbook (buku tabungan). Extract "
            "the account header and all printed transaction rows. Return "
            "transactions as an array of objects with keys date, description, "
            "debit, credit, balance, and teller_or_channel. Use YYYY-MM-DD for "
            "dates and plain numbers for amounts. Preserve account numbers and "
            "ignore handwritten notes that are not part of the printed entries."
        ),
    ),
    "rekening_koran": OcrPreset(
        id="rekening_koran",
        label="Rekening Koran Bank",
        category=KEUANGAN,
        description="Rekening koran (bank statement) untuk audit dan rekonsiliasi keuangan.",
        target_fields=[
            "bank_name",
            "branch",
            "account_holder",
            "account_number",
            "statement_period",
            "currency",
            "opening_balance",
            "total_debit",
            "total_credit",
            "closing_balance",
            "transactions",
        ],
        instructions=(
            "The document is an Indonesian bank statement (rekening koran). "
            "Extract the account header, summary totals, and all transaction rows. "
            "Return transactions as an array of objects with keys date, "
            "description, reference_number, debit, credit, balance. Use YYYY-MM-DD "
            "for dates and plain numbers for amounts without currency symbols or "
            "thousands separators."
        ),
    ),
    "surat_jalan": OcrPreset(
        id="surat_jalan",
        label="Surat Jalan / Delivery Order",
        category=LOGISTIK,
        description="Surat jalan atau delivery order untuk operasional logistik.",
        target_fields=[
            "document_number",
            "date",
            "sender",
            "recipient",
            "destination_address",
            "items",
            "total_quantity",
            "driver_name",
            "vehicle_number",
            "notes",
        ],
        instructions=(
            "Extract the delivery order or surat jalan. Return items as an array "
            "of objects with keys name, quantity, unit. Use YYYY-MM-DD for dates."
        ),
    ),
    "label_pengiriman": OcrPreset(
        id="label_pengiriman",
        label="Label Pengiriman",
        category=LOGISTIK,
        description="Label pengiriman paket / resi kurir.",
        target_fields=[
            "tracking_number",
            "courier",
            "sender",
            "recipient",
            "destination_address",
            "destination_city",
            "postal_code",
            "weight",
            "service_type",
        ],
        instructions=(
            "Extract shipping label data. Copy the tracking number exactly. "
            "Return recipient details separately from sender details."
        ),
    ),
    "plat_nomor": OcrPreset(
        id="plat_nomor",
        label="Plat Nomor Kendaraan",
        category=LOGISTIK,
        description="Pembacaan plat nomor untuk akses parkir / gerbang logistik.",
        target_fields=[
            "plate_number",
            "vehicle_type",
            "vehicle_color",
            "brand",
            "notes",
        ],
        instructions=(
            "Read the vehicle license plate. Return the plate number in uppercase "
            "with spaces preserved as printed."
        ),
    ),
    "kontrak": OcrPreset(
        id="kontrak",
        label="Kontrak / Perjanjian",
        category=HUKUM_HR,
        description="Digitalisasi kontrak dan ekstraksi klausul utama.",
        target_fields=[
            "contract_number",
            "title",
            "party_first",
            "party_second",
            "effective_date",
            "expiry_date",
            "contract_value",
            "governing_law",
            "key_obligations",
        ],
        instructions=(
            "Extract key contract metadata. Return key_obligations as a short "
            "array of strings. Use YYYY-MM-DD for dates."
        ),
    ),
    "cv": OcrPreset(
        id="cv",
        label="CV / Resume",
        category=HUKUM_HR,
        description="Ekstraksi data kandidat dari CV untuk rekrutmen.",
        target_fields=[
            "full_name",
            "email",
            "phone",
            "address",
            "linkedin",
            "summary",
            "skills",
            "work_experience",
            "education",
            "certifications",
        ],
        instructions=(
            "Extract candidate details from the CV. Return skills, "
            "work_experience, education and certifications as arrays. Keep "
            "contact details exactly as written."
        ),
    ),
    "slip_gaji": OcrPreset(
        id="slip_gaji",
        label="Slip Gaji / Payslip",
        category=HUKUM_HR,
        description="Slip gaji karyawan untuk verifikasi penghasilan dan payroll.",
        target_fields=[
            "company_name",
            "employee_name",
            "employee_id",
            "position",
            "department",
            "period",
            "pay_date",
            "basic_salary",
            "allowances",
            "overtime_pay",
            "bonus",
            "deductions",
            "gross_salary",
            "net_salary",
        ],
        instructions=(
            "The document is an Indonesian employee payslip (slip gaji). "
            "Return allowances as an array of objects with keys name and "
            "amount, and deductions as an array of objects with keys name "
            "and amount (e.g. PPh 21, BPJS Kesehatan, BPJS Ketenagakerjaan). "
            "net_salary is the take-home pay. Return monetary amounts as "
            "numbers without thousands separators, keeping the decimal "
            "separator. Use YYYY-MM-DD for dates."
        ),
    ),
    "sertifikat": OcrPreset(
        id="sertifikat",
        label="Sertifikat",
        category=HUKUM_HR,
        description="Sertifikat pelatihan, kompetensi, atau penghargaan.",
        target_fields=[
            "certificate_number",
            "holder_name",
            "title",
            "issuer",
            "issue_date",
            "expiry_date",
            "score",
        ],
        instructions=(
            "Extract certificate details. Use YYYY-MM-DD for dates and return "
            "null for fields that are not printed."
        ),
    ),
    "formulir": OcrPreset(
        id="formulir",
        label="Formulir",
        category=HUKUM_HR,
        description="Formulir terisi untuk digitalisasi arsip HR atau administrasi.",
        target_fields=[
            "form_title",
            "form_number",
            "submitted_by",
            "submission_date",
            "fields",
        ],
        instructions=(
            "Extract the form header and all filled fields. Return fields as an "
            "object mapping each field label to its written value."
        ),
    ),
    "arsip_dokumen": OcrPreset(
        id="arsip_dokumen",
        label="Arsip Buku / Dokumen Lama",
        category=HUKUM_HR,
        description="Digitalisasi arsip buku atau dokumen lama.",
        target_fields=[
            "title",
            "author",
            "publisher",
            "publication_year",
            "language",
            "page_number",
            "content_text",
            "summary",
        ],
        instructions=(
            "Transcribe the archived page. Preserve paragraph breaks in "
            "content_text and provide a short summary of the page."
        ),
    ),
    "teks_cetak": OcrPreset(
        id="teks_cetak",
        label="Teks Cetak / Tangkapan Layar",
        category=AKSESIBILITAS,
        description=(
            "Transkripsi teks penuh untuk dibacakan (TTS) atau diterjemahkan."
        ),
        target_fields=["text", "language"],
        instructions=(
            "Transcribe all visible text in reading order. Preserve line breaks "
            "and paragraphs. Do not add commentary or markdown formatting. "
            "Set language to the detected language code."
        ),
    ),
    "pdf": OcrPreset(
        id="pdf",
        label="PDF / Document",
        category=DOKUMEN_FILE,
        description="Dokumen PDF umum untuk ekstraksi teks dan field.",
        target_fields=[
            "document_title",
            "document_number",
            "date",
            "content",
        ],
        instructions=(
            "The document is a PDF file. Extract the requested fields from its "
            "text or pages. Preserve document numbers exactly and use YYYY-MM-DD "
            "for dates."
        ),
    ),
    "doc": OcrPreset(
        id="doc",
        label="DOC / Word Document",
        category=DOKUMEN_FILE,
        description="Dokumen Word (DOC/DOCX) untuk ekstraksi teks dan field.",
        target_fields=[
            "document_title",
            "document_number",
            "date",
            "content",
        ],
        instructions=(
            "The document is a Word document (DOC/DOCX). Extract the requested "
            "fields from its paragraphs and tables. Preserve document numbers "
            "exactly and use YYYY-MM-DD for dates."
        ),
    ),
    "excel": OcrPreset(
        id="excel",
        label="Excel File",
        category=DOKUMEN_FILE,
        description="File Excel/CSV untuk ekstraksi sheet, kolom, dan baris data.",
        target_fields=[
            "sheet_names",
            "headers",
            "rows",
        ],
        instructions=(
            "The document content is extracted from an Excel or CSV file with "
            "sheet names and tab-separated rows. Return sheet_names as an array "
            "of strings, headers as an array of column names, and rows as an "
            "array of objects keyed by the header row. Preserve numbers and dates "
            "as printed."
        ),
    ),
    "other": OcrPreset(
        id="other",
        label="Lainnya / Other (Custom Fields)",
        category=LAINNYA,
        description=(
            "Dokumen lain yang tidak ada di preset; gunakan field kustom "
            "sesuai kebutuhan."
        ),
        target_fields=[],
        instructions=(
            "The document type is not covered by a preset. Extract only the "
            "custom fields requested by the user, using the exact field names as "
            "JSON keys. Use null for fields that are not present. Do not add "
            "extra keys or commentary."
        ),
    ),
}

PRESET_ORDER = [
    "ktp",
    "kk",
    "npwp",
    "paspor",
    "bpkb_stnk",
    "invoice",
    "kuitansi",
    "reimbursement",
    "mutasi_rekening",
    "buku_tabungan",
    "rekening_koran",
    "surat_jalan",
    "label_pengiriman",
    "plat_nomor",
    "kontrak",
    "cv",
    "slip_gaji",
    "sertifikat",
    "formulir",
    "arsip_dokumen",
    "teks_cetak",
    "pdf",
    "doc",
    "excel",
    "other",
]


def get_preset(preset_id: Optional[str]) -> Optional[OcrPreset]:
    if not preset_id:
        return None
    normalized = preset_id.strip().lower()
    aliases = {
        "other": "other",
        "others": "other",
        "lainnya": "other",
        "lain": "other",
        "custom": "other",
        "reimburse": "reimbursement",
        "expense_claim": "reimbursement",
        "slipgaji": "slip_gaji",
        "payslip": "slip_gaji",
        "salary_slip": "slip_gaji",
        "pdf_document": "pdf",
        "document": "pdf",
        "pdf_file": "pdf",
        "word": "doc",
        "docx": "doc",
        "word_document": "doc",
        "spreadsheet": "excel",
        "excel_file": "excel",
        "xlsx": "excel",
        "xls": "excel",
        "csv": "excel",
    }
    return PRESETS.get(aliases.get(normalized, normalized))


def list_presets() -> List[OcrPreset]:
    return [PRESETS[preset_id] for preset_id in PRESET_ORDER]
