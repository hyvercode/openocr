(function () {
  "use strict";

  var ALLOWED_IMAGE_TYPES = ["image/jpeg", "image/png", "image/webp"];
  var ALLOWED_EXTENSIONS = /\.(jpe?g|png|webp|pdf|docx?|xlsx|xlsm|xls|csv)$/i;
  var MAX_BYTES = 10 * 1024 * 1024;
  var MAX_FILES = 10;
  var STORAGE_KEY = "open_ocr_api_key";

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

  function startProgress(fileCount) {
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
        ? "Processing " + fileCount + " documents"
        : "Processing document";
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
            ? "Running OCR model (" + fileCount + " documents)"
            : "Running OCR model";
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
      progressStatus.textContent = "Completed";
    } else {
      var activeStep = null;
      Object.keys(stepState).forEach(function (name) {
        if (stepState[name] === "active") activeStep = name;
      });
      if (activeStep) setStepState(activeStep, "error");
      progressStatus.textContent = "Failed";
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

  function loadVerifiedModels() {
    var card = document.getElementById("verified-models-card");
    var list = document.getElementById("verified-models");
    if (!card || !list) return;
    fetch("/v1/ocr/models/verified")
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (data) {
        if (!data || !Array.isArray(data.models) || !data.models.length) return;
        list.textContent = "";
        data.models.forEach(function (item) {
          var li = document.createElement("li");
          li.className = "verified-item " + (item.status === "lolos" ? "pass" : "fail");

          var badge = document.createElement("span");
          badge.className = "verified-badge";
          badge.textContent = item.status === "lolos" ? "Lolos uji" : "Tidak lolos";

          var name = document.createElement("strong");
          name.textContent = item.model;

          var note = document.createElement("span");
          note.className = "verified-note";
          note.textContent = item.note || "";

          li.appendChild(badge);
          li.appendChild(name);
          li.appendChild(note);
          list.appendChild(li);
        });
        card.classList.remove("hidden");
      })
      .catch(function () {
        // Verification list is informational; hide it when unavailable.
      });
  }

  function populateSelect(select, value, fallbackLabel) {
    select.textContent = "";
    var general = document.createElement("option");
    general.value = "";
    general.textContent = "General (custom fields)";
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
        "No preset fields. Use Additional fields, or leave empty to extract all text.";
      container.appendChild(empty);
      if (item.checklistHintEl) {
        item.checklistHintEl.textContent =
          "Field tambahan bisa diisi manual di bawah.";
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
        "Centang atau uncheck field yang ingin diekstrak.";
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

  function updateDetectEl(item) {
    if (!item.detectEl) return;
    item.detectEl.textContent = item.detectText || "";
    item.detectEl.classList.remove("hidden", "loading", "success", "error");
    if (!item.detectText) {
      item.detectEl.classList.add("hidden");
      return;
    }
    if (item.detectKind) item.detectEl.classList.add(item.detectKind);
  }

  function setItemDetect(item, text, kind) {
    item.detectText = text || "";
    item.detectKind = kind || "";
    updateDetectEl(item);
  }

  function detectItem(item) {
    if (item.documentTypeManual) return;
    var apiKey = apiKeyInput.value.trim();
    if (!apiKey) {
      setItemDetect(
        item,
        "Masukkan API key untuk auto-detect tipe dokumen.",
        ""
      );
      return;
    }

    var token = ++item.detectToken;
    setItemDetect(item, "Mendeteksi tipe dokumen…", "loading");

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
          throw new Error("Deteksi tidak mengembalikan tipe dokumen.");
        }
        applyItemPreset(item, payload.document_type, payload, true);
        var pct =
          typeof payload.confidence === "number"
            ? " (" + Math.round(payload.confidence * 100) + "%)"
            : "";
        setItemDetect(
          item,
          "Terdeteksi: " + (payload.label || payload.document_type) + pct,
          "success"
        );
      })
      .catch(function (error) {
        if (token !== item.detectToken) return;
        setItemDetect(
          item,
          "Auto-detect gagal: " + (error.message || "pilih tipe manual."),
          "error"
        );
      });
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
      remove.textContent = "Remove";
      remove.setAttribute("data-file-id", String(item.id));

      top.appendChild(preview);
      top.appendChild(info);
      top.appendChild(remove);

      var settings = document.createElement("div");
      settings.className = "file-item-settings";

      var typeField = document.createElement("label");
      typeField.className = "field compact";
      var typeSpan = document.createElement("span");
      typeSpan.textContent = "Document type";
      var select = document.createElement("select");
      select.className = "file-doc-type";
      typeField.appendChild(typeSpan);
      typeField.appendChild(select);

      var detectEl = document.createElement("p");
      detectEl.className = "detect-status";

      var fieldsField = document.createElement("div");
      fieldsField.className = "field compact wide";
      var fieldsSpan = document.createElement("span");
      fieldsSpan.textContent = "Target fields";
      var checklist = document.createElement("div");
      checklist.className = "checklist";
      var checklistHint = document.createElement("small");
      fieldsField.appendChild(fieldsSpan);
      fieldsField.appendChild(checklist);
      fieldsField.appendChild(checklistHint);

      var extraField = document.createElement("label");
      extraField.className = "field compact";
      var extraSpan = document.createElement("span");
      extraSpan.textContent = "Additional fields";
      var extraInput = document.createElement("input");
      extraInput.type = "text";
      extraInput.className = "file-extra-fields";
      extraInput.placeholder = "custom_field_1, custom_field_2";
      extraInput.value = item.extraFields || "";
      extraInput.addEventListener("input", function () {
        item.extraFields = extraInput.value;
      });
      extraField.appendChild(extraSpan);
      extraField.appendChild(extraInput);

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
      item.extraInputEl = extraInput;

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
        "Unsupported file type. Please choose JPEG, PNG, WEBP, PDF, " +
        "DOC, DOCX, XLSX, XLS or CSV."
      );
    }
    if (file.size > MAX_BYTES) {
      return "File is larger than 10 MB. Please choose a smaller file.";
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
        errors.push("Maximum " + MAX_FILES + " files per batch.");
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
        extraFields: ""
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
        var label = item.filename || item.request_id || "Document";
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
    submitLabel.textContent = isLoading ? "Processing…" : "Extract fields";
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
          return (loc ? loc + ": " : "") + (item.msg || "Invalid value");
        });
        return status + ": " + messages.join("; ");
      }
      if (typeof payload.error === "string") {
        return status + ": " + payload.error;
      }
    }

    var fallback = {
      400: "Invalid image or request.",
      401: "Invalid or missing API key.",
      402: "Insufficient credits.",
      422: "Validation failed. Check the field names and request ID.",
      429: "Rate limit exceeded. Please wait a moment.",
      502: "OCR provider is unavailable or returned an invalid response."
    };
    return status + ": " + (fallback[status] || "Request failed.");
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
    thField.textContent = "Field";
    var thValue = document.createElement("th");
    thValue.textContent = "Value";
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
      addCell(emptyRow, "No fields returned.", "null");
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

    addMetaChip(resultsSummary, "Documents", String(results.length));
    if (payload.document_type) {
      addMetaChip(resultsSummary, "Type", payload.document_type);
    }
    var model = payload.model || (results[0] && results[0].model) || "—";
    addMetaChip(resultsSummary, "Model", model);
    addMetaChip(resultsSummary, "Tokens", String(totalTokens));
    addMetaChip(resultsSummary, "Time", lastElapsed || "—");

    results.forEach(function (item) {
      var block = document.createElement("div");
      block.className = "result-item";

      var head = document.createElement("div");
      head.className = "result-item-head";

      var info = document.createElement("div");
      var title = document.createElement("p");
      title.className = "file-name";
      title.textContent = item.filename || item.request_id || "Result";
      var sub = document.createElement("p");
      sub.className = "file-meta";
      var subParts = [];
      if (item.request_id) subParts.push("Request " + item.request_id);
      if (item.document_type) subParts.push(item.document_type);
      sub.textContent = subParts.join(" · ");
      info.appendChild(title);
      info.appendChild(sub);

      var meta = document.createElement("div");
      meta.className = "meta-row";
      addMetaChip(meta, "Model", item.model || "—");
      addMetaChip(
        meta,
        "Tokens",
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
    toggleRawBtn.textContent = "Show JSON";

    resultCard.classList.remove("hidden");
    resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function parseFieldList(raw) {
    if (!raw) return [];
    return raw
      .split(",")
      .map(function (part) {
        return part.trim();
      })
      .filter(Boolean);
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
    parseFieldList(item.extraFields || "").forEach(add);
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
      showError("Please enter your API key.");
      apiKeyInput.focus();
      return;
    }
    if (!selectedFiles.length) {
      showError("Please choose at least one document image first.");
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
        showError(error.message || "Unexpected error. Please try again.");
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
    speakBtn.title = "Text-to-speech is not supported in this browser.";
  }

  translateBtn.addEventListener("click", function () {
    if (!lastResults.length) return;

    var apiKey = apiKeyInput.value.trim();
    if (!apiKey) {
      showError("Please enter your API key to translate.");
      apiKeyInput.focus();
      return;
    }

    var text = resultsToText(lastResults);
    if (!text) {
      showError("There is no OCR text to translate.");
      return;
    }

    hideError();
    var originalLabel = translateBtn.textContent;
    translateBtn.disabled = true;
    translateBtn.textContent = "Translating…";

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
        showError(error.message || "Translation failed. Please try again.");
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
    toggleRawBtn.textContent = isHidden ? "Show JSON" : "Hide JSON";
  });

  copyJsonBtn.addEventListener("click", function () {
    if (!lastPayload) return;
    var text = JSON.stringify(lastPayload, null, 2);

    function onCopied() {
      var original = copyJsonBtn.textContent;
      copyJsonBtn.textContent = "Copied";
      window.setTimeout(function () {
        copyJsonBtn.textContent = original;
      }, 1400);
    }

    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(onCopied).catch(function () {
        showError("Could not copy JSON to the clipboard.");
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
        showError("Could not copy JSON to the clipboard.");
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
