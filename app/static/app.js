(function () {
  "use strict";

  var ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp"];
  var MAX_BYTES = 5 * 1024 * 1024;
  var STORAGE_KEY = "saas_ocr_api_key";

  var form = document.getElementById("ocr-form");
  var apiKeyInput = document.getElementById("api-key");
  var rememberKey = document.getElementById("remember-key");
  var dropZone = document.getElementById("drop-zone");
  var fileInput = document.getElementById("file-input");
  var preview = document.getElementById("preview");
  var previewImg = document.getElementById("preview-img");
  var fileNameEl = document.getElementById("file-name");
  var fileMetaEl = document.getElementById("file-meta");
  var removeFileBtn = document.getElementById("remove-file");
  var targetFieldsInput = document.getElementById("target-fields");
  var instructionsInput = document.getElementById("instructions");
  var requestIdInput = document.getElementById("request-id");
  var errorBox = document.getElementById("error-box");
  var submitBtn = document.getElementById("submit-btn");
  var submitLabel = document.getElementById("submit-label");
  var spinner = document.getElementById("spinner");
  var resetBtn = document.getElementById("reset-btn");
  var resultCard = document.getElementById("result-card");
  var metaRequest = document.getElementById("meta-request");
  var metaModel = document.getElementById("meta-model");
  var metaTokens = document.getElementById("meta-tokens");
  var resultBody = document.getElementById("result-body");
  var rawJson = document.getElementById("raw-json");
  var toggleRawBtn = document.getElementById("toggle-raw");
  var copyJsonBtn = document.getElementById("copy-json");
  var metaTime = document.getElementById("meta-time");
  var progressPanel = document.getElementById("progress-panel");
  var progressSpinner = document.getElementById("progress-spinner");
  var progressStatus = document.getElementById("progress-status");
  var progressElapsed = document.getElementById("progress-elapsed");
  var progressFill = document.getElementById("progress-fill");
  var stepItems = Array.prototype.slice.call(
    document.querySelectorAll(".steps li[data-step]")
  );
  var documentTypeSelect = document.getElementById("document-type");
  var documentTypeHint = document.getElementById("document-type-hint");
  var voiceLangSelect = document.getElementById("voice-lang");
  var speakBtn = document.getElementById("speak-btn");
  var stopSpeakBtn = document.getElementById("stop-speak-btn");
  var translateLangSelect = document.getElementById("translate-lang");
  var translateBtn = document.getElementById("translate-btn");
  var translatePanel = document.getElementById("translate-panel");
  var translateOutput = document.getElementById("translate-output");
  var translateLangLabel = document.getElementById("translate-lang-label");
  var translateMeta = document.getElementById("translate-meta");

  var selectedFile = null;
  var previewUrl = null;
  var lastResult = null;
  var stepState = {};
  var progressTimer = null;
  var phaseTimers = [];
  var progressStart = 0;
  var lastElapsed = "";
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

  function startProgress() {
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
    progressStatus.textContent = "Processing document";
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
        progressStatus.textContent = "Running OCR model";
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
        var groups = {};
        data.presets.forEach(function (preset) {
          presetsById[preset.id] = preset;
          if (!groups[preset.category]) {
            var optgroup = document.createElement("optgroup");
            optgroup.label = preset.category;
            documentTypeSelect.appendChild(optgroup);
            groups[preset.category] = optgroup;
          }
          var option = document.createElement("option");
          option.value = preset.id;
          option.textContent = preset.label;
          groups[preset.category].appendChild(option);
        });
      })
      .catch(function () {
        // Presets are optional; manual fields still work.
      });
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

  function setSelectedFile(file) {
    if (!file) return;

    if (ALLOWED_TYPES.indexOf(file.type) === -1) {
      showError("Unsupported file type. Please choose a JPEG, PNG or WEBP image.");
      return;
    }
    if (file.size > MAX_BYTES) {
      showError("File is larger than 5 MB. Please choose a smaller image.");
      return;
    }

    selectedFile = file;

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    previewUrl = URL.createObjectURL(file);
    previewImg.src = previewUrl;
    fileNameEl.textContent = file.name;
    fileMetaEl.textContent = file.type + " · " + formatBytes(file.size);
    preview.classList.remove("hidden");
    dropZone.classList.add("hidden");
    hideError();
  }

  function clearSelectedFile() {
    selectedFile = null;
    if (previewUrl) {
      URL.revokeObjectURL(previewUrl);
      previewUrl = null;
    }
    previewImg.removeAttribute("src");
    preview.classList.add("hidden");
    dropZone.classList.remove("hidden");
    fileInput.value = "";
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

  function addCell(row, value, className) {
    var cell = document.createElement("td");
    if (className) cell.className = className;
    cell.textContent = value;
    row.appendChild(cell);
  }

  function renderResult(payload) {
    lastResult = payload;
    translatedText = "";
    stopSpeaking();
    translatePanel.classList.add("hidden");
    translateOutput.textContent = "";
    translateLangLabel.textContent = "";
    translateMeta.textContent = "";

    metaRequest.textContent = payload.request_id || "—";
    metaModel.textContent = payload.model || "—";
    metaTokens.textContent =
      typeof payload.tokens_used === "number" ? String(payload.tokens_used) : "—";
    metaTime.textContent = lastElapsed || "—";

    resultBody.textContent = "";
    var data = payload.data;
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
      resultBody.appendChild(emptyRow);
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
        resultBody.appendChild(row);
      });
    }

    rawJson.textContent = JSON.stringify(payload, null, 2);
    rawJson.classList.add("hidden");
    toggleRawBtn.textContent = "Show JSON";

    resultCard.classList.remove("hidden");
    resultCard.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function parseTargetFields(raw) {
    var trimmed = raw.trim();
    if (!trimmed) return "";
    return trimmed;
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
    if (!selectedFile) {
      showError("Please choose a document image first.");
      dropZone.focus();
      return;
    }

    var requestId = requestIdInput.value.trim() || generateRequestId();
    requestIdInput.value = requestId;

    var formData = new FormData();
    formData.append("request_id", requestId);
    formData.append("file", selectedFile, selectedFile.name);

    var fields = parseTargetFields(targetFieldsInput.value);
    if (fields) formData.append("target_fields", fields);

    var instructions = instructionsInput.value.trim();
    if (instructions) formData.append("instructions", instructions);

    setLoading(true);
    startProgress();

    fetch("/v1/ocr/process", {
      method: "POST",
      headers: { Authorization: "Bearer " + apiKey },
      body: formData
    })
      .then(function (response) {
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
      })
      .then(function (payload) {
        if (rememberKey.checked) {
          localStorage.setItem(STORAGE_KEY, apiKey);
        } else {
          localStorage.removeItem(STORAGE_KEY);
        }
        finishProgress(true);
        renderResult(payload);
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

  documentTypeSelect.addEventListener("change", function () {
    var preset = presetsById[documentTypeSelect.value];
    if (preset) {
      targetFieldsInput.value = preset.target_fields.join(", ");
      documentTypeHint.textContent = preset.description;
    } else {
      targetFieldsInput.value = "";
      documentTypeHint.textContent =
        "Pilih preset untuk mengisi field otomatis, atau isi manual.";
    }
  });

  if (speechSupported) {
    speakBtn.addEventListener("click", function () {
      var text = translatedText || resultToText(lastResult);
      if (text) speakText(text);
    });
    stopSpeakBtn.addEventListener("click", stopSpeaking);
  } else {
    speakBtn.disabled = true;
    speakBtn.title = "Text-to-speech is not supported in this browser.";
  }

  translateBtn.addEventListener("click", function () {
    if (!lastResult) return;

    var apiKey = apiKeyInput.value.trim();
    if (!apiKey) {
      showError("Please enter your API key to translate.");
      apiKeyInput.focus();
      return;
    }

    var text = resultToText(lastResult);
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
      .then(function (response) {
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
      })
      .then(function (payload) {
        if (rememberKey.checked) {
          localStorage.setItem(STORAGE_KEY, apiKey);
        } else {
          localStorage.removeItem(STORAGE_KEY);
        }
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
    setSelectedFile(fileInput.files && fileInput.files[0]);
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
      setSelectedFile(files[0]);
    }
  });

  removeFileBtn.addEventListener("click", clearSelectedFile);

  toggleRawBtn.addEventListener("click", function () {
    var isHidden = rawJson.classList.toggle("hidden");
    toggleRawBtn.textContent = isHidden ? "Show JSON" : "Hide JSON";
  });

  copyJsonBtn.addEventListener("click", function () {
    if (!lastResult) return;
    var text = JSON.stringify(lastResult, null, 2);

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
    clearSelectedFile();
    targetFieldsInput.value = "";
    instructionsInput.value = "";
    requestIdInput.value = generateRequestId();
    resultCard.classList.add("hidden");
    rawJson.classList.add("hidden");
    translatePanel.classList.add("hidden");
    translatedText = "";
    stopSpeaking();
    hideProgress();
    lastResult = null;
    documentTypeSelect.value = "";
    documentTypeHint.textContent =
      "Pilih preset untuk mengisi field otomatis, atau isi manual.";
    hideError();
  });

  requestIdInput.value = generateRequestId();
  loadPresets();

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
