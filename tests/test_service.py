from __future__ import annotations


def test_ingest_event_links_previous_hash(service):
    first = service.ingest_event(
        {
            "stream": "bot-runner",
            "source": "worker-a",
            "level": "info",
            "message": "job started",
            "tags": [],
            "payload": {},
        }
    )["event"]
    second = service.ingest_event(
        {
            "stream": "bot-runner",
            "source": "worker-a",
            "level": "warning",
            "message": "retrying job",
            "tags": ["retry"],
            "payload": {"attempt": 2},
        }
    )["event"]

    assert second["stream_sequence"] == 2
    assert second["previous_hash"] == first["event_hash"]


def test_seal_batch_creates_manifest(service):
    for index in range(3):
        service.ingest_event(
            {
                "stream": "rpc-monitor",
                "source": "checker",
                "level": "info",
                "message": f"sample-{index}",
                "tags": [],
                "payload": {"index": index},
            }
        )

    batch = service.seal_batch(max_events=3)

    assert batch["event_count"] == 3
    assert batch["merkle_root"].startswith("0x")
    assert len(batch["event_ids"]) == 3
    assert len(service.list_batches()) == 1
