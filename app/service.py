from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import time
from typing import Any
from uuid import uuid4

from app.config import Settings
from app.integrity import build_event_hash, merkle_proof, merkle_root, verify_proof
from app.metrics import record_batch_created, record_event_ingest, update_counts
from app.storage import EventStore


class LoggingService:
    def __init__(self, settings: Settings, store: EventStore) -> None:
        self.settings = settings
        self.store = store

    def health_payload(self) -> dict[str, Any]:
        state = self.state_payload()
        return {
            "status": "healthy",
            "event_count": state["event_count"],
            "sealed_batch_count": state["sealed_batch_count"],
            "unsealed_event_count": state["unsealed_event_count"],
            "events_path": str(self.settings.events_path),
            "batch_directory": str(self.settings.batch_directory),
        }

    def state_payload(self) -> dict[str, Any]:
        events = list(reversed(self.store.load_all_events()))
        batches = self.store.list_batches()
        stream_counts = Counter(event["stream"] for event in events)
        sealed_event_ids = self.store.sealed_event_ids()
        unsealed_event_count = sum(
            1 for event in events if event["event_id"] not in sealed_event_ids
        )
        update_counts(
            total_events=len(events),
            unsealed_events=unsealed_event_count,
            stream_counts=dict(stream_counts),
        )
        return {
            "settings": self.settings.public_dict(),
            "event_count": len(events),
            "sealed_batch_count": len(batches),
            "unsealed_event_count": unsealed_event_count,
            "latest_event_id": None if not events else events[0]["event_id"],
            "latest_batch_id": None if not batches else batches[0]["batch_id"],
        }

    def list_streams(self) -> list[dict[str, Any]]:
        events = list(reversed(self.store.load_all_events()))
        stream_state: dict[str, dict[str, Any]] = {}
        for event in reversed(events):
            current = stream_state.setdefault(
                event["stream"],
                {
                    "stream": event["stream"],
                    "event_count": 0,
                    "latest_event_id": None,
                    "latest_event_hash": None,
                    "latest_level": None,
                    "latest_source": None,
                },
            )
            current["event_count"] += 1
            current["latest_event_id"] = event["event_id"]
            current["latest_event_hash"] = event["event_hash"]
            current["latest_level"] = event["level"]
            current["latest_source"] = event["source"]
        return sorted(stream_state.values(), key=lambda item: item["stream"])

    def list_events(
        self,
        *,
        limit: int,
        stream: str | None = None,
        level: str | None = None,
    ) -> list[dict[str, Any]]:
        return self.store.read_events(limit=limit, stream=stream, level=level)

    def get_event(self, event_id: str) -> dict[str, Any]:
        event = self.store.get_event(event_id)
        if event is None:
            raise LookupError(f"Event not found: {event_id}")
        return event

    def ingest_event(self, event_in: dict[str, Any]) -> dict[str, Any]:
        previous_event = self.store.latest_event_for_stream(event_in["stream"])
        sequence = (
            1 if previous_event is None else int(previous_event["stream_sequence"]) + 1
        )
        previous_hash = (
            "0x" + ("0" * 64)
            if previous_event is None
            else previous_event["event_hash"]
        )
        event_id = f"evt-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:10]}"
        ingested_at = datetime.now(timezone.utc).isoformat()

        canonical_payload = {
            "event_id": event_id,
            "ingested_at": ingested_at,
            "stream": event_in["stream"],
            "stream_sequence": sequence,
            "previous_hash": previous_hash,
            "source": event_in["source"],
            "level": event_in["level"].upper(),
            "message": event_in["message"],
            "tags": sorted(event_in["tags"]),
            "payload": event_in["payload"],
        }
        event_hash = build_event_hash(canonical_payload)
        stored_event = {
            **canonical_payload,
            "event_hash": event_hash,
        }
        self.store.append_event(stored_event)
        record_event_ingest(stored_event["stream"], stored_event["level"])

        auto_sealed_batch = None
        if self.settings.auto_seal_event_count > 0:
            unsealed_count = len(self.store.unsealed_events())
            if unsealed_count >= self.settings.auto_seal_event_count:
                auto_sealed_batch = self.seal_batch(
                    max_events=self.settings.auto_seal_event_count
                )

        payload: dict[str, Any] = {"event": stored_event}
        if auto_sealed_batch is not None:
            payload["sealed_batch"] = auto_sealed_batch
        return payload

    def seal_batch(self, *, max_events: int) -> dict[str, Any]:
        if max_events <= 0:
            raise ValueError("max_events must be positive.")
        if max_events > self.settings.max_batch_size:
            raise ValueError(
                f"max_events exceeds MAX_BATCH_SIZE ({self.settings.max_batch_size})."
            )

        candidates = self.store.unsealed_events()[:max_events]
        if not candidates:
            raise LookupError("No unsealed events available.")

        leaf_hashes = [event["event_hash"] for event in candidates]
        started_at = time.perf_counter()
        root_hash = merkle_root(leaf_hashes)
        proofs: dict[str, dict[str, Any]] = {}
        for index, event in enumerate(candidates):
            proofs[event["event_id"]] = {
                "event_id": event["event_id"],
                "event_hash": event["event_hash"],
                "leaf_index": index,
                "proof": merkle_proof(leaf_hashes, index),
            }

        batch_id = f"batch-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{root_hash[2:10]}"
        batch_manifest = {
            "batch_id": batch_id,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "merkle_root": root_hash,
            "event_count": len(candidates),
            "event_ids": [event["event_id"] for event in candidates],
            "first_event_id": candidates[0]["event_id"],
            "last_event_id": candidates[-1]["event_id"],
            "proofs": proofs,
            "seal_duration_ms": round((time.perf_counter() - started_at) * 1000, 2),
        }
        self.store.write_batch(batch_manifest)
        record_batch_created()
        return batch_manifest

    def list_batches(self) -> list[dict[str, Any]]:
        return self.store.list_batches()

    def get_batch(self, batch_id: str) -> dict[str, Any]:
        batch = self.store.get_batch(batch_id)
        if batch is None:
            raise LookupError(f"Batch not found: {batch_id}")
        return batch

    def get_proof(self, event_id: str) -> dict[str, Any]:
        proof_payload = self.store.get_proof(event_id)
        if proof_payload is None:
            raise LookupError(f"Proof not found for event: {event_id}")
        batch = self.get_batch(proof_payload["batch_id"])
        return {
            **proof_payload,
            "merkle_root": batch["merkle_root"],
        }

    def verify(
        self,
        *,
        event_hash: str,
        leaf_index: int,
        proof: list[str],
        merkle_root_hash: str,
    ) -> dict[str, Any]:
        return {
            "verified": verify_proof(
                event_hash=event_hash,
                leaf_index=leaf_index,
                proof=proof,
                merkle_root_hash=merkle_root_hash,
            )
        }
