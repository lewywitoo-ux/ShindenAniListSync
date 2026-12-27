HTML_HEAD_BODY = r"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ShindenAniListSync</title>
<style>
  :root {
    --accent: #c7a5f3;
    --accent-rgb: 199, 165, 243;
    --accent-dark: #191224;
    --accent-soft: #2b263d;
    --accent-text: #c79bf3;
    --bg-outer: #10101a;
    --header-bg: #171623;
    --header-border: #292835;
    --canvas-bg-1: #1a1726;
    --canvas-bg-2: #12111b;
    --canvas-border: #272336;
    --text-main: #f0eff7;
    --text-hero: #c9cfed;
    --text-muted: #9893ad;
    --input-bg: #151320;
    --input-border: #484256;
    --btn-dis-bg: #2c283a;
    --btn-dis-fg: #6f6a7d;
    --ok: #98e38a;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; }

  html, body {
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: var(--bg-outer);
    color: var(--text-main);
    font-family: "Segoe UI Variable", "Segoe UI", "Inter", "Ubuntu", "Cantarell", -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
    -webkit-font-smoothing: antialiased;
  }

  input, textarea { user-select: text; font-family: inherit; }

  .app {
    display: flex;
    flex-direction: column;
    width: 100%;
    height: 100%;
    background: var(--bg-outer);
  }

  /* ===== TOP HEADER BAR (1:1 ShindenToAnilist) ===== */
  .topbar {
    position: relative;
    height: 66px;
    flex: 0 0 66px;
    display: flex;
    align-items: center;
    gap: 18px;
    padding: 0 16px;
    background: var(--header-bg);
    border-bottom: 1px solid var(--header-border);
    transition: border-color 520ms cubic-bezier(0.22, 1, 0.36, 1);
    z-index: 20;
  }
  .topbar::after {
    content: "";
    position: absolute;
    left: 0; right: 0; bottom: -1px; height: 1px;
    background: linear-gradient(90deg, transparent, rgba(var(--accent-rgb), 0.35) 30%, rgba(var(--accent-rgb), 0.16) 70%, transparent);
    transition: background 550ms ease;
    pointer-events: none;
  }

  .brand {
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-width: 196px;
    flex-shrink: 0;
    cursor: default;
  }
  .brand-row {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .brand-logo {
    width: 20px;
    height: 20px;
    flex-shrink: 0;
    filter: drop-shadow(0 0 8px rgba(var(--accent-rgb), 0.35));
    transition: filter 450ms ease;
  }
  .brand-title {
    font-size: 16.5px;
    font-weight: 700;
    letter-spacing: -0.25px;
    color: #f4f3fa;
    line-height: 1.15;
    white-space: nowrap;
  }
  .brand-status {
    margin-top: 3px;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 11.5px;
    font-weight: 600;
    color: var(--ok);
    background: none;
    border: none;
    padding: 0;
    cursor: pointer;
    width: fit-content;
    transition: opacity 180ms ease;
  }
  .brand-status:hover { opacity: 0.85; }
  .brand-status.warn { color: #f0a8c2; }
  .brand-status svg { width: 13px; height: 13px; flex-shrink: 0; }

  /* ===== UNIFIED 3-COLOR SEGMENTED SWITCHER (NO WHITE BORDERS) ===== */
  .tabs {
    display: flex;
    align-items: stretch;
    height: 38px;
    border-radius: 7px;
    overflow: hidden;
    flex-shrink: 0;
    background: #1b1826;
    box-shadow: 0 2px 10px rgba(0, 0, 0, 0.25);
  }
  .tab {
    position: relative;
    border: none;
    outline: none;
    padding: 0 16px;
    font-family: inherit;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.1px;
    cursor: pointer;
    white-space: nowrap;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition:
      background-color 360ms cubic-bezier(0.22, 1, 0.36, 1),
      color 360ms cubic-bezier(0.22, 1, 0.36, 1),
      box-shadow 360ms cubic-bezier(0.22, 1, 0.36, 1),
      filter 180ms ease;
  }
  .tab[data-tab="import"] {
    background-color: #252137;
    color: #c29ef7;
  }
  .tab[data-tab="import"]:hover:not(.active) {
    background-color: #332c4d;
  }
  .tab[data-tab="import"].active {
    background-color: #c7a5f3;
    color: #161021;
    font-weight: 700;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.28);
  }

  .tab[data-tab="export"] {
    background-color: #1e2838;
    color: #79d8e8;
  }
  .tab[data-tab="export"]:hover:not(.active) {
    background-color: #26394e;
  }
  .tab[data-tab="export"].active {
    background-color: #8fe3e9;
    color: #0b1c22;
    font-weight: 700;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.35);
  }

  .tab[data-tab="auth"] {
    background-color: #2e2030;
    color: #ec82ac;
  }
  .tab[data-tab="auth"]:hover:not(.active) {
    background-color: #412941;
  }
  .tab[data-tab="auth"].active {
    background-color: #ea7da7;
    color: #220e17;
    font-weight: 700;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.28);
  }

  /* ===== RIGHT INPUT + GLOWING ACTION BUTTON ===== */
  .search-group {
    flex: 1;
    min-width: 240px;
    height: 38px;
    display: flex;
    align-items: stretch;
  }
  .top-input {
    flex: 1;
    min-width: 0;
    background: var(--input-bg);
    border: 1px solid var(--input-border);
    border-right: none;
    border-radius: 7px 0 0 7px;
    padding: 0 14px;
    color: #f3f2fa;
    font-size: 13px;
    outline: none;
    transition: border-color 320ms ease, background-color 320ms ease, box-shadow 320ms ease;
  }
  .top-input::placeholder { color: #847f94; }
  .top-input:focus {
    border-color: rgba(var(--accent-rgb), 0.72);
    background: #1b1828;
    box-shadow: inset 0 0 0 1px rgba(var(--accent-rgb), 0.14);
  }
  .top-btn {
    flex: 0 0 auto;
    min-width: 112px;
    padding: 0 18px;
    border: none;
    border-radius: 0 7px 7px 0;
    font-family: inherit;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    background: var(--btn-dis-bg);
    color: var(--btn-dis-fg);
    transition:
      background-color 360ms cubic-bezier(0.22, 1, 0.36, 1),
      color 360ms cubic-bezier(0.22, 1, 0.36, 1),
      box-shadow 360ms cubic-bezier(0.22, 1, 0.36, 1),
      transform 140ms ease;
  }
  .top-btn.ready {
    background: var(--accent);
    color: var(--accent-dark);
    box-shadow: 0 0 14px rgba(var(--accent-rgb), 0.32);
  }
  .top-btn.ready:hover {
    box-shadow: 0 0 22px rgba(var(--accent-rgb), 0.72), 0 0 6px rgba(var(--accent-rgb), 0.45);
    filter: brightness(1.05);
  }
  .top-btn.ready:active {
    transform: scale(0.985);
  }
  .top-btn:disabled {
    cursor: not-allowed;
    box-shadow: none;
    background: var(--btn-dis-bg);
    color: var(--btn-dis-fg);
  }

  /* ===== MAIN CANVAS PANEL (1:1 GEOMETRIC LOW-POLY CRYSTALS) ===== */
  .stage-wrap {
    flex: 1;
    min-height: 0;
    padding: 14px 16px 16px;
    display: flex;
  }
  .stage {
    position: relative;
    flex: 1;
    border-radius: 10px;
    border: 1px solid var(--canvas-border);
    overflow: hidden;
    background: radial-gradient(120% 100% at 50% 42%, #1d1a29 0%, #151420 55%, #11101a 100%);
    transition: border-color 600ms ease;
  }
  .stage-glow {
    position: absolute;
    inset: 0;
    pointer-events: none;
    background:
      radial-gradient(62% 55% at 12% 86%, rgba(var(--accent-rgb), 0.14) 0%, transparent 65%),
      radial-gradient(56% 52% at 88% 18%, rgba(var(--accent-rgb), 0.13) 0%, transparent 68%);
    transition: background 750ms ease;
    z-index: 1;
  }
  .crystal-layers {
    position: absolute;
    inset: 0;
    z-index: 2;
    pointer-events: none;
    overflow: hidden;
  }
  .crystal-layer {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    will-change: mask-image, -webkit-mask-image;
  }
  .crystal-layer .glow-wash {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }
  .crystal-layer svg.crystals {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    pointer-events: none;
  }
  .particles {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    display: block;
    z-index: 3;
    pointer-events: none;
  }

  /* subtle soft blur backdrop when progress modal or drag overlay is active */
  .stage-blur {
    position: absolute;
    inset: 0;
    z-index: 6;
    background: rgba(14, 12, 22, 0.42);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    opacity: 0;
    pointer-events: none;
    transition: opacity 320ms cubic-bezier(0.22, 1, 0.36, 1);
  }
  .stage-blur.open {
    opacity: 1;
    pointer-events: auto;
  }

  /* drag highlight */
  .drop-ring {
    position: absolute;
    inset: 14px;
    border-radius: 10px;
    border: 2px dashed rgba(var(--accent-rgb), 0.72);
    background: rgba(var(--accent-rgb), 0.08);
    z-index: 25;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 22px;
    font-weight: 700;
    color: #eef1ff;
    opacity: 0;
    pointer-events: none;
    transition: opacity 180ms ease;
    backdrop-filter: blur(6px);
  }
  .stage.dragover .drop-ring { opacity: 1; }

  /* ===== PAGES ===== */
  .view-layer {
    position: absolute;
    inset: 0;
    z-index: 5;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 28px;
  }
  .page {
    position: absolute;
    inset: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 32px;
    opacity: 0;
    transform: translateY(10px) scale(0.99);
    pointer-events: none;
    transition: opacity 340ms cubic-bezier(0.22, 1, 0.36, 1), transform 360ms cubic-bezier(0.22, 1, 0.36, 1);
  }
  .page.workspace-active {
    padding: 12px;
  }
  .page.active {
    opacity: 1;
    transform: translateY(0) scale(1);
    pointer-events: auto;
  }

  /* Idle Hero (1:1 ShindenToAnilist center text) */
  .hero {
    text-align: center;
    max-width: 560px;
    cursor: pointer;
    padding: 18px 24px;
    border-radius: 14px;
    transition: transform 220ms ease;
  }
  .hero:hover { transform: translateY(-1px); }
  .hero h1 {
    font-size: 35px;
    font-weight: 700;
    line-height: 1.24;
    letter-spacing: -0.6px;
    color: var(--text-hero);
    text-shadow: 0 4px 28px rgba(0, 0, 0, 0.45);
  }
  .hero p {
    margin-top: 14px;
    font-size: 13.5px;
    color: var(--text-muted);
    line-height: 1.5;
  }
  .hero-chip {
    margin-top: 18px;
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 8px 16px;
    border-radius: 999px;
    background: rgba(var(--accent-rgb), 0.10);
    border: 1px solid rgba(var(--accent-rgb), 0.28);
    color: #eae8f6;
    font-size: 12.5px;
    font-weight: 600;
    cursor: pointer;
    transition: background-color 220ms ease, border-color 220ms ease, box-shadow 220ms ease, transform 160ms ease;
  }
  .hero-chip:hover {
    background: rgba(var(--accent-rgb), 0.18);
    border-color: rgba(var(--accent-rgb), 0.55);
    box-shadow: 0 0 18px rgba(var(--accent-rgb), 0.22);
    transform: translateY(-1px);
  }

  /* ===== FROSTED GLASS CARDS (matching v1_card_14_5.png 1:1) ===== */
  .glass-card {
    width: 100%;
    max-width: 650px;
    border-radius: 12px;
    padding: 24px 26px;
    background: linear-gradient(155deg, rgba(31, 27, 42, 0.80) 0%, rgba(21, 18, 30, 0.86) 100%);
    border: 1px solid rgba(255, 255, 255, 0.11);
    box-shadow:
      0 24px 60px rgba(0, 0, 0, 0.48),
      0 0 0 1px rgba(var(--accent-rgb), 0.06),
      inset 0 1px 0 rgba(255, 255, 255, 0.08);
    backdrop-filter: blur(22px);
    -webkit-backdrop-filter: blur(22px);
    transition: border-color 420ms ease;
  }

  .card-head {
    display: flex;
    align-items: center;
    gap: 14px;
  }
  .card-icon {
    width: 44px;
    height: 44px;
    border-radius: 10px;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(var(--accent-rgb), 0.14);
    border: 1px solid rgba(var(--accent-rgb), 0.42);
    color: var(--accent);
    box-shadow: 0 0 18px rgba(var(--accent-rgb), 0.15);
    transition: background-color 420ms ease, border-color 420ms ease, color 420ms ease;
  }
  .card-icon svg { width: 22px; height: 22px; }
  .card-head-text { flex: 1; min-width: 0; }
  .card-title {
    font-size: 18px;
    font-weight: 700;
    color: #f4f3fa;
    letter-spacing: -0.2px;
    line-height: 1.25;
  }
  .card-sub {
    margin-top: 2px;
    font-size: 13px;
    color: #9e99b3;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .pill-badge {
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 600;
    white-space: nowrap;
    border: 1px solid rgba(var(--accent-rgb), 0.35);
    background: rgba(var(--accent-rgb), 0.12);
    color: var(--accent);
  }
  .pill-badge.ok {
    border-color: rgba(152, 227, 138, 0.38);
    background: rgba(152, 227, 138, 0.12);
    color: #9ee38e;
  }

  .btn {
    border: none;
    outline: none;
    border-radius: 8px;
    padding: 10px 18px;
    font-family: inherit;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    transition: background-color 260ms ease, color 260ms ease, box-shadow 260ms ease, transform 140ms ease, border-color 260ms ease;
  }
  .btn:active { transform: scale(0.985); }
  .btn-primary {
    background: var(--accent);
    color: var(--accent-dark);
    box-shadow: 0 0 16px rgba(var(--accent-rgb), 0.28);
  }
  .btn-primary:hover {
    box-shadow: 0 0 24px rgba(var(--accent-rgb), 0.65), 0 0 6px rgba(var(--accent-rgb), 0.4);
    filter: brightness(1.05);
  }
  .btn-primary:disabled {
    background: var(--btn-dis-bg);
    color: var(--btn-dis-fg);
    box-shadow: none;
    cursor: not-allowed;
    filter: none;
  }
  .btn-ghost {
    background: rgba(255, 255, 255, 0.05);
    color: #dedbf0;
    border: 1px solid rgba(255, 255, 255, 0.11);
  }
  .btn-ghost:hover {
    background: rgba(255, 255, 255, 0.09);
    border-color: rgba(255, 255, 255, 0.2);
  }
  .btn-cancel {
    background: rgba(var(--accent-rgb), 0.12);
    color: var(--accent);
    border: 1px solid rgba(var(--accent-rgb), 0.42);
    padding: 8px 14px;
    font-weight: 600;
  }
  .btn-cancel:hover {
    background: rgba(var(--accent-rgb), 0.22);
    box-shadow: 0 0 16px rgba(var(--accent-rgb), 0.25);
  }

  /* XML summary stats */
  .stats-row {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 18px;
  }
  .stat-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 6px 11px;
    border-radius: 7px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.07);
    font-size: 12px;
    color: #ccc8de;
  }
  .stat-pill strong { color: #ffffff; }
  .card-actions {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-top: 22px;
  }
  .inline-hint {
    margin-top: 12px;
    font-size: 12px;
    color: #a69fbe;
    line-height: 1.45;
  }
  .inline-hint.warn { color: #f2a8c2; }

  /* Form fields in Auth card */
  .field-group { margin-top: 16px; }
  .field-label {
    display: block;
    font-size: 12px;
    font-weight: 600;
    color: #aba5c2;
    margin-bottom: 6px;
    letter-spacing: 0.2px;
  }
  .field-row {
    display: flex;
    align-items: stretch;
    gap: 8px;
  }
  .field-input {
    flex: 1;
    min-width: 0;
    height: 40px;
    background: rgba(13, 11, 20, 0.72);
    border: 1px solid rgba(255, 255, 255, 0.11);
    border-radius: 8px;
    padding: 0 13px;
    color: #f4f3fa;
    font-size: 13px;
    outline: none;
    transition: border-color 260ms ease, box-shadow 260ms ease;
  }
  .field-input::placeholder { color: #6e6982; }
  .field-input:focus {
    border-color: rgba(var(--accent-rgb), 0.72);
    box-shadow: 0 0 0 2px rgba(var(--accent-rgb), 0.12);
  }
  .field-input.mono { font-family: "Cascadia Mono", Consolas, monospace; font-size: 12px; color: #dcd6ef; }

  .divider {
    height: 1px;
    margin: 18px 0 4px;
    background: rgba(255, 255, 255, 0.07);
  }

  .link-btn {
    background: none;
    border: none;
    color: var(--accent);
    font-family: inherit;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    text-decoration: none;
    padding: 0;
  }
  .link-btn:hover { text-decoration: underline; }

  /* ===== PROGRESS MODAL (EXACT 1:1 with v1_card_14_5.png) ===== */
  .progress-wrap {
    position: absolute;
    inset: 0;
    z-index: 10;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 28px;
    opacity: 0;
    pointer-events: none;
    transform: scale(0.97);
    transition: opacity 280ms cubic-bezier(0.22, 1, 0.36, 1), transform 300ms cubic-bezier(0.22, 1, 0.36, 1);
  }
  .progress-wrap.open {
    opacity: 1;
    pointer-events: auto;
    transform: scale(1);
  }
  .prog-track {
    margin-top: 20px;
    height: 8px;
    width: 100%;
    border-radius: 999px;
    background: rgba(10, 9, 16, 0.8);
    border: 1px solid rgba(255, 255, 255, 0.08);
    overflow: hidden;
    position: relative;
  }
  .prog-fill {
    height: 100%;
    width: 2%;
    border-radius: 999px;
    background: linear-gradient(90deg, rgba(var(--accent-rgb), 0.72), var(--accent));
    box-shadow: 0 0 12px rgba(var(--accent-rgb), 0.65);
    transition: width 260ms ease;
  }
  .prog-fill.indeterminate {
    width: 30% !important;
    animation: slideBar 1.4s ease-in-out infinite;
  }
  @keyframes slideBar {
    0% { transform: translateX(-110%); }
    100% { transform: translateX(350%); }
  }
  .prog-meta {
    margin-top: 7px;
    display: flex;
    justify-content: space-between;
    font-size: 12px;
    font-weight: 600;
    color: #9e99b3;
  }
  .prog-body {
    margin-top: 16px;
    min-height: 168px;
    border-radius: 9px;
    border: 1px solid rgba(255, 255, 255, 0.06);
    background: rgba(14, 12, 22, 0.42);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 18px;
    gap: 10px;
  }
  .prog-pill {
    padding: 9px 20px;
    border-radius: 999px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: rgba(28, 25, 39, 0.78);
    color: #d7d4e8;
    font-size: 13px;
    font-weight: 600;
    max-width: 92%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .prog-recent {
    width: 100%;
    max-width: 520px;
    font-size: 11.5px;
    color: #827c99;
    text-align: center;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  /* ===== TOAST NOTIFICATION (EXACT 1:1 with v1_toast_15_5.png) ===== */
  .toast-stack {
    position: absolute;
    right: 18px;
    bottom: 18px;
    z-index: 30;
    display: flex;
    flex-direction: column;
    gap: 10px;
    pointer-events: none;
  }
  .toast {
    pointer-events: auto;
    min-width: 320px;
    max-width: 410px;
    border-radius: 10px;
    padding: 13px 14px 13px 15px;
    display: flex;
    align-items: flex-start;
    gap: 11px;
    background: rgba(19, 16, 28, 0.94);
    backdrop-filter: blur(16px);
    -webkit-backdrop-filter: blur(16px);
    border: 1.5px solid #ea7da7;
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.52);
    animation: toastIn 260ms cubic-bezier(0.22, 1, 0.36, 1);
  }
  .toast.success { border-color: #8ee395; }
  .toast.info { border-color: var(--accent); }
  .toast.error { border-color: #f07fa4; }
  @keyframes toastIn {
    from { opacity: 0; transform: translateY(14px) scale(0.97); }
    to { opacity: 1; transform: translateY(0) scale(1); }
  }
  .toast-ico {
    width: 19px;
    height: 19px;
    flex-shrink: 0;
    margin-top: 1px;
    color: #f07fa4;
  }
  .toast.success .toast-ico { color: #8ee395; }
  .toast.info .toast-ico { color: var(--accent); }
  .toast-text { flex: 1; min-width: 0; }
  .toast-title { font-size: 13.5px; font-weight: 700; color: #f6f4fb; line-height: 1.3; }
  .toast-desc { margin-top: 3px; font-size: 12.2px; color: #b6b1c8; line-height: 1.4; }
  .toast-act {
    margin-top: 7px;
    display: inline-block;
    background: none;
    border: none;
    color: var(--accent);
    font-family: inherit;
    font-size: 12px;
    font-weight: 700;
    cursor: pointer;
    padding: 0;
  }
  .toast-act:hover { text-decoration: underline; }
  .toast-x {
    background: none;
    border: none;
    color: #9e99b3;
    font-size: 17px;
    line-height: 1;
    cursor: pointer;
    padding: 0 2px;
  }
  .toast-x:hover { color: #ffffff; }

  /* ===== FULL ANIME LIST CARD (XML & PROFILE READER) ===== */
  .glass-card.list-card {
    max-width: 980px;
    height: 100%;
    max-height: 100%;
    display: flex;
    flex-direction: column;
    padding: 20px 22px 18px;
  }
  .list-toolbar {
    margin-top: 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
  }
  .filter-pills {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 6px;
  }
  .filter-pill {
    border: 1px solid rgba(255, 255, 255, 0.09);
    background: rgba(255, 255, 255, 0.04);
    color: #c9c4dc;
    border-radius: 999px;
    padding: 5px 11px;
    font-family: inherit;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
    transition: background-color 180ms ease, border-color 180ms ease, color 180ms ease;
  }
  .filter-pill:hover {
    background: rgba(255, 255, 255, 0.08);
    color: #ffffff;
  }
  .filter-pill.active {
    background: rgba(var(--accent-rgb), 0.18);
    border-color: rgba(var(--accent-rgb), 0.65);
    color: var(--accent);
  }
  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-left: auto;
  }
  .list-search {
    width: 215px;
    height: 32px;
    border-radius: 7px;
    border: 1px solid rgba(255, 255, 255, 0.10);
    background: rgba(12, 10, 19, 0.72);
    padding: 0 11px;
    color: #f3f2fa;
    font-size: 12px;
    outline: none;
    transition: border-color 200ms ease;
  }
  .list-search::placeholder { color: #78728c; }
  .list-search:focus { border-color: rgba(var(--accent-rgb), 0.68); }
  .merge-toggle {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 10px;
    border-radius: 7px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.08);
    font-size: 11.5px;
    font-weight: 600;
    color: #c8c3dc;
    cursor: pointer;
    white-space: nowrap;
  }
  .merge-toggle input { accent-color: var(--accent); cursor: pointer; }

  .anime-scroll {
    margin-top: 12px;
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    border-radius: 9px;
    border: 1px solid rgba(255, 255, 255, 0.06);
    background: rgba(12, 10, 19, 0.45);
    padding: 6px;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .anime-scroll::-webkit-scrollbar { width: 8px; }
  .anime-scroll::-webkit-scrollbar-track { background: transparent; }
  .anime-scroll::-webkit-scrollbar-thumb {
    background: rgba(var(--accent-rgb), 0.25);
    border-radius: 999px;
  }
  .anime-scroll::-webkit-scrollbar-thumb:hover {
    background: rgba(var(--accent-rgb), 0.45);
  }
  .anime-row {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 7px 10px;
    border-radius: 7px;
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.04);
    transition: background-color 150ms ease, border-color 150ms ease;
  }
  .anime-row:hover {
    background: rgba(var(--accent-rgb), 0.07);
    border-color: rgba(var(--accent-rgb), 0.22);
  }
  .anime-cover {
    width: 30px;
    height: 42px;
    border-radius: 5px;
    flex-shrink: 0;
    overflow: hidden;
    background: rgba(var(--accent-rgb), 0.14);
    border: 1px solid rgba(255, 255, 255, 0.08);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 10px;
    font-weight: 700;
    color: var(--accent);
  }
  .anime-cover img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }
  .anime-main { flex: 1; min-width: 0; }
  .anime-title {
    font-size: 13px;
    font-weight: 600;
    color: #f4f3fa;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .anime-sub {
    margin-top: 2px;
    font-size: 11px;
    color: #8f89a6;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .anime-sub .warn-tag { color: #f2a8c2; }
  .anime-metrics {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-shrink: 0;
  }
  .anime-ep {
    font-size: 12px;
    font-weight: 600;
    color: #d2cee6;
    min-width: 72px;
    text-align: right;
  }
  .anime-score {
    font-size: 12px;
    font-weight: 700;
    color: #f4cf7a;
    min-width: 38px;
    text-align: right;
  }
  .anime-score.empty { color: #67617d; font-weight: 500; }
  .status-tag {
    min-width: 86px;
    text-align: center;
    padding: 4px 9px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 700;
    border: 1px solid transparent;
  }
  .status-tag.COMPLETED { background: rgba(142, 227, 149, 0.12); color: #96e49c; border-color: rgba(142, 227, 149, 0.28); }
  .status-tag.CURRENT { background: rgba(143, 227, 233, 0.12); color: #8fe3e9; border-color: rgba(143, 227, 233, 0.28); }
  .status-tag.PLANNING { background: rgba(199, 165, 243, 0.12); color: #c7a5f3; border-color: rgba(199, 165, 243, 0.28); }
  .status-tag.PAUSED { background: rgba(244, 207, 122, 0.12); color: #f4cf7a; border-color: rgba(244, 207, 122, 0.28); }
  .status-tag.DROPPED { background: rgba(234, 125, 167, 0.12); color: #ea7da7; border-color: rgba(234, 125, 167, 0.28); }

  .anime-empty {
    padding: 28px 16px;
    text-align: center;
    font-size: 12.5px;
    color: #8f89a6;
  }
  .list-footer {
    margin-top: 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
  }
  .list-footer-left, .list-footer-right {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }
  .format-select {
    height: 38px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: rgba(13, 11, 20, 0.85);
    color: #f0eff7;
    padding: 0 12px;
    font-family: inherit;
    font-size: 12.5px;
    font-weight: 600;
    outline: none;
    cursor: pointer;
  }
  .format-select:focus { border-color: rgba(var(--accent-rgb), 0.72); }
  .hero-actions {
    margin-top: 18px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    flex-wrap: wrap;
  }
  .hero-actions .hero-chip { margin-top: 0; }
  .export-saved-pill {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 6px 12px;
    border-radius: 8px;
    background: rgba(142, 227, 149, 0.10);
    border: 1px solid rgba(142, 227, 149, 0.30);
    color: #9ee38e;
    font-size: 12px;
    font-weight: 600;
    max-width: 340px;
  }
  .export-saved-pill > span {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  /* ===== WORKSPACE 1:1 SHINDENTOOANILIST SPLIT MATCHING VIEW ===== */
  .ws-shell {
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    border-radius: 10px;
    background: linear-gradient(160deg, rgba(24, 21, 35, 0.90) 0%, rgba(16, 15, 24, 0.94) 100%);
    border: 1px solid rgba(255, 255, 255, 0.09);
    box-shadow: 0 20px 54px rgba(0, 0, 0, 0.45);
    backdrop-filter: blur(18px);
    -webkit-backdrop-filter: blur(18px);
    overflow: hidden;
  }
  .ws-subbar {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 0 14px;
    height: 48px;
    background: rgba(19, 17, 29, 0.85);
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
  }
  .ws-subtabs {
    display: flex;
    align-items: stretch;
    height: 100%;
    gap: 4px;
  }
  .ws-subtab {
    position: relative;
    background: none;
    border: none;
    outline: none;
    padding: 0 12px;
    font-family: inherit;
    font-size: 12.5px;
    font-weight: 600;
    color: #938da9;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: color 180ms ease;
    white-space: nowrap;
  }
  .ws-subtab:hover { color: #e2def2; }
  .ws-subtab.active { color: #f6f4fc; font-weight: 700; }
  .ws-subtab.active::after {
    content: "";
    position: absolute;
    left: 6px;
    right: 6px;
    bottom: 0;
    height: 2px;
    border-radius: 2px 2px 0 0;
    background: #eef0f9;
  }
  .ws-subtab-cnt {
    font-size: 11px;
    padding: 1px 6px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.07);
    color: #b7b2cd;
  }
  .ws-subtab.active .ws-subtab-cnt {
    background: rgba(var(--accent-rgb), 0.20);
    color: var(--accent);
  }
  .ws-sub-mid {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
  }
  .ws-sub-right {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  .ws-guide-btn {
    height: 31px;
    padding: 0 12px;
    border-radius: 7px;
    border: 1px solid rgba(154, 174, 244, 0.25);
    background: rgba(41, 46, 72, 0.55);
    color: #c8d2fb;
    font-family: inherit;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: background-color 180ms ease, border-color 180ms ease;
    white-space: nowrap;
  }
  .ws-guide-btn:hover {
    background: rgba(55, 63, 98, 0.72);
    border-color: rgba(154, 174, 244, 0.48);
  }
  .ws-clear-btn {
    height: 31px;
    padding: 0 12px;
    border-radius: 7px;
    border: 1px solid rgba(234, 125, 167, 0.34);
    background: rgba(234, 125, 167, 0.10);
    color: #f09bb9;
    font-family: inherit;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: background-color 180ms ease, border-color 180ms ease;
    white-space: nowrap;
  }
  .ws-clear-btn:hover {
    background: rgba(234, 125, 167, 0.20);
    border-color: rgba(234, 125, 167, 0.55);
  }
  .ws-mini-select {
    height: 31px;
    border-radius: 7px;
    border: 1px solid rgba(255, 255, 255, 0.10);
    background: rgba(14, 12, 22, 0.75);
    color: #dedaf0;
    padding: 0 9px;
    font-family: inherit;
    font-size: 11.5px;
    font-weight: 600;
    outline: none;
    cursor: pointer;
  }
  .ws-mini-filter {
    width: 155px;
    height: 31px;
    border-radius: 7px;
    border: 1px solid rgba(255, 255, 255, 0.10);
    background: rgba(14, 12, 22, 0.75);
    color: #f0eff7;
    padding: 0 10px;
    font-size: 11.5px;
    outline: none;
  }
  .ws-mini-filter::placeholder { color: #746e88; }
  .ws-mini-filter:focus, .ws-mini-select:focus { border-color: rgba(var(--accent-rgb), 0.65); }

  .ws-split {
    flex: 1;
    min-height: 0;
    display: grid;
    grid-template-columns: minmax(320px, 0.94fr) minmax(380px, 1.06fr);
    gap: 12px;
    padding: 10px 12px;
  }

  /* LEFT PANE */
  .ws-left {
    min-height: 0;
    display: flex;
    flex-direction: column;
    border-radius: 9px;
    background: rgba(14, 12, 22, 0.45);
    border: 1px solid rgba(255, 255, 255, 0.06);
    overflow: hidden;
  }
  .ws-left-meta {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 7px 11px;
    font-size: 11.5px;
    color: #938da9;
    border-bottom: 1px solid rgba(255, 255, 255, 0.05);
    background: rgba(20, 18, 30, 0.55);
  }
  .ws-left-meta-title {
    font-weight: 600;
    color: #d7d3eb;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .ws-entry-list {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    padding: 6px;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .ws-entry-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 9px 11px;
    border-radius: 8px;
    background: rgba(255, 255, 255, 0.025);
    border: 1px solid rgba(255, 255, 255, 0.045);
    cursor: pointer;
    text-align: left;
    transition: background-color 150ms ease, border-color 150ms ease, box-shadow 150ms ease;
  }
  .ws-entry-row:hover {
    background: rgba(255, 255, 255, 0.055);
    border-color: rgba(255, 255, 255, 0.12);
  }
  .ws-entry-row.tone-review {
    background: rgba(240, 168, 194, 0.055);
    border-color: rgba(240, 168, 194, 0.22);
  }
  .ws-entry-row.tone-manual {
    background: rgba(143, 227, 233, 0.055);
    border-color: rgba(143, 227, 233, 0.22);
  }
  .ws-entry-row.tone-ignored {
    opacity: 0.52;
  }
  .ws-entry-row.selected {
    background: rgba(var(--accent-rgb), 0.11);
    border-color: rgba(var(--accent-rgb), 0.85);
    box-shadow: inset 0 0 0 1px rgba(var(--accent-rgb), 0.25), 0 0 14px rgba(var(--accent-rgb), 0.12);
  }
  .ws-entry-left {
    flex: 1;
    min-width: 0;
  }
  .ws-entry-title {
    font-size: 13px;
    font-weight: 700;
    color: #f4f3fa;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    line-height: 1.3;
  }
  .ws-pills {
    margin-top: 5px;
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 5px;
  }
  .meta-pill {
    display: inline-flex;
    align-items: center;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 10.8px;
    font-weight: 600;
    line-height: 1.35;
    border: 1px solid transparent;
    white-space: nowrap;
  }
  .meta-pill.date { background: rgba(144, 152, 238, 0.14); color: #b7bff9; border-color: rgba(144, 152, 238, 0.28); }
  .meta-pill.season { background: rgba(143, 227, 233, 0.13); color: #8be0ea; border-color: rgba(143, 227, 233, 0.28); }
  .meta-pill.format { background: rgba(199, 165, 243, 0.15); color: #cfaef8; border-color: rgba(199, 165, 243, 0.30); }
  .meta-pill.airing-fin { background: rgba(142, 227, 149, 0.14); color: #95e39d; border-color: rgba(142, 227, 149, 0.30); }
  .meta-pill.airing-rel { background: rgba(143, 227, 233, 0.14); color: #8fe3e9; border-color: rgba(143, 227, 233, 0.30); }
  .meta-pill.airing-plan { background: rgba(244, 207, 122, 0.14); color: #f4cf7a; border-color: rgba(244, 207, 122, 0.30); }
  .meta-pill.manual-tag { background: rgba(143, 227, 233, 0.18); color: #9ef0f6; border-color: rgba(143, 227, 233, 0.42); }
  .meta-pill.warn-tag { background: rgba(234, 125, 167, 0.16); color: #f4a4c2; border-color: rgba(234, 125, 167, 0.38); }
  .meta-pill.ign-tag { background: rgba(255, 255, 255, 0.08); color: #b5b0c7; border-color: rgba(255, 255, 255, 0.16); }

  .ws-entry-right {
    flex-shrink: 0;
    text-align: right;
  }
  .ws-watch-st {
    font-size: 12px;
    font-weight: 700;
    color: #efedf8;
  }
  .ws-watch-st.CURRENT { color: #8fe3e9; }
  .ws-watch-st.COMPLETED { color: #9ee38e; }
  .ws-watch-st.PAUSED { color: #f4cf7a; }
  .ws-watch-st.DROPPED { color: #ea7da7; }
  .ws-watch-st.PLANNING { color: #d5d0e8; }
  .ws-watch-ep {
    margin-top: 3px;
    font-size: 11px;
    color: #8f89a6;
  }

  /* RIGHT PANE */
  .ws-right {
    min-height: 0;
    display: flex;
    flex-direction: column;
    gap: 9px;
    overflow: hidden;
  }
  .ws-cand-search-row {
    flex: 0 0 auto;
    display: flex;
    align-items: stretch;
    gap: 7px;
  }
  .ws-cand-input {
    flex: 1;
    min-width: 0;
    height: 36px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.12);
    background: rgba(13, 11, 20, 0.80);
    padding: 0 12px;
    color: #f4f3fa;
    font-size: 12.5px;
    outline: none;
    transition: border-color 180ms ease;
  }
  .ws-cand-input::placeholder { color: #75708a; }
  .ws-cand-input:focus { border-color: rgba(var(--accent-rgb), 0.78); }
  .ws-icon-btn {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.11);
    background: rgba(255, 255, 255, 0.05);
    color: #dad6ee;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: background-color 160ms ease, border-color 160ms ease, color 160ms ease;
  }
  .ws-icon-btn:hover:not(:disabled) {
    background: rgba(255, 255, 255, 0.11);
    border-color: rgba(255, 255, 255, 0.22);
  }
  .ws-icon-btn:disabled { opacity: 0.4; cursor: not-allowed; }
  .ws-icon-btn.active {
    background: rgba(234, 125, 167, 0.18);
    border-color: rgba(234, 125, 167, 0.55);
    color: #f59ec0;
  }
  .ws-results-head {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.7px;
    text-transform: uppercase;
    color: #8f89a6;
    padding: 0 2px;
  }
  .ws-results-box {
    flex: 1;
    min-height: 110px;
    overflow-y: auto;
    border-radius: 9px;
    border: 1px solid rgba(255, 255, 255, 0.07);
    background: rgba(14, 12, 22, 0.50);
    padding: 6px;
    display: flex;
    flex-direction: column;
    gap: 5px;
  }
  .ws-cand-card {
    display: flex;
    flex-direction: column;
    gap: 5px;
    padding: 8px 11px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.06);
    background: rgba(255, 255, 255, 0.025);
    cursor: pointer;
    text-align: left;
    transition: background-color 150ms ease, border-color 150ms ease;
  }
  .ws-cand-card:hover {
    background: rgba(255, 255, 255, 0.055);
    border-color: rgba(255, 255, 255, 0.15);
  }
  .ws-cand-card.duplicate-used {
    background: rgba(244, 207, 122, 0.08);
    border-color: rgba(244, 207, 122, 0.34);
  }
  .ws-cand-card.selected {
    background: rgba(var(--accent-rgb), 0.11);
    border-color: rgba(var(--accent-rgb), 0.85);
    box-shadow: inset 0 0 0 1px rgba(var(--accent-rgb), 0.24);
  }
  .ws-cand-top {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 10px;
  }
  .ws-cand-title {
    font-size: 13px;
    font-weight: 700;
    color: #f4f3fa;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .ws-cand-score {
    font-size: 12px;
    font-weight: 700;
    color: #e2def4;
    flex-shrink: 0;
  }
  .ws-cand-bottom {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }
  .ws-cand-ep {
    font-size: 11.5px;
    color: #a59fb9;
    white-space: nowrap;
    flex-shrink: 0;
  }

  /* DETAILS CARD */
  .ws-details {
    flex: 0 0 auto;
    border-radius: 9px;
    border: 1px solid rgba(255, 255, 255, 0.06);
    background: rgba(15, 13, 24, 0.52);
    padding: 10px 12px;
  }
  .ws-details-cap {
    font-size: 11px;
    color: #8f89a6;
  }
  .ws-details-head {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 10px;
    margin-top: 1px;
    margin-bottom: 9px;
  }
  .ws-details-title {
    font-size: 16.5px;
    font-weight: 700;
    color: #f6f4fc;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .ws-details-ids {
    font-size: 11px;
    color: #8f89a6;
    white-space: nowrap;
    flex-shrink: 0;
  }
  .ws-details-body {
    display: flex;
    gap: 12px;
    align-items: stretch;
  }
  .ws-poster {
    width: 106px;
    height: 150px;
    border-radius: 8px;
    flex-shrink: 0;
    overflow: hidden;
    border: 1px solid rgba(255, 255, 255, 0.10);
    background: rgba(var(--accent-rgb), 0.10);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    font-weight: 700;
    color: var(--accent);
  }
  .ws-poster img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }
  .ws-detail-grid {
    flex: 1;
    min-width: 0;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 7px;
  }
  .ws-detail-box {
    border-radius: 7px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    background: rgba(255, 255, 255, 0.025);
    padding: 6px 10px;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }
  .ws-detail-k {
    font-size: 10.5px;
    color: #938da9;
  }
  .ws-detail-v {
    margin-top: 2px;
    font-size: 12.5px;
    font-weight: 700;
    color: #f3f2fa;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .ws-detail-v.ok { color: #95e39d; }
  .ws-detail-v.cyan { color: #8be0ea; }
  .ws-detail-v.warn { color: #f4cf7a; }

  /* BOTTOM STATUS BAR */
  .ws-statusbar {
    flex: 0 0 auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 9px 14px;
    background: rgba(18, 16, 28, 0.90);
    border-top: 1px solid rgba(255, 255, 255, 0.07);
    flex-wrap: wrap;
  }
  .ws-badges {
    display: flex;
    align-items: center;
    gap: 7px;
    flex-wrap: wrap;
  }
  .ws-sbadge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 11.5px;
    font-weight: 700;
    border: 1px solid transparent;
    white-space: nowrap;
  }
  .ws-sbadge.rec { background: rgba(142, 227, 149, 0.14); color: #96e49c; border-color: rgba(142, 227, 149, 0.30); }
  .ws-sbadge.all { background: rgba(154, 168, 214, 0.13); color: #c7d1ef; border-color: rgba(154, 168, 214, 0.25); }
  .ws-sbadge.rev { background: rgba(244, 207, 122, 0.14); color: #f4cf7a; border-color: rgba(244, 207, 122, 0.32); cursor: pointer; }
  .ws-sbadge.rev.zero { background: rgba(142, 227, 149, 0.12); color: #96e49c; border-color: rgba(142, 227, 149, 0.25); }
  .ws-sbadge.api { background: rgba(143, 227, 233, 0.12); color: #93dde4; border-color: rgba(143, 227, 233, 0.24); }
  .ws-sbadge.prog { background: rgba(234, 125, 167, 0.13); color: #e8a4c0; border-color: rgba(234, 125, 167, 0.25); }
  .ws-sbadge.logs { background: rgba(255, 255, 255, 0.05); color: #c2bdd6; border-color: rgba(255, 255, 255, 0.12); cursor: pointer; }
  .ws-sbadge.logs:hover { background: rgba(255, 255, 255, 0.10); color: #ffffff; }

  .ws-status-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
    margin-left: auto;
  }
  .btn-export-ready {
    background: linear-gradient(90deg, #ff7c9c 0%, #ffd166 24%, #82e39c 50%, #6dd5fa 76%, #c79bf3 100%) !important;
    background-size: 240% 100% !important;
    color: #14111b !important;
    box-shadow: 0 0 18px rgba(143, 227, 233, 0.36), 0 0 28px rgba(234, 125, 167, 0.24) !important;
    animation: exportShine 4s linear infinite;
  }
  @keyframes exportShine {
    0% { background-position: 0% 50%; }
    100% { background-position: 240% 50%; }
  }

  /* MODALS (Poradnik & Confirm) */
  .modal-overlay {
    position: absolute;
    inset: 0;
    z-index: 40;
    background: rgba(10, 9, 17, 0.68);
    backdrop-filter: blur(12px);
    -webkit-backdrop-filter: blur(12px);
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 20px;
  }
  .modal-panel {
    width: 100%;
    max-width: 680px;
    max-height: calc(100vh - 70px);
    overflow-y: auto;
    border-radius: 12px;
    padding: 20px 22px;
    background: linear-gradient(155deg, rgba(29, 25, 40, 0.96) 0%, rgba(19, 17, 29, 0.98) 100%);
    border: 1px solid rgba(255, 255, 255, 0.13);
    box-shadow: 0 28px 68px rgba(0, 0, 0, 0.62);
  }
  .modal-panel.compact { max-width: 470px; }
  .modal-head {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 14px;
  }
  .modal-title { font-size: 18px; font-weight: 700; color: #f6f4fc; }
  .help-sec { margin-top: 13px; }
  .help-sec h4 { font-size: 12.5px; font-weight: 700; color: #e8e5f7; margin-bottom: 7px; }
  .help-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 7px;
  }
  .help-chip {
    border-radius: 8px;
    padding: 8px 10px;
    background: rgba(255, 255, 255, 0.035);
    border: 1px solid rgba(255, 255, 255, 0.08);
    font-size: 11.5px;
    color: #c2bdd6;
  }
  .help-chip strong { display: block; color: #f4f3fa; margin-bottom: 2px; }
  .kbd {
    display: inline-block;
    padding: 1px 6px;
    border-radius: 4px;
    border: 1px solid rgba(255, 255, 255, 0.18);
    background: rgba(255, 255, 255, 0.07);
    font-family: Consolas, monospace;
    font-size: 11px;
    color: #f4f3fa;
    margin-right: 4px;
  }
  .ws-entry-list::-webkit-scrollbar,
  .ws-results-box::-webkit-scrollbar,
  .modal-panel::-webkit-scrollbar { width: 7px; }
  .ws-entry-list::-webkit-scrollbar-thumb,
  .ws-results-box::-webkit-scrollbar-thumb,
  .modal-panel::-webkit-scrollbar-thumb {
    background: rgba(var(--accent-rgb), 0.28);
    border-radius: 999px;
  }

  .hidden { display: none !important; }
</style>
</head>
<body>
<div class="app">
  <!-- TOP HEADER BAR -->
  <header class="topbar">
    <div class="brand">
      <div class="brand-row">
        <svg class="brand-logo" viewBox="0 0 32 32" aria-hidden="true">
          <rect width="32" height="32" rx="7" fill="#231d32" />
          <polygon points="16,4.5 26.5,11.5 16,16.5 5.5,11.5" fill="#cba6f7" />
          <polygon points="5.5,12.8 15.2,17.6 15.2,27.5 5.5,20.8" fill="#89dce8" />
          <polygon points="26.5,12.8 16.8,17.6 16.8,27.5 26.5,20.8" fill="#ea7da7" />
        </svg>
        <span class="brand-title">ShindenAniListSync</span>
      </div>
      <button id="statusBadge" class="brand-status" type="button" title="Przejdź do ustawień połączenia">
        <svg viewBox="0 0 20 20" fill="currentColor">
          <circle cx="10" cy="10" r="8.5" />
          <path d="M6.4 10.3l2.3 2.3 4.9-5" fill="none" stroke="#141816" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
        <span id="statusText">Gotowy · eksport publiczny działa</span>
      </button>
    </div>

    <nav class="tabs" role="tablist">
      <button class="tab active" data-tab="import" role="tab">Import XML</button>
      <button class="tab" data-tab="export" role="tab">Eksport listy</button>
      <button class="tab" data-tab="auth" role="tab">Połączenie</button>
    </nav>

    <div class="search-group">
      <input id="topInput" class="top-input" type="text" placeholder="Wybierz lub upuść plik XML z ShindenToAniList" autocomplete="off" />
      <button id="topBtn" class="top-btn" type="button">Wybierz</button>
    </div>
  </header>

  <!-- MAIN CANVAS -->
  <main class="stage-wrap">
    <section id="stage" class="stage">
      <!-- 1:1 TRACED LOW-POLY CRYSTAL SHARDS WITH LEFT->RIGHT WAVE LAYERS -->
      <div id="crystalLayers" class="crystal-layers" aria-hidden="true"></div>

      <!-- Live drifting subtle micro-triangles -->
      <canvas id="particlesCanvas" class="particles"></canvas>

      <!-- Main views -->
      <div class="view-layer">
        <!-- TAB 1: IMPORT XML -->
        <div id="page-import" class="page active">
          <div id="importIdle" class="hero" title="Kliknij, aby wybrać plik XML">
            <h1>Wczytaj plik XML, aby<br />rozpocząć import do AniList</h1>
            <p>Upuść plik z ShindenToAniList w dowolnym miejscu okna albo wybierz go powyżej.</p>
            <div class="hero-actions">
              <button id="pickXmlChip" class="hero-chip" type="button">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M12 16V4m0 0l-4 4m4-4l4 4" /><path d="M4 17v2a2 2 0 002 2h12a2 2 0 002-2v-2" />
                </svg>
                Wybierz plik .xml
              </button>
            </div>
          </div>

          <div id="importPreview" class="ws-shell hidden"></div>

          <div id="importDone" class="glass-card hidden">
            <div class="card-head">
              <div class="card-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <circle cx="12" cy="12" r="9" /><polyline points="8.5 12.5 11 15 15.8 9.5" />
                </svg>
              </div>
              <div class="card-head-text">
                <div class="card-title">Import zakończony</div>
                <div id="importDoneSub" class="card-sub">Lista została zaktualizowana na AniList</div>
              </div>
              <span id="importDoneTime" class="pill-badge ok">0s</span>
            </div>
            <div class="card-actions">
              <button id="goExportAfterImport" class="btn btn-primary" type="button">Eksportuj listę z AniList</button>
              <button id="newImportBtn" class="btn btn-ghost" type="button">Wczytaj inny XML</button>
            </div>
          </div>
        </div>

        <!-- TAB 2: EKSPORT LISTY (XML LUB PROFIL) -->
        <div id="page-export" class="page">
          <div id="exportIdle" class="hero">
            <h1>Wczytaj plik XML lub profil,<br />aby wyeksportować listę</h1>
            <p>Daj plik XML z ShindenToAniList albo wpisz nick AniList powyżej — aplikacja odczyta wszystkie anime i zapisze gotowy plik bez logowania.</p>
            <div class="hero-actions">
              <button id="exportPickXmlChip" class="hero-chip" type="button">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
                  <polyline points="14 2 14 8 20 8" />
                </svg>
                Wybierz plik .xml
              </button>
              <button id="quickExportChip" class="hero-chip hidden" type="button"></button>
            </div>
          </div>

          <div id="exportPreview" class="ws-shell hidden"></div>
        </div>

        <!-- TAB 3: POŁĄCZENIE -->
        <div id="page-auth" class="page">
          <div class="glass-card">
            <div class="card-head">
              <div class="card-icon">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <rect x="4" y="11" width="16" height="10" rx="2.5" />
                  <path d="M8 11V7a4 4 0 018 0v4" />
                </svg>
              </div>
              <div class="card-head-text">
                <div class="card-title">Połączenie z AniList</div>
                <div class="card-sub">Potrzebne tylko do wgrywania listy na konto i prywatnego eksportu</div>
              </div>
              <span id="authStatePill" class="pill-badge">Niezalogowano</span>
            </div>

            <div class="field-group">
              <label class="field-label" for="clientInput">Client ID aplikacji AniList</label>
              <div class="field-row">
                <input id="clientInput" class="field-input" type="text" placeholder="np. 12345" autocomplete="off" />
                <button id="openAuthBtn" class="btn btn-primary" type="button">Otwórz logowanie</button>
              </div>
            </div>

            <div class="field-group">
              <label class="field-label" for="redirectInput">Redirect URL (wklej w ustawieniach aplikacji AniList)</label>
              <div class="field-row">
                <input id="redirectInput" class="field-input mono" type="text" readonly />
                <button id="copyRedirectBtn" class="btn btn-ghost" type="button">Kopiuj</button>
              </div>
            </div>

            <div class="divider"></div>

            <div class="field-group">
              <label class="field-label" for="tokenInput">Token dostępu (zapisywany wyłącznie lokalnie na tym komputerze)</label>
              <div class="field-row">
                <input id="tokenInput" class="field-input" type="password" placeholder="Wklej access_token ze strony po zalogowaniu" autocomplete="off" />
                <button id="toggleTokenBtn" class="btn btn-ghost" type="button" title="Pokaż lub ukryj">Pokaż</button>
                <button id="saveTokenBtn" class="btn btn-primary" type="button">Zapisz i sprawdź</button>
              </div>
            </div>

            <div style="display:flex; align-items:center; justify-content:space-between; gap:12px; margin-top:16px;">
              <button id="openDevBtn" class="link-btn" type="button">Utwórz aplikację w AniList → Settings → Developer</button>
              <button id="logoutBtn" class="btn btn-ghost hidden" style="padding:7px 14px; font-size:12px;" type="button">Wyloguj</button>
            </div>
          </div>
        </div>
      </div>

      <!-- BLURRED BACKDROP + PROGRESS MODAL (1:1 v1_card_14_5.png) -->
      <div id="stageBlur" class="stage-blur"></div>
      <div id="progressWrap" class="progress-wrap">
        <div class="glass-card">
          <div class="card-head">
            <div class="card-icon">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M7 16a4 4 0 01-.88-7.9A5.5 5.5 0 0116.9 6.5a4.5 4.5 0 011.1 8.85" />
                <path d="M12 12v8m0 0l-3-3m3 3l3-3" />
              </svg>
            </div>
            <div class="card-head-text">
              <div id="progTitle" class="card-title">Pobieranie listy</div>
              <div id="progSub" class="card-sub">Łączenie z AniList</div>
            </div>
            <button id="cancelJobBtn" class="btn btn-cancel" type="button">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round">
                <circle cx="12" cy="12" r="9" /><line x1="9" y1="9" x2="15" y2="15" /><line x1="15" y1="9" x2="9" y2="15" />
              </svg>
              Anuluj
            </button>
          </div>

          <div class="prog-track">
            <div id="progFill" class="prog-fill indeterminate"></div>
          </div>
          <div class="prog-meta">
            <span id="progCount">Przygotowanie...</span>
            <span id="progElapsed">0s</span>
          </div>

          <div class="prog-body">
            <div id="progPill" class="prog-pill">Wczytywanie danych</div>
            <div id="progRecent" class="prog-recent"></div>
          </div>
        </div>
      </div>

      <!-- DRAG & DROP OVERLAY -->
      <div class="drop-ring">Upuść plik XML, aby go wczytać</div>

      <!-- PORADNIK MODAL (ShindenToAnilist WorkflowHelp 1:1) -->
      <div id="helpModal" class="modal-overlay hidden" role="dialog" aria-modal="true" aria-labelledby="helpModalTitle">
        <div class="modal-panel">
          <div class="modal-head">
            <h2 id="helpModalTitle" class="modal-title">Jak przenieść listę?</h2>
            <button id="closeHelpBtn" class="btn btn-ghost" style="padding:5px 11px;" type="button">Zamknij</button>
          </div>
          <p style="font-size:12.5px; color:#c8c3dc; line-height:1.5;">
            1. Wczytaj plik XML (np. z <strong>ShindenToAnilist</strong>) lub pobierz publiczny profil AniList.<br />
            2. Zacznij od zakładki <strong>Ręczna interwencja</strong>: wybierz wpis po lewej, wpisz tytuł lub ID po prawej i kliknij pasujący wynik z AniList (lub zignoruj ikoną <strong>⊘</strong>).<br />
            3. Zapisz czysty eksport przyciskiem <strong>Eksport</strong> i wgraj go na AniList, MyAnimeList albo ShareSpotApp.
          </p>
          <div class="help-sec">
            <h4>Oznaczenia wpisów</h4>
            <div class="help-grid">
              <div class="help-chip"><strong>Automatyczne</strong>Aplikacja dopasowała anime automatycznie po ID</div>
              <div class="help-chip" style="border-color:rgba(240,168,194,0.35);"><strong>Do sprawdzenia</strong>Brak pewnego dopasowania — wybierz wynik ręcznie</div>
              <div class="help-chip" style="border-color:rgba(143,227,233,0.35);"><strong>Ręczne</strong>Wybrane przez Ciebie dopasowanie z wyników</div>
              <div class="help-chip" style="opacity:0.7;"><strong>Ignorowane</strong>Pominięte przy eksporcie i imporcie</div>
            </div>
          </div>
          <div class="help-sec">
            <h4>Skróty klawiszowe</h4>
            <div class="help-grid">
              <div class="help-chip"><span class="kbd">/</span><span class="kbd">Ctrl+F</span> Szukaj tytułu w AniList</div>
              <div class="help-chip"><span class="kbd">←</span><span class="kbd">→</span> Przełącz między listą a wynikami</div>
              <div class="help-chip"><span class="kbd">↑</span><span class="kbd">↓</span> Zmień wpis lub wynik</div>
              <div class="help-chip"><span class="kbd">Enter</span> Wybierz · <span class="kbd">Ctrl+Enter</span> Wybierz i dalej</div>
            </div>
          </div>
          <div class="help-sec" style="display:flex; align-items:center; justify-content:space-between; gap:8px; flex-wrap:wrap; border-top:1px solid rgba(255,255,255,0.08); padding-top:12px;">
            <div style="display:flex; gap:8px; flex-wrap:wrap;">
              <button class="btn btn-ghost ext-link-btn" data-url="https://anilist.co/settings/import" style="padding:7px 12px; font-size:12px;" type="button">AniList Import ↗</button>
              <button class="btn btn-ghost ext-link-btn" data-url="https://myanimelist.net/import.php" style="padding:7px 12px; font-size:12px;" type="button">MyAnimeList Import ↗</button>
              <button class="btn btn-ghost ext-link-btn" data-url="https://sharespotapp.com/" style="padding:7px 12px; font-size:12px;" type="button">ShareSpotApp ↗</button>
            </div>
            <button id="helpOpenLogsBtn" class="btn btn-ghost" style="padding:7px 12px; font-size:12px;" type="button">Folder logów</button>
          </div>
        </div>
      </div>

      <!-- CONFIRM DIALOG MODAL -->
      <div id="confirmModal" class="modal-overlay hidden" role="dialog" aria-modal="true" aria-labelledby="confirmModalTitle">
        <div class="modal-panel compact">
          <div class="modal-head">
            <h2 id="confirmModalTitle" class="modal-title">Potwierdź działanie</h2>
          </div>
          <p id="confirmModalBody" style="font-size:13px; color:#cbc6df; line-height:1.5;"></p>
          <div id="confirmModalActions" class="card-actions" style="justify-content:flex-end; margin-top:18px;"></div>
        </div>
      </div>

      <!-- TOASTS (1:1 v1_toast_15_5.png) -->
      <div id="toastStack" class="toast-stack"></div>
    </section>
  </main>
</div>

"""
