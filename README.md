<img src="app_icon.png" alt="Logo ShindenAniListSync" align="left" width="72" />

# ShindenAniListSync

> Niezależny dodatek do [ShindenToAnilist](https://github.com/Kacper-Kondracki/ShindenToAnilist), który wczytuje eksport XML, pomaga dopasować i wyczyścić listę anime oraz eksportuje lub importuje ją do AniList, MyAnimeList i ShareSpotApp.

[![Licencja: MPL-2.0](https://img.shields.io/badge/licencja-MPL--2.0-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776ab.svg)](https://www.python.org/)
[![pywebview](https://img.shields.io/badge/UI-pywebview-8b5cf6.svg)](https://pywebview.flowrl.com/)

ShindenAniListSync jest osobną aplikacją towarzyszącą dla [ShindenToAnilist](https://github.com/Kacper-Kondracki/ShindenToAnilist). Zawiera dokładny kod źródłowy oraz ikonę wersji **2.0.0** odpowiadające plikowi `ShindenAniListSync.exe`.

## Pobieranie

Gotowe paczki znajdziesz w zakładce [Wydania (Releases)](https://github.com/lewywitoo-ux/ShindenAniListSync/releases).

| System | Pliki |
| --- | --- |
| Windows 10 i 11 (x64) | `ShindenAniListSync.exe`, instalator `ShindenAniListSync-Setup-2.0.0-win-x64.exe`, paczka `ShindenAniListSync-2.0.0-win-x64-portable.zip` |
| Linux (x64) | Flatpak `.flatpak`, Debian/Ubuntu `.deb`, paczka `.tar.gz` |
| macOS (Apple Silicon `arm64`) | `.dmg` oraz `.zip` |
| macOS (Intel `x64`) | `.dmg` oraz `.zip` |

Sumy kontrolne wszystkich plików są zapisane w `SHA256SUMS.txt` przy każdym wydaniu.

### Uwagi instalacyjne

- **Windows 10/11:** aplikacja korzysta z Microsoft Edge WebView2 Runtime (wbudowanego w Windows 11 i większość instalacji Windows 10). Pliki nie są podpisane płatnym certyfikatem, więc SmartScreen może wyświetlić ostrzeżenie przy pierwszym uruchomieniu.
- **Linux (Flatpak):** instalacja poleceniem `flatpak install ./ShindenAniListSync-2.0.0-linux-x64.flatpak` (środowisko uruchomieniowe GNOME i WebKit2GTK pobierze się automatycznie z Flathuba).
- **Linux (`.deb`):** instalacja poleceniem `sudo apt install ./ShindenAniListSync_2.0.0_amd64.deb` (automatycznie doinstaluje `python3-gi`, GTK 3 i WebKit2GTK 4.1).
- **macOS:** aplikacja jest podpisana lokalnie (ad-hoc). Przy pierwszym uruchomieniu system może wymagać potwierdzenia w *Ustawienia systemowe → Prywatność i ochrona*.

## Co potrafi aplikacja

- **Import XML:** wczytuje eksport MAL/Shinden XML, wykrywa i scala duplikaty po MAL ID, dopasowuje tytuły przez publiczne API AniList i pozwala ręcznie poprawić status, postęp, ocenę lub wybór anime.
- **Eksport listy:** przygotowuje pełny plik XML (m.in. pod AniList, MyAnimeList lub ShareSpotApp), XML ze statusami liczbowymi albo plik JSON z wczytanego XML lub publicznego profilu AniList.
- **Połączenie:** pozwala połączyć konto AniList tokenem OAuth i wysłać dopasowaną listę bezpośrednio do AniList.

## Uruchamianie ze źródeł i testy

```bash
pip install -r requirements.txt
python ShindenAniListSync.py
```

Testy jednostkowe:

```bash
python -m unittest discover -s tests -v
```

Budowanie paczki (PyInstaller):

```bash
pyinstaller --noconfirm --clean ShindenAniListSync.spec
```

## Pliki projektu

- `ShindenAniListSync.py` — logika importu, dopasowania, eksportu oraz okno `pywebview`
- `ui_head.py` i `ui_script.py` — interfejs HTML/CSS/JS wbudowany w aplikację
- `app_icon.ico` i `app_icon.png` — ikony aplikacji
- `ShindenAniListSync.spec` — konfiguracja PyInstaller dla Windows, Linux i macOS
- `packaging/` — instalator Inno Setup (Windows), metadane Linux i manifest Flatpak
- `.github/workflows/release.yml` — automatyczne budowanie wydań dla Windows, Linux i macOS

## Licencja

Projekt jest udostępniany na licencji [Mozilla Public License 2.0 (MPL-2.0)](LICENSE).
