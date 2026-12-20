# pulse

Real-time collaboration primitives — per-channel **message ordering** (sequence
assignment and an out-of-order reorder buffer) and per-user **unread counters** —
implemented in **six languages** with identical behavior, proven byte-for-byte by shared
golden vectors. Plus a Slack-style demo UI.

[![Continuous integration](https://github.com/parag-labs/pulse/actions/workflows/tests.yml/badge.svg)](https://github.com/parag-labs/pulse/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3670A0?style=flat-square&logo=python&logoColor=ffdd54)
![Go](https://img.shields.io/badge/Go-00ADD8?style=flat-square&logo=go&logoColor=white)
![Rust](https://img.shields.io/badge/Rust-000000?style=flat-square&logo=rust&logoColor=white)
![C#](https://img.shields.io/badge/C%23-512BD4?style=flat-square&logo=dotnet&logoColor=white)
![Java](https://img.shields.io/badge/Java-ED8B00?style=flat-square&logo=openjdk&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat-square&logo=typescript&logoColor=white)

**▶ [Live demo](https://parag-labs.github.io/pulse/)** — channels with live unread
badges, and a reorder buffer that delivers out-of-order messages in sequence.

![chat](docs/chat.png)

![architecture](docs/diagrams/architecture.png)

*Architecture at a glance — the server sequence + client reorder buffer, one conformance vector replayed, and the unread subtraction. Source: [`docs/diagrams/architecture.svg`](docs/diagrams/architecture.svg).*

## Why

A Slack-style backend fans messages to many clients over unreliable transports, where
messages arrive out of order, twice, or not at all while a user is briefly offline. Two
things must be deterministic so every server and client agrees on the conversation:

- **Ordering.** The server stamps each message in a channel with a monotonic sequence.
  Clients receive them possibly out of order and use a **reorder buffer** to deliver in
  sequence, hold gaps until the missing message arrives, and drop duplicates.
- **Unread counts.** Each user has a last-read sequence per channel; unread is how many
  messages sit above it. Marking read advances the pointer (never backwards).

```python
from pulse import ReorderBuffer, UnreadTracker

buf = ReorderBuffer()
buf.receive(2)   # []          — held, waiting on #1
buf.receive(1)   # [1, 2]      — #1 arrives, the run flushes in order
buf.receive(1)   # []          — duplicate, dropped

ut = UnreadTracker()
ut.mark_read("alice", "general", 7)
ut.unread("alice", "general", head_seq=10)   # 3
```

Everything is integer sequence arithmetic, so all six ports agree byte-for-byte.
Details in [DESIGN.md](DESIGN.md) and [architecture/ADR](architecture/ADR).

## Six languages, one behavior

| Language | Run | Conformance |
|----------|-----|:-----------:|
| Python | `cd python && PYTHONPATH=src pytest -q` | ✓ |
| Go | `cd go && go test ./...` | ✓ |
| Rust | `cd rust && cargo test` | ✓ |
| C# (.NET 10) | `cd csharp/tests && dotnet test` | ✓ |
| Java (17+) | `cd java && mvn test` | ✓ |
| TypeScript | `cd web && npm test` | ✓ |

Each port replays a shared out-of-order arrival stream (with a duplicate and a late gap
fill) through the reorder buffer, then a series of unread operations, and asserts every
result matches [conformance/vectors.json](conformance/). If any language disagrees, CI
fails.

## Numbers

Measured (`python bench/benchmark.py`), detail in [BENCHMARKS.md](BENCHMARKS.md): the
reorder buffer processes ~1.2M arrivals/sec (all delivered in order) and unread lookups
run at ~2.25M/sec in pure Python.

## Layout

```
pulse/
├── python/         reference implementation + pytest
├── go/ rust/ csharp/ java/   ports, each with a conformance test
├── web/            TypeScript core + the Slack-style demo (Vite/React)
├── conformance/    golden vectors + generator; the cross-language contract
├── bench/          reorder + unread throughput benchmark
├── architecture/   ADRs
├── docs/           architecture diagram (svg + png)
├── DESIGN.md       sequencing, the reorder buffer, unread counters
└── BENCHMARKS.md   reproducible numbers
```

Part of [parag-labs](https://github.com/parag-labs).
