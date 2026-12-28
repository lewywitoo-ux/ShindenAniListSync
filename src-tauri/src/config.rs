use crate::models::AppConfig;
use chrono::Local;
use std::fs::{self, OpenOptions};
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

pub const APP_TITLE: &str = "ShindenAniListSync";
pub const APP_VERSION: &str = env!("CARGO_PKG_VERSION");
const MAX_LOG_BYTES: u64 = 1024 * 1024;

static LOG_LOCK: Mutex<()> = Mutex::new(());

pub fn get_config_path_for(platform_os: &str, env_lookup: impl Fn(&str) -> Option<String>) -> PathBuf {
    let base = match platform_os {
        "windows" => env_lookup("APPDATA")
            .filter(|s| !s.is_empty())
            .or_else(|| env_lookup("USERPROFILE"))
            .map(PathBuf::from)
            .unwrap_or_else(|| PathBuf::from(".")),
        "macos" => env_lookup("HOME")
            .filter(|s| !s.is_empty())
            .map(|h| PathBuf::from(h).join("Library").join("Application Support"))
            .unwrap_or_else(|| PathBuf::from(".")),
        _ => env_lookup("XDG_CONFIG_HOME")
            .filter(|s| !s.is_empty())
            .map(PathBuf::from)
            .or_else(|| env_lookup("HOME").map(|h| PathBuf::from(h).join(".config")))
            .unwrap_or_else(|| PathBuf::from(".")),
    };
    base.join(APP_TITLE).join("settings.json")
}

pub fn get_log_dir_for(platform_os: &str, env_lookup: impl Fn(&str) -> Option<String>) -> PathBuf {
    match platform_os {
        "windows" => env_lookup("LOCALAPPDATA")
            .filter(|s| !s.is_empty())
            .map(PathBuf::from)
            .or_else(|| env_lookup("USERPROFILE").map(|h| PathBuf::from(h).join("AppData").join("Local")))
            .unwrap_or_else(|| PathBuf::from("."))
            .join(APP_TITLE)
            .join("logs"),
        "macos" => env_lookup("HOME")
            .filter(|s| !s.is_empty())
            .map(PathBuf::from)
            .unwrap_or_else(|| PathBuf::from("."))
            .join("Library")
            .join("Logs")
            .join(APP_TITLE),
        _ => env_lookup("XDG_STATE_HOME")
            .filter(|s| !s.is_empty())
            .map(PathBuf::from)
            .or_else(|| env_lookup("HOME").map(|h| PathBuf::from(h).join(".local").join("state")))
            .unwrap_or_else(|| PathBuf::from("."))
            .join(APP_TITLE)
            .join("logs"),
    }
}

pub fn get_config_path() -> PathBuf {
    get_config_path_for(std::env::consts::OS, |key| std::env::var(key).ok())
}

pub fn get_log_dir() -> PathBuf {
    get_log_dir_for(std::env::consts::OS, |key| std::env::var(key).ok())
}

pub fn load_config(path: &Path) -> AppConfig {
    let Ok(raw) = fs::read_to_string(path) else {
        return AppConfig::default();
    };
    serde_json::from_str::<AppConfig>(&raw).unwrap_or_default()
}

pub fn save_config(path: &Path, cfg: &AppConfig) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("Nie udało się utworzyć folderu konfiguracji: {e}"))?;
    }
    let content = serde_json::to_string_pretty(cfg)
        .map_err(|e| format!("Nie udało się zapisać konfiguracji: {e}"))?;
    fs::write(path, content).map_err(|e| format!("Nie udało się zapisać pliku konfiguracji: {e}"))
}

pub fn log_line(level: &str, message: &str) {
    let _guard = LOG_LOCK.lock().ok();
    let dir = get_log_dir();
    if fs::create_dir_all(&dir).is_err() {
        return;
    }
    let log_path = dir.join("app.log");
    if let Ok(meta) = fs::metadata(&log_path) {
        if meta.len() >= MAX_LOG_BYTES {
            let backup = dir.join("app.log.1");
            let _ = fs::remove_file(&backup);
            let _ = fs::rename(&log_path, &backup);
        }
    }
    let ts = Local::now().format("%Y-%m-%d %H:%M:%S");
    if let Ok(mut file) = OpenOptions::new().create(true).append(true).open(&log_path) {
        let _ = writeln!(file, "{ts} [{level}] {message}");
    }
}

pub fn log_session_start() {
    log_line(
        "INFO",
        &format!(
            "Session start: {APP_TITLE} v{APP_VERSION} | OS={} | Arch={} | Runtime=Rust/Tauri v2",
            std::env::consts::OS,
            std::env::consts::ARCH
        ),
    );
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::collections::HashMap;

    #[test]
    fn cross_platform_paths_match_v2() {
        let linux_env: HashMap<&str, &str> = [
            ("XDG_CONFIG_HOME", "/tmp/cfg"),
            ("XDG_STATE_HOME", "/tmp/state"),
        ]
        .into_iter()
        .collect();
        let cfg = get_config_path_for("linux", |k| linux_env.get(k).map(|s| s.to_string()));
        let log = get_log_dir_for("linux", |k| linux_env.get(k).map(|s| s.to_string()));
        assert_eq!(cfg.to_string_lossy().replace('\\', "/"), "/tmp/cfg/ShindenAniListSync/settings.json");
        assert_eq!(log.to_string_lossy().replace('\\', "/"), "/tmp/state/ShindenAniListSync/logs");

        let mac_env: HashMap<&str, &str> = [("HOME", "/Users/tester")].into_iter().collect();
        let cfg_mac = get_config_path_for("macos", |k| mac_env.get(k).map(|s| s.to_string()));
        let log_mac = get_log_dir_for("macos", |k| mac_env.get(k).map(|s| s.to_string()));
        assert!(cfg_mac.to_string_lossy().replace('\\', "/").ends_with("/Library/Application Support/ShindenAniListSync/settings.json"));
        assert!(log_mac.to_string_lossy().replace('\\', "/").ends_with("/Library/Logs/ShindenAniListSync"));
    }
}
