use serde::{Deserialize, Serialize};

pub const STATUS_KEYS_ORDER: [&str; 5] = ["CURRENT", "COMPLETED", "PAUSED", "DROPPED", "PLANNING"];

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AppConfig {
    #[serde(default)]
    pub client: String,
    #[serde(default)]
    pub token: String,
    #[serde(default)]
    pub user: String,
    #[serde(default)]
    pub viewer_name: String,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AnimeItem {
    #[serde(default)]
    pub index: usize,
    #[serde(default)]
    pub mal_id: Option<u32>,
    #[serde(default)]
    pub xml_mal_id: Option<u32>,
    #[serde(default)]
    pub anilist_id: Option<u32>,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub xml_title: String,
    #[serde(default)]
    pub has_xml_title: bool,
    #[serde(default)]
    pub series_type: String,
    #[serde(default)]
    pub episodes: u32,
    #[serde(default)]
    pub duration: u32,
    #[serde(default)]
    pub airing_status: String,
    #[serde(default)]
    pub season: String,
    #[serde(default)]
    pub air_date_label: String,
    #[serde(default)]
    pub progress: u32,
    #[serde(default)]
    pub score: u32,
    #[serde(default)]
    pub status: String,
    #[serde(default)]
    pub start_date: String,
    #[serde(default)]
    pub finish_date: String,
    #[serde(default)]
    pub comments: String,
    #[serde(default)]
    pub rewatching: u8,
    #[serde(default)]
    pub times_watched: u32,
    #[serde(default)]
    pub year: Option<i32>,
    #[serde(default)]
    pub cover: String,
    #[serde(default)]
    pub cover_large: String,
    #[serde(default)]
    pub cover_color: String,
    #[serde(default)]
    pub matched: bool,
    #[serde(default)]
    pub match_score: u32,
    #[serde(default)]
    pub match_state: String,
    #[serde(default)]
    pub match_method: String,
    #[serde(default)]
    pub ignored: bool,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct MediaMeta {
    pub anilist_id: Option<u32>,
    pub mal_id: Option<u32>,
    pub title: String,
    #[serde(skip_serializing)]
    pub all_titles: Vec<String>,
    pub series_type: String,
    pub format_raw: String,
    pub episodes: u32,
    pub duration: u32,
    pub airing_status: String,
    pub airing_status_pl: String,
    pub season: String,
    pub season_pl: String,
    pub year: Option<i32>,
    pub air_date_label: String,
    pub cover: String,
    pub cover_large: String,
    pub cover_color: String,
    pub match_score: u32,
}

#[derive(Clone, Debug, Default, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SourceItemHint {
    #[serde(default)]
    pub mal_id: Option<u32>,
    #[serde(default)]
    pub xml_mal_id: Option<u32>,
    #[serde(default)]
    pub xml_title: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub series_type: String,
    #[serde(default)]
    pub episodes: u32,
    #[serde(default)]
    pub year: Option<i32>,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ExportPayload {
    #[serde(default)]
    pub items: Vec<AnimeItem>,
    #[serde(default = "default_export_format")]
    pub format_kind: String,
    #[serde(default = "default_true")]
    pub merge_duplicates: bool,
    #[serde(default)]
    pub source_name: String,
    #[serde(default)]
    pub user_name: String,
}

#[derive(Clone, Debug, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ImportItemsPayload {
    #[serde(default)]
    pub items: Vec<AnimeItem>,
    #[serde(default = "default_true")]
    pub merge_duplicates: bool,
}

fn default_export_format() -> String {
    "xml_full".to_string()
}

fn default_true() -> bool {
    true
}

#[derive(Clone, Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct FuzzyDate {
    pub year: i32,
    pub month: u32,
    pub day: u32,
}

pub fn normalize_status(raw: &str) -> &'static str {
    let s = raw.trim().to_ascii_lowercase().replace('_', " ");
    match s.as_str() {
        "1" | "watching" | "current" | "repeating" | "rewatching" => "CURRENT",
        "2" | "completed" => "COMPLETED",
        "3" | "on-hold" | "on hold" | "paused" => "PAUSED",
        "4" | "dropped" => "DROPPED",
        "6" | "plan to watch" | "plantowatch" | "planning" => "PLANNING",
        _ => "PLANNING",
    }
}

pub fn status_out(status: &str) -> &'static str {
    match status {
        "CURRENT" | "REPEATING" => "Watching",
        "COMPLETED" => "Completed",
        "PAUSED" => "On-Hold",
        "DROPPED" => "Dropped",
        _ => "Plan to Watch",
    }
}

pub fn status_to_num(status: &str) -> &'static str {
    match status {
        "CURRENT" | "REPEATING" => "1",
        "COMPLETED" => "2",
        "PAUSED" => "3",
        "DROPPED" => "4",
        _ => "6",
    }
}

pub fn status_priority(status: &str) -> u8 {
    match status {
        "COMPLETED" => 5,
        "CURRENT" => 4,
        "PAUSED" => 3,
        "DROPPED" => 2,
        "PLANNING" => 1,
        _ => 0,
    }
}

pub fn anilist_format_to_mal(fmt_raw: &str) -> String {
    match fmt_raw {
        "TV" | "TV_SHORT" => "TV".to_string(),
        "MOVIE" => "Movie".to_string(),
        "SPECIAL" => "Special".to_string(),
        "OVA" => "OVA".to_string(),
        "ONA" => "ONA".to_string(),
        "MUSIC" => "Music".to_string(),
        "" => "TV".to_string(),
        other => other.to_string(),
    }
}

pub fn season_label_pl(season_raw: &str) -> &'static str {
    match season_raw {
        "WINTER" => "Zima",
        "SPRING" => "Wiosna",
        "SUMMER" => "Lato",
        "FALL" => "Jesień",
        _ => "",
    }
}

pub fn airing_status_pl(airing_raw: &str) -> &'static str {
    match airing_raw {
        "FINISHED" => "Zakończone",
        "RELEASING" => "Emitowane",
        "NOT_YET_RELEASED" => "Zapowiedziane",
        "CANCELLED" => "Anulowane",
        "HIATUS" => "Zawieszone",
        _ => "",
    }
}

fn month_short_pl(month: u32) -> &'static str {
    match month {
        1 => "sty",
        2 => "lut",
        3 => "mar",
        4 => "kwi",
        5 => "maj",
        6 => "cze",
        7 => "lip",
        8 => "sie",
        9 => "wrz",
        10 => "paź",
        11 => "lis",
        12 => "gru",
        _ => "",
    }
}

pub fn parse_fuzzy_date(value: &str) -> Option<FuzzyDate> {
    let trimmed = value.trim();
    if trimmed.len() != 10 || trimmed.starts_with("0000") {
        return None;
    }
    let bytes = trimmed.as_bytes();
    if bytes[4] != b'-' || bytes[7] != b'-' {
        return None;
    }
    let year = trimmed[0..4].parse::<i32>().ok()?;
    let month = trimmed[5..7].parse::<u32>().ok()?;
    let day = trimmed[8..10].parse::<u32>().ok()?;
    if year <= 0 || month == 0 || month > 12 || day == 0 || day > 31 {
        return None;
    }
    Some(FuzzyDate { year, month, day })
}

pub fn fmt_date(d: Option<&FuzzyDate>) -> String {
    match d {
        Some(fd) if fd.year > 0 => format!(
            "{:04}-{:02}-{:02}",
            fd.year,
            fd.month.max(1),
            fd.day.max(1)
        ),
        _ => "0000-00-00".to_string(),
    }
}

pub fn fmt_air_date_pl(year: Option<i32>, month: Option<u32>, day: Option<u32>, season_year: Option<i32>) -> String {
    if let Some(y) = year.filter(|&v| v > 0) {
        if let (Some(m), Some(d)) = (month.filter(|&v| v > 0), day.filter(|&v| v > 0)) {
            let label = month_short_pl(m);
            if !label.is_empty() {
                return format!("{y}, {d} {label}");
            }
            return format!("{y}, {d} {m}");
        }
        if let Some(m) = month.filter(|&v| v > 0) {
            let label = month_short_pl(m);
            if !label.is_empty() {
                return format!("{y}, {label}");
            }
            return format!("{y}, {m}");
        }
        return y.to_string();
    }
    season_year.filter(|&v| v > 0).map(|y| y.to_string()).unwrap_or_default()
}

pub fn normalize_title(value: &str) -> String {
    let mut out = String::with_capacity(value.len());
    let mut prev_space = true;
    for ch in value.to_lowercase().chars() {
        let is_punct = matches!(
            ch,
            '(' | ')' | '[' | ']' | '{' | '}' | ':' | ';' | ',' | '.' | '!' | '?'
                | '-' | '–' | '—' | '_' | '/' | '\\' | '\'' | '"' | '*'
        );
        if is_punct || ch.is_whitespace() {
            if !prev_space {
                out.push(' ');
                prev_space = true;
            }
        } else {
            out.push(ch);
            prev_space = false;
        }
    }
    out.trim().to_string()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn status_and_title_normalization_match_v2() {
        assert_eq!(normalize_status("Watching"), "CURRENT");
        assert_eq!(normalize_status("2"), "COMPLETED");
        assert_eq!(normalize_status("on_hold"), "PAUSED");
        assert_eq!(normalize_status("unknown"), "PLANNING");
        assert_eq!(normalize_title("Mirai Nikki: Redial!"), "mirai nikki redial");
    }

    #[test]
    fn fuzzy_dates_and_air_labels_match_v2() {
        let parsed = parse_fuzzy_date("2024-05-12").expect("valid date");
        assert_eq!(parsed.year, 2024);
        assert_eq!(parsed.month, 5);
        assert_eq!(parsed.day, 12);
        assert!(parse_fuzzy_date("0000-00-00").is_none());
        assert_eq!(
            fmt_date(Some(&FuzzyDate { year: 2024, month: 5, day: 2 })),
            "2024-05-02"
        );
        assert_eq!(fmt_air_date_pl(Some(2010), Some(12), Some(9), None), "2010, 9 gru");
        assert_eq!(fmt_air_date_pl(None, None, None, Some(2011)), "2011");
    }
}
