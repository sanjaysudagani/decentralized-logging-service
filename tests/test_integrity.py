from __future__ import annotations

from app.integrity import build_event_hash, merkle_proof, merkle_root, verify_proof


def test_merkle_proof_verifies_leaf():
    leaves = [
        build_event_hash({"id": "evt-1"}),
        build_event_hash({"id": "evt-2"}),
        build_event_hash({"id": "evt-3"}),
    ]
    root = merkle_root(leaves)
    proof = merkle_proof(leaves, 1)

    assert verify_proof(
        event_hash=leaves[1],
        leaf_index=1,
        proof=proof,
        merkle_root_hash=root,
    )
