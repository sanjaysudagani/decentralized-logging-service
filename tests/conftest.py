from __future__ import annotations

from pathlib import Path
import sys

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.service import LoggingService  # noqa: E402
from app.storage import EventStore  # noqa: E402


@pytest.fixture()
def settings(tmp_path: Path) -> Settings:
    return Settings(
        api_host="127.0.0.1",
        api_port=8000,
        log_level="INFO",
        api_key="test-key",
        events_path=tmp_path / "events.jsonl",
        batch_directory=tmp_path / "batches",
        default_query_limit=20,
        max_query_limit=100,
        max_batch_size=50,
        auto_seal_event_count=0,
    )


@pytest.fixture()
def service(settings: Settings) -> LoggingService:
    store = EventStore(
        events_path=settings.events_path,
        batch_directory=settings.batch_directory,
    )
    return LoggingService(settings=settings, store=store)


@pytest.fixture()
def app(settings: Settings, service: LoggingService):
    return create_app(settings=settings, service=service)
