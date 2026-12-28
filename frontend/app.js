(() => {
  // ===== 3 EXACT THEMES (sampled directly from ShindenToAnilist) =====
  const THEMES = {
    import: {
      accent: "#c7a5f3", rgb: [199, 165, 243], dark: "#171122",
      border: "#2f2740",
      headerBorder: "#2d263d",
      crystals: {
        "bl-outer":   ["#6a5a8c", 0.14],
        "bl-upper":   ["#4b4166", 0.62],
        "bl-sheen":   ["#6f6196", 0.42],
        "bl-poke":    ["#9d84cf", 0.48],
        "bl-lower-l": ["#413759", 0.68],
        "bl-lower-m": ["#5d4f7c", 0.72],
        "bl-ridge-r": ["#39304d", 0.56],
        "tr-top":     ["#58456c", 0.66],
        "tr-wing":    ["#3f3454", 0.56],
        "tr-bright":  ["#8c6c9e", 0.58],
        "tr-mid-l":   ["#4c3d5e", 0.66],
        "tr-side-r":  ["#362c44", 0.68],
        "tr-chip":    ["#745d8b", 0.36],
        "tr-crease":  ["#b59be0", 0.22],
      },
      particleRgb: [164, 146, 210],
    },
    export: {
      accent: "#8fe3e9", rgb: [143, 227, 233], dark: "#0c1d22",
      border: "#253944",
      headerBorder: "#243440",
      crystals: {
        "bl-outer":   ["#4a8594", 0.14],
        "bl-upper":   ["#385063", 0.64],
        "bl-sheen":   ["#4d7d8c", 0.45],
        "bl-poke":    ["#6cc3cf", 0.44],
        "bl-lower-l": ["#2c4252", 0.70],
        "bl-lower-m": ["#466878", 0.72],
        "bl-ridge-r": ["#293b47", 0.56],
        "tr-top":     ["#3e5a68", 0.68],
        "tr-wing":    ["#2f4452", 0.58],
        "tr-bright":  ["#6a888e", 0.60],
        "tr-mid-l":   ["#384e5c", 0.68],
        "tr-side-r":  ["#283740", 0.70],
        "tr-chip":    ["#578a94", 0.36],
        "tr-crease":  ["#92e2e8", 0.24],
      },
      particleRgb: [120, 198, 214],
    },
    auth: {
      accent: "#ea7da7", rgb: [234, 125, 167], dark: "#220f18",
      border: "#422737",
      headerBorder: "#3b2334",
      crystals: {
        "bl-outer":   ["#944d6e", 0.14],
        "bl-upper":   ["#583d59", 0.64],
        "bl-sheen":   ["#854e6b", 0.42],
        "bl-poke":    ["#c97296", 0.44],
        "bl-lower-l": ["#473049", 0.70],
        "bl-lower-m": ["#6c4660", 0.72],
        "bl-ridge-r": ["#3b273b", 0.56],
        "tr-top":     ["#633a50", 0.68],
        "tr-wing":    ["#462b3d", 0.58],
        "tr-bright":  ["#98546d", 0.60],
        "tr-mid-l":   ["#59364a", 0.68],
        "tr-side-r":  ["#3b2433", 0.70],
        "tr-chip":    ["#b06384", 0.36],
        "tr-crease":  ["#ee98b8", 0.24],
      },
      particleRgb: [212, 122, 158],
    },
  };

  // Geometry & left->right diagonal sweep parameters (calibrated to 144738 recording)
  const CRYSTAL_POLYS = [
    ["bl-outer",   "0,248 485,578 706,702 595,702 0,256"],
    ["bl-upper",   "0,248 378,608 0,554"],
    ["bl-sheen",   "0,248 446,564 378,608"],
    ["bl-poke",    "0,336 184,408 0,418"],
    ["bl-lower-l", "0,554 378,608 192,702 0,702"],
    ["bl-lower-m", "378,608 594,702 192,702"],
    ["bl-ridge-r", "378,608 446,564 706,702 594,702"],
    ["tr-top",     "598,0 1168,0 1168,46 774,120"],
    ["tr-wing",    "602,0 774,120 848,266 756,220"],
    ["tr-bright",  "774,120 1168,46 968,412"],
    ["tr-mid-l",   "774,120 968,412 812,262"],
    ["tr-side-r",  "1168,46 1168,388 968,412"],
    ["tr-chip",    "842,190 896,216 838,246"],
    ["tr-crease",  "602,0 774,120 792,150"],
  ];
  const WAVE_DUR = 660;
  const WAVE_FEATHER = 3.2; // crisp laser-clean diagonal edge matching recording
  const crystalLayers = document.getElementById("crystalLayers");
  let layerSeq = 0;

  function buildCrystalLayer(t) {
    const seq = ++layerSeq;
    const wrap = document.createElement("div");
    wrap.className = "crystal-layer";
    const glow = document.createElement("div");
    glow.className = "glow-wash";
    const rgb = t.rgb.join(", ");
    glow.style.background =
      `radial-gradient(62% 55% at 12% 86%, rgba(${rgb}, 0.14) 0%, transparent 65%), ` +
      `radial-gradient(56% 52% at 88% 18%, rgba(${rgb}, 0.13) 0%, transparent 68%)`;
    const polys = CRYSTAL_POLYS.map(([id, pts]) => {
      const [fill, op] = t.crystals[id];
      return `<polygon points="${pts}" fill="${fill}" fill-opacity="${op}" />`;
    }).join("");
    wrap.innerHTML =
      `<svg class="crystals" viewBox="0 0 1168 702" preserveAspectRatio="xMidYMid slice">` +
      `<defs>` +
      `<linearGradient id="efbl${seq}" x1="0%" y1="0%" x2="100%" y2="100%">` +
      `<stop offset="0%" stop-color="#ffffff" stop-opacity="0.45" />` +
      `<stop offset="65%" stop-color="#ffffff" stop-opacity="0.16" />` +
      `<stop offset="100%" stop-color="#ffffff" stop-opacity="0" />` +
      `</linearGradient>` +
      `<linearGradient id="eftr${seq}" x1="0%" y1="0%" x2="100%" y2="100%">` +
      `<stop offset="0%" stop-color="#ffffff" stop-opacity="0.35" />` +
      `<stop offset="55%" stop-color="#ffffff" stop-opacity="0.18" />` +
      `<stop offset="100%" stop-color="#ffffff" stop-opacity="0" />` +
      `</linearGradient>` +
      `</defs>` +
      polys +
      `<line x1="0" y1="248" x2="545" y2="618" stroke="url(#efbl${seq})" stroke-width="1.25" />` +
      `<line x1="0" y1="554" x2="378" y2="608" stroke="rgba(255,255,255,0.12)" stroke-width="0.9" />` +
      `<line x1="378" y1="608" x2="594" y2="702" stroke="rgba(255,255,255,0.08)" stroke-width="0.9" />` +
      `<line x1="602" y1="0" x2="875" y2="278" stroke="url(#eftr${seq})" stroke-width="1.15" />` +
      `<line x1="774" y1="120" x2="1168" y2="46" stroke="rgba(255,255,255,0.22)" stroke-width="1.1" />` +
      `<line x1="774" y1="120" x2="968" y2="412" stroke="rgba(255,255,255,0.12)" stroke-width="0.95" />` +
      `</svg>`;
    wrap.prepend(glow);
    return wrap;
  }

  let currentTab = "import";
  let state = {
    client: "",
    user: "",
    hasToken: false,
    viewerName: "",
    redirectUrl: "https://anilist.co/api/v2/oauth/pin",
    lastExportPath: "",
    lists: {
      import: null,
      export: null,
    },
  };
  let busy = false;
  let elapsedTimer = null;
  let jobStartMs = 0;

  const STATUS_LABELS_PL = {
    CURRENT: "W trakcie",
    COMPLETED: "Obejrzane",
    PAUSED: "Wstrzymane",
    DROPPED: "Porzucone",
    PLANNING: "W planach",
  };
  const STATUS_KEYS = ["CURRENT", "COMPLETED", "PAUSED", "DROPPED", "PLANNING"];
  const STATUS_PRIORITY = { COMPLETED: 5, CURRENT: 4, PAUSED: 3, DROPPED: 2, PLANNING: 1 };
  const FORMAT_LABELS_PL = {
    TV: "Serial TV",
    TV_SHORT: "Krótki TV",
    Movie: "Film",
    Special: "Odcinek specjalny",
    OVA: "OVA",
    ONA: "ONA",
    Music: "Muzyczne",
  };
  const SEASON_LABELS_PL = {
    WINTER: "Zima",
    SPRING: "Wiosna",
    SUMMER: "Lato",
    FALL: "Jesień",
  };
  const AIRING_STATUS_PL = {
    FINISHED: "Zakończone",
    RELEASING: "Emitowane",
    NOT_YET_RELEASED: "Zapowiedziane",
    CANCELLED: "Anulowane",
    HIATUS: "Zawieszone",
  };
  const SUBTABS = [
    { id: "manual", label: "Ręczna interwencja" },
    { id: "auto", label: "Automatyczne" },
    { id: "ignored", label: "Ignorowane" },
    { id: "all", label: "Wszystko" },
  ];

  const $ = (id) => document.getElementById(id);
  const topInput = $("topInput");
  const topBtn = $("topBtn");
  const stage = $("stage");

  // ===== AMBIENT DRIFTING MICRO-TRIANGLES (Canvas 60fps synced to left->right wave) =====
  const canvas = $("particlesCanvas");
  const ctx = canvas.getContext("2d");
  let particles = [];
  let waveState = {
    fromRgb: [...THEMES.import.particleRgb],
    toRgb: [...THEMES.import.particleRgb],
    start: performance.now(),
    dur: WAVE_DUR,
    edge: 120,
  };

  function resizeCanvas() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = stage.getBoundingClientRect();
    canvas.width = Math.max(1, Math.floor(rect.width * dpr));
    canvas.height = Math.max(1, Math.floor(rect.height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function initParticles() {
    particles = [];
    const seeds = [
      [0.10, 0.35, 11, true,  0.008, -0.006, 0.25],
      [0.12, 0.37, 8,  false, 0.006, -0.004, 1.3],
      [0.24, 0.20, 9,  true,  0.005,  0.003, 0.7],
      [0.37, 0.14, 13, false, -0.004, 0.005, 2.0],
      [0.42, 0.24, 7,  true,  0.004, -0.004, 0.4],
      [0.54, 0.21, 14, false, -0.003, 0.004, 1.7],
      [0.31, 0.62, 10, false, 0.005, -0.006, 2.4],
      [0.53, 0.74, 11, true,  -0.004, -0.005, 0.9],
      [0.64, 0.62, 13, false, 0.003, -0.004, 1.1],
      [0.73, 0.72, 12, false, -0.005, -0.003, 2.9],
      [0.82, 0.78, 9,  true,  -0.003, -0.005, 0.3],
      [0.91, 0.69, 10, false, -0.004, -0.004, 1.9],
      [0.68, 0.36, 7,  true,  0.003,  0.004, 0.6],
    ];
    for (const [x, y, sz, filled, vx, vy, rot] of seeds) {
      particles.push({ x, y, sz, filled, vx, vy, rot, vr: (Math.random() - 0.5) * 0.18, alpha: filled ? 0.16 : 0.20 });
    }
  }

  let lastTs = performance.now();
  function drawParticles(now) {
    const dt = Math.min(0.05, (now - lastTs) / 1000);
    lastTs = now;
    const w = stage.clientWidth || 1168;
    const h = stage.clientHeight || 702;
    ctx.clearRect(0, 0, w, h);

    for (const p of particles) {
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.rot += p.vr * dt;
      if (p.x < -0.04) p.x = 1.04;
      if (p.x > 1.04)  p.x = -0.04;
      if (p.y < -0.05) p.y = 1.05;
      if (p.y > 1.05)  p.y = -0.05;

      // Always sweep LEFT -> RIGHT (76deg: bottom-left first, top-right last) matching the crystal wipe
      const pos = (p.x * 0.90 + (1 - p.y) * 0.10) * 100;
      const t = Math.max(0, Math.min(1, (waveState.edge - (pos - WAVE_FEATHER)) / (WAVE_FEATHER * 2)));
      const e = t * t * (3 - 2 * t);
      const r = Math.round(waveState.fromRgb[0] + (waveState.toRgb[0] - waveState.fromRgb[0]) * e);
      const g = Math.round(waveState.fromRgb[1] + (waveState.toRgb[1] - waveState.fromRgb[1]) * e);
      const b = Math.round(waveState.fromRgb[2] + (waveState.toRgb[2] - waveState.fromRgb[2]) * e);

      ctx.save();
      ctx.translate(p.x * w, p.y * h);
      ctx.rotate(p.rot);
      ctx.beginPath();
      const s = p.sz;
      ctx.moveTo(0, -s * 0.9);
      ctx.lineTo(s * 0.85, s * 0.65);
      ctx.lineTo(-s * 0.85, s * 0.65);
      ctx.closePath();
      if (p.filled) {
        ctx.fillStyle = `rgba(${r},${g},${b},${p.alpha})`;
        ctx.fill();
      } else {
        ctx.strokeStyle = `rgba(${r},${g},${b},${p.alpha + 0.04})`;
        ctx.lineWidth = 1;
        ctx.stroke();
      }
      ctx.restore();
    }
    requestAnimationFrame(drawParticles);
  }

  // ===== APPLY THEME WITH ALWAYS-LEFT-TO-RIGHT CRYSTAL WIPE =====
  function applyTheme(tabKey, instant = false) {
    const prevTheme = THEMES[currentTab];
    const t = THEMES[tabKey];
    const root = document.documentElement.style;

    root.setProperty("--accent", t.accent);
    root.setProperty("--accent-rgb", t.rgb.join(", "));
    root.setProperty("--accent-dark", t.dark);
    root.setProperty("--canvas-border", t.border);
    root.setProperty("--header-border", t.headerBorder);

    const layer = buildCrystalLayer(t);
    if (instant) {
      crystalLayers.innerHTML = "";
      crystalLayers.appendChild(layer);
      waveState = {
        fromRgb: [...t.particleRgb],
        toRgb: [...t.particleRgb],
        start: performance.now(),
        dur: WAVE_DUR,
        edge: 120,
      };
      return;
    }

    // Start masked off-screen on the left; sweep cleanly LEFT -> RIGHT (76deg: bottom-left leads, top-right last)
    const startEdge = -16;
    const endEdge = 118;
    const initMask = `linear-gradient(76deg, #000 ${startEdge - WAVE_FEATHER}%, transparent ${startEdge + WAVE_FEATHER}%)`;
    layer.style.webkitMaskImage = initMask;
    layer.style.maskImage = initMask;
    crystalLayers.appendChild(layer);

    while (crystalLayers.children.length > 4) {
      crystalLayers.firstElementChild.remove();
    }

    const t0 = performance.now();
    waveState = {
      fromRgb: [...prevTheme.particleRgb],
      toRgb: [...t.particleRgb],
      start: t0,
      dur: WAVE_DUR,
      edge: startEdge,
    };

    const easeInOutQuad = (x) => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2);
    const step = (now) => {
      if (!layer.isConnected) return;
      const p = Math.min(1, (now - t0) / WAVE_DUR);
      const e = easeInOutQuad(p);
      const edge = startEdge + (endEdge - startEdge) * e;
      if (layer === crystalLayers.lastElementChild) {
        waveState.edge = edge;
      }
      if (p < 1) {
        const m = `linear-gradient(76deg, #000 ${edge - WAVE_FEATHER}%, transparent ${edge + WAVE_FEATHER}%)`;
        layer.style.webkitMaskImage = m;
        layer.style.maskImage = m;
        requestAnimationFrame(step);
      } else {
        layer.style.webkitMaskImage = "none";
        layer.style.maskImage = "none";
        while (layer.previousElementSibling) {
          layer.previousElementSibling.remove();
        }
        if (layer === crystalLayers.lastElementChild) {
          waveState.fromRgb = [...t.particleRgb];
          waveState.edge = 120;
        }
      }
    };
    requestAnimationFrame(step);
  }

  function switchTab(tabKey, instant = false) {
    if (!THEMES[tabKey]) return;
    if (!instant && tabKey === currentTab) return;
    applyTheme(tabKey, instant);
    currentTab = tabKey;

    document.querySelectorAll(".tab").forEach((el) => {
      el.classList.toggle("active", el.dataset.tab === tabKey);
    });
    document.querySelectorAll(".page").forEach((el) => {
      el.classList.toggle("active", el.id === `page-${tabKey}`);
    });

    syncTopBar();
  }

  function updateTopBtnText() {
    if (currentTab === "import") {
      const imp = state.lists.import;
      const typed = topInput.value.trim();
      const loadedVal = imp ? (imp.displayPath || imp.sourcePath || imp.sourceName || "") : "";
      if (typed && (!imp || typed !== loadedVal)) {
        topBtn.textContent = "Wczytaj";
        topBtn.classList.toggle("ready", !busy);
        topBtn.disabled = busy;
      } else if (imp) {
        topBtn.textContent = "Importuj";
        topBtn.classList.toggle("ready", Boolean(state.hasToken && !busy));
        topBtn.disabled = busy;
      } else {
        topBtn.textContent = "Wybierz";
        topBtn.classList.toggle("ready", !busy);
        topBtn.disabled = busy;
      }
    } else if (currentTab === "export") {
      const exp = state.lists.export;
      const typed = topInput.value.trim();
      const loadedVal = exp ? (exp.displayPath || exp.sourcePath || exp.sourceName || "") : "";
      if (typed && (!exp || typed !== loadedVal)) {
        topBtn.textContent = "Wczytaj";
      } else if (exp) {
        topBtn.textContent = "Eksportuj";
      } else {
        topBtn.textContent = "Wybierz XML";
      }
      topBtn.classList.toggle("ready", !busy);
      topBtn.disabled = busy;
    } else {
      topBtn.textContent = "Zaloguj";
      const ready = Boolean(topInput.value.trim() && !busy);
      topBtn.classList.toggle("ready", ready);
      topBtn.disabled = busy || !ready;
    }
  }

  function syncTopBar() {
    if (currentTab === "import") {
      const imp = state.lists.import;
      topInput.placeholder = "Wybierz lub upuść plik XML z ShindenToAniList";
      topInput.value = imp ? (imp.displayPath || imp.sourcePath || imp.sourceName || "") : "";
    } else if (currentTab === "export") {
      const exp = state.lists.export;
      topInput.placeholder = "Wybierz/upuść plik XML albo wpisz nick AniList";
      topInput.value = exp ? (exp.displayPath || exp.sourcePath || exp.sourceName || "") : (state.user || "");
    } else {
      topInput.placeholder = "Client ID aplikacji AniList";
      topInput.value = state.client || "";
    }
    updateTopBtnText();
  }

  function renderAuthState() {
    const badge = $("statusBadge");
    const statusText = $("statusText");
    const authPill = $("authStatePill");
    const logoutBtn = $("logoutBtn");
    const quickChip = $("quickExportChip");
    const importNote = $("importAuthNote");

    if (state.hasToken) {
      const label = state.viewerName ? `Połączono: ${state.viewerName}` : "Połączono z AniList";
      statusText.textContent = label;
      badge.classList.remove("warn");
      authPill.textContent = label;
      authPill.classList.add("ok");
      logoutBtn.classList.remove("hidden");
      if (state.viewerName) {
        quickChip.textContent = `Wczytaj moje konto (${state.viewerName})`;
        quickChip.classList.remove("hidden");
      } else {
        quickChip.classList.add("hidden");
      }
      if (importNote) {
        importNote.textContent = "Połączenie aktywne. Import zaktualizuje listę na Twoim profilu AniList.";
        importNote.classList.remove("warn");
      }
    } else {
      statusText.textContent = "Gotowy · odczyt i eksport XML działają bez logowania";
      badge.classList.remove("warn");
      authPill.textContent = "Niezalogowano";
      authPill.classList.remove("ok");
      logoutBtn.classList.add("hidden");
      quickChip.classList.add("hidden");
      if (importNote) {
        importNote.textContent = "Do zapisu na koncie AniList zaloguj się w zakładce Połączenie (eksport działa od razu).";
        importNote.classList.add("warn");
      }
    }
    syncTopBar();
  }

  function cloneOriginals(items) {
    return items.map((it) => ({ ...it, _orig: { ...it } }));
  }

  function computeMergedItems(items) {
    const merged = [];
    const byMal = new Map();
    for (const item of items) {
      if (!item.malId) {
        merged.push(item);
        continue;
      }
      const existingIdx = byMal.get(item.malId);
      if (existingIdx === undefined) {
        byMal.set(item.malId, merged.length);
        merged.push(item);
        continue;
      }
      const cur = merged[existingIdx];
      const rank = (it) => [
        it.ignored ? 0 : 1,
        it.matchMethod === "manual" ? 1 : 0,
        STATUS_PRIORITY[it.status] || 0,
        it.progress || 0,
        it.score || 0,
        it.finishDate && it.finishDate !== "0000-00-00" ? 1 : 0,
      ];
      const a = rank(cur);
      const b = rank(item);
      let bWins = false;
      for (let i = 0; i < a.length; i++) {
        if (b[i] !== a[i]) {
          bWins = b[i] > a[i];
          break;
        }
      }
      if (bWins) {
        merged[existingIdx] = item;
      }
    }
    return merged;
  }

  function needsReviewItem(it) {
    return !it.ignored && (!it.matched || !it.malId || it.matchState === "review");
  }

  function hasManualChanges(data) {
    if (!data || !data.items) return false;
    return data.items.some((it) => it.ignored || it.matchMethod === "manual");
  }

  function isEntryModified(it) {
    return Boolean(it && (it.ignored || it.matchMethod === "manual"));
  }

  function makePill(cls, txt) {
    const el = document.createElement("span");
    el.className = `meta-pill ${cls}`;
    el.textContent = txt;
    return el;
  }

  function airingPillClass(raw) {
    if (raw === "FINISHED") return "airing-fin";
    if (raw === "RELEASING") return "airing-rel";
    return "airing-plan";
  }

  function mountWorkspaceShell(viewKey) {
    const pfx = viewKey === "import" ? "import" : "export";
    const host = $(`${pfx}Preview`);
    const subTabsHtml = SUBTABS.map(
      (t) => `<button class="ws-subtab" data-subtab="${t.id}" type="button"><span>${t.label}</span><span class="ws-subtab-cnt">0</span></button>`
    ).join("");
    const statusOpts = `<option value="ALL">Status: Wszystkie</option>` +
      STATUS_KEYS.map((k) => `<option value="${k}">${STATUS_LABELS_PL[k]}</option>`).join("");

    const rightActionsHtml = viewKey === "export"
      ? `
        <div id="exportSavedBanner" class="export-saved-pill hidden">
          <span id="exportSavedText">Zapisano</span>
          <button id="openExportFolderBtn" class="link-btn" style="color:#9ee38e;" type="button">Pokaż w folderze</button>
        </div>
        <select id="exportFormatSelect" class="format-select" style="height:34px;" title="Format pliku wyjściowego">
          <option value="xml_full">Pełny XML (AniList / MAL)</option>
          <option value="xml_num">XML z kodami statusów (1–6)</option>
          <option value="json">JSON (AniList / lista)</option>
        </select>
        <button id="doExportBtn" class="btn btn-primary" style="padding:8px 20px;" type="button">Eksport</button>
      `
      : `
        <div id="importAuthNote" class="inline-hint" style="margin-top:0; max-width:340px;"></div>
        <button id="sendToExportBtn" class="btn btn-ghost" style="padding:8px 14px;" type="button">Otwórz w Eksporcie</button>
        <button id="startImportBtn" class="btn btn-primary" style="padding:8px 18px;" type="button">Importuj do AniList</button>
      `;

    host.innerHTML = `
      <div class="ws-subbar">
        <div id="${pfx}Subtabs" class="ws-subtabs">${subTabsHtml}</div>
        <div class="ws-sub-mid">
          <button id="${pfx}GuideBtn" class="ws-guide-btn" type="button" title="Instrukcja i skróty klawiszowe">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M2 4h7a3 3 0 013 3v13a2 2 0 00-2-2H2z"/><path d="M22 4h-7a3 3 0 00-3 3v13a2 2 0 012-2h8z"/></svg>
            Poradnik
          </button>
          <select id="${pfx}StatusSelect" class="ws-mini-select" title="Filtruj według statusu">${statusOpts}</select>
          <label id="${pfx}MergeWrap" class="merge-toggle hidden" style="height:31px;">
            <input id="${pfx}MergeChk" type="checkbox" checked />
            <span id="${pfx}MergeText">Scal duplikaty</span>
          </label>
          <input id="${pfx}SearchInput" class="ws-mini-filter" type="text" placeholder="Filtruj listę..." autocomplete="off" />
        </div>
        <div class="ws-sub-right">
          <button id="${pfx}PickOtherBtn" class="btn btn-ghost" style="height:31px; padding:0 11px; font-size:12px;" type="button">${viewKey === "import" ? "Zmień plik" : "Wczytaj XML"}</button>
          <button id="${pfx}ClearListBtn" class="ws-clear-btn" type="button" title="Resetuj poprawki lub zamknij listę">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 103-6.7L3 8"/><polyline points="3 3 3 8 8 8"/></svg>
            Wyczyść listę
          </button>
        </div>
      </div>

      <div class="ws-split">
        <div class="ws-left">
          <div class="ws-left-meta">
            <span id="${pfx}SourceTitle" class="ws-left-meta-title">Lista</span>
            <span id="${pfx}ListCountMeta">0 pozycji</span>
          </div>
          <div id="${pfx}EntryList" class="ws-entry-list"></div>
        </div>

        <div class="ws-right">
          <div class="ws-cand-search-row">
            <input id="${pfx}CandSearchInput" class="ws-cand-input" type="text" placeholder="Szukaj anime w AniList (tytuł, MAL ID lub AniList ID)..." autocomplete="off" />
            <button id="${pfx}ResetEntryBtn" class="ws-icon-btn" type="button" title="Przywróć automatyczne dopasowanie">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 103-6.7L3 8"/><polyline points="3 3 3 8 8 8"/></svg>
            </button>
            <button id="${pfx}IgnoreEntryBtn" class="ws-icon-btn" type="button" title="Ignoruj / przywróć ten wpis w eksporcie">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><line x1="5.6" y1="5.6" x2="18.4" y2="18.4"/></svg>
            </button>
          </div>
          <div class="ws-results-head">
            <span>WYNIKI WYSZUKIWANIA</span>
            <span id="${pfx}CandStatusText" style="text-transform:none; letter-spacing:0; font-weight:600;">Gotowe</span>
          </div>
          <div id="${pfx}CandResultsBox" class="ws-results-box"></div>
          <div class="ws-details">
            <div class="ws-details-cap">Tytuł</div>
            <div class="ws-details-head">
              <div id="${pfx}DetailsTitle" class="ws-details-title">—</div>
              <div id="${pfx}DetailsIds" class="ws-details-ids"></div>
            </div>
            <div class="ws-details-body">
              <div id="${pfx}DetailsPoster" class="ws-poster">?</div>
              <div id="${pfx}DetailsGrid" class="ws-detail-grid"></div>
            </div>
          </div>
        </div>
      </div>

      <footer class="ws-statusbar">
        <div id="${pfx}StatusBadges" class="ws-badges"></div>
        <div class="ws-status-actions">${rightActionsHtml}</div>
      </footer>
    `;

    host.querySelectorAll(".ws-subtab").forEach((btn) => {
      btn.addEventListener("click", () => {
        const d = state.lists[viewKey];
        if (!d) return;
        d.subTab = btn.dataset.subtab;
        d.focusPane = "list";
        renderListView(viewKey);
      });
    });

    $(`${pfx}GuideBtn`).addEventListener("click", openHelpModal);
    $(`${pfx}StatusSelect`).addEventListener("change", (e) => {
      const d = state.lists[viewKey];
      if (!d) return;
      d.filterStatus = e.target.value;
      renderListView(viewKey);
    });
    $(`${pfx}MergeChk`).addEventListener("change", (e) => {
      const d = state.lists[viewKey];
      if (!d) return;
      d.mergeDuplicates = e.target.checked;
      renderListView(viewKey);
    });
    $(`${pfx}SearchInput`).addEventListener("input", (e) => {
      const d = state.lists[viewKey];
      if (!d) return;
      d.search = e.target.value;
      renderListView(viewKey);
    });
    $(`${pfx}PickOtherBtn`).addEventListener("click", () => handlePickXml(viewKey));
    $(`${pfx}ClearListBtn`).addEventListener("click", () => openClearListConfirm(viewKey));

    const candInput = $(`${pfx}CandSearchInput`);
    let candDebounce = null;
    candInput.addEventListener("input", () => {
      const d = state.lists[viewKey];
      if (!d || d.selectedIdx === null) return;
      d.candQueries[d.selectedIdx] = candInput.value;
      clearTimeout(candDebounce);
      const q = candInput.value.trim();
      if (!q) return;
      candDebounce = setTimeout(() => runCandidateSearch(viewKey, d.selectedIdx, q, false), 340);
    });
    candInput.addEventListener("keydown", (e) => {
      const d = state.lists[viewKey];
      if (!d) return;
      if (e.key === "Enter" && !e.ctrlKey) {
        e.preventDefault();
        clearTimeout(candDebounce);
        const q = candInput.value.trim();
        if (q && d.selectedIdx !== null) runCandidateSearch(viewKey, d.selectedIdx, q, true);
      } else if (e.key === "Enter" && e.ctrlKey) {
        e.preventDefault();
        assignHighlightedCandidate(viewKey, true);
      } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        moveCandidateSelection(viewKey, e.key === "ArrowDown" ? 1 : -1);
      }
    });
    $(`${pfx}ResetEntryBtn`).addEventListener("click", () => resetSelectedEntry(viewKey));
    $(`${pfx}IgnoreEntryBtn`).addEventListener("click", () => toggleIgnoreSelectedEntry(viewKey));

    if (viewKey === "import") {
      $("startImportBtn").addEventListener("click", handleStartImport);
      $("sendToExportBtn").addEventListener("click", () => {
        const imp = state.lists.import;
        if (!imp) return;
        state.lists.export = {
          ...imp,
          items: imp.items.map((it) => ({ ...it, _orig: it._orig ? { ...it._orig } : { ...it } })),
          candQueries: { ...imp.candQueries },
          candResults: { ...imp.candResults },
          filterStatus: "ALL",
          search: "",
        };
        $("exportSearchInput").value = "";
        $("exportSavedBanner").classList.add("hidden");
        switchTab("export");
        renderListView("export");
      });
    } else {
      $("doExportBtn").addEventListener("click", handleExportButtonClick);
      $("openExportFolderBtn").addEventListener("click", () => {
        if (state.lastExportPath) apiCall("open_in_explorer", state.lastExportPath);
      });
    }
  }

  function getActiveItems(data) {
    return (data.mergeDuplicates && data.duplicateCount > 0)
      ? computeMergedItems(data.items)
      : data.items;
  }

  function getFilteredItems(data, activeItems) {
    const sub = data.subTab || "all";
    const q = (data.search || "").trim().toLowerCase();
    return activeItems.filter((it) => {
      if (sub === "manual" && !(needsReviewItem(it) || (!it.ignored && it.matchMethod === "manual"))) return false;
      if (sub === "auto" && !(!it.ignored && it.matched && it.malId && it.matchMethod !== "manual" && it.matchState !== "review")) return false;
      if (sub === "ignored" && !it.ignored) return false;
      if (data.filterStatus !== "ALL" && it.status !== data.filterStatus) return false;
      if (!q) return true;
      return (
        (it.title || "").toLowerCase().includes(q) ||
        (it.xmlTitle || "").toLowerCase().includes(q) ||
        String(it.malId || "").includes(q) ||
        String(it.anilistId || "").includes(q)
      );
    });
  }

  function itemToCandidate(it) {
    return {
      anilistId: it.anilistId,
      malId: it.malId,
      title: it.title,
      seriesType: it.seriesType,
      episodes: it.episodes,
      duration: it.duration,
      airingStatus: it.airingStatus,
      airingStatusPl: AIRING_STATUS_PL[it.airingStatus] || "",
      season: it.season,
      seasonPl: SEASON_LABELS_PL[it.season] || "",
      year: it.year,
      airDateLabel: it.airDateLabel,
      cover: it.cover,
      coverLarge: it.coverLarge || it.cover,
      coverColor: it.coverColor,
      matchScore: it.matchScore || (it.matched ? 100 : 0),
    };
  }

  function getVisibleCandidates(data, selectedItem) {
    if (!selectedItem) return [];
    const q = (data.candQueries[selectedItem.index] !== undefined
      ? data.candQueries[selectedItem.index]
      : (selectedItem.xmlTitle || selectedItem.title || "")
    ).trim().toLowerCase();
    const fetched = data.candResults[q] || [];
    const list = [];
    const seen = new Set();
    if (selectedItem.matched && selectedItem.anilistId) {
      list.push(itemToCandidate(selectedItem));
      seen.add(selectedItem.anilistId);
    }
    for (const c of fetched) {
      if (c && c.anilistId && !seen.has(c.anilistId)) {
        seen.add(c.anilistId);
        list.push(c);
      }
    }
    return list;
  }

  let autoSearchTimer = null;
  function selectEntry(viewKey, itemIndex, shouldFocus = false) {
    const data = state.lists[viewKey];
    if (!data) return;
    data.selectedIdx = itemIndex;
    data.candActiveIdx = 0;
    const activeItems = getActiveItems(data);
    const selectedItem = activeItems.find((it) => it.index === itemIndex) || null;
    renderListView(viewKey);

    if (shouldFocus) {
      const pfx = viewKey === "import" ? "import" : "export";
      const row = $(`${pfx}EntryList`).querySelector(`[data-idx="${itemIndex}"]`);
      if (row) row.scrollIntoView({ block: "nearest" });
    }

    if (selectedItem) {
      const q = (data.candQueries[selectedItem.index] !== undefined
        ? data.candQueries[selectedItem.index]
        : (selectedItem.xmlTitle || selectedItem.title || "")
      ).trim();
      const isPlaceholder = /^(Anime MAL #\d+|Pozycja #\d+)$/i.test(q);
      if (q && !isPlaceholder && data.candResults[q.toLowerCase()] === undefined) {
        clearTimeout(autoSearchTimer);
        autoSearchTimer = setTimeout(() => {
          runCandidateSearch(viewKey, selectedItem.index, q, false);
        }, needsReviewItem(selectedItem) ? 80 : 240);
      }
    }
  }

  async function runCandidateSearch(viewKey, itemIndex, query, explicit = false) {
    const data = state.lists[viewKey];
    if (!data) return;
    const q = (query || "").trim();
    const pfx = viewKey === "import" ? "import" : "export";
    if (!q) return;
    const key = q.toLowerCase();
    if (!explicit && data.candResults[key] !== undefined) {
      renderRightPane(viewKey);
      return;
    }

    const activeItems = getActiveItems(data);
    const srcItem = activeItems.find((it) => it.index === itemIndex) || {};
    data.candLoading = true;
    const statusEl = $(`${pfx}CandStatusText`);
    if (statusEl) statusEl.textContent = "Szukam w AniList...";

    const res = await apiCall("search_anilist_candidates", q, srcItem);
    data.candLoading = false;
    if (!res || !res.ok) {
      if (statusEl) statusEl.textContent = res ? `Błąd: ${res.error}` : "Błąd wyszukiwania";
      return;
    }
    data.candResults[key] = res.candidates || [];
    if (data.selectedIdx === itemIndex) {
      data.candActiveIdx = 0;
      renderRightPane(viewKey);
    }
  }

  function assignCandidate(viewKey, itemIndex, cand, advanceNext = false) {
    const data = state.lists[viewKey];
    if (!data || !cand) return;
    const rawItem = data.items.find((it) => it.index === itemIndex);
    if (!rawItem) return;
    if (!rawItem._orig) rawItem._orig = { ...rawItem };

    if (cand.title) rawItem.title = cand.title;
    if (cand.anilistId) rawItem.anilistId = cand.anilistId;
    if (cand.malId) rawItem.malId = cand.malId;
    if (cand.seriesType) rawItem.seriesType = cand.seriesType;
    if (cand.episodes !== undefined) rawItem.episodes = cand.episodes || 0;
    if (cand.duration !== undefined) rawItem.duration = cand.duration || 0;
    if (cand.airingStatus !== undefined) rawItem.airingStatus = cand.airingStatus || "";
    if (cand.season !== undefined) rawItem.season = cand.season || "";
    if (cand.year !== undefined) rawItem.year = cand.year;
    if (cand.airDateLabel !== undefined) rawItem.airDateLabel = cand.airDateLabel || "";
    if (cand.cover !== undefined) rawItem.cover = cand.cover || "";
    if (cand.coverLarge !== undefined) rawItem.coverLarge = cand.coverLarge || cand.cover || "";
    if (cand.coverColor !== undefined) rawItem.coverColor = cand.coverColor || "";

    rawItem.matched = true;
    rawItem.matchScore = cand.matchScore || 100;
    rawItem.matchState = "manual";
    rawItem.matchMethod = "manual";
    rawItem.ignored = false;

    if (advanceNext) {
      const activeItems = getActiveItems(data);
      const reviewList = activeItems.filter((it) => needsReviewItem(it) && it.index !== itemIndex);
      if (reviewList.length > 0) {
        data.subTab = "manual";
        selectEntry(viewKey, reviewList[0].index, true);
        return;
      }
    }
    renderListView(viewKey);
  }

  function assignHighlightedCandidate(viewKey, advanceNext = false) {
    const data = state.lists[viewKey];
    if (!data || data.selectedIdx === null) return;
    const activeItems = getActiveItems(data);
    const selectedItem = activeItems.find((it) => it.index === data.selectedIdx);
    const cands = getVisibleCandidates(data, selectedItem);
    const cand = cands[data.candActiveIdx] || cands[0];
    if (cand) assignCandidate(viewKey, data.selectedIdx, cand, advanceNext);
  }

  function moveCandidateSelection(viewKey, delta) {
    const data = state.lists[viewKey];
    if (!data || data.selectedIdx === null) return;
    const activeItems = getActiveItems(data);
    const selectedItem = activeItems.find((it) => it.index === data.selectedIdx);
    const cands = getVisibleCandidates(data, selectedItem);
    if (!cands.length) return;
    data.candActiveIdx = Math.max(0, Math.min(cands.length - 1, (data.candActiveIdx || 0) + delta));
    renderRightPane(viewKey);
  }

  function resetSelectedEntry(viewKey) {
    const data = state.lists[viewKey];
    if (!data || data.selectedIdx === null) return;
    const rawItem = data.items.find((it) => it.index === data.selectedIdx);
    if (!rawItem || !rawItem._orig) return;
    const orig = rawItem._orig;
    Object.keys(orig).forEach((k) => {
      if (k !== "_orig") rawItem[k] = orig[k];
    });
    delete data.candQueries[rawItem.index];
    renderListView(viewKey);
    toast("info", "Przywrócono wpis", rawItem.title || `Pozycja #${rawItem.index}`);
  }

  function toggleIgnoreSelectedEntry(viewKey) {
    const data = state.lists[viewKey];
    if (!data || data.selectedIdx === null) return;
    const rawItem = data.items.find((it) => it.index === data.selectedIdx);
    if (!rawItem) return;
    if (!rawItem._orig) rawItem._orig = { ...rawItem };
    rawItem.ignored = !rawItem.ignored;
    renderListView(viewKey);
  }

  function renderRightPane(viewKey) {
    const data = state.lists[viewKey];
    if (!data) return;
    const pfx = viewKey === "import" ? "import" : "export";
    const activeItems = getActiveItems(data);
    const selectedItem = activeItems.find((it) => it.index === data.selectedIdx) || null;

    const candInput = $(`${pfx}CandSearchInput`);
    const resetBtn = $(`${pfx}ResetEntryBtn`);
    const ignoreBtn = $(`${pfx}IgnoreEntryBtn`);
    const statusEl = $(`${pfx}CandStatusText`);
    const box = $(`${pfx}CandResultsBox`);
    const detTitle = $(`${pfx}DetailsTitle`);
    const detIds = $(`${pfx}DetailsIds`);
    const detPoster = $(`${pfx}DetailsPoster`);
    const detGrid = $(`${pfx}DetailsGrid`);

    box.innerHTML = "";
    detGrid.innerHTML = "";

    if (!selectedItem) {
      candInput.value = "";
      candInput.disabled = true;
      resetBtn.disabled = true;
      ignoreBtn.disabled = true;
      ignoreBtn.classList.remove("active");
      statusEl.textContent = "Brak zaznaczenia";
      detTitle.textContent = "Wybierz anime z listy po lewej";
      detIds.textContent = "";
      detPoster.textContent = "?";
      return;
    }

    candInput.disabled = false;
    const queryVal = data.candQueries[selectedItem.index] !== undefined
      ? data.candQueries[selectedItem.index]
      : (selectedItem.xmlTitle || selectedItem.title || "");
    if (document.activeElement !== candInput) {
      candInput.value = queryVal;
    }
    resetBtn.disabled = !isEntryModified(selectedItem);
    ignoreBtn.disabled = false;
    ignoreBtn.classList.toggle("active", Boolean(selectedItem.ignored));

    // Used AniList IDs by other entries (duplicate match warning)
    const usedAniByOther = new Set();
    for (const it of activeItems) {
      if (!it.ignored && it.anilistId && it.index !== selectedItem.index) {
        usedAniByOther.add(it.anilistId);
      }
    }

    const cands = getVisibleCandidates(data, selectedItem);
    if (data.candLoading) {
      statusEl.textContent = "Szukam w AniList...";
    } else if (cands.length) {
      statusEl.textContent = `Wyników: ${cands.length}`;
    } else {
      statusEl.textContent = "Wpisz tytuł i naciśnij Enter";
    }

    if (!cands.length) {
      const empty = document.createElement("div");
      empty.className = "anime-empty";
      empty.textContent = data.candLoading
        ? "Pobieranie kandydatów z AniList..."
        : "Brak wyników. Wpisz inny tytuł, MAL ID lub AniList ID powyżej i naciśnij Enter.";
      box.appendChild(empty);
    } else {
      const frag = document.createDocumentFragment();
      cands.forEach((cand, idx) => {
        const card = document.createElement("button");
        card.type = "button";
        const isMatchedCand = Boolean(selectedItem.matched && selectedItem.anilistId && cand.anilistId === selectedItem.anilistId);
        const isKbdActive = data.focusPane === "results" && idx === (data.candActiveIdx || 0);
        const isUsedElsewhere = Boolean(cand.anilistId && usedAniByOther.has(cand.anilistId) && !isMatchedCand);

        card.className = `ws-cand-card${isMatchedCand || isKbdActive ? " selected" : ""}${isUsedElsewhere ? " duplicate-used" : ""}`;
        card.addEventListener("click", () => {
          data.focusPane = "results";
          data.candActiveIdx = idx;
          assignCandidate(viewKey, selectedItem.index, cand, false);
        });

        const top = document.createElement("div");
        top.className = "ws-cand-top";
        const t = document.createElement("div");
        t.className = "ws-cand-title";
        t.textContent = cand.title || `AniList #${cand.anilistId}`;
        const sc = document.createElement("div");
        sc.className = "ws-cand-score";
        sc.textContent = `${cand.matchScore ?? 0}%`;
        top.appendChild(t);
        top.appendChild(sc);

        const bot = document.createElement("div");
        bot.className = "ws-cand-bottom";
        const pills = document.createElement("div");
        pills.className = "ws-pills";
        pills.style.marginTop = "0";
        if (cand.year) pills.appendChild(makePill("date", String(cand.year)));
        if (cand.seasonPl) pills.appendChild(makePill("season", cand.seasonPl));
        if (cand.seriesType) pills.appendChild(makePill("format", FORMAT_LABELS_PL[cand.seriesType] || cand.seriesType));
        if (cand.airingStatusPl) pills.appendChild(makePill(airingPillClass(cand.airingStatus), cand.airingStatusPl));
        if (isUsedElsewhere) pills.appendChild(makePill("airing-plan", "Już na liście"));

        const ep = document.createElement("div");
        ep.className = "ws-cand-ep";
        ep.textContent = cand.episodes > 0 ? `${cand.episodes} odc.` : "Brak odc.";
        bot.appendChild(pills);
        bot.appendChild(ep);

        card.appendChild(top);
        card.appendChild(bot);
        frag.appendChild(card);
      });
      box.appendChild(frag);
    }

    // Details card (uses highlighted candidate if browsing results, else selectedItem)
    const preview = (data.focusPane === "results" && cands[data.candActiveIdx]) ? cands[data.candActiveIdx] : selectedItem;
    detTitle.textContent = preview.title || `MAL #${preview.malId || selectedItem.index}`;
    const idParts = [];
    if (preview.malId) idParts.push(`MAL #${preview.malId}`);
    if (preview.anilistId) idParts.push(`AniList #${preview.anilistId}`);
    detIds.textContent = idParts.join(" · ") || "Brak ID";

    detPoster.innerHTML = "";
    const posterUrl = preview.coverLarge || preview.cover;
    if (posterUrl) {
      const img = document.createElement("img");
      img.src = posterUrl;
      img.alt = preview.title || "";
      img.onerror = () => { detPoster.textContent = "#"; };
      detPoster.appendChild(img);
    } else {
      detPoster.textContent = preview.malId ? "#" : "?";
    }

    const boxes = [
      ["Rok", preview.year ? String(preview.year) : "—", ""],
      ["Typ", FORMAT_LABELS_PL[preview.seriesType] || preview.seriesType || "—", ""],
      ["Status", AIRING_STATUS_PL[preview.airingStatus] || "—", preview.airingStatus === "FINISHED" ? "ok" : (preview.airingStatus === "RELEASING" ? "cyan" : "warn")],
      ["Sezon", SEASON_LABELS_PL[preview.season] || preview.seasonPl || "—", "cyan"],
      ["Liczba odcinków", preview.episodes > 0 ? String(preview.episodes) : "—", ""],
      ["Czas odcinka", preview.duration > 0 ? `${preview.duration} min` : "—", ""],
    ];
    for (const [k, v, cls] of boxes) {
      const boxEl = document.createElement("div");
      boxEl.className = "ws-detail-box";
      const kEl = document.createElement("div");
      kEl.className = "ws-detail-k";
      kEl.textContent = k;
      const vEl = document.createElement("div");
      vEl.className = `ws-detail-v${cls ? " " + cls : ""}`;
      vEl.textContent = v;
      boxEl.appendChild(kEl);
      boxEl.appendChild(vEl);
      detGrid.appendChild(boxEl);
    }
  }

  function renderListView(viewKey) {
    const data = state.lists[viewKey];
    const pfx = viewKey === "import" ? "import" : "export";
    const pageEl = $(`page-${pfx}`);
    const idleEl = $(`${pfx}Idle`);
    const prevEl = $(`${pfx}Preview`);

    if (!data) {
      prevEl.classList.add("hidden");
      pageEl.classList.remove("workspace-active");
      idleEl.classList.remove("hidden");
      if (viewKey === "import") $("importDone").classList.add("hidden");
      syncTopBar();
      return;
    }

    idleEl.classList.add("hidden");
    if (viewKey === "import") $("importDone").classList.add("hidden");
    pageEl.classList.add("workspace-active");
    prevEl.classList.remove("hidden");

    const activeItems = getActiveItems(data);
    const tabCounts = {
      manual: activeItems.filter((it) => needsReviewItem(it) || (!it.ignored && it.matchMethod === "manual")).length,
      auto: activeItems.filter((it) => !it.ignored && it.matched && it.malId && it.matchMethod !== "manual" && it.matchState !== "review").length,
      ignored: activeItems.filter((it) => Boolean(it.ignored)).length,
      all: activeItems.length,
    };

    if (!data.subTab) {
      data.subTab = tabCounts.manual > 0 ? "manual" : "all";
    }

    $(`${pfx}Subtabs`).querySelectorAll(".ws-subtab").forEach((btn) => {
      const id = btn.dataset.subtab;
      btn.classList.toggle("active", id === data.subTab);
      const cntEl = btn.querySelector(".ws-subtab-cnt");
      if (cntEl) cntEl.textContent = String(tabCounts[id] ?? 0);
    });

    const mergeWrap = $(`${pfx}MergeWrap`);
    const mergeChk = $(`${pfx}MergeChk`);
    const mergeText = $(`${pfx}MergeText`);
    if (data.duplicateCount > 0) {
      mergeWrap.classList.remove("hidden");
      mergeChk.checked = Boolean(data.mergeDuplicates);
      mergeText.textContent = `Scal (${data.duplicateCount})`;
    } else {
      mergeWrap.classList.add("hidden");
    }
    $(`${pfx}StatusSelect`).value = data.filterStatus || "ALL";

    const filtered = getFilteredItems(data, activeItems);
    if (data.selectedIdx === null || !filtered.some((it) => it.index === data.selectedIdx)) {
      data.selectedIdx = filtered.length ? filtered[0].index : null;
      data.candActiveIdx = 0;
    }

    $(`${pfx}SourceTitle`).textContent = data.sourceKind === "profile"
      ? `Profil: ${data.sourceName}`
      : data.sourceName;
    $(`${pfx}ListCountMeta`).textContent = `Wyświetlono ${filtered.length} z ${activeItems.length}`;

    const listEl = $(`${pfx}EntryList`);
    listEl.innerHTML = "";
    if (!filtered.length) {
      const empty = document.createElement("div");
      empty.className = "anime-empty";
      empty.textContent = data.subTab === "manual"
        ? "Wszystkie pozycje są dopasowane! Sprawdź zakładkę Automatyczne albo Wszystko."
        : "Brak anime pasujących do aktualnego filtra.";
      listEl.appendChild(empty);
    } else {
      const MAX_ROWS = 500;
      const frag = document.createDocumentFragment();
      const slice = filtered.slice(0, MAX_ROWS);
      for (const it of slice) {
        const row = document.createElement("button");
        row.type = "button";
        row.dataset.idx = String(it.index);
        const isSel = it.index === data.selectedIdx;
        const isRev = needsReviewItem(it);
        const tone = it.ignored
          ? "tone-ignored"
          : (isRev ? "tone-review" : (it.matchMethod === "manual" ? "tone-manual" : ""));
        row.className = `ws-entry-row ${tone}${isSel ? " selected" : ""}`;
        row.addEventListener("click", () => {
          data.focusPane = "list";
          selectEntry(viewKey, it.index, false);
        });

        const left = document.createElement("div");
        left.className = "ws-entry-left";
        const titleEl = document.createElement("div");
        titleEl.className = "ws-entry-title";
        titleEl.title = it.title || "";
        titleEl.textContent = it.title || `Anime MAL #${it.malId || it.index}`;

        const pills = document.createElement("div");
        pills.className = "ws-pills";
        if (it.airDateLabel || it.year) {
          pills.appendChild(makePill("date", it.airDateLabel || String(it.year)));
        }
        if (it.seriesType) {
          pills.appendChild(makePill("format", FORMAT_LABELS_PL[it.seriesType] || it.seriesType));
        }
        if (it.airingStatus && AIRING_STATUS_PL[it.airingStatus]) {
          pills.appendChild(makePill(airingPillClass(it.airingStatus), AIRING_STATUS_PL[it.airingStatus]));
        }
        if (it.ignored) {
          pills.appendChild(makePill("ign-tag", "Ignorowane"));
        } else if (isRev) {
          pills.appendChild(makePill("warn-tag", it.malId ? "Niepewne / brak w AniList" : "Brak MAL ID"));
        } else if (it.matchMethod === "manual") {
          pills.appendChild(makePill("manual-tag", `Ręczne · ${it.matchScore || 100}%`));
        }
        left.appendChild(titleEl);
        left.appendChild(pills);

        const right = document.createElement("div");
        right.className = "ws-entry-right";
        const stEl = document.createElement("div");
        stEl.className = `ws-watch-st ${it.status || "PLANNING"}`;
        stEl.textContent = STATUS_LABELS_PL[it.status] || "W planach";
        const epEl = document.createElement("div");
        epEl.className = "ws-watch-ep";
        if (it.episodes > 0) {
          epEl.textContent = `${it.progress || 0} / ${it.episodes} odc.`;
        } else if (it.progress > 0) {
          epEl.textContent = `${it.progress} odc.`;
        } else {
          epEl.textContent = "Brak odc.";
        }
        right.appendChild(stEl);
        right.appendChild(epEl);

        row.appendChild(left);
        row.appendChild(right);
        frag.appendChild(row);
      }
      if (filtered.length > MAX_ROWS) {
        const more = document.createElement("div");
        more.className = "anime-empty";
        more.style.padding = "10px";
        more.textContent = `Wyświetlono ${MAX_ROWS} z ${filtered.length} pozycji — użyj filtra u góry, aby zawęzić widok.`;
        frag.appendChild(more);
      }
      listEl.appendChild(frag);
    }

    renderRightPane(viewKey);

    // Bottom status bar badges (1:1 WorkspaceStatusBar)
    const nonIgnored = activeItems.filter((it) => !it.ignored);
    const reviewCount = activeItems.filter((it) => needsReviewItem(it)).length;
    const readyCount = nonIgnored.filter((it) => it.matched && it.malId && it.matchState !== "review").length;
    const pct = nonIgnored.length ? Math.round((readyCount / nonIgnored.length) * 100) : 100;

    const badgesEl = $(`${pfx}StatusBadges`);
    badgesEl.innerHTML = "";
    const addSBadge = (cls, text, clickable = false, onClick = null) => {
      const el = document.createElement(clickable ? "button" : "span");
      if (clickable) el.type = "button";
      el.className = `ws-sbadge ${cls}`;
      el.textContent = text;
      if (onClick) el.addEventListener("click", onClick);
      badgesEl.appendChild(el);
    };
    addSBadge("rec", `Rozpoznano ${pct}%`);
    addSBadge("all", `Wszystkie ${activeItems.length}`);
    addSBadge(`rev${reviewCount === 0 ? " zero" : ""}`, `Do sprawdzenia ${reviewCount}`, true, () => {
      data.subTab = "manual";
      renderListView(viewKey);
    });
    if (data.apiElapsed !== undefined) addSBadge("api", `API ${Number(data.apiElapsed).toFixed(2)}s`);
    if (data.programElapsed !== undefined) addSBadge("prog", `Program ${Number(data.programElapsed).toFixed(2)}s`);
    addSBadge("logs", "Logi", true, () => apiCall("open_logs_dir"));

    if (viewKey === "export") {
      const expBtn = $("doExportBtn");
      expBtn.classList.toggle("btn-export-ready", reviewCount === 0 && nonIgnored.length > 0);
    }

    syncTopBar();
  }

  function openHelpModal() {
    $("helpModal").classList.remove("hidden");
  }
  function closeHelpModal() {
    $("helpModal").classList.add("hidden");
  }

  function openConfirmModal({ title, body, actions }) {
    $("confirmModalTitle").textContent = title;
    $("confirmModalBody").textContent = body;
    const actEl = $("confirmModalActions");
    actEl.innerHTML = "";
    for (const act of actions) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = act.cls || "btn btn-ghost";
      btn.textContent = act.label;
      btn.addEventListener("click", () => {
        $("confirmModal").classList.add("hidden");
        if (act.onClick) act.onClick();
      });
      actEl.appendChild(btn);
    }
    $("confirmModal").classList.remove("hidden");
  }

  function openClearListConfirm(viewKey) {
    const data = state.lists[viewKey];
    if (!data) return;
    const edited = hasManualChanges(data);
    const actions = [
      { label: "Anuluj", cls: "btn btn-ghost" },
    ];
    if (edited) {
      actions.push({
        label: "Resetuj ręczne poprawki",
        cls: "btn btn-ghost",
        onClick: () => {
          data.items = data.items.map((it) => (it._orig ? { ...it._orig, _orig: { ...it._orig } } : it));
          data.candQueries = {};
          renderListView(viewKey);
          toast("info", "Zresetowano poprawki", "Przywrócono automatyczne dopasowania listy.");
        },
      });
    }
    actions.push({
      label: "Zamknij listę",
      cls: "btn btn-primary",
      onClick: () => {
        state.lists[viewKey] = null;
        if (viewKey === "export") $("exportSavedBanner").classList.add("hidden");
        renderListView(viewKey);
      },
    });
    openConfirmModal({
      title: "Wyczyść listę",
      body: edited
        ? "Masz ręcznie zmienione lub zignorowane wpisy. Możesz zresetować same poprawki albo zamknąć całą listę."
        : "Czy na pewno chcesz zamknąć wczytaną listę i wrócić do ekranu startowego?",
      actions,
    });
  }

  function toast(kind, title, desc, actionLabel = "", onAction = null) {
    const stack = $("toastStack");
    const el = document.createElement("div");
    el.className = `toast ${kind}`;
    const ico = kind === "success"
      ? `<svg class="toast-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><circle cx="12" cy="12" r="9"/><polyline points="8.5 12.5 11 15 15.8 9.5"/></svg>`
      : kind === "info"
        ? `<svg class="toast-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><circle cx="12" cy="12" r="9"/><line x1="12" y1="11" x2="12" y2="16"/><circle cx="12" cy="7.5" r=".7" fill="currentColor"/></svg>`
        : `<svg class="toast-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1"><circle cx="12" cy="12" r="9"/><line x1="12" y1="8" x2="12" y2="13"/><circle cx="12" cy="16.2" r=".7" fill="currentColor"/></svg>`;

    el.innerHTML = `${ico}<div class="toast-text"><div class="toast-title"></div><div class="toast-desc"></div></div><button class="toast-x" type="button" aria-label="Zamknij">×</button>`;
    el.querySelector(".toast-title").textContent = title;
    el.querySelector(".toast-desc").textContent = desc;
    if (actionLabel && onAction) {
      const btn = document.createElement("button");
      btn.className = "toast-act";
      btn.type = "button";
      btn.textContent = actionLabel;
      btn.onclick = () => { onAction(); el.remove(); };
      el.querySelector(".toast-text").appendChild(btn);
    }
    el.querySelector(".toast-x").onclick = () => el.remove();
    stack.appendChild(el);
    while (stack.children.length > 3) stack.firstElementChild.remove();
    setTimeout(() => {
      if (el.isConnected) {
        el.style.transition = "opacity 240ms ease, transform 240ms ease";
        el.style.opacity = "0";
        el.style.transform = "translateY(8px)";
        setTimeout(() => el.remove(), 260);
      }
    }, 6500);
  }

  function openProgress(title, sub) {
    busy = true;
    jobStartMs = Date.now();
    $("progTitle").textContent = title;
    $("progSub").textContent = sub;
    $("progFill").classList.add("indeterminate");
    $("progFill").style.width = "10%";
    $("progCount").textContent = "Łączenie...";
    $("progElapsed").textContent = "0s";
    $("progPill").textContent = "Wczytywanie danych";
    $("progRecent").textContent = "";
    $("stageBlur").classList.add("open");
    $("progressWrap").classList.add("open");
    syncTopBar();
    clearInterval(elapsedTimer);
    elapsedTimer = setInterval(() => {
      $("progElapsed").textContent = `${Math.floor((Date.now() - jobStartMs) / 1000)}s`;
    }, 500);
  }

  function closeProgress() {
    busy = false;
    clearInterval(elapsedTimer);
    $("stageBlur").classList.remove("open");
    $("progressWrap").classList.remove("open");
    syncTopBar();
  }

  // ===== BACKEND EVENTS & ANIMATED ERROR SCREEN =====
  let lastRetryAction = null;
  function showAppError(appErr, fallbackTitle, fallbackMsg, retryFn = null) {
    if (window.__errorScreen && appErr && appErr.code && appErr.code !== "BUSY" && appErr.code !== "VALIDATION") {
      window.__errorScreen.show(appErr, {
        onPickFile: () => handlePickXml(currentTab === "import" ? "import" : "export"),
        onOpenAuth: () => switchTab("auth"),
        onOpenLogs: () => apiCall("open_logs_dir"),
        onRetry: retryFn || lastRetryAction,
      });
      return;
    }
    toast("error", fallbackTitle, fallbackMsg || (appErr && appErr.message) || "Wystąpił nieznany błąd.");
  }

  window.__onBackendEvent = (msg) => {
    const { event, data } = msg || {};
    if (event === "job_start") {
      openProgress(data.title, data.subtitle);
    } else if (event === "job_progress") {
      const fill = $("progFill");
      if (data.total > 0) {
        fill.classList.remove("indeterminate");
        const pct = Math.max(3, Math.min(100, Math.round((data.current / data.total) * 100)));
        fill.style.width = `${pct}%`;
        $("progCount").textContent = `${data.current} / ${data.total} (${pct}%)`;
      } else {
        fill.classList.add("indeterminate");
        $("progCount").textContent = "Pobieranie...";
      }
      if (data.elapsed !== undefined) $("progElapsed").textContent = `${data.elapsed}s`;
      if (data.label) $("progPill").textContent = data.label;
      if (data.log) $("progRecent").textContent = data.log;
    } else if (event === "job_done") {
      closeProgress();
      if (data.kind === "import") {
        $("importPreview").classList.add("hidden");
        $("importIdle").classList.add("hidden");
        $("page-import").classList.remove("workspace-active");
        $("importDone").classList.remove("hidden");
        $("importDoneSub").textContent = `Zapisano ${data.done} pozycji, pominięto ${data.skipped}.`;
        $("importDoneTime").textContent = `${data.elapsed}s`;
        toast("success", "Import zakończony", `Zapisano ${data.done} z ${data.total} anime na Twoim profilu AniList.`);
      } else if (data.kind === "load_list") {
        const tab = data.targetTab === "import" ? "import" : "export";
        const items = cloneOriginals(data.items || []);
        const hasReview = items.some((it) => needsReviewItem(it));
        state.lists[tab] = {
          sourceKind: data.sourceKind,
          sourceName: data.sourceName,
          sourcePath: data.sourcePath || "",
          displayPath: data.displayPath || data.sourcePath || data.sourceName || "",
          xmlUser: data.xmlUser || "",
          items,
          matchedCount: data.matchedCount || 0,
          missingMal: data.missingMal || 0,
          duplicateCount: data.duplicateCount || 0,
          warning: data.warning || "",
          apiElapsed: data.apiElapsed ?? 0,
          programElapsed: data.programElapsed ?? 0.01,
          subTab: hasReview ? "manual" : "all",
          filterStatus: "ALL",
          search: "",
          mergeDuplicates: true,
          selectedIdx: null,
          candQueries: {},
          candResults: {},
          candLoading: false,
          candActiveIdx: 0,
          focusPane: "list",
        };
        if (tab === "export") {
          $("exportSavedBanner").classList.add("hidden");
        }
        $(`${tab}SearchInput`).value = "";
        switchTab(tab);
        renderListView(tab);
        const firstIdx = state.lists[tab].selectedIdx;
        if (firstIdx !== null) selectEntry(tab, firstIdx, false);
        const shownCount = getActiveItems(state.lists[tab]).length;
        if (data.warning) {
          toast("info", "Wczytano listę lokalnie", `${data.sourceName}: ${shownCount} anime. ${data.warning}`);
        } else {
          toast("success", "Wczytano wszystkie anime", `${data.sourceName}: odczytano ${shownCount} anime.`);
        }
      }
    } else if (event === "job_error") {
      closeProgress();
      if (data.cancelled) {
        toast("info", "Operacja anulowana", data.message || "Przerwano na Twoje żądanie.");
      } else {
        const errTitle = data.kind === "import"
          ? "Nie udało się zaimportować listy"
          : "Nie udało się wczytać listy";
        const fallbackErr = data.error || {
          code: data.kind === "import" ? "IMPORT_ERROR" : "LOAD_ERROR",
          category: data.kind === "import" ? "import" : "file_format",
          title: errTitle,
          message: data.message || "Wystąpił nieznany błąd.",
          hint: "Sprawdź szczegóły błędu lub otwórz folder logów, aby zobaczyć więcej informacji.",
          details: data.message || "",
          retryable: true,
        };
        showAppError(fallbackErr, errTitle, data.message, lastRetryAction);
      }
    }
  };

  async function apiCall(method, ...args) {
    if (!window.pywebview || !window.pywebview.api) {
      toast("error", "Brak połączenia z aplikacją", "Odczekaj chwilę i spróbuj ponownie.");
      return null;
    }
    return window.pywebview.api[method](...args);
  }

  async function handlePickXml(targetTab = currentTab === "import" ? "import" : "export") {
    lastRetryAction = () => handlePickXml(targetTab);
    const res = await apiCall("pick_xml", targetTab);
    if (!res || res.cancelled) return;
    if (!res.ok) {
      showAppError(res.appError, "Nie udało się otworzyć XML", res.error);
    }
  }

  async function handleTopAction() {
    if (busy) return;
    if (currentTab === "import") {
      const imp = state.lists.import;
      const typed = topInput.value.trim();
      const loadedVal = imp ? (imp.displayPath || imp.sourcePath || imp.sourceName || "") : "";
      if (typed && (!imp || typed !== loadedVal)) {
        lastRetryAction = () => apiCall("start_load_xml", typed, "import").then((r) => {
          if (r && !r.ok) showAppError(r.appError, "Niepoprawny plik XML", r.error);
        });
        const res = await apiCall("start_load_xml", typed, "import");
        if (res && !res.ok) showAppError(res.appError, "Niepoprawny plik XML", res.error);
        return;
      }
      if (!imp) {
        await handlePickXml("import");
        return;
      }
      await handleStartImport();
    } else if (currentTab === "export") {
      const exp = state.lists.export;
      const typed = topInput.value.trim();
      const loadedVal = exp ? (exp.displayPath || exp.sourcePath || exp.sourceName || "") : "";
      if (typed && (!exp || typed !== loadedVal)) {
        const looksLikeFile = typed.toLowerCase().endsWith(".xml") || typed.includes("\\") || typed.includes("/") || /^[a-zA-Z]:/.test(typed);
        const runLoad = async () => {
          const r = looksLikeFile
            ? await apiCall("start_load_xml", typed, "export")
            : await apiCall("start_load_profile", typed);
          if (r && !r.ok) showAppError(r.appError, "Nie można wczytać źródła", r.error);
        };
        lastRetryAction = runLoad;
        await runLoad();
        return;
      }
      if (exp) {
        await handleExportButtonClick();
        return;
      }
      await handlePickXml("export");
    } else {
      const cid = topInput.value.trim();
      $("clientInput").value = cid;
      state.client = cid;
      const res = await apiCall("open_auth", cid);
      if (res && !res.ok) toast("error", "Brak Client ID", res.error);
      else if (res && res.ok) toast("info", "Otwarto logowanie AniList", "Po zgodzie skopiuj access_token ze strony i wklej go poniżej.");
    }
  }

  async function handleStartImport() {
    const imp = state.lists.import;
    if (!imp || !imp.items || !imp.items.length) { await handlePickXml("import"); return; }
    if (!state.hasToken) {
      toast("info", "Wymagane logowanie", "Przejdź do zakładki Połączenie i zapisz token dostępu AniList.");
      switchTab("auth");
      return;
    }
    const activeItems = getActiveItems(imp);
    const unresolved = activeItems.filter((it) => !it.ignored && !it.malId && !it.anilistId).length;
    const run = async () => {
      lastRetryAction = run;
      const res = await apiCall("start_import_items", {
        items: imp.items,
        mergeDuplicates: imp.duplicateCount > 0 ? Boolean(imp.mergeDuplicates) : false,
      });
      if (res && !res.ok) showAppError(res.appError, "Nie można rozpocząć importu", res.error);
    };
    if (unresolved > 0) {
      openConfirmModal({
        title: "Nierozwiązane wpisy",
        body: `Wpisy bez dopasowanego AniList/MAL ID zostaną pominięte podczas importu: ${unresolved}.`,
        actions: [
          { label: "Anuluj", cls: "btn btn-ghost" },
          { label: "Importuj mimo to", cls: "btn btn-primary", onClick: run },
        ],
      });
    } else {
      await run();
    }
  }

  function handleExportButtonClick() {
    const exp = state.lists.export;
    if (!exp || !exp.items || !exp.items.length) {
      handlePickXml("export");
      return;
    }
    const activeItems = getActiveItems(exp);
    const reviewCount = activeItems.filter((it) => needsReviewItem(it)).length;
    if (reviewCount > 0) {
      openConfirmModal({
        title: "Nierozwiązane wpisy",
        body: `Na liście jest ${reviewCount} wpisów wymagających sprawdzenia (wpisy bez MAL ID zostaną pominięte w eksporcie XML).`,
        actions: [
          { label: "Anuluj", cls: "btn btn-ghost" },
          { label: "Eksportuj mimo to", cls: "btn btn-primary", onClick: handleExportLoadedList },
        ],
      });
      return;
    }
    handleExportLoadedList();
  }

  async function handleExportLoadedList() {
    const exp = state.lists.export;
    if (!exp || !exp.items || !exp.items.length) {
      await handlePickXml("export");
      return;
    }
    const formatKind = $("exportFormatSelect").value || "xml_full";
    const cleanStateUser = (state.user && !/(\.xml|[\\\/])/i.test(state.user)) ? state.user : "";
    const res = await apiCall("export_loaded_list", {
      items: exp.items,
      formatKind,
      mergeDuplicates: exp.duplicateCount > 0 ? Boolean(exp.mergeDuplicates) : false,
      sourceName: exp.sourceName || "anilist_export",
      userName: exp.xmlUser || state.viewerName || cleanStateUser,
    });
    if (!res || res.cancelled) return;
    if (!res.ok) {
      showAppError(res.appError, "Nie udało się wyeksportować listy", res.error);
      return;
    }
    state.lastExportPath = res.path;
    $("exportSavedText").textContent = `Zapisano ${res.count} → ${res.fileName}`;
    $("exportSavedBanner").classList.remove("hidden");
    toast("success", "Eksport zapisany", `Zapisano ${res.count} anime w pliku ${res.fileName}.`, "Pokaż w folderze", () => {
      apiCall("open_in_explorer", res.path);
    });
  }

  // ===== WIRE EVENTS =====
  document.querySelectorAll(".tab").forEach((b) => {
    b.addEventListener("click", () => switchTab(b.dataset.tab));
  });
  $("statusBadge").addEventListener("click", () => switchTab("auth"));

  topInput.addEventListener("input", () => {
    if (currentTab === "export") {
      if (!state.lists.export && !/(\.xml|[\\\/])/i.test(topInput.value)) {
        state.user = topInput.value;
      }
    } else if (currentTab === "auth") {
      state.client = topInput.value;
      $("clientInput").value = topInput.value;
    }
    updateTopBtnText();
  });
  topInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") handleTopAction();
  });
  topBtn.addEventListener("click", handleTopAction);

  $("importIdle").addEventListener("click", () => handlePickXml("import"));
  $("pickXmlChip").addEventListener("click", (e) => { e.stopPropagation(); handlePickXml("import"); });
  $("newImportBtn").addEventListener("click", () => handlePickXml("import"));
  $("goExportAfterImport").addEventListener("click", async () => {
    switchTab("export");
    if (state.viewerName) {
      lastRetryAction = () => apiCall("start_load_profile", state.viewerName);
      const res = await apiCall("start_load_profile", state.viewerName);
      if (res && !res.ok) showAppError(res.appError, "Nie można wczytać profilu", res.error);
    }
  });

  $("exportPickXmlChip").addEventListener("click", () => handlePickXml("export"));
  $("quickExportChip").addEventListener("click", async () => {
    lastRetryAction = () => apiCall("start_load_profile", state.viewerName);
    const res = await apiCall("start_load_profile", state.viewerName);
    if (res && !res.ok) showAppError(res.appError, "Nie można wczytać profilu", res.error);
  });

  $("closeHelpBtn").addEventListener("click", closeHelpModal);
  $("helpModal").addEventListener("click", (e) => {
    if (e.target === $("helpModal")) closeHelpModal();
  });
  $("helpOpenLogsBtn").addEventListener("click", () => apiCall("open_logs_dir"));
  document.querySelectorAll(".ext-link-btn").forEach((btn) => {
    btn.addEventListener("click", () => apiCall("open_external_url", btn.dataset.url));
  });
  $("confirmModal").addEventListener("click", (e) => {
    if (e.target === $("confirmModal")) $("confirmModal").classList.add("hidden");
  });

  // Global keyboard shortcuts matching ShindenToAnilist
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      if (window.__errorScreen && window.__errorScreen.isOpen()) window.__errorScreen.close();
      closeHelpModal();
      $("confirmModal").classList.add("hidden");
      return;
    }
    if (
      (window.__errorScreen && window.__errorScreen.isOpen()) ||
      !$("helpModal").classList.contains("hidden") ||
      !$("confirmModal").classList.contains("hidden") ||
      busy
    ) {
      return;
    }
    if (currentTab !== "import" && currentTab !== "export") return;
    const data = state.lists[currentTab];
    if (!data) return;
    const pfx = currentTab === "import" ? "import" : "export";
    const target = e.target;
    const isEditing = target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT");

    if ((e.key === "/" && !e.ctrlKey && !isEditing) || (e.key.toLowerCase() === "f" && e.ctrlKey)) {
      e.preventDefault();
      const candInp = $(`${pfx}CandSearchInput`);
      if (candInp && !candInp.disabled) candInp.focus();
      return;
    }
    if (isEditing) return;

    if (e.key === "ArrowLeft") {
      e.preventDefault();
      data.focusPane = "list";
      renderRightPane(currentTab);
    } else if (e.key === "ArrowRight") {
      e.preventDefault();
      data.focusPane = "results";
      renderRightPane(currentTab);
    } else if (e.key === "ArrowUp" || e.key === "ArrowDown") {
      e.preventDefault();
      const delta = e.key === "ArrowDown" ? 1 : -1;
      if (data.focusPane === "results") {
        moveCandidateSelection(currentTab, delta);
      } else {
        const filtered = getFilteredItems(data, getActiveItems(data));
        if (!filtered.length) return;
        const pos = filtered.findIndex((it) => it.index === data.selectedIdx);
        const nextPos = Math.max(0, Math.min(filtered.length - 1, (pos < 0 ? 0 : pos) + delta));
        selectEntry(currentTab, filtered[nextPos].index, true);
      }
    } else if (e.key === "Enter" && data.focusPane === "results") {
      e.preventDefault();
      assignHighlightedCandidate(currentTab, e.ctrlKey);
    }
  });

  $("clientInput").addEventListener("input", () => {
    state.client = $("clientInput").value;
    if (currentTab === "auth") syncTopBar();
  });
  $("openAuthBtn").addEventListener("click", async () => {
    const cid = $("clientInput").value.trim();
    const res = await apiCall("open_auth", cid);
    if (res && !res.ok) toast("error", "Brak Client ID", res.error);
    else if (res && res.ok) toast("info", "Otwarto logowanie AniList", "Po zgodzie skopiuj access_token ze strony i wklej go poniżej.");
  });
  $("openDevBtn").addEventListener("click", () => apiCall("open_dev_settings"));
  $("copyRedirectBtn").addEventListener("click", async () => {
    const txt = $("redirectInput").value;
    try { await navigator.clipboard.writeText(txt); } catch { await apiCall("copy_text", txt); }
    toast("success", "Skopiowano Redirect URL", txt);
  });
  $("toggleTokenBtn").addEventListener("click", () => {
    const inp = $("tokenInput");
    const show = inp.type === "password";
    inp.type = show ? "text" : "password";
    $("toggleTokenBtn").textContent = show ? "Ukryj" : "Pokaż";
  });
  $("saveTokenBtn").addEventListener("click", async () => {
    const tok = $("tokenInput").value.trim();
    const cid = $("clientInput").value.trim();
    const btn = $("saveTokenBtn");
    btn.disabled = true;
    btn.textContent = "Sprawdzam...";
    const res = await apiCall("save_and_verify_token", tok, cid);
    btn.disabled = false;
    btn.textContent = "Zapisz i sprawdź";
    if (!res || !res.ok) {
      if (res && res.appError && res.appError.category === "network") {
        showAppError(res.appError, "Nie udało się zweryfikować tokenu", res.error);
      } else {
        toast("error", "Nie udało się zweryfikować tokenu", res ? res.error : "Sprawdź token i spróbuj ponownie.");
      }
      return;
    }
    state.hasToken = true;
    state.viewerName = res.viewerName || "";
    if (!state.user && state.viewerName) state.user = state.viewerName;
    $("tokenInput").value = "";
    renderAuthState();
    toast("success", "Połączono z AniList", `Zalogowano jako ${state.viewerName}.`);
  });
  $("logoutBtn").addEventListener("click", async () => {
    await apiCall("logout");
    state.hasToken = false;
    state.viewerName = "";
    renderAuthState();
    toast("info", "Wylogowano", "Usunięto lokalny token dostępu z tego komputera.");
  });

  $("cancelJobBtn").addEventListener("click", () => {
    apiCall("cancel_job");
    $("progPill").textContent = "Anulowanie...";
  });

  // Drag & Drop ANY file onto the stage (Rust validates format and triggers animated error screen on bad files)
  const MAX_DROP_BYTES = 25 * 1024 * 1024;
  window.__handleNativeFileDrop = async (filePath) => {
    if (busy || !filePath) return;
    const target = currentTab === "export" ? "export" : "import";
    lastRetryAction = () => window.__handleNativeFileDrop(filePath);
    const res = await apiCall("start_load_xml", filePath, target);
    if (res && !res.ok) {
      showAppError(res.appError, "Nie udało się odczytać pliku", res.error || "Sprawdź plik.");
    }
  };

  let dragDepth = 0;
  stage.addEventListener("dragenter", (e) => {
    e.preventDefault();
    dragDepth++;
    stage.classList.add("dragover");
  });
  stage.addEventListener("dragover", (e) => { e.preventDefault(); });
  stage.addEventListener("dragleave", () => {
    dragDepth = Math.max(0, dragDepth - 1);
    if (!dragDepth) stage.classList.remove("dragover");
  });
  stage.addEventListener("drop", async (e) => {
    e.preventDefault();
    dragDepth = 0;
    stage.classList.remove("dragover");
    const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (!file) return;
    const target = currentTab === "export" ? "export" : "import";
    if (file.size > MAX_DROP_BYTES) {
      const sizeMb = (file.size / (1024 * 1024)).toFixed(1);
      showAppError({
        code: "FILE_TOO_LARGE",
        category: "file_size",
        title: "Plik jest za duży",
        message: `Wybrany plik „${file.name}” zajmuje ${sizeMb} MB, a limit wynosi 25 MB.`,
        hint: "Eksport listy anime w XML zajmuje zwykle mniej niż kilka megabajtów. Sprawdź, czy nie wybrano przypadkiem archiwum lub filmu.",
        details: `Rozmiar: ${file.size} B / limit: ${MAX_DROP_BYTES} B`,
        fileName: file.name,
        retryable: false,
      }, "Plik jest za duży", `Plik „${file.name}” przekracza limit 25 MB.`);
      return;
    }
    const buf = new Uint8Array(await file.arrayBuffer());
    const res = await apiCall("start_load_xml_bytes", file.name, Array.from(buf), target);
    if (res && !res.ok) {
      showAppError(res.appError, "Nie udało się odczytać pliku", res.error || "Sprawdź plik.");
    }
  });

  // ===== INIT =====
  mountWorkspaceShell("import");
  mountWorkspaceShell("export");
  window.addEventListener("resize", resizeCanvas);
  initParticles();
  resizeCanvas();
  applyTheme("import", true);
  requestAnimationFrame(drawParticles);

  async function boot() {
    const init = await apiCall("get_initial_state");
    if (!init) return;
    state.client = init.client || "";
    state.user = init.user || "";
    state.hasToken = Boolean(init.hasToken);
    state.viewerName = init.viewerName || "";
    state.redirectUrl = init.redirectUrl || "https://anilist.co/api/v2/oauth/pin";
    $("clientInput").value = state.client;
    $("redirectInput").value = state.redirectUrl;
    renderAuthState();
    if (state.hasToken) {
      const check = await apiCall("verify_saved_token");
      if (check && check.ok) {
        state.viewerName = check.viewerName || state.viewerName;
        renderAuthState();
      }
    }
  }
  if (window.pywebview && window.pywebview.api) boot();
  else window.addEventListener("pywebviewready", boot, { once: true });
})();
