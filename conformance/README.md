# Cross-language conformance

A collaboration backend fans messages to many clients across servers, and they all have
to agree on message order and unread counts. This directory pins that agreement.

## What's here

- **`vectors.json`** — a shared out-of-order arrival stream (with a duplicate and a late
  gap fill) and the exact sequences the reorder buffer delivers at each step, plus an
  unread scenario and its results.
- **`generate.py`** — regenerates the vectors from the Python reference.

## The contract

Each port feeds the arrival stream through a reorder buffer and asserts the delivered
sequences match at every step, then replays the unread operations and asserts the
counts match. Everything is integer sequence arithmetic, so the ports agree
byte-for-byte. If any disagrees, CI fails.

| Port | Conformance test |
|------|------------------|
| Python | `python/tests/test_conformance.py` |
| Go | `go/conformance_test.go` |
| Rust | `rust/tests/conformance.rs` |
| C# | `csharp/tests/ConformanceTests.cs` |
| Java | `java/.../ConformanceTest.java` |
| TypeScript | `web/src/core/conformance.test.ts` |
