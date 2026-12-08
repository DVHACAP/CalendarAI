from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    # Variabilele de mediu au prioritate; altfel se citesc din .env
    # (radacina proiectului sau backend/). Fisierele .env nu intra in git.
    model_config = SettingsConfigDict(
        extra="ignore",
        env_file=(REPO_ROOT / ".env", REPO_ROOT / "backend" / ".env"),
        env_file_encoding="utf-8",
    )

    database_url: str = ""
    calendar_backend: str = "memory"
    seed_dir: str = ""
    calendar_mcp_config: str = ""
    confirm_timeout_seconds: int = 120
    # Câte sugestii poate face asistentul pentru o cerere care se suprapune.
    max_suggestions: int = 10
    timezone: str = "Europe/Bucharest"
    travel_time_enabled: bool = False
    radicale_url: str = "http://localhost:5232"
    radicale_username: str = "demo"
    radicale_password: str = "demo"
    radicale_calendar: str = "calendar"
    default_mode: str = "proposed"
    calendar_mcp_url: str = ""
    calendar_mcp_api_key: str = "dev-token"

    # Asistentul (clientul MCP) care foloseste Gemini pentru inferenta.
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    gemini_temperature: float = 0.0
    gemini_retry_attempts: int = 6
    # Unde asculta proxy-ul pentru unelte MCP (nu calendarul de dedesubt).
    assistant_mcp_url: str = "http://127.0.0.1:8000/mcp/"
    # Data de referinta pentru "azi" / "vineri asta". Gol = ora curenta.
    assistant_today: str = ""
    # O buclă completă de sugestii are nevoie de mulți pași de unelte.
    assistant_max_steps: int = 40

    def resolved_database_url(self) -> str:
        if self.database_url:
            return self.database_url
        path = (REPO_ROOT / "data" / "app.db").as_posix()
        return f"sqlite:///{path}"

    def resolved_seed_dir(self) -> Path:
        if self.seed_dir:
            return Path(self.seed_dir)
        return REPO_ROOT / "data" / "seed"

    def resolved_mcp_config(self) -> Path:
        if self.calendar_mcp_config:
            return Path(self.calendar_mcp_config)
        return REPO_ROOT / "config" / "calendar_mcp.yaml"
