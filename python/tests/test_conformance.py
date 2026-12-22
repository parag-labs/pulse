"""The Python reference must reproduce the committed conformance vectors exactly."""

from __future__ import annotations

import json
from pathlib import Path

from pulse import ReorderBuffer, UnreadTracker

VECTORS = json.loads(
    (Path(__file__).resolve().parents[2] / "conformance" / "vectors.json").read_text(
        encoding="utf-8"
    )
)


def test_reorder_matches():
    buf = ReorderBuffer()
    got = [buf.receive(seq) for seq in VECTORS["arrivals"]]
    assert got == VECTORS["delivered_per_arrival"]


def test_unread_matches():
    ut = UnreadTracker()
    results = []
    for op in VECTORS["unread_ops"]:
        if op["op"] == "mark_read":
            ut.mark_read(op["user"], op["channel"], op["seq"])
        else:
            results.append(ut.unread(op["user"], op["channel"], op["head"]))
    assert results == VECTORS["unread_results"]
