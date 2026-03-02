from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@dataclass(slots=True)
class Settings:
    api_host: str
    api_port: int
    log_level: str
    api_key: str
    events_path: Path
    batch_directory: Path
    default_query_limit: int
    max_query_limit: int
    max_batch_size: int
    auto_seal_event_count: int

    def public_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["api_key"] = "***redacted***"
        payload["events_path"] = str(self.events_path)
        payload["batch_directory"] = str(self.batch_directory)
        return payload


def _resolve_path(raw_path: str) -> Path:
    path = Path(raw_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    return path


def load_settings() -> Settings:
    load_dotenv(PROJECT_ROOT / ".env")

    settings = Settings(
        api_host=os.getenv("API_HOST", "0.0.0.0").strip(),
        api_port=int(os.getenv("API_PORT", "8000")),
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper(),
        api_key=os.getenv("API_KEY", "change-me").strip(),
        events_path=_resolve_path(os.getenv("EVENTS_PATH", "data/events.jsonl")),
        batch_directory=_resolve_path(os.getenv("BATCH_DIRECTORY", "data/batches")),
        default_query_limit=int(os.getenv("DEFAULT_QUERY_LIMIT", "20")),
        max_query_limit=int(os.getenv("MAX_QUERY_LIMIT", "100")),
        max_batch_size=int(os.getenv("MAX_BATCH_SIZE", "50")),
        auto_seal_event_count=int(os.getenv("AUTO_SEAL_EVENT_COUNT", "0")),
    )

    if settings.api_port <= 0:
        raise ValueError("API_PORT must be positive.")
    if settings.default_query_limit <= 0:
        raise ValueError("DEFAULT_QUERY_LIMIT must be positive.")
    if settings.max_query_limit < settings.default_query_limit:
        raise ValueError(
            "MAX_QUERY_LIMIT must be greater than or equal to DEFAULT_QUERY_LIMIT."
        )
    if settings.max_batch_size <= 0:
        raise ValueError("MAX_BATCH_SIZE must be positive.")
    if settings.auto_seal_event_count < 0:
        raise ValueError("AUTO_SEAL_EVENT_COUNT cannot be negative.")
    if not settings.api_key:
        raise ValueError("API_KEY cannot be empty.")

    return settings
