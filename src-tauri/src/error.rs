use serde::Serialize;
use std::fmt;

/// Structured application error sent to the frontend so both toasts and
/// the animated error screen can display clear, actionable information.
#[derive(Clone, Debug, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct AppError {
    pub code: String,
    pub category: String,
    pub title: String,
    pub message: String,
    pub hint: String,
    pub details: String,
    pub file_name: Option<String>,
    pub retryable: bool,
}

impl AppError {
    pub fn new(
        code: impl Into<String>,
        category: impl Into<String>,
        title: impl Into<String>,
        message: impl Into<String>,
    ) -> Self {
        Self {
            code: code.into(),
            category: category.into(),
            title: title.into(),
            message: message.into(),
            hint: String::new(),
            details: String::new(),
            file_name: None,
            retryable: false,
        }
    }

    pub fn with_hint(mut self, hint: impl Into<String>) -> Self {
        self.hint = hint.into();
        self
    }

    pub fn with_details(mut self, details: impl Into<String>) -> Self {
        self.details = details.into();
        self
    }

    pub fn with_file(mut self, file_name: impl Into<String>) -> Self {
        self.file_name = Some(file_name.into());
        self
    }

    pub fn retryable(mut self, retryable: bool) -> Self {
        self.retryable = retryable;
        self
    }

    pub fn invalid_format(file_name: &str, reason: impl Into<String>, details: impl Into<String>) -> Self {
        Self::new(
            "INVALID_FORMAT",
            "file_format",
            "Nieprawidłowy format pliku",
            reason,
        )
        .with_file(file_name.to_string())
        .with_hint("Aplikacja obsługuje wyłącznie pliki tekstowe .xml (UTF-8) wyeksportowane z ShindenToAnilist, AniList lub MyAnimeList.")
        .with_details(details)
    }

    pub fn xml_syntax(file_name: &str, details: impl Into<String>) -> Self {
        Self::new(
            "XML_SYNTAX_ERROR",
            "file_format",
            "Plik XML jest uszkodzony",
            format!("Nie udało się poprawnie odczytać struktury XML w pliku „{file_name}”."),
        )
        .with_file(file_name.to_string())
        .with_hint("Plik może być ucięty, uszkodzony albo zawierać niedozwolone znaki. Wyeksportuj go ponownie i spróbuj jeszcze raz.")
        .with_details(details)
    }

    pub fn empty_list(file_name: &str) -> Self {
        Self::new(
            "EMPTY_ANIME_LIST",
            "file_content",
            "Brak wpisów anime w pliku",
            format!("Plik „{file_name}” ma poprawną składnię XML, ale nie zawiera żadnych tagów <anime>."),
        )
        .with_file(file_name.to_string())
        .with_hint("Upewnij się, że wybierasz pełny eksport listy anime (format MyAnimeList / ShindenToAnilist), a nie inny plik XML.")
        .with_details("Nie znaleziono elementów <anime> w drzewie dokumentu.")
    }

    pub fn file_too_large(file_name: &str, size_bytes: u64, max_bytes: usize) -> Self {
        let size_mb = size_bytes as f64 / (1024.0 * 1024.0);
        let max_mb = max_bytes as f64 / (1024.0 * 1024.0);
        Self::new(
            "FILE_TOO_LARGE",
            "file_size",
            "Plik jest za duży",
            format!("Wybrany plik „{file_name}” zajmuje {size_mb:.1} MB, a limit wynosi {max_mb:.0} MB."),
        )
        .with_file(file_name.to_string())
        .with_hint("Eksport listy anime w XML zajmuje zwykle mniej niż kilka megabajtów. Sprawdź, czy nie wybrano przypadkiem archiwum lub filmu.")
        .with_details(format!("Rozmiar: {size_bytes} B / limit: {max_bytes} B"))
    }

    pub fn file_not_found(path: &str) -> Self {
        Self::new(
            "FILE_NOT_FOUND",
            "file_io",
            "Nie znaleziono pliku",
            "Nie udało się znaleźć pliku XML pod wskazaną ścieżką.",
        )
        .with_hint("Sprawdź, czy plik nie został przeniesiony, usunięty albo czy ścieżka nie zawiera literówki.")
        .with_details(path.to_string())
    }

    pub fn file_read_error(file_name: &str, details: impl Into<String>) -> Self {
        Self::new(
            "FILE_READ_ERROR",
            "file_io",
            "Nie udało się otworzyć pliku",
            format!("System nie pozwolił odczytać pliku „{file_name}”."),
        )
        .with_file(file_name.to_string())
        .with_hint("Sprawdź uprawnienia dostępu i upewnij się, że plik nie jest zablokowany przez inny program.")
        .with_details(details)
    }

    pub fn invalid_encoding(file_name: &str) -> Self {
        Self::new(
            "INVALID_ENCODING",
            "file_format",
            "Nieobsługiwane kodowanie pliku",
            format!("Plik „{file_name}” zawiera bajty, które nie są poprawnym tekstem UTF-8."),
        )
        .with_file(file_name.to_string())
        .with_hint("Otwórz plik w edytorze tekstu i zapisz go w kodowaniu UTF-8, albo wyeksportuj go ponownie z ShindenToAnilist.")
        .with_details("Oczekiwano UTF-8 (z opcjonalnym BOM).")
    }

    pub fn auth_error(message: impl Into<String>, details: impl Into<String>) -> Self {
        Self::new("AUTH_ERROR", "auth", "Problem z autoryzacją AniList", message)
            .with_hint("Przejdź do zakładki Połączenie, wygeneruj nowy token i zapisz go ponownie.")
            .with_details(details)
    }

    pub fn network_error(message: impl Into<String>, details: impl Into<String>) -> Self {
        Self::new("NETWORK_ERROR", "network", "Brak połączenia z AniList", message)
            .with_hint("Sprawdź połączenie z internetem oraz dostępność serwisu anilist.co, a następnie spróbuj ponownie.")
            .with_details(details)
            .retryable(true)
    }

    pub fn profile_not_found(user_name: &str, message: impl Into<String>) -> Self {
        Self::new(
            "PROFILE_NOT_FOUND",
            "not_found",
            "Nie znaleziono profilu",
            message,
        )
        .with_hint(format!(
            "Sprawdź pisownię nicku „{user_name}” i upewnij się, że lista anime jest publiczna (lub zaloguj się w zakładce Połączenie)."
        ))
        .with_details(format!("Profil: {user_name}"))
        .retryable(true)
    }

    pub fn export_error(message: impl Into<String>, details: impl Into<String>) -> Self {
        Self::new("EXPORT_ERROR", "export", "Nie udało się zapisać eksportu", message)
            .with_hint("Sprawdź, czy masz uprawnienia zapisu w wybranym folderze i czy lista zawiera dopasowane wpisy z MAL ID (dla XML).")
            .with_details(details)
    }

    pub fn import_error(message: impl Into<String>, details: impl Into<String>) -> Self {
        Self::new("IMPORT_ERROR", "import", "Import do AniList nie powiódł się", message)
            .with_hint("Sprawdź połączenie z internetem i ważność tokenu w zakładce Połączenie. Eksport do pliku XML/JSON działa niezależnie.")
            .with_details(details)
            .retryable(true)
    }

    pub fn busy() -> Self {
        Self::new(
            "BUSY",
            "state",
            "Trwa już inna operacja",
            "Poczekaj na zakończenie bieżącego zadania albo kliknij Anuluj.",
        )
    }

    pub fn cancelled(message: impl Into<String>) -> Self {
        Self::new("CANCELLED", "cancelled", "Operacja anulowana", message)
    }
}

impl fmt::Display for AppError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.message)
    }
}

impl std::error::Error for AppError {}
