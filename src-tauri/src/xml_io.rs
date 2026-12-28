use crate::error::AppError;
use crate::models::{
    fmt_date, normalize_status, parse_fuzzy_date, status_out, status_priority, status_to_num,
    AnimeItem, STATUS_KEYS_ORDER,
};
use roxmltree::{Document, Node};
use serde_json::json;
use std::collections::HashMap;
use std::fs;
use std::path::Path;

pub const MAX_XML_BYTES: usize = 25 * 1024 * 1024;

fn xml_text(parent: Node<'_, '_>, tag: &str) -> String {
    parent
        .children()
        .find(|n| n.is_element() && n.tag_name().name() == tag)
        .map(|n| {
            n.children()
                .filter_map(|c| c.text())
                .collect::<String>()
                .trim()
                .to_string()
        })
        .unwrap_or_default()
}

fn safe_u32(value: &str) -> u32 {
    value.trim().parse::<u32>().unwrap_or(0)
}

fn detect_binary_signature(bytes: &[u8]) -> Option<&'static str> {
    if bytes.starts_with(b"\x89PNG\r\n\x1a\n") {
        Some("obraz PNG")
    } else if bytes.starts_with(&[0xFF, 0xD8, 0xFF]) {
        Some("obraz JPEG")
    } else if bytes.starts_with(b"GIF87a") || bytes.starts_with(b"GIF89a") {
        Some("obraz GIF")
    } else if bytes.starts_with(b"PK\x03\x04") || bytes.starts_with(b"PK\x05\x06") {
        Some("archiwum ZIP / dokument Office")
    } else if bytes.starts_with(b"%PDF-") {
        Some("dokument PDF")
    } else if bytes.starts_with(b"MZ") {
        Some("plik wykonywalny EXE/DLL")
    } else if bytes.starts_with(b"\x1f\x8b") {
        Some("archiwum GZIP")
    } else if bytes.starts_with(b"Rar!\x1a\x07") {
        Some("archiwum RAR")
    } else if bytes.starts_with(b"7z\xbc\xaf\x27\x1c") {
        Some("archiwum 7-Zip")
    } else if bytes.len() >= 12 && &bytes[4..8] == b"ftyp" {
        Some("plik wideo MP4/MOV")
    } else if bytes.starts_with(b"SQLite format 3") {
        Some("baza danych SQLite")
    } else if bytes.iter().take(4096).any(|&b| b == 0) {
        Some("plik binarny")
    } else {
        None
    }
}

pub fn validate_and_decode_xml_bytes(bytes: &[u8], file_name: &str) -> Result<String, AppError> {
    if bytes.is_empty() {
        return Err(AppError::invalid_format(
            file_name,
            format!("Plik „{file_name}” jest pusty (0 bajtów)."),
            "Plik nie zawiera żadnych danych XML.",
        ));
    }
    if bytes.len() > MAX_XML_BYTES {
        return Err(AppError::file_too_large(file_name, bytes.len() as u64, MAX_XML_BYTES));
    }
    if let Some(detected) = detect_binary_signature(bytes) {
        return Err(AppError::invalid_format(
            file_name,
            format!("Ten plik wygląda na {detected}, a nie na eksport listy anime w formacie XML."),
            format!("Wykryta sygnatura: {detected} ({} B)", bytes.len()),
        ));
    }

    let text = std::str::from_utf8(bytes)
        .map_err(|_| AppError::invalid_encoding(file_name))?;
    let cleaned = text.trim_start_matches('\u{feff}');
    let trimmed = cleaned.trim_start();

    if trimmed.is_empty() {
        return Err(AppError::invalid_format(
            file_name,
            format!("Plik „{file_name}” zawiera wyłącznie puste znaki."),
            "Brak treści XML.",
        ));
    }

    let lower_head: String = trimmed.chars().take(256).collect::<String>().to_ascii_lowercase();
    if trimmed.starts_with('{') || trimmed.starts_with('[') {
        return Err(AppError::invalid_format(
            file_name,
            "Wybrany plik jest w formacie JSON, a nie XML.",
            "Wykryto początek obiektu lub tablicy JSON. Wybierz plik eksportu .xml (MyAnimeList / ShindenToAnilist).",
        ));
    }
    if lower_head.starts_with("<!doctype html") || lower_head.starts_with("<html") {
        return Err(AppError::invalid_format(
            file_name,
            "Wybrany plik to strona internetowa HTML, a nie eksport listy anime XML.",
            "Wykryto nagłówek dokumentu HTML zamiast <myanimelist>.",
        ));
    }
    if !trimmed.starts_with('<') {
        let preview: String = trimmed.chars().take(80).collect();
        return Err(AppError::invalid_format(
            file_name,
            format!("Plik „{file_name}” nie zaczyna się od znacznika XML."),
            format!("Początek pliku: {preview}"),
        ));
    }

    Ok(cleaned.to_string())
}

pub fn parse_xml_file(path: &Path, display_name: &str) -> Result<(Vec<AnimeItem>, String), AppError> {
    let meta = fs::metadata(path).map_err(|e| {
        if e.kind() == std::io::ErrorKind::NotFound {
            AppError::file_not_found(&path.to_string_lossy())
        } else {
            AppError::file_read_error(display_name, e.to_string())
        }
    })?;
    if !meta.is_file() {
        return Err(AppError::invalid_format(
            display_name,
            "Wskazana ścieżka nie jest plikiem XML.",
            path.to_string_lossy(),
        ));
    }
    if meta.len() > MAX_XML_BYTES as u64 {
        return Err(AppError::file_too_large(display_name, meta.len(), MAX_XML_BYTES));
    }

    let bytes = fs::read(path).map_err(|e| AppError::file_read_error(display_name, e.to_string()))?;
    parse_xml_bytes(&bytes, display_name)
}

pub fn parse_xml_bytes(bytes: &[u8], display_name: &str) -> Result<(Vec<AnimeItem>, String), AppError> {
    let ext_lower = Path::new(display_name)
        .extension()
        .and_then(|s| s.to_str())
        .map(|s| s.to_ascii_lowercase())
        .unwrap_or_default();

    // Let obvious wrong extensions fail immediately with a crystal-clear format error
    // unless the file actually starts with valid XML bytes.
    let decoded = validate_and_decode_xml_bytes(bytes, display_name).map_err(|mut err| {
        if !ext_lower.is_empty() && ext_lower != "xml" && err.code == "INVALID_FORMAT" {
            err.message = format!(
                "Rozszerzenie „.{ext_lower}” nie jest obsługiwane. {}",
                err.message
            );
        }
        err
    })?;

    parse_xml_str(&decoded, display_name)
}

pub fn parse_xml_str(xml_content: &str, display_name: &str) -> Result<(Vec<AnimeItem>, String), AppError> {
    let doc = Document::parse(xml_content).map_err(|err| {
        let pos = err.pos();
        AppError::xml_syntax(
            display_name,
            format!("Błąd składni w wierszu {}, kolumnie {}: {err}", pos.row, pos.col),
        )
    })?;

    let root = doc.root_element();
    let xml_user = root
        .children()
        .find(|n| n.is_element() && n.tag_name().name() == "myinfo")
        .map(|info| xml_text_field(info, "user_name"))
        .unwrap_or_default();

    let entries: Vec<Node<'_, '_>> = root
        .descendants()
        .filter(|n| n.is_element() && n.tag_name().name() == "anime")
        .collect();

    if entries.is_empty() {
        return Err(AppError::empty_list(display_name));
    }

    let mut items = Vec::with_capacity(entries.len());
    for (idx, e) in entries.into_iter().enumerate() {
        let mal_raw = xml_text(e, "series_animedb_id");
        let mal_id = mal_raw
            .parse::<u32>()
            .ok()
            .filter(|&id| id > 0);
        let ani_raw = xml_text(e, "series_anilist_id");
        let anilist_id = ani_raw
            .parse::<u32>()
            .ok()
            .filter(|&id| id > 0);
        let raw_title = xml_text(e, "series_title");
        let status = normalize_status(&xml_text(e, "my_status")).to_string();
        let display_title = if !raw_title.is_empty() {
            raw_title.clone()
        } else if let Some(mid) = mal_id {
            format!("Anime MAL #{mid}")
        } else {
            format!("Pozycja #{}", idx + 1)
        };
        let start_date = fmt_date(parse_fuzzy_date(&xml_text(e, "my_start_date")).as_ref());
        let finish_date = fmt_date(parse_fuzzy_date(&xml_text(e, "my_finish_date")).as_ref());

        items.push(AnimeItem {
            index: idx + 1,
            mal_id,
            xml_mal_id: mal_id,
            anilist_id,
            title: display_title,
            has_xml_title: !raw_title.is_empty(),
            xml_title: raw_title,
            series_type: xml_text(e, "series_type"),
            episodes: safe_u32(&xml_text(e, "series_episodes")),
            duration: 0,
            airing_status: String::new(),
            season: String::new(),
            air_date_label: String::new(),
            progress: safe_u32(&xml_text(e, "my_watched_episodes")),
            score: safe_u32(&xml_text(e, "my_score")),
            status,
            start_date,
            finish_date,
            comments: xml_text(e, "my_comments"),
            rewatching: u8::from(xml_text(e, "my_rewatching") == "1"),
            times_watched: safe_u32(&xml_text(e, "my_times_watched")),
            year: None,
            cover: String::new(),
            cover_large: String::new(),
            cover_color: String::new(),
            matched: false,
            match_score: 0,
            match_state: "review".to_string(),
            match_method: "none".to_string(),
            ignored: false,
        });
    }

    Ok((items, xml_user))
}

fn xml_text_field(parent: Node<'_, '_>, tag: &str) -> String {
    xml_text(parent, tag)
}

fn item_merge_rank(it: &AnimeItem) -> (u8, u8, u8, u32, u32, u8) {
    (
        u8::from(!it.ignored),
        u8::from(it.match_method == "manual"),
        status_priority(&it.status),
        it.progress,
        it.score,
        u8::from(!it.finish_date.is_empty() && it.finish_date != "0000-00-00"),
    )
}

pub fn merge_items_by_mal(items: &[AnimeItem]) -> (Vec<AnimeItem>, usize) {
    let mut merged: Vec<AnimeItem> = Vec::with_capacity(items.len());
    let mut by_mal: HashMap<u32, usize> = HashMap::new();
    let mut dup_count = 0usize;

    for item in items {
        let Some(mal_id) = item.mal_id.filter(|&id| id > 0) else {
            merged.push(item.clone());
            continue;
        };
        if let Some(&existing_idx) = by_mal.get(&mal_id) {
            dup_count += 1;
            let cur_rank = item_merge_rank(&merged[existing_idx]);
            let new_rank = item_merge_rank(item);
            if new_rank > cur_rank {
                let prev_comments = merged[existing_idx].comments.clone();
                let mut best = item.clone();
                if best.comments.is_empty() && !prev_comments.is_empty() {
                    best.comments = prev_comments;
                }
                merged[existing_idx] = best;
            }
        } else {
            by_mal.insert(mal_id, merged.len());
            merged.push(item.clone());
        }
    }

    (merged, dup_count)
}

pub fn xml_escape(value: &str) -> String {
    let mut out = String::with_capacity(value.len());
    for ch in value.chars() {
        let valid = matches!(
            ch,
            '\u{9}' | '\u{A}' | '\u{D}' | '\u{20}'..='\u{D7FF}' | '\u{E000}'..='\u{FFFD}' | '\u{10000}'..='\u{10FFFF}'
        );
        if !valid {
            continue;
        }
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            '\'' => out.push_str("&apos;"),
            _ => out.push(ch),
        }
    }
    out
}

pub fn write_export_file(
    items: &[AnimeItem],
    format_kind: &str,
    destination: &Path,
    user_name: &str,
) -> Result<usize, AppError> {
    let clean_items: Vec<&AnimeItem> = items
        .iter()
        .filter(|it| !it.ignored && (it.mal_id.is_some() || format_kind == "json"))
        .collect();

    if clean_items.is_empty() {
        return Err(AppError::export_error(
            "Brak poprawnych, nieignorowanych wpisów z MAL ID do wyeksportowania.",
            format!("Format: {format_kind}, wszystkich wpisów: {}", items.len()),
        ));
    }

    let content = match format_kind {
        "json" => {
            let entries: Vec<_> = clean_items
                .iter()
                .map(|it| {
                    let st = if it.status.is_empty() {
                        "PLANNING"
                    } else {
                        it.status.as_str()
                    };
                    json!({
                        "malId": it.mal_id,
                        "anilistId": it.anilist_id,
                        "title": it.title,
                        "format": if it.series_type.is_empty() { "TV" } else { it.series_type.as_str() },
                        "episodes": it.episodes,
                        "status": st,
                        "statusLabel": status_out(st),
                        "progress": it.progress,
                        "score": it.score,
                        "startDate": if it.start_date.is_empty() { "0000-00-00" } else { it.start_date.as_str() },
                        "finishDate": if it.finish_date.is_empty() { "0000-00-00" } else { it.finish_date.as_str() },
                        "comments": it.comments,
                    })
                })
                .collect();
            let payload = json!({
                "source": "ShindenAniListSync",
                "user": user_name,
                "total": clean_items.len(),
                "entries": entries,
            });
            serde_json::to_string_pretty(&payload)
                .map_err(|e| AppError::export_error("Nie udało się utworzyć pliku JSON.", e.to_string()))?
        }
        "xml_full" | "xml_num" => {
            let use_numeric = format_kind == "xml_num";
            let mut counts: HashMap<&str, usize> = STATUS_KEYS_ORDER.iter().map(|&k| (k, 0)).collect();
            for it in &clean_items {
                let st = normalize_status(&it.status);
                *counts.entry(st).or_insert(0) += 1;
            }
            let effective_user = if user_name.trim().is_empty() {
                "ShindenAniListSync"
            } else {
                user_name.trim()
            };
            let mut xml = String::with_capacity(clean_items.len() * 520 + 400);
            xml.push_str("<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n");
            xml.push_str("<myanimelist>\n");
            xml.push_str("  <myinfo>\n");
            xml.push_str("    <user_id>0</user_id>\n");
            xml.push_str(&format!("    <user_name>{}</user_name>\n", xml_escape(effective_user)));
            xml.push_str("    <user_export_type>1</user_export_type>\n");
            xml.push_str(&format!("    <user_total_anime>{}</user_total_anime>\n", clean_items.len()));
            xml.push_str(&format!("    <user_total_watching>{}</user_total_watching>\n", counts["CURRENT"]));
            xml.push_str(&format!("    <user_total_completed>{}</user_total_completed>\n", counts["COMPLETED"]));
            xml.push_str(&format!("    <user_total_onhold>{}</user_total_onhold>\n", counts["PAUSED"]));
            xml.push_str(&format!("    <user_total_dropped>{}</user_total_dropped>\n", counts["DROPPED"]));
            xml.push_str(&format!("    <user_total_plantowatch>{}</user_total_plantowatch>\n", counts["PLANNING"]));
            xml.push_str("  </myinfo>\n");

            for it in &clean_items {
                let mal_id = it.mal_id.unwrap_or(0);
                let st = normalize_status(&it.status);
                let status_val = if use_numeric {
                    status_to_num(st)
                } else {
                    status_out(st)
                };
                let title = if it.title.is_empty() {
                    format!("Anime MAL #{mal_id}")
                } else {
                    it.title.clone()
                };
                let series_type = if it.series_type.is_empty() {
                    "TV"
                } else {
                    it.series_type.as_str()
                };
                let start_date = if it.start_date.is_empty() { "0000-00-00" } else { it.start_date.as_str() };
                let finish_date = if it.finish_date.is_empty() { "0000-00-00" } else { it.finish_date.as_str() };

                xml.push_str("  <anime>\n");
                xml.push_str(&format!("    <series_animedb_id>{mal_id}</series_animedb_id>\n"));
                xml.push_str(&format!("    <series_title>{}</series_title>\n", xml_escape(&title)));
                xml.push_str(&format!("    <series_type>{}</series_type>\n", xml_escape(series_type)));
                xml.push_str(&format!("    <series_episodes>{}</series_episodes>\n", it.episodes));
                xml.push_str("    <my_id>0</my_id>\n");
                xml.push_str(&format!("    <my_watched_episodes>{}</my_watched_episodes>\n", it.progress));
                xml.push_str(&format!("    <my_start_date>{}</my_start_date>\n", xml_escape(start_date)));
                xml.push_str(&format!("    <my_finish_date>{}</my_finish_date>\n", xml_escape(finish_date)));
                xml.push_str("    <my_rated />\n");
                xml.push_str(&format!("    <my_score>{}</my_score>\n", it.score));
                xml.push_str("    <my_storage />\n");
                xml.push_str(&format!("    <my_status>{}</my_status>\n", xml_escape(status_val)));
                if it.comments.is_empty() {
                    xml.push_str("    <my_comments />\n");
                } else {
                    xml.push_str(&format!("    <my_comments>{}</my_comments>\n", xml_escape(&it.comments)));
                }
                xml.push_str(&format!("    <my_times_watched>{}</my_times_watched>\n", it.times_watched));
                xml.push_str("    <my_rewatch_value />\n");
                xml.push_str("    <my_priority>LOW</my_priority>\n");
                xml.push_str("    <my_tags />\n");
                xml.push_str(&format!("    <my_rewatching>{}</my_rewatching>\n", u8::from(it.rewatching != 0)));
                xml.push_str("    <my_rewatching_ep>0</my_rewatching_ep>\n");
                xml.push_str("    <my_discuss>1</my_discuss>\n");
                xml.push_str("    <my_sns>default</my_sns>\n");
                xml.push_str("    <update_on_import>1</update_on_import>\n");
                xml.push_str("  </anime>\n");
            }
            xml.push_str("</myanimelist>\n");
            xml
        }
        other => {
            return Err(AppError::export_error(
                format!("Nieznany format eksportu: {other}"),
                "Obsługiwane formaty: xml_full, xml_num, json.",
            ));
        }
    };

    if let Some(parent) = destination.parent() {
        if !parent.as_os_str().is_empty() {
            fs::create_dir_all(parent)
                .map_err(|e| AppError::export_error("Nie udało się utworzyć folderu docelowego.", e.to_string()))?;
        }
    }
    fs::write(destination, content.as_bytes())
        .map_err(|e| AppError::export_error("Nie udało się zapisać pliku na dysku.", e.to_string()))?;

    Ok(clean_items.len())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::Value;

    const SAMPLE_XML: &str = r#"<?xml version="1.0" encoding="UTF-8"?>
<myanimelist>
  <myinfo>
    <user_name>TesterPL</user_name>
  </myinfo>
  <anime>
    <series_animedb_id>16498</series_animedb_id>
    <series_title>Shingeki no Kyojin</series_title>
    <series_type>TV</series_type>
    <series_episodes>25</series_episodes>
    <my_watched_episodes>0</my_watched_episodes>
    <my_start_date>0000-00-00</my_start_date>
    <my_finish_date>0000-00-00</my_finish_date>
    <my_score>0</my_score>
    <my_status>Plan to Watch</my_status>
  </anime>
  <anime>
    <series_animedb_id>16498</series_animedb_id>
    <series_title>Shingeki no Kyojin</series_title>
    <series_type>TV</series_type>
    <series_episodes>25</series_episodes>
    <my_watched_episodes>25</my_watched_episodes>
    <my_start_date>2023-01-05</my_start_date>
    <my_finish_date>2023-02-01</my_finish_date>
    <my_score>9</my_score>
    <my_status>Completed</my_status>
  </anime>
  <anime>
    <series_animedb_id>0</series_animedb_id>
    <series_title>Mirai Nikki OVA</series_title>
    <series_type>OVA</series_type>
    <series_episodes>1</series_episodes>
    <my_watched_episodes>1</my_watched_episodes>
    <my_score>8</my_score>
    <my_status>2</my_status>
  </anime>
</myanimelist>"#;

    #[test]
    fn parse_merge_and_export_match_v2() {
        let (items, user) = parse_xml_bytes(SAMPLE_XML.as_bytes(), "sample.xml").expect("valid xml");
        assert_eq!(user, "TesterPL");
        assert_eq!(items.len(), 3);
        assert_eq!(items[2].mal_id, None);
        assert_eq!(items[2].status, "COMPLETED");

        let (mut merged, dups) = merge_items_by_mal(&items);
        assert_eq!(dups, 1);
        assert_eq!(merged.len(), 2);
        assert_eq!(merged[0].status, "COMPLETED");
        assert_eq!(merged[0].progress, 25);

        let dir = std::env::temp_dir().join(format!("shinden_rust_test_{}", std::process::id()));
        fs::create_dir_all(&dir).unwrap();

        merged[0].ignored = true;
        let err = write_export_file(&merged, "xml_full", &dir.join("empty.xml"), "TesterPL").unwrap_err();
        assert_eq!(err.code, "EXPORT_ERROR");

        merged[0].ignored = false;
        let out_xml = dir.join("out_full.xml");
        let written = write_export_file(&merged, "xml_full", &out_xml, "TesterPL").unwrap();
        assert_eq!(written, 1);
        let text = fs::read_to_string(&out_xml).unwrap();
        assert!(text.contains("<user_name>TesterPL</user_name>"));
        assert!(text.contains("<my_status>Completed</my_status>"));

        let out_json = dir.join("out.json");
        let written_json = write_export_file(&merged, "json", &out_json, "TesterPL").unwrap();
        assert_eq!(written_json, 2);
        let payload: Value = serde_json::from_str(&fs::read_to_string(&out_json).unwrap()).unwrap();
        assert_eq!(payload["total"], 2);

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn rejects_invalid_formats_with_structured_errors() {
        assert_eq!(parse_xml_bytes(b"", "empty.xml").unwrap_err().code, "INVALID_FORMAT");
        assert_eq!(parse_xml_bytes(b"\x89PNG\r\n\x1a\nfake", "fake.xml").unwrap_err().code, "INVALID_FORMAT");
        assert_eq!(parse_xml_bytes(b"{\"hello\": 1}", "list.json").unwrap_err().code, "INVALID_FORMAT");
        assert_eq!(parse_xml_bytes(b"<!DOCTYPE html><html></html>", "page.xml").unwrap_err().code, "INVALID_FORMAT");
        assert_eq!(parse_xml_bytes(b"<myanimelist><anime>", "broken.xml").unwrap_err().code, "XML_SYNTAX_ERROR");
        assert_eq!(parse_xml_bytes(b"<myanimelist><myinfo/></myanimelist>", "no_anime.xml").unwrap_err().code, "EMPTY_ANIME_LIST");
        assert_eq!(parse_xml_bytes(&[0xFF, 0xFE, 0xFD], "bad_utf8.xml").unwrap_err().code, "INVALID_ENCODING");
    }

    #[test]
    fn strips_utf8_bom_and_escapes_xml() {
        let with_bom = format!("\u{feff}{SAMPLE_XML}");
        let (items, user) = parse_xml_bytes(with_bom.as_bytes(), "bom.xml").expect("bom xml");
        assert_eq!(user, "TesterPL");
        assert_eq!(items.len(), 3);
        assert_eq!(xml_escape("A & B <C> \"D\" 'E'"), "A &amp; B &lt;C&gt; &quot;D&quot; &apos;E&apos;");
    }
}
