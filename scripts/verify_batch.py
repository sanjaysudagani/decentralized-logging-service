from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.integrity import verify_proof  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Verify an event against a batch manifest."
    )
    parser.add_argument(
        "--batch-file", required=True, help="Path to the batch manifest JSON file."
    )
    parser.add_argument("--event-id", required=True, help="Event id to verify.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    path = Path(args.batch_file)
    with path.open("r", encoding="utf-8") as handle:
        batch = json.load(handle)

    proof = batch["proofs"].get(args.event_id)
    if proof is None:
        print(
            json.dumps(
                {"verified": False, "reason": "event not found in batch"}, indent=2
            )
        )
        return 1

    verified = verify_proof(
        event_hash=proof["event_hash"],
        leaf_index=proof["leaf_index"],
        proof=proof["proof"],
        merkle_root_hash=batch["merkle_root"],
    )
    print(
        json.dumps(
            {
                "verified": verified,
                "batch_id": batch["batch_id"],
                "event_id": args.event_id,
                "merkle_root": batch["merkle_root"],
            },
            indent=2,
        )
    )
    return 0 if verified else 1


if __name__ == "__main__":
    raise SystemExit(main())
