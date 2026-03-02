from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class EventStore:
    def __init__(self, *, events_path: Path, batch_directory: Path) -> None:
        self.events_path = events_path
        self.batch_directory = batch_directory
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        self.batch_directory.mkdir(parents=True, exist_ok=True)

    def append_event(self, event: dict[str, Any]) -> None:
        with self.events_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")

    def load_all_events(self) -> list[dict[str, Any]]:
        if not self.events_path.exists():
            return []

        rows: list[dict[str, Any]] = []
        with self.events_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                rows.append(json.loads(line))
        return rows

    def read_events(
        self,
        *,
        limit: int,
        stream: str | None = None,
        level: str | None = None,
    ) -> list[dict[str, Any]]:
        rows = self.load_all_events()

        if stream is not None:
            rows = [row for row in rows if row["stream"] == stream]
        if level is not None:
            rows = [row for row in rows if row["level"] == level.upper()]

        rows.reverse()
        return rows[:limit]

    def latest_event_for_stream(self, stream: str) -> dict[str, Any] | None:
        for event in reversed(self.load_all_events()):
            if event["stream"] == stream:
                return event
        return None

    def get_event(self, event_id: str) -> dict[str, Any] | None:
        for event in reversed(self.load_all_events()):
            if event["event_id"] == event_id:
                return event
        return None

    def batch_file(self, batch_id: str) -> Path:
        return self.batch_directory / f"{batch_id}.json"

    def write_batch(self, batch_manifest: dict[str, Any]) -> None:
        path = self.batch_file(batch_manifest["batch_id"])
        with path.open("w", encoding="utf-8") as handle:
            json.dump(batch_manifest, handle, indent=2, sort_keys=True)
            handle.write("\n")

    def list_batches(self) -> list[dict[str, Any]]:
        batches: list[dict[str, Any]] = []
        for path in sorted(self.batch_directory.glob("*.json"), reverse=True):
            with path.open("r", encoding="utf-8") as handle:
                batches.append(json.load(handle))
        return batches

    def get_batch(self, batch_id: str) -> dict[str, Any] | None:
        path = self.batch_file(batch_id)
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)

    def sealed_event_ids(self) -> set[str]:
        sealed: set[str] = set()
        for batch in self.list_batches():
            sealed.update(batch["event_ids"])
        return sealed

    def unsealed_events(self) -> list[dict[str, Any]]:
        sealed = self.sealed_event_ids()
        events = self.load_all_events()
        return [event for event in events if event["event_id"] not in sealed]

    def get_proof(self, event_id: str) -> dict[str, Any] | None:
        for batch in self.list_batches():
            proof = batch["proofs"].get(event_id)
            if proof is not None:
                return {
                    "batch_id": batch["batch_id"],
                    **proof,
                }
        return None
