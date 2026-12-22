"""Generate conformance/vectors.json for Pulse. Run from repo root:
python conformance/generate.py"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

from pulse import ReorderBuffer, UnreadTracker

# A shared out-of-order arrival stream (sequence numbers as they hit a client), with a
# duplicate (2 twice) and a gap that fills late.
ARRIVALS = [2, 3, 1, 1, 5, 4, 6, 6, 7]

# Unread scenario: a channel head and a series of (user, mark_read) then queries.
UNREAD_OPS = [
    {"op": "mark_read", "user": "alice", "channel": "general", "seq": 7},
    {"op": "mark_read", "user": "bob", "channel": "general", "seq": 3},
    {"op": "query", "user": "alice", "channel": "general", "head": 10},
    {"op": "query", "user": "bob", "channel": "general", "head": 10},
    {"op": "mark_read", "user": "bob", "channel": "general", "seq": 2},  # stale, ignored
    {"op": "query", "user": "bob", "channel": "general", "head": 10},
]


def build() -> dict:
    buf = ReorderBuffer()
    delivered_per_arrival = [buf.receive(seq) for seq in ARRIVALS]

    ut = UnreadTracker()
    unread_results = []
    for op in UNREAD_OPS:
        if op["op"] == "mark_read":
            ut.mark_read(op["user"], op["channel"], op["seq"])
        else:
            unread_results.append(ut.unread(op["user"], op["channel"], op["head"]))

    return {
        "_comment": "Pulse cross-language conformance vectors. See conformance/README.md.",
        "arrivals": ARRIVALS,
        "delivered_per_arrival": delivered_per_arrival,
        "unread_ops": UNREAD_OPS,
        "unread_results": unread_results,
    }


def main() -> None:
    out = ROOT / "conformance" / "vectors.json"
    out.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
