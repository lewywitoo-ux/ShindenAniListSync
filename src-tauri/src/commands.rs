use crate::anilist::{
    build_http_client, enrich_items_from_anilist, fetch_user_list, fetch_viewer,
    import_items_to_anilist, search_candidates, REDIRECT_URL,
};
use crate::config::{get_config_path, get_log_dir, load_config, log_line, save_config, APP_VERSION};
use crate::error::AppError;
use crate::models::{AppConfig, ExportPayload, ImportItemsPayload, MediaMeta, SourceItemHint};
use crate::xml_io::{
    merge_items_by_mal, parse_xml_bytes, parse_xml_file, write_export_file, MAX_XML_BYTES,
};
use reqwest::Client;
use serde_json::{json, Value};
use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::Instant;
use tauri::{AppHandle, Emitter, State};
use tauri_plugin_dialog::DialogExt;

pub struct AppState {
    pub config: Mutex<AppConfig>,
    pub config_path: PathBuf,
    pub busy: Arc<AtomicBool>,
    pub cancel: Arc<AtomicBool>,
    pub client: Client,
    pub search_cache: Arc<Mutex<HashMap<String, Vec<MediaMeta>>>>,
}

impl AppState {
    pub fn new() -> Self {
        let config_path = get_config_path();
        let config = load_config(&config_path);
        Self {
            config: Mutex::new(config),
            config_path,
            busy: Arc::new(AtomicBool::new(false)),
            cancel: Arc::new(AtomicBool::new(false)),
            client: build_http_client(),
            search_cache: Arc::new(Mutex::new(HashMap::new())),
        }
    }

    fn snapshot_config(&self) -> AppConfig {
        self.config.lock().map(|g| g.clone()).unwrap_or_default()
    }

    fn persist_config(&self, cfg: &AppConfig) -> Result<(), String> {
        save_config(&self.config_path, cfg)
    }

    fn try_acquire_job(&self) -> Result<BusyGuard, AppError> {
        if self
            .busy
            .compare_exchange(false, true, Ordering::SeqCst, Ordering::SeqCst)
            .is_err()
        {
            return Err(AppError::busy());
        }
        self.cancel.store(false, Ordering::SeqCst);
        Ok(BusyGuard {
            flag: Arc::clone(&self.busy),
        })
    }
}

struct BusyGuard {
    flag: Arc<AtomicBool>,
}

impl Drop for BusyGuard {
    fn drop(&mut self) {
        self.flag.store(false, Ordering::SeqCst);
    }
}

fn emit_event(app: &AppHandle, event: &str, data: Value) {
    let _ = app.emit(
        "backend-event",
        json!({
            "event": event,
            "data": data,
        }),
    );
}

fn emit_job_error(app: &AppHandle, kind: &str, err: &AppError) {
    let cancelled = err.code == "CANCELLED";
    if cancelled {
        emit_event(
            app,
            "job_error",
            json!({
                "kind": kind,
                "cancelled": true,
                "message": err.message,
            }),
        );
    } else {
        emit_event(
            app,
            "job_error",
            json!({
                "kind": kind,
                "cancelled": false,
                "message": err.message,
                "error": err,
            }),
        );
    }
}

fn err_response(err: AppError) -> Value {
    json!({
        "ok": false,
        "error": err.message,
        "appError": err,
    })
}

fn percent_encode(input: &str) -> String {
    let mut out = String::with_capacity(input.len());
    for byte in input.bytes() {
        if byte.is_ascii_alphanumeric() || matches!(byte, b'-' | b'_' | b'.' | b'~') {
            out.push(byte as char);
        } else {
            out.push_str(&format!("%{byte:02X}"));
        }
    }
    out
}

fn sanitize_filename(name: &str) -> String {
    name.chars()
        .map(|ch| match ch {
            '<' | '>' | ':' | '"' | '/' | '\\' | '|' | '?' | '*' => '_',
            _ => ch,
        })
        .collect()
}

fn strip_quotes(raw: &str) -> String {
    raw.trim().trim_matches('"').to_string()
}

#[tauri::command]
pub fn get_initial_state(state: State<'_, AppState>) -> Value {
    let cfg = state.snapshot_config();
    let platform = match std::env::consts::OS {
        "windows" => "win32",
        "macos" => "darwin",
        other => other,
    };
    json!({
        "client": cfg.client,
        "user": cfg.user,
        "hasToken": !cfg.token.trim().is_empty(),
        "viewerName": cfg.viewer_name,
        "redirectUrl": REDIRECT_URL,
        "configPath": state.config_path.to_string_lossy(),
        "logDir": get_log_dir().to_string_lossy(),
        "appVersion": APP_VERSION,
        "platform": platform,
    })
}

#[tauri::command]
pub fn save_fields(client: Option<String>, user: Option<String>, state: State<'_, AppState>) -> Value {
    let mut cfg = state.snapshot_config();
    if let Some(c) = client {
        cfg.client = c.trim().to_string();
    }
    if let Some(u) = user {
        cfg.user = u.trim().to_string();
    }
    if let Err(e) = state.persist_config(&cfg) {
        return json!({ "ok": false, "error": e });
    }
    if let Ok(mut guard) = state.config.lock() {
        *guard = cfg;
    }
    json!({ "ok": true })
}

#[tauri::command]
pub async fn save_and_verify_token(
    token: String,
    client: Option<String>,
    state: State<'_, AppState>,
) -> Result<Value, String> {
    let tok = token.trim().to_string();
    let mut cfg = state.snapshot_config();
    if let Some(c) = client {
        let trimmed = c.trim();
        if !trimmed.is_empty() {
            cfg.client = trimmed.to_string();
        }
    }
    if tok.is_empty() {
        let err = AppError::auth_error(
            "Wklej token dostępu z AniList.",
            "Pole tokenu jest puste.",
        );
        return Ok(err_response(err));
    }

    match fetch_viewer(&state.client, &tok).await {
        Ok(viewer_name) => {
            cfg.token = tok;
            cfg.viewer_name = viewer_name.clone();
            if cfg.user.is_empty() {
                cfg.user = viewer_name.clone();
            }
            if let Err(e) = state.persist_config(&cfg) {
                return Ok(err_response(AppError::auth_error(e, "")));
            }
            if let Ok(mut guard) = state.config.lock() {
                *guard = cfg;
            }
            Ok(json!({
                "ok": true,
                "viewerName": viewer_name,
                "hasToken": true,
            }))
        }
        Err(err) => Ok(err_response(err)),
    }
}

#[tauri::command]
pub async fn verify_saved_token(state: State<'_, AppState>) -> Result<Value, String> {
    let mut cfg = state.snapshot_config();
    let tok = cfg.token.trim().to_string();
    if tok.is_empty() {
        return Ok(json!({
            "ok": false,
            "hasToken": false,
            "viewerName": "",
        }));
    }

    match fetch_viewer(&state.client, &tok).await {
        Ok(viewer_name) => {
            cfg.viewer_name = viewer_name.clone();
            let _ = state.persist_config(&cfg);
            if let Ok(mut guard) = state.config.lock() {
                *guard = cfg;
            }
            Ok(json!({
                "ok": true,
                "hasToken": true,
                "viewerName": viewer_name,
            }))
        }
        Err(err) => Ok(json!({
            "ok": false,
            "hasToken": true,
            "error": err.message,
            "appError": err,
            "viewerName": cfg.viewer_name,
        })),
    }
}

#[tauri::command]
pub fn logout(state: State<'_, AppState>) -> Value {
    let mut cfg = state.snapshot_config();
    cfg.token.clear();
    cfg.viewer_name.clear();
    let _ = state.persist_config(&cfg);
    if let Ok(mut guard) = state.config.lock() {
        *guard = cfg;
    }
    json!({ "ok": true })
}

#[tauri::command]
pub fn open_auth(client_id: String, state: State<'_, AppState>) -> Value {
    let cid = client_id.trim().to_string();
    if cid.is_empty() {
        let err = AppError::new(
            "MISSING_CLIENT_ID",
            "validation",
            "Brak Client ID",
            "Najpierw wpisz Client ID aplikacji utworzonej w AniList.",
        )
        .with_hint("Znajdziesz je w ustawieniach deweloperskich AniList (Settings → Developer).");
        return err_response(err);
    }
    let mut cfg = state.snapshot_config();
    cfg.client = cid.clone();
    let _ = state.persist_config(&cfg);
    if let Ok(mut guard) = state.config.lock() {
        *guard = cfg;
    }
    let url = format!(
        "https://anilist.co/api/v2/oauth/authorize?client_id={}&response_type=token",
        percent_encode(&cid)
    );
    if let Err(e) = open::that_detached(&url) {
        return json!({ "ok": false, "error": format!("Nie udało się otworzyć przeglądarki: {e}") });
    }
    json!({ "ok": true })
}

#[tauri::command]
pub fn open_dev_settings() -> Value {
    match open::that_detached("https://anilist.co/settings/developer") {
        Ok(()) => json!({ "ok": true }),
        Err(e) => json!({ "ok": false, "error": e.to_string() }),
    }
}

#[tauri::command]
pub fn copy_text(text: String) -> Value {
    match arboard::Clipboard::new().and_then(|mut cb| cb.set_text(text)) {
        Ok(()) => json!({ "ok": true }),
        Err(e) => {
            log_line("WARN", &format!("copy_text failed: {e}"));
            json!({ "ok": false, "error": e.to_string() })
        }
    }
}

#[tauri::command]
pub fn open_logs_dir() -> Value {
    let dir = get_log_dir();
    if let Err(e) = fs::create_dir_all(&dir) {
        return json!({ "ok": false, "error": e.to_string() });
    }
    open_path_in_system(&dir)
}

#[tauri::command]
pub fn open_in_explorer(path: String) -> Value {
    open_path_in_system(Path::new(&path))
}

fn open_path_in_system(p: &Path) -> Value {
    #[cfg(target_os = "windows")]
    {
        let res = if p.is_dir() {
            Command::new("explorer").arg(p).spawn()
        } else if p.exists() {
            Command::new("explorer")
                .arg(format!("/select,{}", p.to_string_lossy()))
                .spawn()
        } else if let Some(parent) = p.parent() {
            Command::new("explorer").arg(parent).spawn()
        } else {
            return json!({ "ok": false, "error": "Ścieżka nie istnieje." });
        };
        return match res {
            Ok(_) => json!({ "ok": true }),
            Err(e) => json!({ "ok": false, "error": e.to_string() }),
        };
    }

    #[cfg(target_os = "macos")]
    {
        let target = if p.exists() {
            p
        } else {
            p.parent().unwrap_or(p)
        };
        let mut cmd = Command::new("open");
        if !target.is_dir() {
            cmd.arg("-R");
        }
        cmd.arg(target);
        return match cmd.spawn() {
            Ok(_) => json!({ "ok": true }),
            Err(e) => json!({ "ok": false, "error": e.to_string() }),
        };
    }

    #[cfg(all(not(target_os = "windows"), not(target_os = "macos")))]
    {
        let target = if p.is_dir() {
            p
        } else {
            p.parent().unwrap_or(p)
        };
        match Command::new("xdg-open").arg(target).spawn() {
            Ok(_) => json!({ "ok": true }),
            Err(e) => {
                log_line("WARN", &format!("open_in_explorer failed: {e}"));
                json!({ "ok": false, "error": format!("Nie udało się otworzyć folderu (xdg-open): {e}") })
            }
        }
    }
}

#[tauri::command]
pub fn open_external_url(url: String) -> Value {
    let u = url.trim();
    if !(u.starts_with("https://") || u.starts_with("http://")) {
        return json!({ "ok": false, "error": "Dozwolone są tylko adresy http/https." });
    }
    match open::that_detached(u) {
        Ok(()) => json!({ "ok": true }),
        Err(e) => {
            log_line("WARN", &format!("open_external_url failed for {u}: {e}"));
            json!({ "ok": false, "error": e.to_string() })
        }
    }
}

#[tauri::command]
pub async fn search_anilist_candidates(
    query: String,
    source_item: Option<SourceItemHint>,
    state: State<'_, AppState>,
) -> Result<Value, String> {
    let src = source_item.unwrap_or_default();
    match search_candidates(&state.client, &state.search_cache, &query, &src).await {
        Ok((candidates, api_ms)) => Ok(json!({
            "ok": true,
            "candidates": candidates,
            "apiMs": api_ms,
        })),
        Err(err) => {
            log_line(
                "WARN",
                &format!("search_anilist_candidates failed for '{query}': {}", err.message),
            );
            Ok(err_response(err))
        }
    }
}

fn spawn_load_parsed(
    app: AppHandle,
    client: Client,
    cancel: Arc<AtomicBool>,
    guard: BusyGuard,
    mut items: Vec<crate::models::AnimeItem>,
    xml_user: String,
    target_tab: String,
    display_name: String,
    source_path: String,
    display_path: String,
) {
    tauri::async_runtime::spawn(async move {
        let _guard = guard;
        let t0 = Instant::now();
        let unique_ids = items
            .iter()
            .filter_map(|it| it.mal_id.filter(|&id| id > 0))
            .collect::<std::collections::HashSet<_>>()
            .len();

        log_line(
            "INFO",
            &format!(
                "Loaded XML '{display_name}': {} entries ({unique_ids} unique MAL IDs)",
                items.len()
            ),
        );

        emit_event(
            &app,
            "job_start",
            json!({
                "kind": "load_list",
                "title": "Wczytywanie pliku XML",
                "subtitle": format!("Odczytywanie {} pozycji z {display_name}", items.len()),
                "total": unique_ids,
            }),
        );

        let app_prog = app.clone();
        let res = enrich_items_from_anilist(&client, &mut items, &cancel, move |cur, tot, label| {
            emit_event(
                &app_prog,
                "job_progress",
                json!({
                    "kind": "load_list",
                    "current": cur,
                    "total": tot,
                    "elapsed": t0.elapsed().as_secs(),
                    "label": label,
                }),
            );
        })
        .await;

        match res {
            Ok((matched_count, warning, api_elapsed)) => {
                let (_, dup_count) = merge_items_by_mal(&items);
                let missing_mal = items.iter().filter(|it| it.mal_id.is_none()).count();
                let total_elapsed = t0.elapsed().as_secs_f64();
                let program_elapsed = (total_elapsed - api_elapsed).max(0.01);

                log_line(
                    "INFO",
                    &format!(
                        "XML match complete '{display_name}': matched={matched_count}/{} dups={dup_count} api={api_elapsed:.2}s prog={program_elapsed:.2}s",
                        items.len()
                    ),
                );

                emit_event(
                    &app,
                    "job_done",
                    json!({
                        "kind": "load_list",
                        "sourceKind": "xml",
                        "targetTab": target_tab,
                        "sourceName": display_name,
                        "sourcePath": source_path,
                        "displayPath": display_path,
                        "xmlUser": xml_user,
                        "items": items,
                        "total": items.len(),
                        "uniqueMal": unique_ids,
                        "matchedCount": matched_count,
                        "missingMal": missing_mal,
                        "duplicateCount": dup_count,
                        "warning": warning,
                        "elapsed": total_elapsed as u64,
                        "apiElapsed": (api_elapsed * 100.0).round() / 100.0,
                        "programElapsed": (program_elapsed * 100.0).round() / 100.0,
                    }),
                );
            }
            Err(err) => {
                emit_job_error(&app, "load_list", &err);
            }
        }
    });
}

fn begin_load_xml_from_path(
    app: AppHandle,
    state: &AppState,
    raw_path: &str,
    target_tab: &str,
) -> Value {
    let guard = match state.try_acquire_job() {
        Ok(g) => g,
        Err(err) => return err_response(err),
    };

    let cleaned = strip_quotes(raw_path);
    if cleaned.is_empty() {
        return err_response(AppError::file_not_found(raw_path));
    }
    let path = Path::new(&cleaned);
    let display_name = path
        .file_name()
        .and_then(|s| s.to_str())
        .filter(|s| !s.is_empty())
        .unwrap_or(&cleaned)
        .to_string();

    let (items, xml_user) = match parse_xml_file(path, &display_name) {
        Ok(parsed) => parsed,
        Err(err) => {
            log_line(
                "WARN",
                &format!("Rejected XML file '{display_name}' ({}): {}", err.code, err.message),
            );
            return err_response(err);
        }
    };

    let tab = if target_tab == "import" { "import" } else { "export" }.to_string();
    spawn_load_parsed(
        app,
        state.client.clone(),
        Arc::clone(&state.cancel),
        guard,
        items,
        xml_user,
        tab,
        display_name,
        cleaned.clone(),
        cleaned,
    );
    json!({ "ok": true })
}

#[tauri::command]
pub async fn pick_xml(
    target_tab: Option<String>,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Result<Value, String> {
    if state.busy.load(Ordering::SeqCst) {
        return Ok(err_response(AppError::busy()));
    }

    let app_for_dialog = app.clone();
    let picked = tauri::async_runtime::spawn_blocking(move || {
        app_for_dialog
            .dialog()
            .file()
            .set_title("Wybierz plik XML")
            .add_filter("Pliki XML", &["xml"])
            .add_filter("Wszystkie pliki", &["*"])
            .blocking_pick_file()
    })
    .await
    .map_err(|e| format!("Błąd okna wyboru pliku: {e}"))?;

    let Some(file_path) = picked else {
        return Ok(json!({ "ok": false, "cancelled": true }));
    };

    let path_str = match file_path.into_path() {
        Ok(p) => p.to_string_lossy().to_string(),
        Err(e) => {
            return Ok(err_response(AppError::file_read_error(
                "wybrany plik",
                e.to_string(),
            )));
        }
    };

    let tab = target_tab.unwrap_or_else(|| "export".to_string());
    Ok(begin_load_xml_from_path(app, &state, &path_str, &tab))
}

#[tauri::command]
pub fn start_load_xml(
    path: String,
    target_tab: Option<String>,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Value {
    let tab = target_tab.unwrap_or_else(|| "export".to_string());
    begin_load_xml_from_path(app, &state, &path, &tab)
}

#[tauri::command]
pub fn start_load_xml_content(
    filename: String,
    content: String,
    target_tab: Option<String>,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Value {
    start_load_xml_bytes_inner(filename, content.into_bytes(), target_tab, app, &state)
}

#[tauri::command]
pub fn start_load_xml_bytes(
    filename: String,
    bytes: Vec<u8>,
    target_tab: Option<String>,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Value {
    start_load_xml_bytes_inner(filename, bytes, target_tab, app, &state)
}

fn start_load_xml_bytes_inner(
    filename: String,
    bytes: Vec<u8>,
    target_tab: Option<String>,
    app: AppHandle,
    state: &AppState,
) -> Value {
    let guard = match state.try_acquire_job() {
        Ok(g) => g,
        Err(err) => return err_response(err),
    };

    let display_name = Path::new(if filename.trim().is_empty() {
        "lista.xml"
    } else {
        filename.trim()
    })
    .file_name()
    .and_then(|s| s.to_str())
    .unwrap_or("lista.xml")
    .to_string();

    if bytes.len() > MAX_XML_BYTES {
        return err_response(AppError::file_too_large(
            &display_name,
            bytes.len() as u64,
            MAX_XML_BYTES,
        ));
    }

    let (items, xml_user) = match parse_xml_bytes(&bytes, &display_name) {
        Ok(parsed) => parsed,
        Err(err) => {
            log_line(
                "WARN",
                &format!("Rejected dropped file '{display_name}' ({}): {}", err.code, err.message),
            );
            return err_response(err);
        }
    };

    let tab = if target_tab.as_deref() == Some("import") {
        "import"
    } else {
        "export"
    }
    .to_string();

    spawn_load_parsed(
        app,
        state.client.clone(),
        Arc::clone(&state.cancel),
        guard,
        items,
        xml_user,
        tab,
        display_name.clone(),
        String::new(),
        display_name,
    );
    json!({ "ok": true })
}

#[tauri::command]
pub fn start_load_profile(username: String, app: AppHandle, state: State<'_, AppState>) -> Value {
    let guard = match state.try_acquire_job() {
        Ok(g) => g,
        Err(err) => return err_response(err),
    };

    let mut cfg = state.snapshot_config();
    let uname = username.trim().to_string();
    let token = if cfg.token.trim().is_empty() {
        None
    } else {
        Some(cfg.token.trim().to_string())
    };
    if uname.is_empty() && token.is_none() {
        let err = AppError::new(
            "MISSING_USERNAME",
            "validation",
            "Brak nazwy użytkownika",
            "Wpisz nazwę użytkownika AniList albo wybierz plik XML.",
        );
        return err_response(err);
    }

    cfg.user = uname.clone();
    let _ = state.persist_config(&cfg);
    if let Ok(mut guard_cfg) = state.config.lock() {
        *guard_cfg = cfg.clone();
    }

    let viewer_name = cfg.viewer_name;
    let client = state.client.clone();
    let cancel = Arc::clone(&state.cancel);

    tauri::async_runtime::spawn(async move {
        let _guard = guard;
        let t0 = Instant::now();
        let label_name = if !uname.is_empty() {
            uname.clone()
        } else if !viewer_name.is_empty() {
            viewer_name.clone()
        } else {
            "AniList".to_string()
        };

        emit_event(
            &app,
            "job_start",
            json!({
                "kind": "load_list",
                "title": "Pobieranie listy z AniList",
                "subtitle": format!("Wczytywanie profilu {label_name}"),
                "total": 0,
            }),
        );

        let app_prog = app.clone();
        let res = fetch_user_list(
            &client,
            &uname,
            &viewer_name,
            token.as_deref(),
            &cancel,
            move |cur, tot, label| {
                emit_event(
                    &app_prog,
                    "job_progress",
                    json!({
                        "kind": "load_list",
                        "current": cur,
                        "total": tot,
                        "elapsed": t0.elapsed().as_secs(),
                        "label": label,
                    }),
                );
            },
        )
        .await;

        match res {
            Ok(loaded) => {
                let total_elapsed = t0.elapsed().as_secs_f64();
                let program_elapsed = (total_elapsed - loaded.api_elapsed).max(0.01);
                let total = loaded.items.len();
                log_line(
                    "INFO",
                    &format!(
                        "Loaded profile '{}': {total} entries api={:.2}s prog={program_elapsed:.2}s",
                        loaded.target_name, loaded.api_elapsed
                    ),
                );
                emit_event(
                    &app,
                    "job_done",
                    json!({
                        "kind": "load_list",
                        "sourceKind": "profile",
                        "targetTab": "export",
                        "sourceName": loaded.target_name,
                        "sourcePath": "",
                        "xmlUser": loaded.target_name,
                        "items": loaded.items,
                        "total": total,
                        "uniqueMal": total.saturating_sub(loaded.missing_mal),
                        "matchedCount": total,
                        "missingMal": loaded.missing_mal,
                        "duplicateCount": 0,
                        "warning": "",
                        "elapsed": total_elapsed as u64,
                        "apiElapsed": (loaded.api_elapsed * 100.0).round() / 100.0,
                        "programElapsed": (program_elapsed * 100.0).round() / 100.0,
                    }),
                );
            }
            Err(err) => {
                log_line("WARN", &format!("Failed loading profile '{uname}': {}", err.message));
                emit_job_error(&app, "load_list", &err);
            }
        }
    });

    json!({ "ok": true })
}

#[tauri::command]
pub async fn export_loaded_list(
    payload: ExportPayload,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Result<Value, String> {
    if state.busy.load(Ordering::SeqCst) {
        return Ok(err_response(AppError::busy()));
    }
    let cfg = state.snapshot_config();
    let format_kind = if payload.format_kind.is_empty() {
        "xml_full".to_string()
    } else {
        payload.format_kind
    };
    let source_name = if payload.source_name.trim().is_empty() {
        "anilist_export".to_string()
    } else {
        payload.source_name.trim().to_string()
    };

    let mut raw_user = if !payload.user_name.trim().is_empty() {
        payload.user_name.trim().to_string()
    } else if !cfg.viewer_name.trim().is_empty() {
        cfg.viewer_name.trim().to_string()
    } else {
        cfg.user.trim().to_string()
    };
    if raw_user.contains('\\')
        || raw_user.contains('/')
        || raw_user.to_ascii_lowercase().ends_with(".xml")
    {
        raw_user = cfg.viewer_name;
    }

    let items = if payload.merge_duplicates {
        merge_items_by_mal(&payload.items).0
    } else {
        payload.items
    };
    if items.is_empty() {
        return Ok(err_response(AppError::export_error(
            "Lista jest pusta — najpierw wczytaj plik XML lub profil.",
            "Brak elementów do zapisania.",
        )));
    }

    let stem = if source_name.to_ascii_lowercase().ends_with(".xml") {
        Path::new(&source_name)
            .file_stem()
            .and_then(|s| s.to_str())
            .unwrap_or(&source_name)
            .to_string()
    } else {
        source_name
    };
    let ext = if format_kind == "json" { ".json" } else { ".xml" };
    let default_name = sanitize_filename(&format!("{stem}_AniList{ext}"));
    let filter_label = if ext == ".json" {
        "Pliki JSON"
    } else {
        "Pliki XML"
    };
    let filter_ext = if ext == ".json" { "json" } else { "xml" };

    let app_for_dialog = app.clone();
    let default_for_dialog = default_name.clone();
    let picked = tauri::async_runtime::spawn_blocking(move || {
        app_for_dialog
            .dialog()
            .file()
            .set_title("Zapisz wyeksportowaną listę")
            .set_file_name(&default_for_dialog)
            .add_filter(filter_label, &[filter_ext])
            .add_filter("Wszystkie pliki", &["*"])
            .blocking_save_file()
    })
    .await
    .map_err(|e| format!("Błąd okna zapisu pliku: {e}"))?;

    let Some(dest_fp) = picked else {
        return Ok(json!({ "ok": false, "cancelled": true }));
    };
    let mut out_path = match dest_fp.into_path() {
        Ok(p) => p,
        Err(e) => {
            return Ok(err_response(AppError::export_error(
                "Nie udało się odczytać ścieżki zapisu.",
                e.to_string(),
            )));
        }
    };
    let out_str_lower = out_path.to_string_lossy().to_ascii_lowercase();
    if !out_str_lower.ends_with(ext) {
        let mut s = out_path.into_os_string();
        s.push(ext);
        out_path = PathBuf::from(s);
    }

    match write_export_file(&items, &format_kind, &out_path, &raw_user) {
        Ok(written) => {
            let file_name = out_path
                .file_name()
                .and_then(|s| s.to_str())
                .unwrap_or(&default_name)
                .to_string();
            Ok(json!({
                "ok": true,
                "count": written,
                "path": out_path.to_string_lossy(),
                "fileName": file_name,
                "formatKind": format_kind,
            }))
        }
        Err(err) => Ok(err_response(err)),
    }
}

#[tauri::command]
pub fn cancel_job(state: State<'_, AppState>) -> Value {
    state.cancel.store(true, Ordering::SeqCst);
    json!({ "ok": true })
}

fn spawn_import_task(
    app: AppHandle,
    client: Client,
    cancel: Arc<AtomicBool>,
    guard: BusyGuard,
    entries: Vec<crate::models::AnimeItem>,
    token: String,
) {
    tauri::async_runtime::spawn(async move {
        let _guard = guard;
        let t0 = Instant::now();
        let total = entries.len();

        emit_event(
            &app,
            "job_start",
            json!({
                "kind": "import",
                "title": "Importowanie listy",
                "subtitle": "Zapisywanie wpisów na Twoim profilu AniList",
                "total": total,
            }),
        );

        let app_prog = app.clone();
        let res = import_items_to_anilist(
            &client,
            &entries,
            &token,
            &cancel,
            move |cur, tot, label, log_entry| {
                let mut payload = json!({
                    "kind": "import",
                    "current": cur,
                    "total": tot,
                    "elapsed": t0.elapsed().as_secs(),
                    "label": label,
                });
                if let Some(log) = log_entry {
                    if let Some(obj) = payload.as_object_mut() {
                        obj.insert("log".to_string(), Value::String(log));
                    }
                }
                emit_event(&app_prog, "job_progress", payload);
            },
        )
        .await;

        match res {
            Ok((done, skipped)) => {
                log_line(
                    "INFO",
                    &format!("Import complete: done={done} skipped={skipped} total={total}"),
                );
                emit_event(
                    &app,
                    "job_done",
                    json!({
                        "kind": "import",
                        "done": done,
                        "skipped": skipped,
                        "total": total,
                        "elapsed": t0.elapsed().as_secs(),
                    }),
                );
            }
            Err(err) => {
                log_line("WARN", &format!("Import failed: {}", err.message));
                emit_job_error(&app, "import", &err);
            }
        }
    });
}

#[tauri::command]
pub fn start_import(path: String, app: AppHandle, state: State<'_, AppState>) -> Value {
    let guard = match state.try_acquire_job() {
        Ok(g) => g,
        Err(err) => return err_response(err),
    };
    let cfg = state.snapshot_config();
    let tok = cfg.token.trim().to_string();
    if tok.is_empty() {
        return err_response(AppError::auth_error(
            "Zaloguj konto w zakładce Połączenie, aby zapisać listę na AniList.",
            "Brak zapisanego tokenu dostępu.",
        ));
    }

    let cleaned = strip_quotes(&path);
    let p = Path::new(&cleaned);
    let display_name = p
        .file_name()
        .and_then(|s| s.to_str())
        .unwrap_or(&cleaned)
        .to_string();
    let (raw_items, _) = match parse_xml_file(p, &display_name) {
        Ok(res) => res,
        Err(err) => return err_response(err),
    };
    let (entries, _) = merge_items_by_mal(&raw_items);
    spawn_import_task(app, state.client.clone(), Arc::clone(&state.cancel), guard, entries, tok);
    json!({ "ok": true })
}

#[tauri::command]
pub fn start_import_items(
    payload: ImportItemsPayload,
    app: AppHandle,
    state: State<'_, AppState>,
) -> Value {
    let guard = match state.try_acquire_job() {
        Ok(g) => g,
        Err(err) => return err_response(err),
    };
    let cfg = state.snapshot_config();
    let tok = cfg.token.trim().to_string();
    if tok.is_empty() {
        return err_response(AppError::auth_error(
            "Zaloguj konto w zakładce Połączenie, aby zapisać listę na AniList.",
            "Brak zapisanego tokenu dostępu.",
        ));
    }

    let active: Vec<_> = payload.items.into_iter().filter(|it| !it.ignored).collect();
    let entries = if payload.merge_duplicates {
        merge_items_by_mal(&active).0
    } else {
        active
    };
    if entries.is_empty() {
        return err_response(AppError::import_error(
            "Brak aktywnych (nieignorowanych) wpisów do zaimportowania.",
            "Odznacz ignorowanie lub wczytaj inną listę XML.",
        ));
    }

    spawn_import_task(app, state.client.clone(), Arc::clone(&state.cancel), guard, entries, tok);
    json!({ "ok": true })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn percent_encode_and_filename_sanitize() {
        assert_eq!(percent_encode("12345"), "12345");
        assert_eq!(percent_encode("a b&c"), "a%20b%26c");
        assert_eq!(sanitize_filename("a<b>c:d/e.xml"), "a_b_c_d_e.xml");
    }
}
