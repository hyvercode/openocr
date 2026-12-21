(function () {
  "use strict";

  var ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
  var ALLOWED_EXTENSIONS = /\.(jpe?g|png|webp|pdf|docx?|xlsx|xlsm|xls|csv)$/i;
  var MAX_BYTES = 10 * 1024 * 1024;
  var MAX_FILES = 10;
  var STORAGE_KEY = "open_ocr_api_key";
  var LANG_KEY = "open_ocr_lang";
  var THEME_KEY = "open_ocr_theme";

  var I18N = {
    en: {
      docTitle: "Open OCR — Document Extraction",
      heroTitle: "Extract structured data from any document",
      heroSub: "Upload an image, choose the fields you need, and let the OCR model return clean JSON.",
      themeToLight: "Light mode",
      themeToDark: "Dark mode",
      secAuth: "1. Authenticate",
      authHint: "Bearer API key",
      apiKeyLabel: "API key",
      apiKeyPh: "Paste the key printed by create_tenant.py",
      rememberKey: "Remember key in this browser",
      secDocs: "2. Documents & fields",
      docsHint: "JPEG, PNG, WEBP, PDF, DOC/DOCX, XLSX, XLS, CSV · max 10 MB · up to 10 files",
      dropTitle: 'Drop images here or <span>browse</span>',
      dropSub: "Images, PDF, DOC/DOCX, and Excel/CSV files supported. Each file gets its own auto-detected document type and field checklist.",
      secOpts: "3. Extraction options",
      optsHint: "Optional fields",
      instrLabel: "Instructions",
      instrPh: "e.g. Amounts are in IDR. Use YYYY-MM-DD for dates.",
      reqIdLabel: "Request ID",
      reqIdNote: "Unique identifier echoed back in the response.",
      stepPrepare: "Preparing request",
      stepValidate: "Uploading, validating image & quota",
      stepOcr: "Running OCR model",
      stepParse: "Parsing result & saving usage",
      submit: "Extract fields",
      processing: "Processing…",
      reset: "Reset",
      verifiedTitle: "Verified models",
      verifiedHint: "Local OCR test results using files in the example/ folder",
      passBadge: "Passed",
      failBadge: "Failed",
      resultTitle: "Result",
      showJson: "Show JSON",
      hideJson: "Hide JSON",
      copyJson: "Copy JSON",
      copied: "Copied",
      copyFail: "Could not copy JSON to the clipboard.",
      readAloud: "Read aloud",
      readAloudBtn: "Read aloud",
      stopBtn: "Stop",
      translateTo: "Translate to",
      translateBtn: "Translate",
      translating: "Translating…",
      translateHead: "Translation",
      processingDoc: "Processing document",
      processingN: "Processing {n} documents",
      runningOcr: "Running OCR model",
      runningOcrN: "Running OCR model ({n} documents)",
      completed: "Completed",
      failed: "Failed",
      generalCustom: "General (custom fields)",
      noPreset: "No preset fields. Use Additional fields, or leave empty to extract all text.",
      manualHint: "Additional fields can be filled in manually below.",
      checklistHint: "Check or uncheck the fields to extract.",
      needKeyDetect: "Enter your API key to auto-detect the document type.",
      detecting: "Detecting document type…",
      detectNoType: "Detection returned no document type.",
      detected: "Detected: {label}{pct}",
      detectFail: "Auto-detect failed: {msg}",
      chooseManual: "choose the type manually.",
      remove: "Remove",
      docType: "Document type",
      targetFields: "Target fields",
      additional: "Additional fields",
      extraPh: "new_field_name",
      addField: "Add",
      editField: "Edit",
      saveField: "Save",
      removeField: "Remove field {name}",
      invalidField: "Field names may only contain letters, numbers, and underscores (max 40 characters).",
      duplicateField: "That field is already in the list.",
      emptyField: "Type a field name first.",
      unsupported: "Unsupported file type. Please choose JPEG, PNG, WEBP, PDF, DOC, DOCX, XLSX, XLS or CSV.",
      tooBig: "File is larger than 10 MB. Please choose a smaller file.",
      maxFiles: "Maximum 10 files per batch.",
      docFallback: "Document",
      resultFallback: "Result",
      requestPrefix: "Request ",
      invalidValue: "Invalid value",
      err400: "Invalid image or request.",
      err401: "Invalid or missing API key.",
      err402: "Insufficient credits.",
      err422: "Validation failed. Check the field names and request ID.",
      err429: "Rate limit exceeded. Please wait a moment.",
      err502: "OCR provider is unavailable or returned an invalid response.",
      reqFail: "Request failed.",
      fieldCol: "Field",
      valueCol: "Value",
      noFields: "No fields returned.",
      chipDocs: "Documents",
      chipType: "Type",
      chipModel: "Model",
      chipTokens: "Tokens",
      chipTime: "Time",
      needKey: "Please enter your API key.",
      needFile: "Please choose at least one document image first.",
      unexpected: "Unexpected error. Please try again.",
      needKeyTranslate: "Please enter your API key to translate.",
      noTextTranslate: "There is no OCR text to translate.",
      transFail: "Translation failed. Please try again.",
      ttsNo: "Text-to-speech is not supported in this browser."
    },
    id: {
      docTitle: "Open OCR — Ekstraksi Dokumen",
      heroTitle: "Ekstrak data terstruktur dari dokumen apa pun",
      heroSub: "Unggah gambar, pilih field yang dibutuhkan, dan biarkan model OCR mengembalikan JSON bersih.",
      themeToLight: "Mode terang",
      themeToDark: "Mode gelap",
      secAuth: "1. Autentikasi",
      authHint: "API key Bearer",
      apiKeyLabel: "Kunci API",
      apiKeyPh: "Tempel kunci dari create_tenant.py",
      rememberKey: "Ingat kunci di browser ini",
      secDocs: "2. Dokumen & field",
      docsHint: "JPEG, PNG, WEBP, PDF, DOC/DOCX, XLSX, XLS, CSV · maks 10 MB · hingga 10 file",
      dropTitle: 'Tarik gambar ke sini atau <span>telusuri</span>',
      dropSub: "File gambar, PDF, DOC/DOCX, dan Excel/CSV didukung. Tiap file dapat tipe dokumen dan daftar field otomatis.",
      secOpts: "3. Opsi ekstraksi",
      optsHint: "Field opsional",
      instrLabel: "Instruksi",
      instrPh: "mis. Nominal dalam IDR. Format tanggal YYYY-MM-DD.",
      reqIdLabel: "ID Request",
      reqIdNote: "Pengenal unik yang dikembalikan dalam respons.",
      stepPrepare: "Menyiapkan permintaan",
      stepValidate: "Mengunggah, memvalidasi gambar & kuota",
      stepOcr: "Menjalankan model OCR",
      stepParse: "Memparsing hasil & menyimpan pemakaian",
      submit: "Ekstrak field",
      processing: "Memproses…",
      reset: "Atur ulang",
      verifiedTitle: "Model terverifikasi",
      verifiedHint: "Hasil uji OCR lokal memakai file di folder example/",
      passBadge: "Lolos uji",
      failBadge: "Tidak lolos",
      resultTitle: "Hasil",
      showJson: "Tampilkan JSON",
      hideJson: "Sembunyikan JSON",
      copyJson: "Salin JSON",
      copied: "Tersalin",
      copyFail: "JSON gagal disalin ke clipboard.",
      readAloud: "Bacakan",
      readAloudBtn: "Bacakan",
      stopBtn: "Berhenti",
      translateTo: "Terjemahkan ke",
      translateBtn: "Terjemahkan",
      translating: "Menerjemahkan…",
      translateHead: "Terjemahan",
      processingDoc: "Memproses dokumen",
      processingN: "Memproses {n} dokumen",
      runningOcr: "Menjalankan model OCR",
      runningOcrN: "Menjalankan model OCR ({n} dokumen)",
      completed: "Selesai",
      failed: "Gagal",
      generalCustom: "Umum (field kustom)",
      noPreset: "Tidak ada field preset. Gunakan field tambahan, atau kosongkan untuk mengekstrak semua teks.",
      manualHint: "Field tambahan bisa diisi manual di bawah.",
      checklistHint: "Centang atau uncheck field yang ingin diekstrak.",
      needKeyDetect: "Masukkan API key untuk auto-detect tipe dokumen.",
      detecting: "Mendeteksi tipe dokumen…",
      detectNoType: "Deteksi tidak mengembalikan tipe dokumen.",
      detected: "Terdeteksi: {label}{pct}",
      detectFail: "Auto-detect gagal: {msg}",
      chooseManual: "pilih tipe manual.",
      remove: "Hapus",
      docType: "Tipe dokumen",
      targetFields: "Field target",
      additional: "Field tambahan",
      extraPh: "nama_field_baru",
      addField: "Tambah",
      editField: "Ubah",
      saveField: "Simpan",
      removeField: "Hapus field {name}",
      invalidField: "Nama field hanya boleh huruf, angka, dan garis bawah (maks 40 karakter).",
      duplicateField: "Field itu sudah ada di daftar.",
      emptyField: "Ketik nama field dulu.",
      unsupported: "Tipe file tidak didukung. Pilih JPEG, PNG, WEBP, PDF, DOC, DOCX, XLSX, XLS atau CSV.",
      tooBig: "File lebih besar dari 10 MB. Pilih file yang lebih kecil.",
      maxFiles: "Maksimal 10 file per batch.",
      docFallback: "Dokumen",
      resultFallback: "Hasil",
      requestPrefix: "Permintaan ",
      invalidValue: "Nilai tidak valid",
      err400: "Gambar atau permintaan tidak valid.",
      err401: "API key tidak valid atau hilang.",
      err402: "Kredit tidak cukup.",
      err422: "Validasi gagal. Periksa nama field dan ID request.",
      err429: "Batas laju terlampaui. Tunggu sebentar.",
      err502: "Penyedia OCR tidak tersedia atau mengembalikan respons tidak valid.",
      reqFail: "Permintaan gagal.",
      fieldCol: "Field",
      valueCol: "Nilai",
      noFields: "Tidak ada field yang dikembalikan.",
      chipDocs: "Dokumen",
      chipType: "Tipe",
      chipModel: "Model",
      chipTokens: "Token",
      chipTime: "Waktu",
      needKey: "Masukkan API key Anda.",
      needFile: "Pilih minimal satu gambar dokumen dulu.",
      unexpected: "Kesalahan tak terduga. Coba lagi.",
      needKeyTranslate: "Masukkan API key untuk menerjemahkan.",
      noTextTranslate: "Tidak ada teks OCR untuk diterjemahkan.",
      transFail: "Terjemahan gagal. Coba lagi.",
      ttsNo: "Text-to-speech tidak didukung browser ini."
    }
  };

  var currentLang = "id";
  try {
    var savedLang = localStorage.getItem(LANG_KEY);
    if (savedLang === "en" || savedLang === "id") currentLang = savedLang;
  } catch (err) {
    // localStorage may be unavailable in private mode; ignore.
  }

  function t(key, vars) {
    var str = (I18N[currentLang] && I18N[currentLang][key]) || I18N.en[key] || key;
    if (vars) {
      Object.keys(vars).forEach(function (name) {
        str = str.split("{" + name + "}").join(String(vars[name]));
      });
    }
    return str;
  }

  function currentTheme() {
    return document.documentElement.getAttribute("data-theme") || "dark";
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    try {
      localStorage.setItem(THEME_KEY, theme);
    } catch (err) {
      // ignore
    }
    var themeBtn = document.getElementById("theme-btn");
    if (themeBtn) {
      var label = theme === "dark" ? t("themeToLight") : t("themeToDark");
      themeBtn.setAttribute("aria-label", label);
      themeBtn.setAttribute("title", label);
      var sun = document.getElementById("theme-icon-sun");
      var moon = document.getElementById("theme-icon-moon");
      if (sun) sun.classList.toggle("hidden", theme !== "dark");
      if (moon) moon.classList.toggle("hidden", theme !== "light");
    }
  }

  var form = document.getElementById("ocr-form");
  var apiKeyInput = document.getElementById("api-key");
  var rememberKey = document.getElementById("remember-key");
  var dropZone = document.getElementById("drop-zone");
  var fileInput = document.getElementById("file-input");
  var fileList = document.getElementById("file-list");
  var instructionsInput = document.getElementById("instructions");
  var requestIdInput = document.getElementById("request-id");
  var errorBox = document.getElementById("error-box");
  var submitBtn = document.getElementById("submit-btn");
  var submitLabel = document.getElementById("submit-label");
  var spinner = document.getElementById("spinner");
  var resetBtn = document.getElementById("reset-btn");
  var resultCard = document.getElementById("result-card");
  var resultsSummary = document.getElementById("results-summary");
  var resultsContainer = document.getElementById("results-container");
  var rawJson = document.getElementById("raw-json");
  var toggleRawBtn = document.getElementById("toggle-raw");
  var copyJsonBtn = document.getElementById("copy-json");
  var progressPanel = document.getElementById("progress-panel");
  var progressSpinner = document.getElementById("progress-spinner");
  var progressStatus = document.getElementById("progress-status");
  var progressElapsed = document.getElementById("progress-elapsed");
  var progressFill = document.getElementById("progress-fill");
  var stepItems = Array.prototype.slice.call(
    document.querySelectorAll(".steps li[data-step]")
  );
  var voiceLangSelect = document.getElementById("voice-lang");
  var speakBtn = document.getElementById("speak-btn");
  var stopSpeakBtn = document.getElementById("stop-speak-btn");
  var translateLangSelect = document.getElementById("translate-lang");
  var translateBtn = document.getElementById("translate-btn");
  var translatePanel = document.getElementById("translate-panel");
  var translateOutput = document.getElementById("translate-output");
  var translateLangLabel = document.getElementById("translate-lang-label");
  var translateMeta = document.getElementById("translate-meta");

  var selectedFiles = [];
  var nextFileId = 1;
  var lastResults = [];
  var lastPayload = null;
  var stepState = {};
  var progressTimer = null;
  var phaseTimers = [];
  var progressStart = 0;
  var lastElapsed = "";
  var presetList = [];
  var presetsById = {};
  var translatedText = "";
  var speechSupported = !!(
    window.speechSynthesis && window.SpeechSynthesisUtterance
  );

  function generateRequestId() {
    return (
      "req_" +
      Date.now().toString(36) +
      "_" +
      Math.random().toString(36).slice(2, 8)
    );
  }

  function formatBytes(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(2) + " MB";
  }

  function formatElapsed(ms) {
    return (ms / 1000).toFixed(1) + "s";
  }

  function setStepState(name, state) {
    stepState[name] = state;
    stepItems.forEach(function (item) {
      if (item.getAttribute("data-step") === name) {
        item.classList.remove("active", "done", "error");
        if (state) item.classList.add(state);
      }
    });
  }

  function updateElapsed() {
    progressElapsed.textContent = formatElapsed(Date.now() - progressStart);
  }

  function clearProgressTimers() {
    if (progressTimer) {
      clearInterval(progressTimer);
      progressTimer = null;
    }
    phaseTimers.forEach(function (timer) {
      clearTimeout(timer);
    });
    phaseTimers = [];
  }

  var progressFileCount = 1;

  function startProgress(fileCount) {
    progressFileCount = fileCount;
    clearProgressTimers();
    progressStart = Date.now();
    lastElapsed = "";
    stepState = {};
    stepItems.forEach(function (item) {
      item.classList.remove("active", "done", "error");
    });
    progressElapsed.textContent = "0.0s";
    progressFill.style.width = "8%";
    progressSpinner.classList.remove("hidden");
    progressStatus.textContent =
      fileCount > 1
        ? t("processingN", { n: fileCount })
        : t("processingDoc");
    progressPanel.classList.remove("hidden");

    setStepState("prepare", "done");
    setStepState("validate", "active");
    progressTimer = window.setInterval(updateElapsed, 100);

    phaseTimers.push(
      window.setTimeout(function () {
        if (stepState.validate !== "active") return;
        setStepState("validate", "done");
        setStepState("ocr", "active");
        progressFill.style.width = "55%";
        progressStatus.textContent =
          fileCount > 1
            ? t("runningOcrN", { n: fileCount })
            : t("runningOcr");
      }, 450)
    );
    phaseTimers.push(
      window.setTimeout(function () {
        if (stepState.ocr !== "active") return;
        progressFill.style.width = "82%";
      }, 1600)
    );
    phaseTimers.push(
      window.setTimeout(function () {
        if (stepState.ocr !== "active") return;
        progressFill.style.width = "92%";
      }, 5000)
    );
  }

  function finishProgress(success) {
    clearProgressTimers();
    var elapsedMs = Date.now() - progressStart;
    lastElapsed = formatElapsed(elapsedMs);
    progressElapsed.textContent = lastElapsed;
    progressSpinner.classList.add("hidden");

    if (success) {
      ["prepare", "validate", "ocr", "parse"].forEach(function (name) {
        setStepState(name, "done");
      });
      progressFill.style.width = "100%";
      progressStatus.textContent = t("completed");
    } else {
      var activeStep = null;
      Object.keys(stepState).forEach(function (name) {
        if (stepState[name] === "active") activeStep = name;
      });
      if (activeStep) setStepState(activeStep, "error");
      progressStatus.textContent = t("failed");
    }
  }

  function hideProgress() {
    clearProgressTimers();
    progressPanel.classList.add("hidden");
    progressFill.style.width = "0";
    progressSpinner.classList.add("hidden");
    stepItems.forEach(function (item) {
      item.classList.remove("active", "done", "error");
    });
    stepState = {};
  }

  function loadPresets() {
    fetch("/v1/ocr/presets")
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (data) {
        if (!data || !Array.isArray(data.presets)) return;
        presetList = data.presets;
        presetList.forEach(function (preset) {
          presetsById[preset.id] = preset;
        });
        renderFileList();
      })
      .catch(function () {
        // Presets are optional; manual fields still work.
      });
  }

  var verifiedData = null;

  function renderVerifiedModels() {
    var card = document.getElementById("verified-models-card");
    var list = document.getElementById("verified-models");
    if (!card || !list) return;
    if (!verifiedData || !verifiedData.length) return;
    list.textContent = "";
    verifiedData.forEach(function (item) {
      var li = document.createElement("li");
      li.className = "verified-item " + (item.status === "lolos" ? "pass" : "fail");

      var badge = document.createElement("span");
      badge.className = "verified-badge";
      badge.textContent = item.status === "lolos" ? t("passBadge") : t("failBadge");

      var name = document.createElement("strong");
      name.textContent = item.model;

      var note = document.createElement("span");
      note.className = "verified-note";
      note.textContent =
        (currentLang === "en" && item.note_en ? item.note_en : item.note) || "";

      li.appendChild(badge);
      li.appendChild(name);
      li.appendChild(note);
      list.appendChild(li);
    });
    card.classList.remove("hidden");
  }

  function loadVerifiedModels() {
    fetch("/v1/ocr/models/verified")
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (data) {
        if (!data || !Array.isArray(data.models) || !data.models.length) return;
        verifiedData = data.models;
        renderVerifiedModels();
      })
      .catch(function () {
        // Verification list is informational; hide it when unavailable.
      });
  }

  function applyLang(lang) {
    currentLang = lang === "en" ? "en" : "id";
    try {
      localStorage.setItem(LANG_KEY, currentLang);
    } catch (err) {
      // ignore
    }
    document.documentElement.setAttribute("lang", currentLang);
    document.title = t("docTitle");
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-i18n]"),
      function (el) {
        el.textContent = t(el.getAttribute("data-i18n"));
      }
    );
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-i18n-ph]"),
      function (el) {
        el.setAttribute("placeholder", t(el.getAttribute("data-i18n-ph")));
      }
    );
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-i18n-html]"),
      function (el) {
        el.innerHTML = t(el.getAttribute("data-i18n-html"));
      }
    );
    var langId = document.getElementById("lang-id");
    var langEn = document.getElementById("lang-en");
    if (langId) langId.classList.toggle("active", currentLang === "id");
    if (langEn) langEn.classList.toggle("active", currentLang === "en");
    applyTheme(currentTheme());
    renderVerifiedModels();
    if (selectedFiles.length) renderFileList();
    selectedFiles.forEach(function (item) {
      updateDetectEl(item);
    });
    if (lastPayload && !resultCard.classList.contains("hidden")) {
      renderResults(lastPayload);
    }
    if (!progressPanel.classList.contains("hidden")) {
      refreshProgressStatus();
    }
    toggleRawBtn.textContent = rawJson.classList.contains("hidden") ? t("showJson") : t("hideJson");
    setLoading(submitBtn.disabled);
    speakBtn.title = t("ttsNo");
  }

  function refreshProgressStatus() {
    if (progressPanel.classList.contains("hidden")) return;
    if (stepState.ocr === "active") {
      progressStatus.textContent =
        progressFileCount > 1
          ? t("runningOcrN", { n: progressFileCount })
          : t("runningOcr");
      return;
    }
    progressStatus.textContent =
      progressFileCount > 1
        ? t("processingN", { n: progressFileCount })
        : t("processingDoc");
  }

  function populateSelect(select, value, fallbackLabel) {
    select.textContent = "";
    var general = document.createElement("option");
    general.value = "";
    general.textContent = t("generalCustom");
    select.appendChild(general);

    var groups = {};
    presetList.forEach(function (preset) {
      if (!groups[preset.category]) {
        var optgroup = document.createElement("optgroup");
        optgroup.label = preset.category;
        select.appendChild(optgroup);
        groups[preset.category] = optgroup;
      }
      var option = document.createElement("option");
      option.value = preset.id;
      option.textContent = preset.label;
      groups[preset.category].appendChild(option);
    });

    if (value) {
      var found = Array.prototype.some.call(select.options, function (option) {
        return option.value === value;
      });
      if (!found) {
        var fallbackOption = document.createElement("option");
        fallbackOption.value = value;
        fallbackOption.textContent = fallbackLabel || value;
        select.appendChild(fallbackOption);
      }
    }
    select.value = value || "";
  }

  function renderItemChecklist(item) {
    var container = item.checklistEl;
    if (!container) return;
    container.textContent = "";

    if (!item.checklistFields.length) {
      var empty = document.createElement("span");
      empty.className = "checklist-empty";
      empty.textContent =
        t("noPreset");
      container.appendChild(empty);
      if (item.checklistHintEl) {
        item.checklistHintEl.textContent =
          t("manualHint");
      }
      return;
    }

    item.checklistFields.forEach(function (field) {
      var label = document.createElement("label");
      label.className = "check-item";
      var input = document.createElement("input");
      input.type = "checkbox";
      input.value = field;
      input.checked = item.checkedFields[field] !== false;
      input.addEventListener("change", function () {
        item.checkedFields[field] = input.checked;
      });
      var span = document.createElement("span");
      span.textContent = field;
      label.appendChild(input);
      label.appendChild(span);
      container.appendChild(label);
    });
    if (item.checklistHintEl) {
      item.checklistHintEl.textContent =
        t("checklistHint");
    }
  }

  function applyItemPreset(item, presetId, fallbackPreset, resetChecks) {
    item.documentType = presetId || "";
    var preset = presetsById[presetId] || fallbackPreset || null;
    item.documentTypeLabel = preset ? preset.label : "";
    var fields =
      preset && Array.isArray(preset.target_fields)
        ? preset.target_fields.slice()
        : [];
    item.checklistFields = fields;
    if (resetChecks || !item.checkedFields) {
      item.checkedFields = {};
      fields.forEach(function (field) {
        item.checkedFields[field] = true;
      });
    } else {
      fields.forEach(function (field) {
        if (!(field in item.checkedFields)) {
          item.checkedFields[field] = true;
        }
      });
    }
    if (item.selectEl) {
      populateSelect(item.selectEl, item.documentType, item.documentTypeLabel);
    }
    renderItemChecklist(item);
  }

  function detectTextFor(item) {
    if (item.detectKey) {
      if (item.detectKey === "detectFail") {
        return t("detectFail", {
          msg: item.detectArgs.error || t("chooseManual")
        });
      }
      return t(item.detectKey, item.detectArgs);
    }
    return item.detectText || "";
  }

  function updateDetectEl(item) {
    if (!item.detectEl) return;
    var text = detectTextFor(item);
    item.detectEl.textContent = text;
    item.detectEl.classList.remove("hidden", "loading", "success", "error");
    if (!text) {
      item.detectEl.classList.add("hidden");
      return;
    }
    if (item.detectKind) item.detectEl.classList.add(item.detectKind);
  }

  function setItemDetect(item, text, kind, isKey, args) {
    if (isKey) {
      item.detectKey = text;
      item.detectArgs = args || {};
      item.detectText = "";
    } else {
      item.detectKey = "";
      item.detectArgs = {};
      item.detectText = text || "";
    }
    item.detectKind = kind || "";
    updateDetectEl(item);
  }

  function detectItem(item) {
    if (item.documentTypeManual) return;
    var apiKey = apiKeyInput.value.trim();
    if (!apiKey) {
      setItemDetect(item, "needKeyDetect", "", true);
      return;
    }

    var token = ++item.detectToken;
    setItemDetect(item, "detecting", "loading", true);

    var formData = new FormData();
    formData.append("file", item.file, item.file.name);

    fetch("/v1/ocr/detect", {
      method: "POST",
      headers: { Authorization: "Bearer " + apiKey },
      body: formData
    })
      .then(parseResponse)
      .then(function (payload) {
        if (token !== item.detectToken) return;
        if (item.documentTypeManual) return;
        if (!payload || !payload.document_type) {
          throw new Error(t("detectNoType"));
        }
        applyItemPreset(item, payload.document_type, payload, true);
        var pct =
          typeof payload.confidence === "number"
            ? " (" + Math.round(payload.confidence * 100) + "%)"
            : "";
        setItemDetect(
          item,
          "detected",
          "success",
          true,
          { label: payload.label || payload.document_type, pct: pct }
        );
      })
      .catch(function (error) {
        if (token !== item.detectToken) return;
        setItemDetect(
          item,
          "detectFail",
          "error",
          true,
          { error: error.message || "" }
        );
      });
  }

  var FIELD_NAME_PATTERN = /^[a-zA-Z0-9_]{1,40}$/;

  function showChipHint(item, message) {
    if (!item.chipHintEl) return;
    if (!message) {
      item.chipHintEl.textContent = "";
      item.chipHintEl.classList.add("hidden");
      return;
    }
    item.chipHintEl.textContent = message;
    item.chipHintEl.classList.remove("hidden");
  }

  function renderExtraChips(item) {
    if (!item.chipListEl) return;
    item.chipListEl.textContent = "";
    (item.extraFields || []).forEach(function (name, index) {
      var chip = document.createElement("span");
      chip.className = "chip";

      var label = document.createElement("span");
      label.className = "chip-label";
      label.textContent = name;

      var editBtn = document.createElement("button");
      editBtn.type = "button";
      editBtn.className = "chip-btn";
      editBtn.textContent = t("editField");

      var delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "chip-btn chip-del";
      delBtn.textContent = "×";
      delBtn.setAttribute("aria-label", t("removeField", { name: name }));

      editBtn.addEventListener("click", function () {
        startChipEdit(item, index);
      });
      delBtn.addEventListener("click", function () {
        item.extraFields.splice(index, 1);
        showChipHint(item, "");
        renderExtraChips(item);
      });

      chip.appendChild(label);
      chip.appendChild(editBtn);
      chip.appendChild(delBtn);
      item.chipListEl.appendChild(chip);
    });
  }

  function startChipEdit(item, index) {
    if (!item.chipListEl) return;
    var chips = item.chipListEl.querySelectorAll
      ? item.chipListEl.querySelectorAll(".chip")
      : [];
    var chip = chips[index];
    if (!chip) {
      renderExtraChips(item);
      return;
    }
    var label = chip.querySelector(".chip-label");
    var editBtn = chip.querySelector(".chip-btn:not(.chip-del)");
    if (!label || !editBtn) return;

    var input = document.createElement("input");
    input.type = "text";
    input.className = "chip-edit-input";
    input.maxLength = 40;
    input.value = item.extraFields[index];
    chip.replaceChild(input, label);
    editBtn.textContent = t("saveField");
    input.focus();
    if (input.setSelectionRange) {
      input.setSelectionRange(input.value.length, input.value.length);
    }

    function finish(save) {
      var next = input.value.trim();
      if (!save) {
        renderExtraChips(item);
        return;
      }
      if (!FIELD_NAME_PATTERN.test(next)) {
        showChipHint(item, t("invalidField"));
        input.focus();
        return;
      }
      if (item.extraFields.some(function (name, i) { return i !== index && name === next; })) {
        showChipHint(item, t("duplicateField"));
        input.focus();
        return;
      }
      item.extraFields[index] = next;
      showChipHint(item, "");
      renderExtraChips(item);
    }

    editBtn.onclick = function () {
      finish(true);
    };
    input.addEventListener("keydown", function (event) {
      if (event.key === "Enter") {
        event.preventDefault();
        finish(true);
      } else if (event.key === "Escape") {
        finish(false);
      }
    });
    input.addEventListener("blur", function () {
      if (input.isConnected) finish(true);
    });
  }

  function commitExtraField(item) {
    var input = item.extraInputEl;
    if (!input) return;
    var name = (input.value || "").trim();
    if (!name) {
      showChipHint(item, t("emptyField"));
      return;
    }
    if (!FIELD_NAME_PATTERN.test(name)) {
      showChipHint(item, t("invalidField"));
      return;
    }
    if ((item.extraFields || []).indexOf(name) !== -1) {
      showChipHint(item, t("duplicateField"));
      return;
    }
    if (!Array.isArray(item.extraFields)) item.extraFields = [];
    item.extraFields.push(name);
    item.extraDraft = "";
    input.value = "";
    showChipHint(item, "");
    renderExtraChips(item);
  }

  function renderFileList() {
    fileList.textContent = "";
    if (!selectedFiles.length) {
      fileList.classList.add("hidden");
      return;
    }
    fileList.classList.remove("hidden");

    selectedFiles.forEach(function (item) {
      var card = document.createElement("div");
      card.className = "file-item";
      card.setAttribute("data-file-id", String(item.id));

      var top = document.createElement("div");
      top.className = "file-item-top";

      var preview;
      if (item.file.type.indexOf("image/") === 0) {
        preview = document.createElement("img");
        preview.src = item.previewUrl;
        preview.alt = item.file.name;
      } else {
        preview = document.createElement("div");
        preview.className = "file-thumb";
        var extParts = item.file.name.split(".");
        preview.textContent = (
          extParts.length > 1 ? extParts[extParts.length - 1] : "FILE"
        ).toUpperCase();
      }

      var info = document.createElement("div");
      info.className = "file-item-info";
      var name = document.createElement("p");
      name.className = "file-name";
      name.textContent = item.file.name;
      var meta = document.createElement("p");
      meta.className = "file-meta";
      meta.textContent =
        (item.file.type || "document") + " · " + formatBytes(item.file.size);
      info.appendChild(name);
      info.appendChild(meta);

      var remove = document.createElement("button");
      remove.type = "button";
      remove.className = "btn ghost small";
      remove.textContent = t("remove");
      remove.setAttribute("data-file-id", String(item.id));

      top.appendChild(preview);
      top.appendChild(info);
      top.appendChild(remove);

      var settings = document.createElement("div");
      settings.className = "file-item-settings";

      var typeField = document.createElement("label");
      typeField.className = "field compact";
      var typeSpan = document.createElement("span");
      typeSpan.textContent = t("docType");
      var select = document.createElement("select");
      select.className = "file-doc-type";
      typeField.appendChild(typeSpan);
      typeField.appendChild(select);

      var detectEl = document.createElement("p");
      detectEl.className = "detect-status";

      var fieldsField = document.createElement("div");
      fieldsField.className = "field compact wide";
      var fieldsSpan = document.createElement("span");
      fieldsSpan.textContent = t("targetFields");
      var checklist = document.createElement("div");
      checklist.className = "checklist";
      var checklistHint = document.createElement("small");
      fieldsField.appendChild(fieldsSpan);
      fieldsField.appendChild(checklist);
      fieldsField.appendChild(checklistHint);

      var extraField = document.createElement("div");
      extraField.className = "field compact wide";
      var extraSpan = document.createElement("span");
      extraSpan.textContent = t("additional");
      var chipList = document.createElement("div");
      chipList.className = "chip-list";
      var chipHint = document.createElement("small");
      chipHint.className = "chip-hint hidden";
      var chipRow = document.createElement("div");
      chipRow.className = "chip-add-row";
      var extraInput = document.createElement("input");
      extraInput.type = "text";
      extraInput.className = "file-extra-input";
      extraInput.placeholder = t("extraPh");
      extraInput.maxLength = 40;
      extraInput.value = item.extraDraft || "";
      extraInput.setAttribute("aria-label", t("additional"));
      var addBtn = document.createElement("button");
      addBtn.type = "button";
      addBtn.className = "btn ghost small";
      addBtn.textContent = t("addField");
      extraInput.addEventListener("input", function () {
        item.extraDraft = extraInput.value;
      });
      extraInput.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
          event.preventDefault();
          commitExtraField(item);
        }
      });
      addBtn.addEventListener("click", function () {
        commitExtraField(item);
      });
      chipRow.appendChild(extraInput);
      chipRow.appendChild(addBtn);
      extraField.appendChild(extraSpan);
      extraField.appendChild(chipList);
      extraField.appendChild(chipRow);
      extraField.appendChild(chipHint);

      settings.appendChild(typeField);
      settings.appendChild(detectEl);
      settings.appendChild(fieldsField);
      settings.appendChild(extraField);

      card.appendChild(top);
      card.appendChild(settings);
      fileList.appendChild(card);

      item.el = card;
      item.selectEl = select;
      item.detectEl = detectEl;
      item.checklistEl = checklist;
      item.checklistHintEl = checklistHint;
      item.chipListEl = chipList;
      item.chipHintEl = chipHint;
      item.extraInputEl = extraInput;
      renderExtraChips(item);

      populateSelect(select, item.documentType, item.documentTypeLabel);
      renderItemChecklist(item);
      updateDetectEl(item);

      select.addEventListener("change", function () {
        item.documentTypeManual = true;
        item.detectToken++;
        setItemDetect(item, "", "");
        applyItemPreset(item, select.value, null, true);
      });
    });
  }

  function isAllowedFile(file) {
    return (
      ALLOWED_IMAGE_TYPES.indexOf(file.type) !== -1 ||
      ALLOWED_EXTENSIONS.test(file.name || "")
    );
  }

  function validateFile(file) {
    if (!isAllowedFile(file)) {
      return (
        t("unsupported")
      );
    }
    if (file.size > MAX_BYTES) {
      return t("tooBig");
    }
    return null;
  }

  function addFiles(fileListObject) {
    var files = Array.prototype.slice.call(fileListObject || []);
    if (!files.length) return;

    hideError();
    var errors = [];
    var added = [];
    files.forEach(function (file) {
      if (selectedFiles.length >= MAX_FILES) {
        errors.push(t("maxFiles"));
        return;
      }
      var error = validateFile(file);
      if (error) {
        errors.push(file.name + ": " + error);
        return;
      }
      var duplicate = selectedFiles.some(function (item) {
        return (
          item.file.name === file.name &&
          item.file.size === file.size &&
          item.file.lastModified === file.lastModified
        );
      });
      if (duplicate) return;

      var item = {
        id: nextFileId++,
        file: file,
        previewUrl: URL.createObjectURL(file),
        documentType: "",
        documentTypeLabel: "",
        documentTypeManual: false,
        detectToken: 0,
        detectText: "",
        detectKind: "",
        checklistFields: [],
        checkedFields: {},
        extraFields: []
      };
      selectedFiles.push(item);
      added.push(item);
    });

    if (errors.length) {
      showError(errors.join("\n"));
    }
    renderFileList();
    added.forEach(function (item) {
      detectItem(item);
    });
  }

  function removeFile(id) {
    var index = -1;
    selectedFiles.forEach(function (item, idx) {
      if (item.id === id) index = idx;
    });
    if (index === -1) return;
    var item = selectedFiles[index];
    item.detectToken++;
    URL.revokeObjectURL(item.previewUrl);
    selectedFiles.splice(index, 1);
    renderFileList();
  }

  function clearSelectedFiles() {
    selectedFiles.forEach(function (item) {
      item.detectToken++;
      URL.revokeObjectURL(item.previewUrl);
    });
    selectedFiles = [];
    renderFileList();
    fileInput.value = "";
  }

  function resultToText(payload) {
    if (!payload || typeof payload.data === "undefined") return "";
    var data = payload.data;
    if (typeof data === "string") return data;
    if (data && typeof data === "object" && !Array.isArray(data)) {
      var lines = [];
      Object.keys(data).forEach(function (key) {
        var value = data[key];
        if (value === null || typeof value === "undefined") {
          lines.push(key + ": -");
        } else if (typeof value === "string") {
          lines.push(key + ": " + value);
        } else {
          lines.push(key + ": " + JSON.stringify(value));
        }
      });
      return lines.join("\n");
    }
    return JSON.stringify(data, null, 2);
  }

  function resultsToText(results) {
    return results
      .map(function (item) {
        var text = resultToText(item);
        if (!text) return "";
        var label = item.filename || item.request_id || t("docFallback");
        return results.length > 1 ? label + "\n" + text : text;
      })
      .filter(Boolean)
      .join("\n\n");
  }

  function speakText(text) {
    if (!speechSupported || !text) return;
    window.speechSynthesis.cancel();
    var utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = voiceLangSelect.value;
    utterance.rate = 1;
    utterance.onstart = function () {
      stopSpeakBtn.classList.remove("hidden");
    };
    utterance.onend = function () {
      stopSpeakBtn.classList.add("hidden");
    };
    utterance.onerror = function () {
      stopSpeakBtn.classList.add("hidden");
    };
    window.speechSynthesis.speak(utterance);
  }

  function stopSpeaking() {
    if (speechSupported) window.speechSynthesis.cancel();
    stopSpeakBtn.classList.add("hidden");
  }

  function showError(message) {
    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
  }

  function hideError() {
    errorBox.textContent = "";
    errorBox.classList.add("hidden");
  }

  function setLoading(isLoading) {
    submitBtn.disabled = isLoading;
    spinner.classList.toggle("hidden", !isLoading);
    submitLabel.textContent = isLoading ? t("processing") : t("submit");
  }

  function extractErrorDetail(status, payload) {
    if (payload && typeof payload === "object") {
      if (typeof payload.detail === "string") {
        return status + ": " + payload.detail;
      }
      if (Array.isArray(payload.detail)) {
        var messages = payload.detail.map(function (item) {
          if (typeof item === "string") return item;
          var loc = Array.isArray(item.loc) ? item.loc.join(".") : "";
          return (loc ? loc + ": " : "") + (item.msg || t("invalidValue"));
        });
        return status + ": " + messages.join("; ");
      }
      if (typeof payload.error === "string") {
        return status + ": " + payload.error;
      }
    }

    var fallback = {
      400: t("err400"),
      401: t("err401"),
      402: t("err402"),
      422: t("err422"),
      429: t("err429"),
      502: t("err502")
    };
    return status + ": " + (fallback[status] || t("reqFail"));
  }

  function parseResponse(response) {
    return response
      .json()
      .catch(function () {
        return null;
      })
      .then(function (payload) {
        if (!response.ok) {
          throw new Error(extractErrorDetail(response.status, payload));
        }
        return payload;
      });
  }

  function addCell(row, value, className) {
    var cell = document.createElement("td");
    if (className) cell.className = className;
    cell.textContent = value;
    row.appendChild(cell);
  }

  function addMetaChip(container, label, value) {
    var chip = document.createElement("span");
    chip.className = "meta-chip";
    chip.appendChild(document.createTextNode(label + " "));
    var strong = document.createElement("strong");
    strong.textContent = value;
    chip.appendChild(strong);
    container.appendChild(chip);
  }

  function buildResultTable(data) {
    var wrap = document.createElement("div");
    wrap.className = "table-wrap";

    var table = document.createElement("table");
    table.className = "result-table";
    var thead = document.createElement("thead");
    var headRow = document.createElement("tr");
    var thField = document.createElement("th");
    thField.textContent = t("fieldCol");
    var thValue = document.createElement("th");
    thValue.textContent = t("valueCol");
    headRow.appendChild(thField);
    headRow.appendChild(thValue);
    thead.appendChild(headRow);
    table.appendChild(thead);

    var tbody = document.createElement("tbody");
    var entries = [];
    if (data && typeof data === "object" && !Array.isArray(data)) {
      entries = Object.keys(data).map(function (key) {
        return [key, data[key]];
      });
    } else {
      entries = [["result", data]];
    }

    if (entries.length === 0) {
      var emptyRow = document.createElement("tr");
      addCell(emptyRow, "—", "null");
      addCell(emptyRow, t("noFields"), "null");
      tbody.appendChild(emptyRow);
    } else {
      entries.forEach(function (entry) {
        var key = entry[0];
        var value = entry[1];
        var row = document.createElement("tr");
        addCell(row, key);
        if (value === null || typeof value === "undefined") {
          addCell(row, "null", "null");
        } else if (typeof value === "string") {
          addCell(row, value);
        } else {
          addCell(row, JSON.stringify(value, null, 2));
        }
        tbody.appendChild(row);
      });
    }
    table.appendChild(tbody);
    wrap.appendChild(table);
    return wrap;
  }

  function renderResults(payload) {
    lastPayload = payload;
    var results = Array.isArray(payload.results) ? payload.results : [payload];
    lastResults = results;
    translatedText = "";
    stopSpeaking();
    translatePanel.classList.add("hidden");
    translateOutput.textContent = "";
    translateLangLabel.textContent = "";
    translateMeta.textContent = "";

    resultsSummary.textContent = "";
    resultsContainer.textContent = "";

    var totalTokens = results.reduce(function (sum, item) {
      return sum + (typeof item.tokens_used === "number" ? item.tokens_used : 0);
    }, 0);

    addMetaChip(resultsSummary, t("chipDocs"), String(results.length));
    if (payload.document_type) {
      addMetaChip(resultsSummary, t("chipType"), payload.document_type);
    }
    var model = payload.model || (results[0] && results[0].model) || "—";
    addMetaChip(resultsSummary, t("chipModel"), model);
    addMetaChip(resultsSummary, t("chipTokens"), String(totalTokens));
    addMetaChip(resultsSummary, t("chipTime"), lastElapsed || "—");

    results.forEach(function (item) {
      var block = document.createElement("div");
      block.className = "result-item";

      var head = document.createElement("div");
      head.className = "result-item-head";

      var info = document.createElement("div");
      var title = document.createElement("p");
      title.className = "file-name";
      title.textContent = item.filename || item.request_id || t("resultFallback");
      var sub = document.createElement("p");
      sub.className = "file-meta";
      var subParts = [];
      if (item.request_id) subParts.push(t("requestPrefix") + item.request_id);
      if (item.document_type) subParts.push(item.document_type);
      sub.textContent = subParts.join(" · ");
      info.appendChild(title);
      info.appendChild(sub);

      var meta = document.createElement("div");
      meta.className = "meta-row";
      addMetaChip(meta, t("chipModel"), item.model || "—");
      addMetaChip(
        meta,
        t("chipTokens"),
        typeof item.tokens_used === "number" ? String(item.tokens_used) : "—"
      );

      head.appendChild(info);
      head.appendChild(meta);
      block.appendChild(head);
      block.appendChild(buildResultTable(item.data));
      resultsContainer.appendChild(block);
    });

    rawJson.textContent = JSON.stringify(payload, null, 2);
    rawJson.classList.add("hidden");
    toggleRawBtn.textContent = t("showJson");

    resultCard.classList.remove("hidden");
    resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function collectItemFields(item) {
    var fields = [];
    var seen = {};
    function add(name) {
      if (!name || seen[name]) return;
      seen[name] = true;
      fields.push(name);
    }
    item.checklistFields.forEach(function (field) {
      if (item.checkedFields[field] !== false) add(field);
    });
    (item.extraFields || []).forEach(add);
    return fields;
  }

  function storeApiKey(apiKey) {
    if (rememberKey.checked) {
      localStorage.setItem(STORAGE_KEY, apiKey);
    } else {
      localStorage.removeItem(STORAGE_KEY);
    }
  }

  function autoDetectMissing() {
    var apiKey = apiKeyInput.value.trim();
    if (!apiKey) return;
    selectedFiles.forEach(function (item) {
      if (!item.documentType && !item.documentTypeManual) {
        detectItem(item);
      }
    });
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    hideError();

    var apiKey = apiKeyInput.value.trim();
    if (!apiKey) {
      showError(t("needKey"));
      apiKeyInput.focus();
      return;
    }
    if (!selectedFiles.length) {
      showError(t("needFile"));
      dropZone.focus();
      return;
    }

    var requestId = requestIdInput.value.trim() || generateRequestId();
    requestIdInput.value = requestId;

    var formData = new FormData();
    formData.append("request_id", requestId);
    selectedFiles.forEach(function (item) {
      formData.append("files", item.file, item.file.name);
    });

    var items = selectedFiles.map(function (item) {
      return {
        document_type: item.documentType || "",
        target_fields: collectItemFields(item)
      };
    });
    formData.append("items", JSON.stringify(items));

    var instructions = instructionsInput.value.trim();
    if (instructions) formData.append("instructions", instructions);

    setLoading(true);
    startProgress(selectedFiles.length);

    fetch("/v1/ocr/process-batch", {
      method: "POST",
      headers: { Authorization: "Bearer " + apiKey },
      body: formData
    })
      .then(parseResponse)
      .then(function (payload) {
        storeApiKey(apiKey);
        finishProgress(true);
        renderResults(payload);
        requestIdInput.value = generateRequestId();
      })
      .catch(function (error) {
        finishProgress(false);
        showError(error.message || t("unexpected"));
      })
      .finally(function () {
        setLoading(false);
      });
  });

  apiKeyInput.addEventListener("change", autoDetectMissing);

  if (speechSupported) {
    speakBtn.addEventListener("click", function () {
      var text = translatedText || resultsToText(lastResults);
      if (text) speakText(text);
    });
    stopSpeakBtn.addEventListener("click", stopSpeaking);
  } else {
    speakBtn.disabled = true;
    speakBtn.title = t("ttsNo");
  }

  translateBtn.addEventListener("click", function () {
    if (!lastResults.length) return;

    var apiKey = apiKeyInput.value.trim();
    if (!apiKey) {
      showError(t("needKeyTranslate"));
      apiKeyInput.focus();
      return;
    }

    var text = resultsToText(lastResults);
    if (!text) {
      showError(t("noTextTranslate"));
      return;
    }

    hideError();
    var originalLabel = translateBtn.textContent;
    translateBtn.disabled = true;
    translateBtn.textContent = t("translating");

    fetch("/v1/ocr/translate", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + apiKey
      },
      body: JSON.stringify({
        text: text,
        target_language: translateLangSelect.value
      })
    })
      .then(parseResponse)
      .then(function (payload) {
        storeApiKey(apiKey);
        translatedText = payload.translated_text || "";
        translateLangLabel.textContent =
          "→ " + (payload.target_language || translateLangSelect.value);
        var metaParts = [];
        if (payload.model) metaParts.push(payload.model);
        if (typeof payload.tokens_used === "number") {
          metaParts.push(payload.tokens_used + " tokens");
        }
        translateMeta.textContent = metaParts.join(" · ");
        translateOutput.textContent = translatedText;
        translatePanel.classList.remove("hidden");
      })
      .catch(function (error) {
        showError(error.message || t("transFail"));
      })
      .finally(function () {
        translateBtn.disabled = false;
        translateBtn.textContent = originalLabel;
      });
  });

  dropZone.addEventListener("click", function () {
    fileInput.click();
  });

  dropZone.addEventListener("keydown", function (event) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      fileInput.click();
    }
  });

  fileInput.addEventListener("change", function () {
    addFiles(fileInput.files);
    fileInput.value = "";
  });

  ["dragenter", "dragover"].forEach(function (name) {
    dropZone.addEventListener(name, function (event) {
      event.preventDefault();
      dropZone.classList.add("dragging");
    });
  });

  ["dragleave", "drop"].forEach(function (name) {
    dropZone.addEventListener(name, function (event) {
      event.preventDefault();
      dropZone.classList.remove("dragging");
    });
  });

  dropZone.addEventListener("drop", function (event) {
    var files = event.dataTransfer && event.dataTransfer.files;
    if (files && files.length > 0) {
      addFiles(files);
    }
  });

  fileList.addEventListener("click", function (event) {
    var target = event.target;
    if (!target || !target.getAttribute) return;
    var id = target.getAttribute("data-file-id");
    if (id === null) return;
    removeFile(parseInt(id, 10));
  });

  toggleRawBtn.addEventListener("click", function () {
    var isHidden = rawJson.classList.toggle("hidden");
    toggleRawBtn.textContent = isHidden ? t("showJson") : t("hideJson");
  });

  copyJsonBtn.addEventListener("click", function () {
    if (!lastPayload) return;
    var text = JSON.stringify(lastPayload, null, 2);

    function onCopied() {
      var original = copyJsonBtn.textContent;
      copyJsonBtn.textContent = t("copied");
      window.setTimeout(function () {
        copyJsonBtn.textContent = original;
      }, 1400);
    }

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(onCopied).catch(function () {
        showError(t("copyFail"));
      });
    } else {
      var textarea = document.createElement("textarea");
      textarea.value = text;
      textarea.style.position = "fixed";
      textarea.style.opacity = "0";
      document.body.appendChild(textarea);
      textarea.select();
      try {
        document.execCommand("copy");
        onCopied();
      } catch (err) {
        showError(t("copyFail"));
      }
      document.body.removeChild(textarea);
    }
  });

  resetBtn.addEventListener("click", function () {
    clearSelectedFiles();
    instructionsInput.value = "";
    requestIdInput.value = generateRequestId();
    resultCard.classList.add("hidden");
    rawJson.classList.add("hidden");
    translatePanel.classList.add("hidden");
    translatedText = "";
    stopSpeaking();
    hideProgress();
    lastResults = [];
    lastPayload = null;
    hideError();
  });

  try {
    var savedTheme = localStorage.getItem(THEME_KEY);
    if (savedTheme === "light" || savedTheme === "dark") {
      document.documentElement.setAttribute("data-theme", savedTheme);
    }
  } catch (err) {
    // ignore
  }

  var langIdBtn = document.getElementById("lang-id");
  var langEnBtn = document.getElementById("lang-en");
  var themeBtn = document.getElementById("theme-btn");
  if (langIdBtn) {
    langIdBtn.addEventListener("click", function () {
      applyLang("id");
    });
  }
  if (langEnBtn) {
    langEnBtn.addEventListener("click", function () {
      applyLang("en");
    });
  }
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      applyTheme(currentTheme() === "dark" ? "light" : "dark");
    });
  }

  applyLang(currentLang);

  requestIdInput.value = generateRequestId();
  loadPresets();
  loadVerifiedModels();

  try {
    var savedKey = localStorage.getItem(STORAGE_KEY);
    if (savedKey) {
      apiKeyInput.value = savedKey;
      rememberKey.checked = true;
    }
  } catch (err) {
    // localStorage may be unavailable in private mode; ignore.
  }
})();
