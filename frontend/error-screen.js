(() => {
  const CATEGORY_META = {
    file_format: { label: "Błąd formatu pliku", tone: "error", kind: "file" },
    file_content: { label: "Błąd zawartości pliku", tone: "warn", kind: "file" },
    file_size: { label: "Plik za duży", tone: "warn", kind: "file" },
    file_io: { label: "Błąd odczytu pliku", tone: "error", kind: "file" },
    network: { label: "Błąd połączenia", tone: "network", kind: "network" },
    auth: { label: "Problem z autoryzacją", tone: "auth", kind: "auth" },
    not_found: { label: "Nie znaleziono", tone: "warn", kind: "search" },
    export: { label: "Błąd eksportu", tone: "error", kind: "alert" },
    import: { label: "Błąd importu", tone: "error", kind: "alert" },
  };

  function iconMarkup(kind) {
    if (kind === "file") {
      return `
        <svg class="error-icon-svg" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path class="err-draw" d="M13 6h15l9 9v27a2 2 0 0 1-2 2H13a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z" />
          <path class="err-draw" d="M28 6v9h9" />
          <path class="err-draw" d="M19 25l10 10M29 25L19 35" />
        </svg>`;
    }
    if (kind === "network") {
      return `
        <svg class="error-icon-svg" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path class="err-draw" d="M12 31h24a7 7 0 0 0 1.4-13.8A10 10 0 0 0 18.2 14a8 8 0 0 0-6.2 17z" />
          <path class="err-draw err-blink" d="M20 35l-4 7M29 35l4 7" />
          <line class="err-draw" x1="8" y1="8" x2="40" y2="40" />
        </svg>`;
    }
    if (kind === "auth") {
      return `
        <svg class="error-icon-svg" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect class="err-draw" x="11" y="21" width="26" height="20" rx="4" />
          <path class="err-draw" d="M17 21v-6a7 7 0 0 1 13.4-2.8" />
          <circle class="err-blink" cx="24" cy="30" r="2.2" fill="currentColor" />
          <path class="err-draw" d="M24 32v4" />
        </svg>`;
    }
    if (kind === "search") {
      return `
        <svg class="error-icon-svg" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle class="err-draw" cx="21" cy="21" r="12" />
          <path class="err-draw" d="M30 30l10 10" />
          <path class="err-blink" d="M18.6 17.5a2.6 2.6 0 1 1 3.7 2.4c-.9.4-1.3.9-1.3 1.9" />
          <circle class="err-blink" cx="21" cy="25.8" r="0.9" fill="currentColor" />
        </svg>`;
    }
    return `
      <svg class="error-icon-svg" viewBox="0 0 48 48" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <polygon class="err-draw" points="16,6 32,6 42,16 42,32 32,42 16,42 6,32 6,16" />
        <line class="err-draw" x1="24" y1="15" x2="24" y2="26" />
        <circle class="err-blink" cx="24" cy="33" r="1.4" fill="currentColor" />
      </svg>`;
  }

  function extractExt(fileName) {
    if (!fileName || typeof fileName !== "string") return "";
    const clean = fileName.split(/[\\/]/).pop() || "";
    const dot = clean.lastIndexOf(".");
    if (dot <= 0 || dot === clean.length - 1) return "PLIK";
    return clean.slice(dot).toUpperCase().slice(0, 7);
  }

  let overlayEl = null;
  let currentCallbacks = {};

  function ensureOverlay() {
    if (overlayEl) return overlayEl;
    const host = document.getElementById("stage") || document.body;
    const el = document.createElement("div");
    el.id = "errorOverlay";
    el.className = "error-overlay hidden";
    el.setAttribute("role", "alertdialog");
    el.setAttribute("aria-modal", "true");
    el.setAttribute("aria-labelledby", "errorOverlayTitle");
    el.innerHTML = `
      <div class="error-overlay-shards" aria-hidden="true">
        <span class="error-shard s1"></span>
        <span class="error-shard s2"></span>
        <span class="error-shard s3"></span>
        <span class="error-shard s4"></span>
        <span class="error-shard s5"></span>
      </div>
      <div class="error-card">
        <button id="errCloseX" class="error-close-x" type="button" aria-label="Zamknij ekran błędu">×</button>
        <div class="error-visual">
          <div class="error-ring r1"></div>
          <div class="error-ring r2"></div>
          <div id="errIconWrap" class="error-icon-wrap"></div>
          <span id="errExtTag" class="error-ext-tag hidden"></span>
        </div>
        <div class="error-meta-row">
          <span id="errCatBadge" class="error-cat-badge">Błąd</span>
          <span id="errCodeBadge" class="error-code-badge hidden"></span>
        </div>
        <h2 id="errorOverlayTitle" class="error-title">Wystąpił błąd</h2>
        <p id="errMessage" class="error-message"></p>
        <div id="errFileChip" class="error-file-chip hidden">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
            <polyline points="14 2 14 8 20 8" />
          </svg>
          <span id="errFileName"></span>
        </div>
        <div id="errHintBox" class="error-hint-box hidden">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="12" cy="12" r="9" />
            <line x1="12" y1="11" x2="12" y2="16" />
            <circle cx="12" cy="7.5" r="0.8" fill="currentColor" />
          </svg>
          <span id="errHintText"></span>
        </div>
        <div id="errDetailsWrap" class="error-details-wrap hidden">
          <button id="errDetailsToggle" class="error-details-toggle" type="button">▸ Szczegóły techniczne</button>
          <div id="errDetailsPanel" class="hidden">
            <pre id="errDetailsText" class="error-details-body"></pre>
            <div class="error-details-actions">
              <button id="errCopyDetailsBtn" class="link-btn" type="button">Kopiuj szczegóły</button>
            </div>
          </div>
        </div>
        <div id="errActions" class="error-actions"></div>
      </div>
    `;
    host.appendChild(el);
    overlayEl = el;

    el.addEventListener("click", (e) => {
      if (e.target === el) closeErrorScreen();
    });
    el.querySelector("#errCloseX").addEventListener("click", closeErrorScreen);
    el.querySelector("#errDetailsToggle").addEventListener("click", () => {
      const panel = el.querySelector("#errDetailsPanel");
      const btn = el.querySelector("#errDetailsToggle");
      const open = panel.classList.toggle("hidden") === false;
      btn.textContent = `${open ? "▾" : "▸"} Szczegóły techniczne`;
    });
    el.querySelector("#errCopyDetailsBtn").addEventListener("click", async () => {
      const txt = el.querySelector("#errDetailsText").textContent || "";
      const btn = el.querySelector("#errCopyDetailsBtn");
      try {
        await navigator.clipboard.writeText(txt);
      } catch {
        if (window.pywebview && window.pywebview.api && window.pywebview.api.copy_text) {
          await window.pywebview.api.copy_text(txt);
        }
      }
      const prev = btn.textContent;
      btn.textContent = "Skopiowano!";
      setTimeout(() => { btn.textContent = prev; }, 1600);
    });

    return el;
  }

  function closeErrorScreen() {
    if (!overlayEl || overlayEl.classList.contains("hidden")) return;
    overlayEl.classList.remove("open");
    const target = overlayEl;
    setTimeout(() => {
      if (target && !target.classList.contains("open")) {
        target.classList.add("hidden");
      }
    }, 290);
    currentCallbacks = {};
  }

  function isErrorScreenOpen() {
    return Boolean(overlayEl && !overlayEl.classList.contains("hidden"));
  }

  function showErrorScreen(rawErr, callbacks = {}) {
    const el = ensureOverlay();
    const err = rawErr || {};
    const category = err.category || "file_format";
    const meta = CATEGORY_META[category] || { label: "Błąd aplikacji", tone: "error", kind: "alert" };

    currentCallbacks = callbacks || {};

    el.classList.remove("tone-error", "tone-network", "tone-auth", "tone-warn");
    el.classList.add(`tone-${meta.tone}`);

    el.querySelector("#errIconWrap").innerHTML = iconMarkup(meta.kind);

    const extTag = el.querySelector("#errExtTag");
    if (err.fileName && (category === "file_format" || category === "file_size" || category === "file_content")) {
      extTag.textContent = extractExt(err.fileName);
      extTag.classList.remove("hidden");
    } else {
      extTag.classList.add("hidden");
    }

    el.querySelector("#errCatBadge").textContent = meta.label;
    const codeBadge = el.querySelector("#errCodeBadge");
    if (err.code) {
      codeBadge.textContent = err.code;
      codeBadge.classList.remove("hidden");
    } else {
      codeBadge.classList.add("hidden");
    }

    el.querySelector("#errorOverlayTitle").textContent = err.title || "Wystąpił błąd";
    el.querySelector("#errMessage").textContent = err.message || "Nie udało się wykonać operacji.";

    const fileChip = el.querySelector("#errFileChip");
    if (err.fileName) {
      el.querySelector("#errFileName").textContent = err.fileName;
      fileChip.classList.remove("hidden");
    } else {
      fileChip.classList.add("hidden");
    }

    const hintBox = el.querySelector("#errHintBox");
    if (err.hint) {
      el.querySelector("#errHintText").textContent = err.hint;
      hintBox.classList.remove("hidden");
    } else {
      hintBox.classList.add("hidden");
    }

    const detWrap = el.querySelector("#errDetailsWrap");
    const detPanel = el.querySelector("#errDetailsPanel");
    const detToggle = el.querySelector("#errDetailsToggle");
    detPanel.classList.add("hidden");
    detToggle.textContent = "▸ Szczegóły techniczne";
    if (err.details) {
      const summary = [
        err.code ? `Kod: ${err.code}` : "",
        err.fileName ? `Plik: ${err.fileName}` : "",
        err.details,
      ].filter(Boolean).join("\n");
      el.querySelector("#errDetailsText").textContent = summary;
      detWrap.classList.remove("hidden");
    } else {
      detWrap.classList.add("hidden");
    }

    const actions = el.querySelector("#errActions");
    actions.innerHTML = "";
    const addBtn = (label, cls, handler) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = cls;
      btn.textContent = label;
      btn.addEventListener("click", () => {
        closeErrorScreen();
        if (handler) handler();
      });
      actions.appendChild(btn);
    };

    const isFileError = category === "file_format" || category === "file_content" || category === "file_size" || category === "file_io";
    if (isFileError && currentCallbacks.onPickFile) {
      addBtn("Wybierz inny plik XML", "btn btn-primary error-primary-btn", currentCallbacks.onPickFile);
    } else if (category === "auth" && currentCallbacks.onOpenAuth) {
      addBtn("Przejdź do Połączenia", "btn btn-primary error-primary-btn", currentCallbacks.onOpenAuth);
    } else if (err.retryable && currentCallbacks.onRetry) {
      addBtn("Spróbuj ponownie", "btn btn-primary error-primary-btn", currentCallbacks.onRetry);
    }

    if (currentCallbacks.onOpenLogs) {
      addBtn("Folder logów", "btn btn-ghost", currentCallbacks.onOpenLogs);
    }
    addBtn("Zamknij", actions.children.length ? "btn btn-ghost" : "btn btn-primary error-primary-btn", null);

    // Restart CSS entrance + shake animations cleanly even if triggered back-to-back.
    el.classList.remove("open", "hidden");
    void el.offsetWidth;
    el.classList.add("open");
  }

  window.__errorScreen = {
    show: showErrorScreen,
    close: closeErrorScreen,
    isOpen: isErrorScreenOpen,
  };
})();
