<img src="app_icon.png" alt="Logo ShindenAniListSync" align="left" width="72" />

# ShindenAniListSync

> Niezależny dodatek do [ShindenToAnilist](https://github.com/Kacper-Kondracki/ShindenToAnilist), który wczytuje eksport XML, pomaga dopasować i wyczyścić listę anime oraz eksportuje lub importuje ją do AniList, MyAnimeList i ShareSpotApp.

[![Licencja: MPL-2.0](https://img.shields.io/badge/licencja-MPL--2.0-blue.svg)](LICENSE)
[![Rust](https://img.shields.io/badge/Rust-Tauri%20v2-orange.svg)](https://v2.tauri.app/)
[![Wersja 3.0.0](https://img.shields.io/badge/wersja-3.0.0-c7a5f3.svg)](https://github.com/lewywitoo-ux/ShindenAniListSync/releases)

ShindenAniListSync **v3.0.0** został przepisany na język **Rust (Tauri v2)** przy zachowaniu dokładnie tego samego menu, układu, kolorów i funkcji co wersja Python (`v2.0.0`), a dodatkowo wprowadza **animowany ekran błędów** dla nieprawidłowego formatu pliku, uszkodzonego XML, pustej listy, za dużego pliku, błędów kodowania, autoryzacji i połączenia.

Poprzednie wydanie Python (`v2.0.0`) pozostaje dostępne bez zmian w gałęzi [`main`](https://github.com/lewywitoo-ux/ShindenAniListSync/tree/main) oraz w zakładce [Wydania (Releases)](https://github.com/lewywitoo-ux/ShindenAniListSync/releases/tag/v2.0.0).

## Pobieranie

Gotowe paczki znajdziesz w zakładce [Wydania (Releases)](https://github.com/lewywitoo-ux/ShindenAniListSync/releases).

| System | Pliki |
| --- | --- |
| Windows 10 i 11 (x64) | `ShindenAniListSync.exe`, instalator `ShindenAniListSync-Setup-3.0.0-win-x64.exe`, paczka `ShindenAniListSync-3.0.0-win-x64-portable.zip` |
| Linux (x64) | Debian/Ubuntu `.deb`, paczka `.tar.gz`, opcjonalnie `.flatpak` |
| macOS (Apple Silicon `arm64`) | `.dmg` oraz `.zip` |
| macOS (Intel `x64`) | `.dmg` oraz `.zip` |

Sumy kontrolne wszystkich plików są zapisane w `SHA256SUMS.txt` przy każdym wydaniu.

### Uwagi instalacyjne

- **Windows 10/11:** aplikacja korzysta z Microsoft Edge WebView2 Runtime (wbudowanego w Windows 11 i większość instalacji Windows 10). Pliki nie są podpisane płatnym certyfikatem deweloperskim, więc SmartScreen może wyświetlić ostrzeżenie „Nieznany wydawca” przy pierwszym uruchomieniu. Nazwa `lewywitoo` jest ustawiona w metadanych pliku.
- **Linux (`.deb`):** instalacja poleceniem `sudo apt install ./ShindenAniListSync_3.0.0_amd64.deb` (automatycznie doinstaluje `libwebkit2gtk-4.1-0` i `libgtk-3-0`).
- **Linux (`.tar.gz`):** rozpakuj archiwum i uruchom `./shinden-anilist-sync` (wymaga zainstalowanego `libwebkit2gtk-4.1-0` i `libgtk-3-0`).
- **Linux (`.flatpak`):** jeśli jest dołączony w wydaniu, instalacja poleceniem `flatpak install ./ShindenAniListSync-3.0.0-linux-x64.flatpak`.
- **macOS:** aplikacja jest podpisana lokalnie (ad-hoc). Przy pierwszym uruchomieniu system może wymagać potwierdzenia w *Ustawienia systemowe → Prywatność i ochrona → Otwórz mimo to*.

## Co potrafi aplikacja

- **Import XML:** wczytuje eksport MAL/Shinden XML, wykrywa i scala duplikaty po MAL ID, dopasowuje tytuły przez publiczne API AniList i pozwala ręcznie poprawić wybór anime lub zignorować wpis.
- **Eksport listy:** przygotowuje pełny plik XML (m.in. pod AniList, MyAnimeList lub ShareSpotApp), XML ze statusami liczbowymi albo plik JSON z wczytanego XML lub publicznego profilu AniList.
- **Połączenie:** pozwala połączyć konto AniList tokenem OAuth i wysłać dopasowaną listę bezpośrednio do AniList.
- **Animowany ekran błędów:** wykrywa m.in. pliki binarne (PNG/JPEG/GIF/ZIP/PDF/EXE/MP4/SQLite), JSON/HTML wrzucone jako XML, błędne kodowanie UTF-8, uszkodzoną składnię XML (z wierszem i kolumną), brak tagów `<anime>`, zbyt duży rozmiar (>25 MB) oraz błędy połączenia lub autoryzacji AniList. Pokazuje czytelną podpowiedź, nazwę pliku, rozwijane szczegóły techniczne z kopiowaniem i przyciski akcji (np. wybór innego pliku albo ponowienie).

## Uruchamianie ze źródeł i testy

Wymaga [Rust](https://rustup.rs/) i Node.js 20+ (oraz na Linuxie `libwebkit2gtk-4.1-dev`, `libgtk-3-dev`, `librsvg2-dev`).

```bash
npm install
cargo test --manifest-path src-tauri/Cargo.toml
npx tauri dev
```

Budowanie paczki wydaniowej:

```bash
npx tauri build
```

## Struktura projektu

- `src-tauri/src/lib.rs`, `main.rs` — start aplikacji Tauri v2 i ciemne obramowanie okna Windows
- `src-tauri/src/commands.rs` — komendy wywoływane z interfejsu (dialogi, schowek, logi, zadania w tle)
- `src-tauri/src/xml_io.rs` — walidacja formatu, parsowanie XML, scalanie duplikatów i eksport XML/JSON
- `src-tauri/src/anilist.rs` — klient GraphQL AniList z obsługą limitów zapytań i anulowania
- `src-tauri/src/matching.rs` — dopasowywanie tytułów (Ratcliff/Obershelp + Jaccard) i metadanych
- `src-tauri/src/models.rs`, `config.rs`, `error.rs` — modele danych, konfiguracja/logi i ustrukturyzowane błędy
- `frontend/` — oryginalny interfejs v2.0.0 (`index.html`, `styles.css`, `app.js`), most Tauri (`tauri-bridge.js`) oraz animowany ekran błędów (`error-screen.css`, `error-screen.js`)
- `packaging/` — instalator Inno Setup (Windows), metadane Linux i manifest Flatpak
- `.github/workflows/release.yml` — automatyczne testy i budowanie wydań dla Windows, Linux i macOS

## Licencja

Projekt jest udostępniany na licencji [Mozilla Public License 2.0 (MPL-2.0)](LICENSE).
