import ctypes
import difflib
import http.client
import json
import logging
from logging.handlers import RotatingFileHandler
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from pathlib import Path

import webview

APP_TITLE = "ShindenAniListSync"
APP_VERSION = "2.0.0"
API_URL = "https://graphql.anilist.co"
REDIRECT_URL = "https://anilist.co/api/v2/oauth/pin"


def get_config_path() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", str(Path.home())))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config")))
    return base / "ShindenAniListSync" / "settings.json"


def get_log_dir() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local")))
        return base / "ShindenAniListSync" / "logs"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "ShindenAniListSync"
    base = Path(os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local" / "state")))
    return base / "ShindenAniListSync" / "logs"


CONFIG_PATH = get_config_path()
LOG_DIR = get_log_dir()
LOGGER = logging.getLogger("ShindenAniListSync")


def setup_logging():
    if LOGGER.handlers:
        return
    LOGGER.setLevel(logging.INFO)
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            LOG_DIR / "app.log",
            maxBytes=1024 * 1024,
            backupCount=1,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        LOGGER.addHandler(handler)
        LOGGER.info(
            "Session start: %s v%s | OS=%s | Python=%s",
            APP_TITLE,
            APP_VERSION,
            platform.platform(),
            platform.python_version(),
        )
    except Exception:
        LOGGER.addHandler(logging.NullHandler())

STATUS_IN = {
    "watching": "CURRENT",
    "current": "CURRENT",
    "repeating": "CURRENT",
    "completed": "COMPLETED",
    "on-hold": "PAUSED",
    "on hold": "PAUSED",
    "paused": "PAUSED",
    "dropped": "DROPPED",
    "plan to watch": "PLANNING",
    "plantowatch": "PLANNING",
    "planning": "PLANNING",
}
STATUS_NUM = {
    "1": "CURRENT",
    "2": "COMPLETED",
    "3": "PAUSED",
    "4": "DROPPED",
    "6": "PLANNING",
}
STATUS_OUT = {
    "CURRENT": "Watching",
    "COMPLETED": "Completed",
    "PAUSED": "On-Hold",
    "DROPPED": "Dropped",
    "PLANNING": "Plan to Watch",
    "REPEATING": "Watching",
}
STATUS_TO_NUM = {
    "CURRENT": "1",
    "COMPLETED": "2",
    "PAUSED": "3",
    "DROPPED": "4",
    "PLANNING": "6",
    "REPEATING": "1",
}
STATUS_LABELS_PL = {
    "CURRENT": "W trakcie",
    "COMPLETED": "Obejrzane",
    "PAUSED": "Wstrzymane",
    "DROPPED": "Porzucone",
    "PLANNING": "Planowane",
}
STATUS_KEYS_ORDER = ("CURRENT", "COMPLETED", "PAUSED", "DROPPED", "PLANNING")
STATUS_PRIORITY = {"COMPLETED": 5, "CURRENT": 4, "PAUSED": 3, "DROPPED": 2, "PLANNING": 1}
ANILIST_FORMAT_TO_MAL = {
    "TV": "TV",
    "TV_SHORT": "TV",
    "MOVIE": "Movie",
    "SPECIAL": "Special",
    "OVA": "OVA",
    "ONA": "ONA",
    "MUSIC": "Music",
}
FORMAT_LABELS_PL = {
    "TV": "Serial TV",
    "TV_SHORT": "Krótki TV",
    "Movie": "Film",
    "Special": "Odcinek specjalny",
    "OVA": "OVA",
    "ONA": "ONA",
    "Music": "Muzyczne",
}
SEASON_LABELS_PL = {
    "WINTER": "Zima",
    "SPRING": "Wiosna",
    "SUMMER": "Lato",
    "FALL": "Jesień",
}
AIRING_STATUS_PL = {
    "FINISHED": "Zakończone",
    "RELEASING": "Emitowane",
    "NOT_YET_RELEASED": "Zapowiedziane",
    "CANCELLED": "Anulowane",
    "HIATUS": "Zawieszone",
}
MONTH_SHORT_PL = {
    1: "sty", 2: "lut", 3: "mar", 4: "kwi", 5: "maj", 6: "cze",
    7: "lip", 8: "sie", 9: "wrz", 10: "paź", 11: "lis", 12: "gru",
}
ANILIST_MEDIA_FIELDS = (
    "id idMal title{userPreferred romaji english native} synonyms "
    "format episodes duration status season seasonYear "
    "startDate{year month day} coverImage{large medium color}"
)


def resource_path(name: str) -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / name


def gql_request(query: str, variables=None, token=None, cancel_event=None, status_cb=None):
    body = json.dumps({"query": query, "variables": variables or {}}).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Connection": "close",
        "User-Agent": f"ShindenAniListSync/{APP_VERSION}",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    for attempt in range(6):
        if cancel_event and cancel_event.is_set():
            raise InterruptedError("Anulowano przez użytkownika.")
        req = urllib.request.Request(API_URL, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 502, 503, 504) and attempt < 5:
                retry_raw = exc.headers.get("Retry-After", "10" if exc.code == 429 else "2")
                try:
                    wait_s = max(1, min(65, int(float(retry_raw))))
                except ValueError:
                    wait_s = 12 if exc.code == 429 else 2
                for rem in range(wait_s, 0, -1):
                    if cancel_event and cancel_event.is_set():
                        raise InterruptedError("Anulowano przez użytkownika.")
                    if status_cb:
                        status_cb(f"Limit lub chwilowy błąd AniList, czekam {rem} s...")
                    time.sleep(1)
                continue
            detail = ""
            try:
                err_json = json.loads(exc.read().decode("utf-8"))
                errs = err_json.get("errors") or []
                if errs:
                    detail = "; ".join(e.get("message", "") for e in errs if e.get("message"))
            except Exception:
                pass
            if exc.code == 401:
                raise RuntimeError("Token wygasł lub jest nieprawidłowy. Zaloguj się ponownie w zakładce Połączenie.")
            raise RuntimeError(detail or f"Błąd AniList (HTTP {exc.code}).")
        except (urllib.error.URLError, http.client.HTTPException, OSError) as exc:
            if attempt < 3:
                if status_cb:
                    status_cb("Ponawiam połączenie z AniList...")
                time.sleep(1.0 + attempt)
                continue
            reason = getattr(exc, "reason", None) or str(exc)
            raise RuntimeError(f"Brak połączenia z AniList: {reason}")

        if data.get("errors"):
            msg = "; ".join(x.get("message", "API error") for x in data["errors"])
            if "not found" in msg.lower():
                return None
            raise RuntimeError(msg)
        return data.get("data")
    raise RuntimeError("Przekroczono limit prób połączenia z AniList.")


def xml_text(parent, tag: str) -> str:
    el = parent.find(tag)
    return (el.text or "").strip() if el is not None else ""


def safe_int(value: str) -> int:
    try:
        return max(0, int(value or 0))
    except ValueError:
        return 0


def parse_fuzzy_date(value: str):
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value or "") and not value.startswith("0000"):
        y, m, d = map(int, value.split("-"))
        return {"year": y, "month": m, "day": d}
    return None


def fmt_date(d) -> str:
    if not d or not d.get("year"):
        return "0000-00-00"
    return f"{d['year']:04}-{(d.get('month') or 1):02}-{(d.get('day') or 1):02}"


def normalize_status(raw: str) -> str:
    s = (raw or "").strip().lower().replace("_", " ")
    if s in STATUS_NUM:
        return STATUS_NUM[s]
    return STATUS_IN.get(s, "PLANNING")


def normalize_title(value: str) -> str:
    s = (value or "").lower().strip()
    s = re.sub(r"[\(\)\[\]\{\}\:\;\,\.\!\?\-\–\—\_\/\\\'\"\*]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def fmt_air_date_pl(start_date_obj, season_year=None) -> str:
    if isinstance(start_date_obj, dict) and start_date_obj.get("year"):
        y = start_date_obj["year"]
        m = start_date_obj.get("month")
        d = start_date_obj.get("day")
        if m and d:
            return f"{y}, {d} {MONTH_SHORT_PL.get(m, m)}"
        if m:
            return f"{y}, {MONTH_SHORT_PL.get(m, m)}"
        return str(y)
    return str(season_year) if season_year else ""


def parse_xml_entries(path: str) -> tuple[list[dict], str]:
    root = ET.parse(path).getroot()
    info = root.find("myinfo")
    xml_user = xml_text(info, "user_name") if info is not None else ""
    entries = root.findall(".//anime")
    if not entries:
        raise ValueError("W tym pliku nie znaleziono żadnych wpisów anime.")

    items = []
    for idx, e in enumerate(entries):
        mal_raw = xml_text(e, "series_animedb_id")
        mal_id = int(mal_raw) if mal_raw.isdigit() and int(mal_raw) > 0 else None
        ani_raw = xml_text(e, "series_anilist_id")
        ani_id = int(ani_raw) if ani_raw.isdigit() and int(ani_raw) > 0 else None
        raw_title = xml_text(e, "series_title")
        st = normalize_status(xml_text(e, "my_status"))
        display_title = raw_title or (f"Anime MAL #{mal_id}" if mal_id else f"Pozycja #{idx + 1}")
        items.append({
            "index": idx + 1,
            "malId": mal_id,
            "xmlMalId": mal_id,
            "anilistId": ani_id,
            "title": display_title,
            "xmlTitle": raw_title,
            "hasXmlTitle": bool(raw_title),
            "seriesType": xml_text(e, "series_type") or "",
            "episodes": safe_int(xml_text(e, "series_episodes")),
            "duration": 0,
            "airingStatus": "",
            "season": "",
            "airDateLabel": "",
            "progress": safe_int(xml_text(e, "my_watched_episodes")),
            "score": safe_int(xml_text(e, "my_score")),
            "status": st,
            "startDate": fmt_date(parse_fuzzy_date(xml_text(e, "my_start_date"))),
            "finishDate": fmt_date(parse_fuzzy_date(xml_text(e, "my_finish_date"))),
            "comments": xml_text(e, "my_comments"),
            "rewatching": 1 if xml_text(e, "my_rewatching") == "1" else 0,
            "timesWatched": safe_int(xml_text(e, "my_times_watched")),
            "year": None,
            "cover": "",
            "coverLarge": "",
            "coverColor": "",
            "matched": False,
            "matchScore": 0,
            "matchState": "review",
            "matchMethod": "none",
            "ignored": False,
        })
    return items, xml_user


def merge_items_by_mal(items: list[dict]) -> tuple[list[dict], int]:
    merged = []
    by_mal = {}
    dup_count = 0
    for item in items:
        mal_id = item.get("malId")
        if not mal_id:
            merged.append(item)
            continue
        existing_idx = by_mal.get(mal_id)
        if existing_idx is None:
            by_mal[mal_id] = len(merged)
            merged.append(dict(item))
            continue
        dup_count += 1
        cur = merged[existing_idx]
        cur_rank = (
            0 if cur.get("ignored") else 1,
            1 if cur.get("matchMethod") == "manual" else 0,
            STATUS_PRIORITY.get(cur.get("status"), 0),
            cur.get("progress") or 0,
            cur.get("score") or 0,
            1 if (cur.get("finishDate") or "0000-00-00") != "0000-00-00" else 0,
        )
        new_rank = (
            0 if item.get("ignored") else 1,
            1 if item.get("matchMethod") == "manual" else 0,
            STATUS_PRIORITY.get(item.get("status"), 0),
            item.get("progress") or 0,
            item.get("score") or 0,
            1 if (item.get("finishDate") or "0000-00-00") != "0000-00-00" else 0,
        )
        if new_rank > cur_rank:
            best = dict(item)
            if not best.get("comments") and cur.get("comments"):
                best["comments"] = cur["comments"]
            merged[existing_idx] = best
    return merged, dup_count


def media_to_meta(media: dict) -> dict:
    titles = media.get("title") or {}
    cover_obj = media.get("coverImage") or {}
    fmt_raw = media.get("format") or ""
    start_obj = media.get("startDate") or {}
    year = media.get("seasonYear") or start_obj.get("year")
    season_raw = media.get("season") or ""
    airing_raw = media.get("status") or ""
    return {
        "anilistId": media.get("id"),
        "malId": media.get("idMal"),
        "title": titles.get("userPreferred") or titles.get("romaji") or titles.get("english") or "",
        "allTitles": [
            t for t in [
                titles.get("userPreferred"),
                titles.get("romaji"),
                titles.get("english"),
                titles.get("native"),
                *(media.get("synonyms") or []),
            ] if t
        ],
        "seriesType": ANILIST_FORMAT_TO_MAL.get(fmt_raw, fmt_raw or "TV"),
        "formatRaw": fmt_raw,
        "episodes": media.get("episodes") or 0,
        "duration": media.get("duration") or 0,
        "airingStatus": airing_raw,
        "airingStatusPl": AIRING_STATUS_PL.get(airing_raw, ""),
        "season": season_raw,
        "seasonPl": SEASON_LABELS_PL.get(season_raw, ""),
        "year": year,
        "airDateLabel": fmt_air_date_pl(start_obj, year),
        "cover": cover_obj.get("medium") or "",
        "coverLarge": cover_obj.get("large") or cover_obj.get("medium") or "",
        "coverColor": cover_obj.get("color") or "",
    }


def compute_match_score(source_item: dict, candidate_meta: dict) -> int:
    if not source_item:
        return 75
    src_mal = source_item.get("malId") or source_item.get("xmlMalId")
    if src_mal and candidate_meta.get("malId") and int(src_mal) == int(candidate_meta["malId"]):
        return 100

    src_title_raw = source_item.get("xmlTitle") or source_item.get("title") or ""
    src_norm = normalize_title(src_title_raw)
    if re.fullmatch(r"anime mal \d+|pozycja \d+", src_norm):
        src_norm = ""

    weights = []
    scores = []

    if src_norm:
        cand_titles = candidate_meta.get("allTitles") or [candidate_meta.get("title") or ""]
        best_t = 0.0
        src_tokens = set(src_norm.split())
        for ct in cand_titles:
            cn = normalize_title(ct)
            if not cn:
                continue
            seq = difflib.SequenceMatcher(None, src_norm, cn).ratio()
            ct_tokens = set(cn.split())
            if src_tokens and ct_tokens:
                jac = len(src_tokens & ct_tokens) / len(src_tokens | ct_tokens)
            else:
                jac = 0.0
            blend = max(seq, 0.55 * seq + 0.45 * jac)
            if src_norm == cn:
                blend = 1.0
            if blend > best_t:
                best_t = blend
        weights.append(0.68)
        scores.append(best_t)

    src_year = source_item.get("year")
    cand_year = candidate_meta.get("year")
    if src_year and cand_year:
        diff = abs(int(src_year) - int(cand_year))
        y_score = 1.0 if diff == 0 else (0.55 if diff == 1 else 0.0)
        weights.append(0.12)
        scores.append(y_score)

    src_type = (source_item.get("seriesType") or "").strip().lower()
    cand_type = (candidate_meta.get("seriesType") or "").strip().lower()
    if src_type and cand_type:
        if src_type == cand_type:
            t_score = 1.0
        elif {src_type, cand_type} <= {"ova", "ona", "special"}:
            t_score = 0.45
        else:
            t_score = 0.0
        weights.append(0.10)
        scores.append(t_score)

    src_ep = int(source_item.get("episodes") or 0)
    cand_ep = int(candidate_meta.get("episodes") or 0)
    if src_ep > 0 and cand_ep > 0:
        ep_diff = abs(src_ep - cand_ep)
        e_score = 1.0 if ep_diff == 0 else (0.6 if ep_diff == 1 else 0.0)
        weights.append(0.10)
        scores.append(e_score)

    if not weights:
        return 50
    total = sum(w * s for w, s in zip(weights, scores)) / sum(weights)
    return max(0, min(99, int(round(total * 100))))


def apply_meta_to_item(it: dict, meta: dict, match_score: int, match_state: str, match_method: str):
    if meta.get("title"):
        it["title"] = meta["title"]
    if meta.get("anilistId"):
        it["anilistId"] = meta["anilistId"]
    if meta.get("malId"):
        it["malId"] = meta["malId"]
    if meta.get("seriesType"):
        it["seriesType"] = meta["seriesType"]
    if meta.get("episodes"):
        it["episodes"] = meta["episodes"]
    if meta.get("duration"):
        it["duration"] = meta["duration"]
    if meta.get("airingStatus"):
        it["airingStatus"] = meta["airingStatus"]
    if meta.get("season"):
        it["season"] = meta["season"]
    if meta.get("year"):
        it["year"] = meta["year"]
    if meta.get("airDateLabel"):
        it["airDateLabel"] = meta["airDateLabel"]
    if meta.get("cover"):
        it["cover"] = meta["cover"]
    if meta.get("coverLarge"):
        it["coverLarge"] = meta["coverLarge"]
    if meta.get("coverColor"):
        it["coverColor"] = meta["coverColor"]
    it["matched"] = True
    it["matchScore"] = int(match_score)
    it["matchState"] = match_state
    it["matchMethod"] = match_method


def enrich_items_from_anilist(items: list[dict], cancel_event=None, progress_cb=None) -> tuple[int, str, float]:
    mal_ids = sorted({int(it["malId"]) for it in items if it.get("malId")})
    if not mal_ids:
        return 0, "", 0.0

    query = (
        "query($ids:[Int],$page:Int){"
        "Page(page:$page,perPage:50){"
        "pageInfo{hasNextPage}"
        "media(idMal_in:$ids,type:ANIME){" + ANILIST_MEDIA_FIELDS + "}}}"
    )
    meta_by_mal = {}
    warning = ""
    total_ids = len(mal_ids)
    api_elapsed = 0.0

    try:
        for i in range(0, total_ids, 50):
            if cancel_event and cancel_event.is_set():
                raise InterruptedError("Wczytywanie anulowane.")
            chunk = mal_ids[i:i + 50]
            page = 1
            while True:
                t_api = time.perf_counter()
                data = gql_request(query, {"ids": chunk, "page": page}, None, cancel_event, progress_cb)
                api_elapsed += time.perf_counter() - t_api
                page_obj = (data or {}).get("Page") or {}
                for m in page_obj.get("media") or []:
                    mid = m.get("idMal")
                    if mid:
                        meta_by_mal[int(mid)] = media_to_meta(m)
                if not (page_obj.get("pageInfo") or {}).get("hasNextPage"):
                    break
                page += 1
            if progress_cb:
                progress_cb(min(i + len(chunk), total_ids), total_ids, f"Pobrano opisy {min(i + len(chunk), total_ids)}/{total_ids} anime...")
    except InterruptedError:
        raise
    except Exception as exc:
        LOGGER.warning("AniList enrich failed: %s", exc)
        warning = f"Nie udało się dociągnąć części tytułów z AniList ({exc})."

    matched_count = 0
    for it in items:
        mid = it.get("malId")
        meta = meta_by_mal.get(mid) if mid else None
        if meta:
            apply_meta_to_item(it, meta, 100, "auto", "mal_id")
            matched_count += 1
        else:
            it["matched"] = False
            it["matchScore"] = 0
            it["matchState"] = "review"
            it["matchMethod"] = "none"

    return matched_count, warning, api_elapsed


def count_statuses(items: list[dict]) -> list[dict]:
    counts = {k: 0 for k in STATUS_KEYS_ORDER}
    for it in items:
        st = normalize_status(it.get("status"))
        counts[st] = counts.get(st, 0) + 1
    return [
        {"key": k, "label": STATUS_LABELS_PL[k], "value": counts[k]}
        for k in STATUS_KEYS_ORDER
        if counts[k] > 0
    ]


def write_export_file(items: list[dict], format_kind: str, destination: str, user_name: str = "") -> int:
    clean_items = [
        it for it in items
        if not it.get("ignored") and (it.get("malId") or format_kind == "json")
    ]
    if not clean_items:
        raise ValueError("Brak poprawnych, nieignorowanych wpisów z MAL ID do wyeksportowania.")

    if format_kind == "json":
        payload = {
            "source": "ShindenAniListSync",
            "user": user_name or "",
            "total": len(clean_items),
            "entries": [
                {
                    "malId": it.get("malId"),
                    "anilistId": it.get("anilistId"),
                    "title": it.get("title") or "",
                    "format": it.get("seriesType") or "TV",
                    "episodes": it.get("episodes") or 0,
                    "status": it.get("status") or "PLANNING",
                    "statusLabel": STATUS_OUT.get(it.get("status"), "Plan to Watch"),
                    "progress": it.get("progress") or 0,
                    "score": it.get("score") or 0,
                    "startDate": it.get("startDate") or "0000-00-00",
                    "finishDate": it.get("finishDate") or "0000-00-00",
                    "comments": it.get("comments") or "",
                }
                for it in clean_items
            ],
        }
        Path(destination).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return len(clean_items)

    use_numeric = format_kind == "xml_num"
    counts = {k: 0 for k in STATUS_KEYS_ORDER}
    for it in clean_items:
        st = normalize_status(it.get("status"))
        counts[st] = counts.get(st, 0) + 1

    out = ET.Element("myanimelist")
    info = ET.SubElement(out, "myinfo")
    ET.SubElement(info, "user_id").text = "0"
    ET.SubElement(info, "user_name").text = user_name or "ShindenAniListSync"
    ET.SubElement(info, "user_export_type").text = "1"
    ET.SubElement(info, "user_total_anime").text = str(len(clean_items))
    ET.SubElement(info, "user_total_watching").text = str(counts["CURRENT"])
    ET.SubElement(info, "user_total_completed").text = str(counts["COMPLETED"])
    ET.SubElement(info, "user_total_onhold").text = str(counts["PAUSED"])
    ET.SubElement(info, "user_total_dropped").text = str(counts["DROPPED"])
    ET.SubElement(info, "user_total_plantowatch").text = str(counts["PLANNING"])

    for it in clean_items:
        st = normalize_status(it.get("status"))
        status_val = STATUS_TO_NUM.get(st, "6") if use_numeric else STATUS_OUT.get(st, "Plan to Watch")
        a = ET.SubElement(out, "anime")
        fields = {
            "series_animedb_id": str(it["malId"]),
            "series_title": it.get("title") or f"Anime MAL #{it['malId']}",
            "series_type": it.get("seriesType") or "TV",
            "series_episodes": str(it.get("episodes") or 0),
            "my_id": "0",
            "my_watched_episodes": str(it.get("progress") or 0),
            "my_start_date": it.get("startDate") or "0000-00-00",
            "my_finish_date": it.get("finishDate") or "0000-00-00",
            "my_rated": "",
            "my_score": str(it.get("score") or 0),
            "my_storage": "",
            "my_status": status_val,
            "my_comments": it.get("comments") or "",
            "my_times_watched": str(it.get("timesWatched") or 0),
            "my_rewatch_value": "",
            "my_priority": "LOW",
            "my_tags": "",
            "my_rewatching": "1" if it.get("rewatching") else "0",
            "my_rewatching_ep": "0",
            "my_discuss": "1",
            "my_sns": "default",
            "update_on_import": "1",
        }
        for k, v in fields.items():
            ET.SubElement(a, k).text = v

    ET.indent(out, space="  ")
    ET.ElementTree(out).write(destination, encoding="UTF-8", xml_declaration=True)
    return len(clean_items)


def open_dialog_flag():
    fd = getattr(webview, "FileDialog", None)
    if fd is not None:
        return fd.OPEN
    return webview.OPEN_DIALOG


def save_dialog_flag():
    fd = getattr(webview, "FileDialog", None)
    if fd is not None:
        return fd.SAVE
    return webview.SAVE_DIALOG


def apply_windows_chrome(title: str):
    if sys.platform != "win32":
        return
    try:
        user32 = ctypes.windll.user32
        dwmapi = ctypes.windll.dwmapi
        hwnd = 0
        for _ in range(30):
            hwnd = user32.FindWindowW(None, title)
            if hwnd:
                break
            time.sleep(0.08)
        if not hwnd:
            return
        dark = ctypes.c_int(1)
        # DWMWA_USE_IMMERSIVE_DARK_MODE (20 for Win11/Win10 20H1+, 19 for older)
        for attr in (20, 19):
            dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(dark), ctypes.sizeof(dark))
        # Caption bar dark obsidian (#1e1b24 -> BGR 0x00241b1e)
        cap_color = ctypes.c_int(0x00221b20)
        dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(cap_color), ctypes.sizeof(cap_color))
        text_color = ctypes.c_int(0x00f6eff2)
        dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(text_color), ctypes.sizeof(text_color))
        border_color = ctypes.c_int(0x00332830)
        dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(border_color), ctypes.sizeof(border_color))

        ico = resource_path("app_icon.ico")
        if ico.exists():
            IMAGE_ICON = 1
            LR_LOADFROMFILE = 0x0010
            WM_SETICON = 0x0080
            h_big = user32.LoadImageW(None, str(ico), IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
            h_small = user32.LoadImageW(None, str(ico), IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
            if h_big:
                user32.SendMessageW(hwnd, WM_SETICON, 1, h_big)
            if h_small:
                user32.SendMessageW(hwnd, WM_SETICON, 0, h_small)
    except Exception:
        pass


class Api:
    def __init__(self):
        self._window = None
        self._cancel = threading.Event()
        self._busy = False
        self._temp_files = []
        self._search_cache = {}
        self._state = self._load_config()

    def attach(self, window):
        self._window = window

    def _emit(self, event: str, payload: dict):
        if not self._window:
            return
        msg = json.dumps({"event": event, "data": payload}, ensure_ascii=False)
        try:
            self._window.evaluate_js(f"window.__onBackendEvent && window.__onBackendEvent({msg});")
        except Exception:
            pass

    def _load_config(self) -> dict:
        data = {"client": "", "token": "", "user": "", "viewerName": ""}
        try:
            if CONFIG_PATH.exists():
                raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                for k in ("client", "token", "user", "viewerName"):
                    if isinstance(raw.get(k), str):
                        data[k] = raw[k]
        except Exception:
            pass
        return data

    def _save_config(self):
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        CONFIG_PATH.write_text(json.dumps(self._state, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_initial_state(self) -> dict:
        return {
            "client": self._state.get("client", ""),
            "user": self._state.get("user", ""),
            "hasToken": bool(self._state.get("token")),
            "viewerName": self._state.get("viewerName", ""),
            "redirectUrl": REDIRECT_URL,
            "configPath": str(CONFIG_PATH),
            "logDir": str(LOG_DIR),
            "appVersion": APP_VERSION,
            "platform": sys.platform,
        }

    def save_fields(self, client="", user="") -> dict:
        if client is not None:
            self._state["client"] = str(client).strip()
        if user is not None:
            self._state["user"] = str(user).strip()
        self._save_config()
        return {"ok": True}

    def save_and_verify_token(self, token: str, client: str = "") -> dict:
        tok = (token or "").strip()
        if client is not None and str(client).strip():
            self._state["client"] = str(client).strip()
        if not tok:
            return {"ok": False, "error": "Wklej token dostępu z AniList."}
        try:
            data = gql_request("query { Viewer { id name } }", token=tok)
            viewer = (data or {}).get("Viewer")
            if not viewer or not viewer.get("name"):
                return {"ok": False, "error": "Nie udało się odczytać konta dla tego tokenu."}
            self._state["token"] = tok
            self._state["viewerName"] = viewer["name"]
            if not self._state.get("user"):
                self._state["user"] = viewer["name"]
            self._save_config()
            return {"ok": True, "viewerName": viewer["name"], "hasToken": True}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def verify_saved_token(self) -> dict:
        tok = self._state.get("token", "").strip()
        if not tok:
            return {"ok": False, "hasToken": False, "viewerName": ""}
        try:
            data = gql_request("query { Viewer { id name } }", token=tok)
            viewer = (data or {}).get("Viewer")
            if viewer and viewer.get("name"):
                self._state["viewerName"] = viewer["name"]
                self._save_config()
                return {"ok": True, "hasToken": True, "viewerName": viewer["name"]}
        except Exception as exc:
            return {"ok": False, "hasToken": True, "error": str(exc), "viewerName": self._state.get("viewerName", "")}
        return {"ok": False, "hasToken": True, "viewerName": self._state.get("viewerName", "")}

    def logout(self) -> dict:
        self._state["token"] = ""
        self._state["viewerName"] = ""
        self._save_config()
        return {"ok": True}

    def open_auth(self, client_id: str) -> dict:
        cid = (client_id or "").strip()
        if not cid:
            return {"ok": False, "error": "Najpierw wpisz Client ID aplikacji utworzonej w AniList."}
        self._state["client"] = cid
        self._save_config()
        url = "https://anilist.co/api/v2/oauth/authorize?" + urllib.parse.urlencode(
            {"client_id": cid, "response_type": "token"}
        )
        webbrowser.open(url)
        return {"ok": True}

    def open_dev_settings(self) -> dict:
        webbrowser.open("https://anilist.co/settings/developer")
        return {"ok": True}

    def copy_text(self, text: str) -> dict:
        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["powershell", "-NoProfile", "-Command", "$input | Set-Clipboard"],
                    input=text,
                    text=True,
                    check=True,
                    creationflags=0x08000000,
                )
            elif sys.platform == "darwin":
                subprocess.run(["pbcopy"], input=text, text=True, check=True)
            else:
                for cmd in (
                    ["wl-copy"],
                    ["xclip", "-selection", "clipboard"],
                    ["xsel", "--clipboard", "--input"],
                ):
                    if shutil.which(cmd[0]):
                        subprocess.run(cmd, input=text, text=True, check=True)
                        return {"ok": True}
                return {"ok": False, "error": "Brak narzędzia schowka (wl-copy / xclip / xsel)."}
            return {"ok": True}
        except Exception as exc:
            LOGGER.warning("copy_text failed: %s", exc)
            return {"ok": False, "error": str(exc)}

    def open_logs_dir(self) -> dict:
        try:
            LOG_DIR.mkdir(parents=True, exist_ok=True)
            return self.open_in_explorer(str(LOG_DIR))
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    def search_anilist_candidates(self, query: str, source_item=None) -> dict:
        q_raw = (query or "").strip()
        if not q_raw:
            return {"ok": False, "error": "Wpisz tytuł albo ID anime."}
        try:
            src = json.loads(source_item) if isinstance(source_item, str) else (source_item or {})
        except Exception:
            src = {}

        cache_key = q_raw.lower()
        t_api = time.perf_counter()
        api_ms = 0
        raw_metas = self._search_cache.get(cache_key)
        if raw_metas is None:
            try:
                found = []
                if q_raw.isdigit():
                    nid = int(q_raw)
                    id_query = (
                        "query($id:Int){"
                        "byMal:Media(idMal:$id,type:ANIME){" + ANILIST_MEDIA_FIELDS + "} "
                        "byAni:Media(id:$id,type:ANIME){" + ANILIST_MEDIA_FIELDS + "}}"
                    )
                    data = gql_request(id_query, {"id": nid})
                    if data:
                        seen = set()
                        for key in ("byMal", "byAni"):
                            m = data.get(key)
                            if m and m.get("id") not in seen:
                                seen.add(m["id"])
                                found.append(media_to_meta(m))
                else:
                    s_query = (
                        "query($q:String){"
                        "Page(page:1,perPage:10){"
                        "media(search:$q,type:ANIME,sort:[SEARCH_MATCH,POPULARITY_DESC]){" + ANILIST_MEDIA_FIELDS + "}}}"
                    )
                    data = gql_request(s_query, {"q": q_raw})
                    media_list = ((data or {}).get("Page") or {}).get("media") or []
                    found = [media_to_meta(m) for m in media_list]
                api_ms = int(round((time.perf_counter() - t_api) * 1000))
                raw_metas = found
                if len(self._search_cache) > 120:
                    self._search_cache.clear()
                self._search_cache[cache_key] = raw_metas
            except Exception as exc:
                LOGGER.warning("search_anilist_candidates failed for %r: %s", q_raw, exc)
                return {"ok": False, "error": str(exc)}

        scored = []
        for meta in raw_metas:
            c = dict(meta)
            c.pop("allTitles", None)
            c["matchScore"] = compute_match_score(src, meta)
            scored.append(c)
        scored.sort(key=lambda x: (-x["matchScore"], -(1 if x.get("malId") else 0)))
        return {"ok": True, "candidates": scored, "apiMs": api_ms}

    def pick_xml(self, target_tab: str = "export") -> dict:
        if self._busy:
            return {"ok": False, "error": "Trwa już inna operacja."}
        if not self._window:
            return {"ok": False, "error": "Okno nie jest gotowe."}
        try:
            result = self._window.create_file_dialog(
                open_dialog_flag(),
                allow_multiple=False,
                file_types=("Pliki XML (*.xml)", "Wszystkie pliki (*.*)"),
            )
        except Exception as exc:
            return {"ok": False, "error": f"Nie udało się otworzyć wyboru pliku: {exc}"}
        if not result:
            return {"ok": False, "cancelled": True}
        path = result[0] if isinstance(result, (list, tuple)) else result
        return self.start_load_xml(path, target_tab)

    def start_load_xml(self, path: str, target_tab: str = "export", display_name: str = "", is_temp: bool = False) -> dict:
        if self._busy:
            return {"ok": False, "error": "Trwa już inna operacja."}
        p = (path or "").strip().strip('"')
        if not p or not os.path.isfile(p):
            return {"ok": False, "error": "Nie znaleziono pliku XML pod podaną ścieżką."}
        self._busy = True
        self._cancel.clear()
        threading.Thread(
            target=self._run_load_xml,
            args=(p, target_tab or "export", display_name or Path(p).name, is_temp),
            daemon=True,
        ).start()
        return {"ok": True}

    def start_load_xml_content(self, filename: str, content: str, target_tab: str = "export") -> dict:
        if self._busy:
            return {"ok": False, "error": "Trwa już inna operacja."}
        try:
            fd, tmp_path = tempfile.mkstemp(prefix="shinden_sync_", suffix=".xml")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(content)
            self._temp_files.append(tmp_path)
            return self.start_load_xml(tmp_path, target_tab, Path(filename or "lista.xml").name, is_temp=True)
        except Exception as exc:
            return {"ok": False, "error": f"Nie udało się odczytać upuszczonego pliku: {exc}"}

    def _run_load_xml(self, path: str, target_tab: str, display_name: str, is_temp: bool = False):
        t0 = time.perf_counter()
        try:
            items, xml_user = parse_xml_entries(path)
            unique_ids = len({it["malId"] for it in items if it.get("malId")})
            LOGGER.info("Loaded XML '%s': %d entries (%d unique MAL IDs)", display_name, len(items), unique_ids)
            self._emit("job_start", {
                "kind": "load_list",
                "title": "Wczytywanie pliku XML",
                "subtitle": f"Odczytywanie {len(items)} pozycji z {display_name}",
                "total": unique_ids,
            })

            def on_progress(cur, tot, label=None):
                if isinstance(cur, str):
                    msg = cur
                    c, t = 0, unique_ids
                else:
                    msg = label or f"Dopasowywanie tytułów ({cur}/{tot})..."
                    c, t = cur, tot
                self._emit("job_progress", {
                    "kind": "load_list",
                    "current": c,
                    "total": t,
                    "elapsed": int(time.perf_counter() - t0),
                    "label": msg,
                })

            matched_count, warning, api_elapsed = enrich_items_from_anilist(items, self._cancel, on_progress)
            _, dup_count = merge_items_by_mal(items)
            missing_mal = sum(1 for it in items if not it.get("malId"))
            total_elapsed = max(0.0, time.perf_counter() - t0)
            program_elapsed = max(0.01, total_elapsed - api_elapsed)
            LOGGER.info(
                "XML match complete '%s': matched=%d/%d dups=%d api=%.2fs prog=%.2fs",
                display_name, matched_count, len(items), dup_count, api_elapsed, program_elapsed,
            )
            self._emit("job_done", {
                "kind": "load_list",
                "sourceKind": "xml",
                "targetTab": target_tab,
                "sourceName": display_name,
                "sourcePath": path,
                "displayPath": display_name if is_temp else path,
                "xmlUser": xml_user,
                "items": items,
                "total": len(items),
                "uniqueMal": unique_ids,
                "matchedCount": matched_count,
                "missingMal": missing_mal,
                "duplicateCount": dup_count,
                "warning": warning,
                "elapsed": int(total_elapsed),
                "apiElapsed": round(api_elapsed, 2),
                "programElapsed": round(program_elapsed, 2),
            })
        except InterruptedError as exc:
            self._emit("job_error", {"kind": "load_list", "cancelled": True, "message": str(exc)})
        except Exception as exc:
            LOGGER.exception("Failed loading XML '%s'", display_name)
            self._emit("job_error", {"kind": "load_list", "cancelled": False, "message": f"Nie udało się odczytać XML: {exc}"})
        finally:
            self._busy = False

    def start_load_profile(self, username: str) -> dict:
        if self._busy:
            return {"ok": False, "error": "Trwa już inna operacja."}
        uname = (username or "").strip()
        tok = self._state.get("token", "").strip() or None
        if not uname and not tok:
            return {"ok": False, "error": "Wpisz nazwę użytkownika AniList albo wybierz plik XML."}
        self._state["user"] = uname
        self._save_config()
        self._busy = True
        self._cancel.clear()
        threading.Thread(target=self._run_load_profile, args=(uname, tok), daemon=True).start()
        return {"ok": True}

    def _run_load_profile(self, username: str, token):
        t0 = time.perf_counter()
        api_elapsed = 0.0
        try:
            self._emit("job_start", {
                "kind": "load_list",
                "title": "Pobieranie listy z AniList",
                "subtitle": f"Wczytywanie profilu {username or self._state.get('viewerName') or 'AniList'}",
                "total": 0,
            })

            def status_wait(msg):
                self._emit("job_progress", {
                    "kind": "load_list",
                    "current": 0,
                    "total": 0,
                    "elapsed": int(time.perf_counter() - t0),
                    "label": msg,
                })

            target_name = username or self._state.get("viewerName") or None
            if not target_name and token:
                ta = time.perf_counter()
                v = gql_request("query { Viewer { name } }", token=token, cancel_event=self._cancel, status_cb=status_wait)
                api_elapsed += time.perf_counter() - ta
                target_name = ((v or {}).get("Viewer") or {}).get("name")
            if not target_name:
                raise ValueError("Podaj nazwę użytkownika AniList.")

            q = (
                "query($name:String,$page:Int){"
                "MediaListCollection(userName:$name,type:ANIME,chunk:$page,perChunk:500){"
                "lists{name entries{media{" + ANILIST_MEDIA_FIELDS + "} "
                "status score progress startedAt{year month day} completedAt{year month day} notes repeat}} hasNextChunk}}"
            )
            page = 1
            entries = []
            while True:
                if self._cancel.is_set():
                    raise InterruptedError("Pobieranie anulowane.")
                self._emit("job_progress", {
                    "kind": "load_list",
                    "current": page,
                    "total": page + 1,
                    "elapsed": int(time.perf_counter() - t0),
                    "label": f"Wczytywanie strony {page} ({len(entries)} anime)...",
                })
                ta = time.perf_counter()
                data = gql_request(q, {"name": target_name, "page": page}, token, self._cancel, status_wait)
                api_elapsed += time.perf_counter() - ta
                coll = (data or {}).get("MediaListCollection") if data else None
                if not coll:
                    raise ValueError(f"Nie znaleziono profilu „{target_name}” na AniList albo lista jest prywatna.")
                for group in coll.get("lists") or []:
                    entries.extend(group.get("entries") or [])
                if not coll.get("hasNextChunk"):
                    break
                page += 1

            if not entries:
                raise ValueError(f"Profil „{target_name}” nie zawiera żadnych wpisów anime.")

            items = []
            seen_ids = set()
            for e in entries:
                media = e.get("media") or {}
                mal = media.get("idMal")
                ani_id = media.get("id")
                dedup_key = mal or (f"ani:{ani_id}" if ani_id else None)
                if dedup_key and dedup_key in seen_ids:
                    continue
                if dedup_key:
                    seen_ids.add(dedup_key)
                meta = media_to_meta(media)
                st = normalize_status(e.get("status"))
                items.append({
                    "index": len(items) + 1,
                    "malId": int(mal) if mal else None,
                    "xmlMalId": int(mal) if mal else None,
                    "anilistId": meta["anilistId"],
                    "title": meta["title"] or f"Anime #{ani_id or len(items) + 1}",
                    "xmlTitle": meta["title"] or "",
                    "hasXmlTitle": True,
                    "seriesType": meta["seriesType"],
                    "episodes": meta["episodes"],
                    "duration": meta["duration"],
                    "airingStatus": meta["airingStatus"],
                    "season": meta["season"],
                    "airDateLabel": meta["airDateLabel"],
                    "progress": int(e.get("progress") or 0),
                    "score": round(e.get("score") or 0),
                    "status": st,
                    "startDate": fmt_date(e.get("startedAt")),
                    "finishDate": fmt_date(e.get("completedAt")),
                    "comments": e.get("notes") or "",
                    "rewatching": 1 if (e.get("repeat") or 0) > 0 else 0,
                    "timesWatched": int(e.get("repeat") or 0),
                    "year": meta["year"],
                    "cover": meta["cover"],
                    "coverLarge": meta["coverLarge"],
                    "coverColor": meta["coverColor"],
                    "matched": True,
                    "matchScore": 100,
                    "matchState": "auto" if mal else "review",
                    "matchMethod": "profile",
                    "ignored": False,
                })

            missing_mal = sum(1 for it in items if not it.get("malId"))
            total_elapsed = max(0.0, time.perf_counter() - t0)
            program_elapsed = max(0.01, total_elapsed - api_elapsed)
            LOGGER.info("Loaded profile '%s': %d entries api=%.2fs prog=%.2fs", target_name, len(items), api_elapsed, program_elapsed)
            self._emit("job_done", {
                "kind": "load_list",
                "sourceKind": "profile",
                "targetTab": "export",
                "sourceName": target_name,
                "sourcePath": "",
                "xmlUser": target_name,
                "items": items,
                "total": len(items),
                "uniqueMal": len(items) - missing_mal,
                "matchedCount": len(items),
                "missingMal": missing_mal,
                "duplicateCount": 0,
                "warning": "",
                "elapsed": int(total_elapsed),
                "apiElapsed": round(api_elapsed, 2),
                "programElapsed": round(program_elapsed, 2),
            })
        except InterruptedError as exc:
            self._emit("job_error", {"kind": "load_list", "cancelled": True, "message": str(exc)})
        except Exception as exc:
            LOGGER.exception("Failed loading profile '%s'", username)
            self._emit("job_error", {"kind": "load_list", "cancelled": False, "message": str(exc)})
        finally:
            self._busy = False

    def export_loaded_list(self, payload) -> dict:
        if self._busy:
            return {"ok": False, "error": "Trwa już inna operacja."}
        if not self._window:
            return {"ok": False, "error": "Okno nie jest gotowe."}
        try:
            data = json.loads(payload) if isinstance(payload, str) else dict(payload or {})
        except Exception:
            return {"ok": False, "error": "Nieprawidłowe dane listy do eksportu."}

        raw_items = data.get("items") or []
        format_kind = data.get("formatKind") or "xml_full"
        merge_dups = bool(data.get("mergeDuplicates", True))
        source_name = str(data.get("sourceName") or "anilist_export")
        raw_user = str(data.get("userName") or self._state.get("viewerName") or self._state.get("user") or "").strip()
        if any(sep in raw_user for sep in ("\\", "/")) or raw_user.lower().endswith(".xml"):
            raw_user = self._state.get("viewerName") or ""
        user_name = raw_user

        items = merge_items_by_mal(raw_items)[0] if merge_dups else list(raw_items)
        if not items:
            return {"ok": False, "error": "Lista jest pusta — najpierw wczytaj plik XML lub profil."}

        stem = Path(source_name).stem if source_name.lower().endswith(".xml") else source_name
        ext = ".json" if format_kind == "json" else ".xml"
        default_name = re.sub(r'[<>:"/\\|?*]+', "_", f"{stem}_AniList{ext}")
        ft = ("Pliki JSON (*.json)", "Wszystkie pliki (*.*)") if ext == ".json" else ("Pliki XML (*.xml)", "Wszystkie pliki (*.*)")

        try:
            dest = self._window.create_file_dialog(
                save_dialog_flag(),
                save_filename=default_name,
                file_types=ft,
            )
        except Exception as exc:
            return {"ok": False, "error": f"Nie udało się otworzyć zapisu pliku: {exc}"}
        if not dest:
            return {"ok": False, "cancelled": True}

        out_path = dest[0] if isinstance(dest, (list, tuple)) else dest
        if not out_path.lower().endswith(ext):
            out_path += ext

        try:
            written = write_export_file(items, format_kind, out_path, user_name)
            return {
                "ok": True,
                "count": written,
                "path": out_path,
                "fileName": Path(out_path).name,
                "formatKind": format_kind,
            }
        except Exception as exc:
            return {"ok": False, "error": f"Nie udało się zapisać pliku: {exc}"}

    def cancel_job(self) -> dict:
        self._cancel.set()
        return {"ok": True}

    def open_in_explorer(self, path: str) -> dict:
        try:
            p = Path(path)
            if sys.platform == "win32":
                if p.is_dir():
                    subprocess.Popen(["explorer", str(p)])
                elif p.exists():
                    subprocess.Popen(["explorer", f"/select,{str(p)}"])
                elif p.parent.exists():
                    subprocess.Popen(["explorer", str(p.parent)])
            elif sys.platform == "darwin":
                target = str(p) if p.exists() else str(p.parent)
                args = ["open", target] if p.is_dir() else ["open", "-R", target]
                subprocess.Popen(args)
            else:
                target = str(p) if p.is_dir() else str(p.parent)
                if shutil.which("xdg-open"):
                    subprocess.Popen(["xdg-open", target])
                else:
                    return {"ok": False, "error": "Brak polecenia xdg-open w systemie."}
            return {"ok": True}
        except Exception as exc:
            LOGGER.warning("open_in_explorer failed for %s: %s", path, exc)
            return {"ok": False, "error": str(exc)}

    def open_external_url(self, url: str) -> dict:
        u = (url or "").strip()
        if not (u.startswith("https://") or u.startswith("http://")):
            return {"ok": False, "error": "Dozwolone są tylko adresy http/https."}
        try:
            webbrowser.open(u)
            return {"ok": True}
        except Exception as exc:
            LOGGER.warning("open_external_url failed for %s: %s", u, exc)
            return {"ok": False, "error": str(exc)}

    def start_import(self, path: str) -> dict:
        if self._busy:
            return {"ok": False, "error": "Trwa już inna operacja."}
        tok = self._state.get("token", "").strip()
        if not tok:
            return {"ok": False, "error": "Zaloguj konto w zakładce Połączenie, aby zapisać listę na AniList."}
        p = (path or "").strip().strip('"')
        if not p or not os.path.isfile(p):
            return {"ok": False, "error": "Najpierw wybierz poprawny plik XML."}
        self._busy = True
        self._cancel.clear()
        threading.Thread(target=self._run_import, args=(p, tok), daemon=True).start()
        return {"ok": True}

    def start_import_items(self, payload) -> dict:
        if self._busy:
            return {"ok": False, "error": "Trwa już inna operacja."}
        tok = self._state.get("token", "").strip()
        if not tok:
            return {"ok": False, "error": "Zaloguj konto w zakładce Połączenie, aby zapisać listę na AniList."}
        try:
            data = json.loads(payload) if isinstance(payload, str) else dict(payload or {})
        except Exception:
            return {"ok": False, "error": "Nieprawidłowe dane listy do importu."}

        raw_items = [it for it in (data.get("items") or []) if not it.get("ignored")]
        merge_dups = bool(data.get("mergeDuplicates", True))
        entries = merge_items_by_mal(raw_items)[0] if merge_dups else list(raw_items)
        if not entries:
            return {"ok": False, "error": "Brak aktywnych (nieignorowanych) wpisów do zaimportowania."}
        self._busy = True
        self._cancel.clear()
        threading.Thread(target=self._run_import_items, args=(entries, tok), daemon=True).start()
        return {"ok": True}

    def _run_import(self, path: str, token: str):
        try:
            raw_items, _ = parse_xml_entries(path)
            entries, _ = merge_items_by_mal(raw_items)
        except Exception as exc:
            self._emit("job_error", {"kind": "import", "cancelled": False, "message": str(exc)})
            self._busy = False
            return
        self._run_import_items(entries, token)

    def _run_import_items(self, entries: list[dict], token: str):
        t0 = time.time()
        try:
            total = len(entries)
            lookup = "query($id:Int){Media(idMal:$id,type:ANIME){id idMal title{userPreferred}}}"
            save_mut = (
                "mutation($mediaId:Int!,$status:MediaListStatus,$score:Float,$progress:Int,"
                "$startedAt:FuzzyDateInput,$completedAt:FuzzyDateInput){"
                "SaveMediaListEntry(mediaId:$mediaId,status:$status,score:$score,progress:$progress,"
                "startedAt:$startedAt,completedAt:$completedAt){id status progress}}"
            )
            done = 0
            skipped = 0
            self._emit("job_start", {
                "kind": "import",
                "title": "Importowanie listy",
                "subtitle": "Zapisywanie wpisów na Twoim profilu AniList",
                "total": total,
            })

            def status_wait(msg):
                self._emit("job_progress", {
                    "kind": "import",
                    "current": done + skipped,
                    "total": total,
                    "elapsed": int(time.time() - t0),
                    "label": msg,
                })

            for i, it in enumerate(entries, 1):
                if self._cancel.is_set():
                    raise InterruptedError("Import anulowany.")
                mal = it.get("malId")
                ani_id = it.get("anilistId")
                title_hint = it.get("title") or (f"MAL #{mal}" if mal else f"Pozycja #{i}")
                media_id = int(ani_id) if ani_id else None
                name = title_hint

                if not media_id:
                    if not mal:
                        skipped += 1
                        self._emit("job_progress", {
                            "kind": "import",
                            "current": i,
                            "total": total,
                            "elapsed": int(time.time() - t0),
                            "label": f"Pominięto wpis bez dopasowania ({i}/{total})",
                            "log": f"Pominięto: {title_hint} (brak MAL/AniList ID)",
                        })
                        continue
                    d = gql_request(lookup, {"id": int(mal)}, token, self._cancel, status_wait)
                    media = (d or {}).get("Media") if d else None
                    if not media:
                        skipped += 1
                        self._emit("job_progress", {
                            "kind": "import",
                            "current": i,
                            "total": total,
                            "elapsed": int(time.time() - t0),
                            "label": f"Nie znaleziono MAL ID {mal}",
                            "log": f"Pominięto MAL ID {mal}: brak w AniList",
                        })
                        continue
                    media_id = int(media["id"])
                    name = (media.get("title") or {}).get("userPreferred") or title_hint

                variables = {
                    "mediaId": media_id,
                    "status": it.get("status") or "PLANNING",
                    "progress": int(it.get("progress") or 0),
                    "score": float(it.get("score") or 0),
                    "startedAt": parse_fuzzy_date(it.get("startDate") or ""),
                    "completedAt": parse_fuzzy_date(it.get("finishDate") or ""),
                }
                gql_request(save_mut, variables, token, self._cancel, status_wait)
                done += 1
                self._emit("job_progress", {
                    "kind": "import",
                    "current": i,
                    "total": total,
                    "elapsed": int(time.time() - t0),
                    "label": name,
                    "log": f"Zapisano ({done}/{total}): {name}",
                })

            LOGGER.info("Import complete: done=%d skipped=%d total=%d", done, skipped, total)
            self._emit("job_done", {
                "kind": "import",
                "done": done,
                "skipped": skipped,
                "total": total,
                "elapsed": int(time.time() - t0),
            })
        except InterruptedError as exc:
            self._emit("job_error", {"kind": "import", "cancelled": True, "message": str(exc)})
        except Exception as exc:
            LOGGER.exception("Import failed")
            self._emit("job_error", {"kind": "import", "cancelled": False, "message": str(exc)})
        finally:
            self._busy = False

    def cleanup(self):
        for tp in self._temp_files:
            try:
                if os.path.exists(tp):
                    os.remove(tp)
            except Exception:
                pass


from ui_head import HTML_HEAD_BODY
from ui_script import HTML_SCRIPT

HTML = HTML_HEAD_BODY + HTML_SCRIPT


def main():
    setup_logging()
    api = Api()
    window = webview.create_window(
        APP_TITLE,
        html=HTML,
        js_api=api,
        width=1280,
        height=860,
        min_size=(960, 680),
        background_color="#10101a",
        text_select=True,
    )
    api.attach(window)

    def on_started():
        apply_windows_chrome(APP_TITLE)

    icon_png = resource_path("app_icon.png")
    icon_arg = str(icon_png) if (icon_png.exists() and sys.platform != "win32") else None
    gui_backend = "edgechromium" if sys.platform == "win32" else None
    try:
        webview.start(on_started, gui=gui_backend, debug=False, icon=icon_arg)
    except Exception as exc:
        LOGGER.exception("Primary webview.start failed (%s), trying fallback", exc)
        if gui_backend == "edgechromium":
            try:
                webview.start(on_started, gui=None, debug=False, icon=icon_arg)
                return
            except Exception as fallback_exc:
                LOGGER.exception("Fallback webview.start failed: %s", fallback_exc)
                ctypes.windll.user32.MessageBoxW(
                    0,
                    f"Nie udało się uruchomić okna aplikacji ({fallback_exc}).\n"
                    "Zainstaluj Microsoft Edge WebView2 Runtime i spróbuj ponownie.",
                    APP_TITLE,
                    0x10,
                )
        raise
    finally:
        api.cleanup()


if __name__ == "__main__":
    main()
