mod anilist;
mod commands;
mod config;
mod error;
mod matching;
mod models;
mod xml_io;

use commands::AppState;
#[cfg(target_os = "windows")]
use tauri::Manager;

#[cfg(target_os = "windows")]
fn apply_windows_chrome(app: &tauri::App) {
    use core::ffi::c_void;
    use std::mem::size_of;
    use windows_sys::Win32::Graphics::Dwm::DwmSetWindowAttribute;

    let Some(window) = app.get_webview_window("main") else {
        return;
    };
    let Ok(raw_hwnd) = window.hwnd() else {
        return;
    };
    let hwnd = raw_hwnd.0 as windows_sys::Win32::Foundation::HWND;

    unsafe {
        let dark: i32 = 1;
        for attr in [20u32, 19u32] {
            DwmSetWindowAttribute(hwnd, attr, &dark as *const i32 as *const c_void, size_of::<i32>() as u32);
        }
        // Caption bar dark obsidian (#201b22 -> COLORREF BGR 0x00221b20) matching v2.0.0
        let cap_color: u32 = 0x0022_1b20;
        DwmSetWindowAttribute(hwnd, 35, &cap_color as *const u32 as *const c_void, size_of::<u32>() as u32);
        let text_color: u32 = 0x00f6_eff2;
        DwmSetWindowAttribute(hwnd, 36, &text_color as *const u32 as *const c_void, size_of::<u32>() as u32);
        let border_color: u32 = 0x0033_2830;
        DwmSetWindowAttribute(hwnd, 34, &border_color as *const u32 as *const c_void, size_of::<u32>() as u32);
    }
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    config::log_session_start();

    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .manage(AppState::new())
        .setup(|app| {
            #[cfg(target_os = "windows")]
            apply_windows_chrome(app);
            let _ = app;
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            commands::get_initial_state,
            commands::save_fields,
            commands::save_and_verify_token,
            commands::verify_saved_token,
            commands::logout,
            commands::open_auth,
            commands::open_dev_settings,
            commands::copy_text,
            commands::open_logs_dir,
            commands::open_in_explorer,
            commands::open_external_url,
            commands::search_anilist_candidates,
            commands::pick_xml,
            commands::start_load_xml,
            commands::start_load_xml_content,
            commands::start_load_xml_bytes,
            commands::start_load_profile,
            commands::export_loaded_list,
            commands::cancel_job,
            commands::start_import,
            commands::start_import_items,
        ])
        .run(tauri::generate_context!())
        .expect("Nie udało się uruchomić aplikacji ShindenAniListSync");
}
