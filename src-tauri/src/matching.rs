use crate::models::{
    airing_status_pl, anilist_format_to_mal, fmt_air_date_pl, normalize_status, normalize_title,
    season_label_pl, AnimeItem, MediaMeta, SourceItemHint, STATUS_KEYS_ORDER,
};
use serde::Serialize;
use serde_json::Value;
use std::collections::{HashMap, HashSet};

#[derive(Clone, Debug, Serialize)]
#[serde(rename_all = "camelCase")]
#[allow(dead_code)]
pub struct StatusCount {
    pub key: &'static str,
    pub label: &'static str,
    pub value: usize,
}

fn status_label_pl(key: &str) -> &'static str {
    match key {
        "CURRENT" => "W trakcie",
        "COMPLETED" => "Obejrzane",
        "PAUSED" => "Wstrzymane",
        "DROPPED" => "Porzucone",
        _ => "Planowane",
    }
}

fn value_u32(v: Option<&Value>) -> u32 {
    v.and_then(|x| {
        x.as_u64()
            .or_else(|| x.as_f64().map(|f| f.round().max(0.0) as u64))
    })
    .map(|n| n.min(u32::MAX as u64) as u32)
    .unwrap_or(0)
}

fn value_opt_u32(v: Option<&Value>) -> Option<u32> {
    v.and_then(|x| x.as_u64())
        .filter(|&n| n > 0 && n <= u32::MAX as u64)
        .map(|n| n as u32)
}

fn value_opt_i32(v: Option<&Value>) -> Option<i32> {
    v.and_then(|x| x.as_i64())
        .filter(|&n| n > 0 && n <= i32::MAX as i64)
        .map(|n| n as i32)
}

fn value_str(v: Option<&Value>) -> String {
    v.and_then(|x| x.as_str()).unwrap_or("").to_string()
}

pub fn media_to_meta(media: &Value) -> MediaMeta {
    let titles = media.get("title").and_then(Value::as_object);
    let cover_obj = media.get("coverImage").and_then(Value::as_object);
    let start_obj = media.get("startDate").and_then(Value::as_object);
    let fmt_raw = value_str(media.get("format"));

    let season_year = value_opt_i32(media.get("seasonYear"));
    let start_year = start_obj.and_then(|o| value_opt_i32(o.get("year")));
    let start_month = start_obj.and_then(|o| value_opt_u32(o.get("month")));
    let start_day = start_obj.and_then(|o| value_opt_u32(o.get("day")));
    let year = season_year.or(start_year);

    let season_raw = value_str(media.get("season"));
    let airing_raw = value_str(media.get("status"));

    let t_preferred = titles
        .and_then(|t| t.get("userPreferred"))
        .and_then(Value::as_str)
        .unwrap_or("");
    let t_romaji = titles
        .and_then(|t| t.get("romaji"))
        .and_then(Value::as_str)
        .unwrap_or("");
    let t_english = titles
        .and_then(|t| t.get("english"))
        .and_then(Value::as_str)
        .unwrap_or("");
    let t_native = titles
        .and_then(|t| t.get("native"))
        .and_then(Value::as_str)
        .unwrap_or("");

    let primary_title = if !t_preferred.is_empty() {
        t_preferred
    } else if !t_romaji.is_empty() {
        t_romaji
    } else {
        t_english
    };

    let mut all_titles = Vec::new();
    for t in [t_preferred, t_romaji, t_english, t_native] {
        if !t.is_empty() {
            all_titles.push(t.to_string());
        }
    }
    if let Some(syns) = media.get("synonyms").and_then(Value::as_array) {
        for s in syns {
            if let Some(text) = s.as_str() {
                if !text.is_empty() {
                    all_titles.push(text.to_string());
                }
            }
        }
    }

    let cover_medium = cover_obj
        .and_then(|c| c.get("medium"))
        .and_then(Value::as_str)
        .unwrap_or("");
    let cover_large = cover_obj
        .and_then(|c| c.get("large"))
        .and_then(Value::as_str)
        .filter(|s| !s.is_empty())
        .unwrap_or(cover_medium);
    let cover_color = cover_obj
        .and_then(|c| c.get("color"))
        .and_then(Value::as_str)
        .unwrap_or("");

    MediaMeta {
        anilist_id: value_opt_u32(media.get("id")),
        mal_id: value_opt_u32(media.get("idMal")),
        title: primary_title.to_string(),
        all_titles,
        series_type: anilist_format_to_mal(&fmt_raw),
        format_raw: fmt_raw,
        episodes: value_u32(media.get("episodes")),
        duration: value_u32(media.get("duration")),
        airing_status: airing_raw.clone(),
        airing_status_pl: airing_status_pl(&airing_raw).to_string(),
        season: season_raw.clone(),
        season_pl: season_label_pl(&season_raw).to_string(),
        year,
        air_date_label: fmt_air_date_pl(start_year, start_month, start_day, season_year),
        cover: cover_medium.to_string(),
        cover_large: cover_large.to_string(),
        cover_color: cover_color.to_string(),
        match_score: 0,
    }
}

fn is_placeholder_norm_title(s: &str) -> bool {
    if let Some(rest) = s.strip_prefix("anime mal ") {
        return !rest.is_empty() && rest.chars().all(|c| c.is_ascii_digit());
    }
    if let Some(rest) = s.strip_prefix("pozycja ") {
        return !rest.is_empty() && rest.chars().all(|c| c.is_ascii_digit());
    }
    false
}

/// Ratcliff/Obershelp similarity ratio over Unicode scalar values, matching
/// Python's `difflib.SequenceMatcher(None, a, b).ratio()`.
pub fn sequence_ratio(a: &str, b: &str) -> f64 {
    let ac: Vec<char> = a.chars().collect();
    let bc: Vec<char> = b.chars().collect();
    if ac.is_empty() && bc.is_empty() {
        return 1.0;
    }
    if ac.is_empty() || bc.is_empty() {
        return 0.0;
    }
    let matched = count_matching_chars(&ac, &bc);
    (2.0 * matched as f64) / ((ac.len() + bc.len()) as f64)
}

fn count_matching_chars(a: &[char], b: &[char]) -> usize {
    if a.is_empty() || b.is_empty() {
        return 0;
    }
    let mut stack = vec![(0usize, a.len(), 0usize, b.len())];
    let mut total = 0usize;

    while let Some((alo, ahi, blo, bhi)) = stack.pop() {
        let mut best_i = alo;
        let mut best_j = blo;
        let mut best_size = 0usize;

        let mut j2len: HashMap<usize, usize> = HashMap::new();
        for (i, ch) in a[alo..ahi].iter().enumerate() {
            let abs_i = alo + i;
            let mut next_j2len: HashMap<usize, usize> = HashMap::new();
            for (j, bch) in b[blo..bhi].iter().enumerate() {
                if ch == bch {
                    let abs_j = blo + j;
                    let k = if abs_j > blo {
                        j2len.get(&(abs_j - 1)).copied().unwrap_or(0) + 1
                    } else {
                        1
                    };
                    next_j2len.insert(abs_j, k);
                    if k > best_size {
                        best_i = abs_i + 1 - k;
                        best_j = abs_j + 1 - k;
                        best_size = k;
                    }
                }
            }
            j2len = next_j2len;
        }

        if best_size > 0 {
            total += best_size;
            if alo < best_i && blo < best_j {
                stack.push((alo, best_i, blo, best_j));
            }
            if best_i + best_size < ahi && best_j + best_size < bhi {
                stack.push((best_i + best_size, ahi, best_j + best_size, bhi));
            }
        }
    }

    total
}

pub fn compute_match_score(source: &SourceItemHint, candidate: &MediaMeta) -> u32 {
    let src_mal = source.mal_id.or(source.xml_mal_id);
    if let (Some(sm), Some(cm)) = (src_mal, candidate.mal_id) {
        if sm > 0 && sm == cm {
            return 100;
        }
    }

    let src_title_raw = if !source.xml_title.is_empty() {
        &source.xml_title
    } else {
        &source.title
    };
    let mut src_norm = normalize_title(src_title_raw);
    if is_placeholder_norm_title(&src_norm) {
        src_norm.clear();
    }

    let mut weights: Vec<f64> = Vec::with_capacity(4);
    let mut scores: Vec<f64> = Vec::with_capacity(4);

    if !src_norm.is_empty() {
        let fallback_slice = [candidate.title.clone()];
        let cand_titles: &[String] = if candidate.all_titles.is_empty() {
            &fallback_slice
        } else {
            &candidate.all_titles
        };
        let src_tokens: HashSet<&str> = src_norm.split_whitespace().collect();
        let mut best_t = 0.0f64;

        for ct in cand_titles {
            let cn = normalize_title(ct);
            if cn.is_empty() {
                continue;
            }
            let seq = sequence_ratio(&src_norm, &cn);
            let ct_tokens: HashSet<&str> = cn.split_whitespace().collect();
            let jac = if !src_tokens.is_empty() && !ct_tokens.is_empty() {
                let inter = src_tokens.intersection(&ct_tokens).count();
                let union = src_tokens.union(&ct_tokens).count();
                inter as f64 / union as f64
            } else {
                0.0
            };
            let mut blend = seq.max(0.55 * seq + 0.45 * jac);
            if src_norm == cn {
                blend = 1.0;
            }
            if blend > best_t {
                best_t = blend;
            }
        }
        weights.push(0.68);
        scores.push(best_t);
    }

    if let (Some(sy), Some(cy)) = (source.year, candidate.year) {
        let diff = (sy - cy).abs();
        let y_score = if diff == 0 {
            1.0
        } else if diff == 1 {
            0.55
        } else {
            0.0
        };
        weights.push(0.12);
        scores.push(y_score);
    }

    let src_type = source.series_type.trim().to_ascii_lowercase();
    let cand_type = candidate.series_type.trim().to_ascii_lowercase();
    if !src_type.is_empty() && !cand_type.is_empty() {
        let t_score = if src_type == cand_type {
            1.0
        } else if matches!(src_type.as_str(), "ova" | "ona" | "special")
            && matches!(cand_type.as_str(), "ova" | "ona" | "special")
        {
            0.45
        } else {
            0.0
        };
        weights.push(0.10);
        scores.push(t_score);
    }

    if source.episodes > 0 && candidate.episodes > 0 {
        let ep_diff = source.episodes.abs_diff(candidate.episodes);
        let e_score = if ep_diff == 0 {
            1.0
        } else if ep_diff == 1 {
            0.6
        } else {
            0.0
        };
        weights.push(0.10);
        scores.push(e_score);
    }

    if weights.is_empty() {
        return 50;
    }
    let w_sum: f64 = weights.iter().sum();
    let weighted: f64 = weights.iter().zip(scores.iter()).map(|(w, s)| w * s).sum();
    let total = (weighted / w_sum) * 100.0;
    total.round().clamp(0.0, 99.0) as u32
}

pub fn apply_meta_to_item(
    it: &mut AnimeItem,
    meta: &MediaMeta,
    match_score: u32,
    match_state: &str,
    match_method: &str,
) {
    if !meta.title.is_empty() {
        it.title = meta.title.clone();
    }
    if meta.anilist_id.is_some() {
        it.anilist_id = meta.anilist_id;
    }
    if meta.mal_id.is_some() {
        it.mal_id = meta.mal_id;
    }
    if !meta.series_type.is_empty() {
        it.series_type = meta.series_type.clone();
    }
    if meta.episodes > 0 {
        it.episodes = meta.episodes;
    }
    if meta.duration > 0 {
        it.duration = meta.duration;
    }
    if !meta.airing_status.is_empty() {
        it.airing_status = meta.airing_status.clone();
    }
    if !meta.season.is_empty() {
        it.season = meta.season.clone();
    }
    if meta.year.is_some() {
        it.year = meta.year;
    }
    if !meta.air_date_label.is_empty() {
        it.air_date_label = meta.air_date_label.clone();
    }
    if !meta.cover.is_empty() {
        it.cover = meta.cover.clone();
    }
    if !meta.cover_large.is_empty() {
        it.cover_large = meta.cover_large.clone();
    }
    if !meta.cover_color.is_empty() {
        it.cover_color = meta.cover_color.clone();
    }
    it.matched = true;
    it.match_score = match_score;
    it.match_state = match_state.to_string();
    it.match_method = match_method.to_string();
}

#[allow(dead_code)]
pub fn count_statuses(items: &[AnimeItem]) -> Vec<StatusCount> {
    let mut counts: HashMap<&'static str, usize> =
        STATUS_KEYS_ORDER.iter().map(|&k| (k, 0)).collect();
    for it in items {
        let st = normalize_status(&it.status);
        *counts.entry(st).or_insert(0) += 1;
    }
    STATUS_KEYS_ORDER
        .iter()
        .filter_map(|&k| {
            let v = counts.get(k).copied().unwrap_or(0);
            if v > 0 {
                Some(StatusCount {
                    key: k,
                    label: status_label_pl(k),
                    value: v,
                })
            } else {
                None
            }
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn match_scoring_matches_v2() {
        let src = SourceItemHint {
            mal_id: Some(10620),
            xml_mal_id: Some(10620),
            xml_title: "Mirai Nikki".to_string(),
            series_type: "TV".to_string(),
            episodes: 26,
            year: Some(2011),
            ..Default::default()
        };
        let exact_mal = MediaMeta {
            mal_id: Some(10620),
            all_titles: vec!["The Future Diary".to_string()],
            ..Default::default()
        };
        assert_eq!(compute_match_score(&src, &exact_mal), 100);

        let src_no_id = SourceItemHint {
            xml_title: "Mirai Nikki OVA".to_string(),
            series_type: "OVA".to_string(),
            episodes: 1,
            year: Some(2010),
            ..Default::default()
        };
        let good = MediaMeta {
            mal_id: Some(8460),
            all_titles: vec!["Mirai Nikki (OVA)".to_string()],
            series_type: "OVA".to_string(),
            episodes: 1,
            year: Some(2010),
            ..Default::default()
        };
        let poor = MediaMeta {
            mal_id: Some(99999),
            all_titles: vec!["Naruto Shippuden".to_string()],
            series_type: "TV".to_string(),
            episodes: 500,
            year: Some(2007),
            ..Default::default()
        };
        assert!(compute_match_score(&src_no_id, &good) > 90);
        assert!(compute_match_score(&src_no_id, &poor) < 35);
    }

    #[test]
    fn placeholder_detection_works() {
        assert!(is_placeholder_norm_title("anime mal 12345"));
        assert!(is_placeholder_norm_title("pozycja 7"));
        assert!(!is_placeholder_norm_title("anime mal test"));
        assert!(!is_placeholder_norm_title("cowboy bebop"));
    }
}
