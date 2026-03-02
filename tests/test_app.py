from __future__ import annotations

from fastapi.testclient import TestClient


def test_event_flow_and_proof_verification(app):
    client = TestClient(app)

    response = client.post(
        "/events",
        headers={"X-API-Key": "test-key"},
        json={
            "stream": "node-monitor",
            "source": "health-checker",
            "level": "info",
            "message": "RPC is healthy",
            "tags": ["ethereum"],
            "payload": {"latency_ms": 123},
        },
    )
    assert response.status_code == 200
    event_id = response.json()["event"]["event_id"]

    seal_response = client.post(
        "/batches/seal?max_events=10",
        headers={"X-API-Key": "test-key"},
    )
    assert seal_response.status_code == 200
    batch = seal_response.json()

    proof_response = client.get(f"/proofs/{event_id}")
    assert proof_response.status_code == 200
    proof = proof_response.json()
    assert proof["batch_id"] == batch["batch_id"]

    verify_response = client.post(
        "/verify",
        json={
            "event_hash": proof["event_hash"],
            "leaf_index": proof["leaf_index"],
            "proof": proof["proof"],
            "merkle_root": proof["merkle_root"],
        },
    )
    assert verify_response.status_code == 200
    assert verify_response.json() == {"verified": True}


def test_invalid_api_key_is_rejected(app):
    client = TestClient(app)
    response = client.post(
        "/events",
        headers={"X-API-Key": "wrong-key"},
        json={
            "stream": "node-monitor",
            "source": "health-checker",
            "level": "info",
            "message": "RPC is healthy",
            "tags": [],
            "payload": {},
        },
    )
    assert response.status_code == 401
