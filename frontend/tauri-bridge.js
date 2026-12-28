(() => {
  const tauri = window.__TAURI__;
  if (!tauri || !tauri.core || typeof tauri.core.invoke !== "function") {
    return;
  }

  const invoke = tauri.core.invoke;
  const listen = tauri.event && tauri.event.listen ? tauri.event.listen : null;

  const api = {
    get_initial_state: () => invoke("get_initial_state"),
    save_fields: (client = "", user = "") => invoke("save_fields", { client, user }),
    save_and_verify_token: (token, client = "") => invoke("save_and_verify_token", { token, client }),
    verify_saved_token: () => invoke("verify_saved_token"),
    logout: () => invoke("logout"),
    open_auth: (clientId) => invoke("open_auth", { clientId }),
    open_dev_settings: () => invoke("open_dev_settings"),
    copy_text: (text) => invoke("copy_text", { text }),
    open_logs_dir: () => invoke("open_logs_dir"),
    open_in_explorer: (path) => invoke("open_in_explorer", { path }),
    open_external_url: (url) => invoke("open_external_url", { url }),
    search_anilist_candidates: (query, sourceItem = null) =>
      invoke("search_anilist_candidates", { query, sourceItem }),
    pick_xml: (targetTab = "export") => invoke("pick_xml", { targetTab }),
    start_load_xml: (path, targetTab = "export") => invoke("start_load_xml", { path, targetTab }),
    start_load_xml_content: (filename, content, targetTab = "export") =>
      invoke("start_load_xml_content", { filename, content, targetTab }),
    start_load_xml_bytes: (filename, bytes, targetTab = "export") =>
      invoke("start_load_xml_bytes", { filename, bytes, targetTab }),
    start_load_profile: (username) => invoke("start_load_profile", { username }),
    export_loaded_list: (payload) => invoke("export_loaded_list", { payload }),
    cancel_job: () => invoke("cancel_job"),
    start_import: (path) => invoke("start_import", { path }),
    start_import_items: (payload) => invoke("start_import_items", { payload }),
  };

  window.pywebview = { api };
  window.__tauriBridgeActive = true;

  if (listen) {
    listen("backend-event", (event) => {
      if (window.__onBackendEvent && event && event.payload) {
        window.__onBackendEvent(event.payload);
      }
    });

    const handleDragType = (type, payload) => {
      const stage = document.getElementById("stage");
      if (type === "enter" || type === "over") {
        if (stage) stage.classList.add("dragover");
      } else if (type === "leave") {
        if (stage) stage.classList.remove("dragover");
      } else if (type === "drop") {
        if (stage) stage.classList.remove("dragover");
        const paths = payload && Array.isArray(payload.paths) ? payload.paths : [];
        if (paths.length > 0 && typeof window.__handleNativeFileDrop === "function") {
          window.__handleNativeFileDrop(paths[0]);
        }
      }
    };

    const webviewWin =
      tauri.webviewWindow && typeof tauri.webviewWindow.getCurrentWebviewWindow === "function"
        ? tauri.webviewWindow.getCurrentWebviewWindow()
        : null;

    if (webviewWin && typeof webviewWin.onDragDropEvent === "function") {
      webviewWin.onDragDropEvent((event) => {
        const p = event && event.payload ? event.payload : null;
        if (!p) return;
        handleDragType(p.type, p);
      });
    } else {
      listen("tauri://drag-enter", (e) => handleDragType("enter", e.payload));
      listen("tauri://drag-over", (e) => handleDragType("over", e.payload));
      listen("tauri://drag-leave", (e) => handleDragType("leave", e.payload));
      listen("tauri://drag-drop", (e) => handleDragType("drop", e.payload));
    }
  }

  window.dispatchEvent(new Event("pywebviewready"));
})();
