use crate::config::{log_line, APP_VERSION};
use crate::error::AppError;
use crate::matching::{apply_meta_to_item, compute_match_score, media_to_meta};
use crate::models::{fmt_date, normalize_status, parse_fuzzy_date, AnimeItem, FuzzyDate, MediaMeta, SourceItemHint};
use reqwest::Client;
use serde_json::{json, Value};
use std::collections::{BTreeSet, HashMap, HashSet};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant};

pub const API_URL: &str = "https://graphql.anilist.co";
pub const REDIRECT_URL: &str = "https://anilist.co/api/v2/oauth/pin";
const MAX_SEARCH_CACHE: usize = 120;

const ANILIST_MEDIA_FIELDS: &str = concat!(
    "id idMal title{userPreferred romaji english native} synonyms ",
    "format episodes duration status season seasonYear ",
    "startDate{year month day} coverImage{large medium color}"
);

pub fn build_http_client() -> Client {
    Client::builder()
        .timeout(Duration::from_secs(30))
        .user_agent(format!("ShindenAniListSync/{APP_VERSION}"))
        .build()
        .unwrap_or_else(|_| Client::new())
}

fn check_cancelled(cancel: &AtomicBool, msg: &str) -> Result<(), AppError> {
    if cancel.load(Ordering::Relaxed) {
        Err(AppError::cancelled(msg))
    } else {
        Ok(())
    }
}

async fn sleep_cancellable(seconds: u64, cancel: &AtomicBool, msg: &str) -> Result<(), AppError> {
    let steps = seconds * 4;
    for _ in 0..steps {
        check_cancelled(cancel, msg)?;
        tokio::time::sleep(Duration::from_millis(250)).await;
    }
    Ok(())
}

pub async fn gql_request<F>(
    client: &Client,
    query: &str,
    variables: Value,
    token: Option<&str>,
    cancel: &AtomicBool,
    mut status_cb: F,
) -> Result<Option<Value>, AppError>
where
    F: FnMut(&str),
{
    let payload = json!({
        "query": query,
        "variables": variables,
    });

    for attempt in 0..6u32 {
        check_cancelled(cancel, "Anulowano przez użytkownika.")?;

        let mut req = client
            .post(API_URL)
            .header("Content-Type", "application/json")
            .header("Accept", "application/json")
            .header("Connection", "close")
            .json(&payload);

        if let Some(tok) = token.filter(|t| !t.trim().is_empty()) {
            req = req.bearer_auth(tok.trim());
        }

        match req.send().await {
            Ok(resp) => {
                let status = resp.status();
                let code = status.as_u16();

                if matches!(code, 429 | 502 | 503 | 504) && attempt < 5 {
                    let wait_s: u64 = resp
                        .headers()
                        .get("retry-after")
                        .and_then(|v| v.to_str().ok())
                        .and_then(|s| s.trim().parse::<f64>().ok())
                        .map(|f| f.round().clamp(1.0, 65.0) as u64)
                        .unwrap_or(if code == 429 { 12 } else { 2 });

                    for rem in (1..=wait_s).rev() {
                        check_cancelled(cancel, "Anulowano przez użytkownika.")?;
                        status_cb(&format!("Limit lub chwilowy błąd AniList, czekam {rem} s..."));
                        sleep_cancellable(1, cancel, "Anulowano przez użytkownika.").await?;
                    }
                    continue;
                }

                let body_text = resp.text().await.unwrap_or_default();
                let parsed_json: Option<Value> = serde_json::from_str(&body_text).ok();

                if !status.is_success() {
                    let detail = parsed_json
                        .as_ref()
                        .and_then(|v| v.get("errors"))
                        .and_then(Value::as_array)
                        .map(|arr| {
                            arr.iter()
                                .filter_map(|e| e.get("message").and_then(Value::as_str))
                                .filter(|s| !s.is_empty())
                                .collect::<Vec<_>>()
                                .join("; ")
                        })
                        .unwrap_or_default();

                    if code == 401 {
                        return Err(AppError::auth_error(
                            "Token wygasł lub jest nieprawidłowy. Zaloguj się ponownie w zakładce Połączenie.",
                            if detail.is_empty() {
                                "HTTP 401 Unauthorized".to_string()
                            } else {
                                detail
                            },
                        ));
                    }

                    let msg = if detail.is_empty() {
                        format!("Błąd AniList (HTTP {code}).")
                    } else {
                        detail.clone()
                    };
                    return Err(AppError::network_error(
                        msg,
                        format!("HTTP {code}{}", if detail.is_empty() { String::new() } else { format!(" — {detail}") }),
                    ));
                }

                let data = parsed_json.ok_or_else(|| {
                    AppError::network_error(
                        "AniList zwrócił niepoprawną odpowiedź JSON.",
                        body_text.chars().take(240).collect::<String>(),
                    )
                })?;

                if let Some(errs) = data.get("errors").and_then(Value::as_array) {
                    if !errs.is_empty() {
                        let joined = errs
                            .iter()
                            .map(|x| x.get("message").and_then(Value::as_str).unwrap_or("API error"))
                            .collect::<Vec<_>>()
                            .join("; ");
                        if joined.to_ascii_lowercase().contains("not found") {
                            return Ok(None);
                        }
                        return Err(AppError::network_error(joined.clone(), joined));
                    }
                }

                return Ok(data.get("data").cloned());
            }
            Err(err) => {
                if attempt < 3 {
                    status_cb("Ponawiam połączenie z AniList...");
                    sleep_cancellable(1 + attempt as u64, cancel, "Anulowano przez użytkownika.").await?;
                    continue;
                }
                return Err(AppError::network_error(
                    format!("Brak połączenia z AniList: {err}"),
                    err.to_string(),
                ));
            }
        }
    }

    Err(AppError::network_error(
        "Przekroczono limit prób połączenia z AniList.",
        "Wszystkie próby ponowienia (6/6) zakończyły się niepowodzeniem.",
    ))
}

fn parse_fuzzy_value(v: Option<&Value>) -> Option<FuzzyDate> {
    let obj = v?.as_object()?;
    let year = obj.get("year")?.as_i64()? as i32;
    if year <= 0 {
        return None;
    }
    let month = obj
        .get("month")
        .and_then(Value::as_u64)
        .unwrap_or(1)
        .max(1) as u32;
    let day = obj
        .get("day")
        .and_then(Value::as_u64)
        .unwrap_or(1)
        .max(1) as u32;
    Some(FuzzyDate { year, month, day })
}

pub async fn fetch_viewer(client: &Client, token: &str) -> Result<String, AppError> {
    let cancel = AtomicBool::new(false);
    let data = gql_request(client, "query { Viewer { id name } }", json!({}), Some(token), &cancel, |_| {}).await?;
    let name = data
        .as_ref()
        .and_then(|d| d.get("Viewer"))
        .and_then(|v| v.get("name"))
        .and_then(Value::as_str)
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .ok_or_else(|| {
            AppError::auth_error(
                "Nie udało się odczytać konta dla tego tokenu.",
                "Odpowiedź Viewer nie zawierała pola name.",
            )
        })?;
    Ok(name.to_string())
}

pub async fn enrich_items_from_anilist<F>(
    client: &Client,
    items: &mut [AnimeItem],
    cancel: &AtomicBool,
    mut progress_cb: F,
) -> Result<(usize, String, f64), AppError>
where
    F: FnMut(usize, usize, String),
{
    let mal_ids: Vec<u32> = items
        .iter()
        .filter_map(|it| it.mal_id.filter(|&id| id > 0))
        .collect::<BTreeSet<_>>()
        .into_iter()
        .collect();

    if mal_ids.is_empty() {
        return Ok((0, String::new(), 0.0));
    }

    let query = format!(
        "query($ids:[Int],$page:Int){{Page(page:$page,perPage:50){{pageInfo{{hasNextPage}}media(idMal_in:$ids,type:ANIME){{{ANILIST_MEDIA_FIELDS}}}}}}}"
    );
    let mut meta_by_mal: HashMap<u32, MediaMeta> = HashMap::new();
    let mut warning = String::new();
    let total_ids = mal_ids.len();
    let mut api_elapsed = 0.0f64;

    let mut processed = 0usize;
    for chunk in mal_ids.chunks(50) {
        if cancel.load(Ordering::Relaxed) {
            return Err(AppError::cancelled("Wczytywanie anulowane."));
        }
        let mut page = 1u32;
        let chunk_result: Result<(), AppError> = async {
            loop {
                let t_api = Instant::now();
                let data = gql_request(
                    client,
                    &query,
                    json!({ "ids": chunk, "page": page }),
                    None,
                    cancel,
                    |msg| progress_cb(processed, total_ids, msg.to_string()),
                )
                .await?;
                api_elapsed += t_api.elapsed().as_secs_f64();

                let page_obj = data.as_ref().and_then(|d| d.get("Page"));
                if let Some(media_arr) = page_obj.and_then(|p| p.get("media")).and_then(Value::as_array) {
                    for m in media_arr {
                        let meta = media_to_meta(m);
                        if let Some(mid) = meta.mal_id {
                            meta_by_mal.insert(mid, meta);
                        }
                    }
                }
                let has_next = page_obj
                    .and_then(|p| p.get("pageInfo"))
                    .and_then(|pi| pi.get("hasNextPage"))
                    .and_then(Value::as_bool)
                    .unwrap_or(false);
                if !has_next {
                    break;
                }
                page += 1;
            }
            Ok(())
        }
        .await;

        match chunk_result {
            Ok(()) => {
                processed = (processed + chunk.len()).min(total_ids);
                progress_cb(
                    processed,
                    total_ids,
                    format!("Pobrano opisy {processed}/{total_ids} anime..."),
                );
            }
            Err(err) if err.code == "CANCELLED" => return Err(err),
            Err(err) => {
                log_line("WARN", &format!("AniList enrich failed: {}", err.message));
                warning = format!("Nie udało się dociągnąć części tytułów z AniList ({}).", err.message);
                break;
            }
        }
    }

    let mut matched_count = 0usize;
    for it in items.iter_mut() {
        let meta = it.mal_id.and_then(|mid| meta_by_mal.get(&mid));
        if let Some(meta) = meta {
            apply_meta_to_item(it, meta, 100, "auto", "mal_id");
            matched_count += 1;
        } else {
            it.matched = false;
            it.match_score = 0;
            it.match_state = "review".to_string();
            it.match_method = "none".to_string();
        }
    }

    Ok((matched_count, warning, api_elapsed))
}

pub async fn search_candidates(
    client: &Client,
    cache: &Arc<Mutex<HashMap<String, Vec<MediaMeta>>>>,
    query: &str,
    source: &SourceItemHint,
) -> Result<(Vec<MediaMeta>, u64), AppError> {
    let q_raw = query.trim();
    if q_raw.is_empty() {
        return Err(AppError::new(
            "EMPTY_QUERY",
            "validation",
            "Brak frazy wyszukiwania",
            "Wpisz tytuł albo ID anime.",
        ));
    }

    let cache_key = q_raw.to_lowercase();
    let cached = cache.lock().ok().and_then(|m| m.get(&cache_key).cloned());
    let mut api_ms = 0u64;

    let raw_metas = if let Some(hit) = cached {
        hit
    } else {
        let cancel = AtomicBool::new(false);
        let t_api = Instant::now();
        let mut found: Vec<MediaMeta> = Vec::new();

        if q_raw.chars().all(|c| c.is_ascii_digit()) {
            if let Ok(nid) = q_raw.parse::<u32>() {
                let id_query = format!(
                    "query($id:Int){{byMal:Media(idMal:$id,type:ANIME){{{ANILIST_MEDIA_FIELDS}}} byAni:Media(id:$id,type:ANIME){{{ANILIST_MEDIA_FIELDS}}}}}"
                );
                let data = gql_request(client, &id_query, json!({ "id": nid }), None, &cancel, |_| {}).await?;
                if let Some(obj) = data {
                    let mut seen = HashSet::new();
                    for key in ["byMal", "byAni"] {
                        if let Some(m) = obj.get(key).filter(|v| !v.is_null()) {
                            let meta = media_to_meta(m);
                            if let Some(aid) = meta.anilist_id {
                                if seen.insert(aid) {
                                    found.push(meta);
                                }
                            }
                        }
                    }
                }
            }
        } else {
            let s_query = format!(
                "query($q:String){{Page(page:1,perPage:10){{media(search:$q,type:ANIME,sort:[SEARCH_MATCH,POPULARITY_DESC]){{{ANILIST_MEDIA_FIELDS}}}}}}}"
            );
            let data = gql_request(client, &s_query, json!({ "q": q_raw }), None, &cancel, |_| {}).await?;
            if let Some(arr) = data
                .as_ref()
                .and_then(|d| d.get("Page"))
                .and_then(|p| p.get("media"))
                .and_then(Value::as_array)
            {
                found = arr.iter().map(media_to_meta).collect();
            }
        }

        api_ms = t_api.elapsed().as_millis() as u64;
        if let Ok(mut guard) = cache.lock() {
            if guard.len() > MAX_SEARCH_CACHE {
                guard.clear();
            }
            guard.insert(cache_key, found.clone());
        }
        found
    };

    let mut scored: Vec<MediaMeta> = raw_metas
        .into_iter()
        .map(|mut meta| {
            meta.match_score = compute_match_score(source, &meta);
            meta
        })
        .collect();

    scored.sort_by(|a, b| {
        b.match_score
            .cmp(&a.match_score)
            .then_with(|| b.mal_id.is_some().cmp(&a.mal_id.is_some()))
    });

    Ok((scored, api_ms))
}

pub struct ProfileLoadResult {
    pub target_name: String,
    pub items: Vec<AnimeItem>,
    pub missing_mal: usize,
    pub api_elapsed: f64,
}

pub async fn fetch_user_list<F>(
    client: &Client,
    username: &str,
    viewer_name: &str,
    token: Option<&str>,
    cancel: &AtomicBool,
    mut progress_cb: F,
) -> Result<ProfileLoadResult, AppError>
where
    F: FnMut(usize, usize, String),
{
    let mut api_elapsed = 0.0f64;
    let mut target_name = if !username.trim().is_empty() {
        username.trim().to_string()
    } else if !viewer_name.trim().is_empty() {
        viewer_name.trim().to_string()
    } else {
        String::new()
    };

    if target_name.is_empty() {
        if let Some(tok) = token {
            let ta = Instant::now();
            let v = gql_request(
                client,
                "query { Viewer { name } }",
                json!({}),
                Some(tok),
                cancel,
                |msg| progress_cb(0, 0, msg.to_string()),
            )
            .await?;
            api_elapsed += ta.elapsed().as_secs_f64();
            if let Some(name) = v
                .as_ref()
                .and_then(|d| d.get("Viewer"))
                .and_then(|u| u.get("name"))
                .and_then(Value::as_str)
            {
                target_name = name.trim().to_string();
            }
        }
    }

    if target_name.is_empty() {
        return Err(AppError::new(
            "MISSING_USERNAME",
            "validation",
            "Brak nazwy użytkownika",
            "Podaj nazwę użytkownika AniList albo wybierz plik XML.",
        ));
    }

    let q = format!(
        "query($name:String,$page:Int){{MediaListCollection(userName:$name,type:ANIME,chunk:$page,perChunk:500){{lists{{name entries{{media{{{ANILIST_MEDIA_FIELDS}}} status score progress startedAt{{year month day}} completedAt{{year month day}} notes repeat}}}} hasNextChunk}}}}"
    );

    let mut page = 1usize;
    let mut raw_entries: Vec<Value> = Vec::new();
    loop {
        check_cancelled(cancel, "Pobieranie anulowane.")?;
        progress_cb(
            page,
            page + 1,
            format!("Wczytywanie strony {page} ({} anime)...", raw_entries.len()),
        );
        let ta = Instant::now();
        let data = gql_request(
            client,
            &q,
            json!({ "name": target_name, "page": page }),
            token,
            cancel,
            |msg| progress_cb(0, 0, msg.to_string()),
        )
        .await?;
        api_elapsed += ta.elapsed().as_secs_f64();

        let coll = data.as_ref().and_then(|d| d.get("MediaListCollection")).filter(|v| !v.is_null());
        let Some(coll) = coll else {
            return Err(AppError::profile_not_found(
                &target_name,
                format!("Nie znaleziono profilu „{target_name}” na AniList albo lista jest prywatna."),
            ));
        };

        if let Some(lists) = coll.get("lists").and_then(Value::as_array) {
            for group in lists {
                if let Some(entries) = group.get("entries").and_then(Value::as_array) {
                    raw_entries.extend(entries.iter().cloned());
                }
            }
        }

        let has_next = coll
            .get("hasNextChunk")
            .and_then(Value::as_bool)
            .unwrap_or(false);
        if !has_next {
            break;
        }
        page += 1;
    }

    if raw_entries.is_empty() {
        return Err(AppError::new(
            "EMPTY_PROFILE_LIST",
            "file_content",
            "Profil nie zawiera anime",
            format!("Profil „{target_name}” nie zawiera żadnych wpisów anime."),
        )
        .with_hint("Upewnij się, że lista anime na tym profilu nie jest pusta ani prywatna."));
    }

    let mut items = Vec::with_capacity(raw_entries.len());
    let mut seen_ids: HashSet<String> = HashSet::new();

    for e in raw_entries {
        let media = e.get("media").cloned().unwrap_or(Value::Null);
        let meta = media_to_meta(&media);
        let dedup_key = meta
            .mal_id
            .map(|id| format!("mal:{id}"))
            .or_else(|| meta.anilist_id.map(|id| format!("ani:{id}")));
        if let Some(ref k) = dedup_key {
            if !seen_ids.insert(k.clone()) {
                continue;
            }
        }
        let st = normalize_status(e.get("status").and_then(Value::as_str).unwrap_or("")).to_string();
        let next_idx = items.len() + 1;
        let title = if !meta.title.is_empty() {
            meta.title.clone()
        } else {
            format!("Anime #{}", meta.anilist_id.unwrap_or(next_idx as u32))
        };
        let progress = e.get("progress").and_then(Value::as_u64).unwrap_or(0) as u32;
        let score = e
            .get("score")
            .and_then(Value::as_f64)
            .unwrap_or(0.0)
            .round()
            .max(0.0) as u32;
        let repeat = e.get("repeat").and_then(Value::as_u64).unwrap_or(0) as u32;
        let start_date = fmt_date(parse_fuzzy_value(e.get("startedAt")).as_ref());
        let finish_date = fmt_date(parse_fuzzy_value(e.get("completedAt")).as_ref());
        let comments = e.get("notes").and_then(Value::as_str).unwrap_or("").to_string();

        items.push(AnimeItem {
            index: next_idx,
            mal_id: meta.mal_id,
            xml_mal_id: meta.mal_id,
            anilist_id: meta.anilist_id,
            title: title.clone(),
            xml_title: meta.title,
            has_xml_title: true,
            series_type: meta.series_type,
            episodes: meta.episodes,
            duration: meta.duration,
            airing_status: meta.airing_status,
            season: meta.season,
            air_date_label: meta.air_date_label,
            progress,
            score,
            status: st,
            start_date,
            finish_date,
            comments,
            rewatching: u8::from(repeat > 0),
            times_watched: repeat,
            year: meta.year,
            cover: meta.cover,
            cover_large: meta.cover_large,
            cover_color: meta.cover_color,
            matched: true,
            match_score: 100,
            match_state: if meta.mal_id.is_some() { "auto" } else { "review" }.to_string(),
            match_method: "profile".to_string(),
            ignored: false,
        });
    }

    let missing_mal = items.iter().filter(|it| it.mal_id.is_none()).count();
    Ok(ProfileLoadResult {
        target_name,
        items,
        missing_mal,
        api_elapsed,
    })
}

pub async fn import_items_to_anilist<F>(
    client: &Client,
    entries: &[AnimeItem],
    token: &str,
    cancel: &AtomicBool,
    mut progress_cb: F,
) -> Result<(usize, usize), AppError>
where
    F: FnMut(usize, usize, String, Option<String>),
{
    let total = entries.len();
    let lookup = "query($id:Int){Media(idMal:$id,type:ANIME){id idMal title{userPreferred}}}";
    let save_mut = concat!(
        "mutation($mediaId:Int!,$status:MediaListStatus,$score:Float,$progress:Int,",
        "$startedAt:FuzzyDateInput,$completedAt:FuzzyDateInput){",
        "SaveMediaListEntry(mediaId:$mediaId,status:$status,score:$score,progress:$progress,",
        "startedAt:$startedAt,completedAt:$completedAt){id status progress}}"
    );

    let mut done = 0usize;
    let mut skipped = 0usize;

    for (pos, it) in entries.iter().enumerate() {
        let i = pos + 1;
        check_cancelled(cancel, "Import anulowany.")?;

        let mal = it.mal_id.filter(|&id| id > 0);
        let title_hint = if !it.title.is_empty() {
            it.title.clone()
        } else if let Some(mid) = mal {
            format!("MAL #{mid}")
        } else {
            format!("Pozycja #{i}")
        };

        let mut media_id = it.anilist_id.filter(|&id| id > 0);
        let mut name = title_hint.clone();

        if media_id.is_none() {
            let Some(mal_id) = mal else {
                skipped += 1;
                progress_cb(
                    i,
                    total,
                    format!("Pominięto wpis bez dopasowania ({i}/{total})"),
                    Some(format!("Pominięto: {title_hint} (brak MAL/AniList ID)")),
                );
                continue;
            };

            let d = gql_request(
                client,
                lookup,
                json!({ "id": mal_id }),
                Some(token),
                cancel,
                |msg| progress_cb(done + skipped, total, msg.to_string(), None),
            )
            .await
            .map_err(|e| {
                if e.code == "CANCELLED" || e.code == "AUTH_ERROR" {
                    e
                } else {
                    AppError::import_error(e.message, e.details)
                }
            })?;

            let media = d.as_ref().and_then(|v| v.get("Media")).filter(|v| !v.is_null());
            let Some(media) = media else {
                skipped += 1;
                progress_cb(
                    i,
                    total,
                    format!("Nie znaleziono MAL ID {mal_id}"),
                    Some(format!("Pominięto MAL ID {mal_id}: brak w AniList")),
                );
                continue;
            };

            media_id = media
                .get("id")
                .and_then(Value::as_u64)
                .map(|id| id as u32);
            if let Some(pref) = media
                .get("title")
                .and_then(|t| t.get("userPreferred"))
                .and_then(Value::as_str)
                .filter(|s| !s.is_empty())
            {
                name = pref.to_string();
            }
        }

        let Some(media_id) = media_id else {
            skipped += 1;
            continue;
        };

        let status = if it.status.is_empty() {
            "PLANNING"
        } else {
            it.status.as_str()
        };
        let vars = json!({
            "mediaId": media_id,
            "status": status,
            "progress": it.progress,
            "score": it.score as f64,
            "startedAt": parse_fuzzy_date(&it.start_date),
            "completedAt": parse_fuzzy_date(&it.finish_date),
        });

        gql_request(
            client,
            save_mut,
            vars,
            Some(token),
            cancel,
            |msg| progress_cb(done + skipped, total, msg.to_string(), None),
        )
        .await
        .map_err(|e| {
            if e.code == "CANCELLED" || e.code == "AUTH_ERROR" {
                e
            } else {
                AppError::import_error(e.message, e.details)
            }
        })?;

        done += 1;
        progress_cb(
            i,
            total,
            name.clone(),
            Some(format!("Zapisano ({done}/{total}): {name}")),
        );
    }

    Ok((done, skipped))
}
