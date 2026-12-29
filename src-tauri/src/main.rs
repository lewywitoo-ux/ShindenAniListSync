// ShindenAniListSync v3.0.0 entry point (Rust + Tauri v2).
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

fn main() {
    shinden_anilist_sync_lib::run()
}
