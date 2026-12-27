"""Benchmark Pulse: reorder-buffer throughput under shuffled arrivals, and unread
lookups. Measured on this machine, reproducible: python bench/benchmark.py"""

from __future__ import annotations

import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python" / "src"))

from pulse import ReorderBuffer, UnreadTracker

RESULTS = ROOT / "bench" / "results"
RESULTS.mkdir(exist_ok=True)


def reorder_throughput() -> dict:
    n = 500_000
    seqs = list(range(1, n + 1))
    # Locally shuffle: swap each element with one a few positions ahead, so arrivals are
    # out of order but the buffer's gaps stay small (realistic network reordering).
    rnd = random.Random(42)
    for i in range(n - 1):
        j = min(n - 1, i + rnd.randint(0, 3))
        seqs[i], seqs[j] = seqs[j], seqs[i]

    buf = ReorderBuffer(1)
    start = time.perf_counter()
    delivered = 0
    for s in seqs:
        delivered += len(buf.receive(s))
    elapsed = time.perf_counter() - start
    return {
        "arrivals": n,
        "delivered": delivered,
        "per_sec": int(n / elapsed),
    }


def unread_throughput() -> dict:
    ut = UnreadTracker()
    users = [f"u{i}" for i in range(100)]
    channels = [f"c{i}" for i in range(50)]
    for u in users:
        for c in channels:
            ut.mark_read(u, c, 10)
    n = 1_000_000
    start = time.perf_counter()
    total = 0
    for i in range(n):
        total += ut.unread(users[i % 100], channels[i % 50], 25)
    elapsed = time.perf_counter() - start
    return {"lookups": n, "per_sec": int(n / elapsed)}


def main() -> None:
    summary = {"reorder": reorder_throughput(), "unread": unread_throughput()}
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
