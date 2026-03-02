from __future__ import annotations

import hashlib
import json
from typing import Any


def _sha256_hex(payload: bytes) -> str:
    return "0x" + hashlib.sha256(payload).hexdigest()


def canonical_json(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def build_event_hash(payload: dict[str, Any]) -> str:
    return _sha256_hex(canonical_json(payload))


def merkle_parent(left: str, right: str) -> str:
    joined = bytes.fromhex(left[2:]) + bytes.fromhex(right[2:])
    return _sha256_hex(joined)


def merkle_root(leaves: list[str]) -> str:
    if not leaves:
        raise ValueError("At least one leaf is required.")

    level = list(leaves)
    while len(level) > 1:
        next_level: list[str] = []
        for index in range(0, len(level), 2):
            left = level[index]
            right = level[index + 1] if index + 1 < len(level) else left
            next_level.append(merkle_parent(left, right))
        level = next_level
    return level[0]


def merkle_proof(leaves: list[str], leaf_index: int) -> list[str]:
    if not leaves:
        raise ValueError("At least one leaf is required.")
    if leaf_index < 0 or leaf_index >= len(leaves):
        raise IndexError("Leaf index out of range.")

    proof: list[str] = []
    index = leaf_index
    level = list(leaves)

    while len(level) > 1:
        if index % 2 == 0:
            sibling_index = index + 1 if index + 1 < len(level) else index
        else:
            sibling_index = index - 1
        proof.append(level[sibling_index])

        next_level: list[str] = []
        for pair_index in range(0, len(level), 2):
            left = level[pair_index]
            right = level[pair_index + 1] if pair_index + 1 < len(level) else left
            next_level.append(merkle_parent(left, right))
        level = next_level
        index //= 2

    return proof


def verify_proof(
    *,
    event_hash: str,
    leaf_index: int,
    proof: list[str],
    merkle_root_hash: str,
) -> bool:
    computed = event_hash
    index = leaf_index
    for sibling in proof:
        if index % 2 == 0:
            computed = merkle_parent(computed, sibling)
        else:
            computed = merkle_parent(sibling, computed)
        index //= 2
    return computed == merkle_root_hash
