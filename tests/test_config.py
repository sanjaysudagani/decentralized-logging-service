from __future__ import annotations

from app.config import load_settings


def test_load_settings_reads_env_override(tmp_path, monkeypatch):
    monkeypatch.setenv("EVENTS_PATH", str(tmp_path / "events.jsonl"))
    monkeypatch.setenv("BATCH_DIRECTORY", str(tmp_path / "batches"))
    monkeypatch.setenv("API_KEY", "override-key")
    monkeypatch.setenv("AUTO_SEAL_EVENT_COUNT", "5")

    settings = load_settings()

    assert settings.api_key == "override-key"
    assert settings.events_path == tmp_path / "events.jsonl"
    assert settings.batch_directory == tmp_path / "batches"
    assert settings.auto_seal_event_count == 5
