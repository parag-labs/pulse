# pulse: design notes

Status: accepted
Author: Parag Sawant

## Goals

Be the deterministic core of a real-time collaboration backend: every server and client
must agree on message order and unread counts, even though messages arrive out of order,
twice, or late.

## Ordering: a server sequence, a client reorder buffer

The server is the single source of truth for order: it stamps each message in a channel
with a monotonic **sequence number**. That's the only ordering anyone trusts — not
wall-clock timestamps (clocks skew) and not arrival order (unreliable).

Clients, though, receive messages over paths that reorder and duplicate. So each client
runs a **reorder buffer**: it tracks the next expected sequence, holds any message that
arrives early (a gap), and flushes a contiguous run the moment the gap fills. Duplicates
and already-delivered sequences are dropped. The result a user sees is always a clean,
gap-free, in-order stream — assembled from a messy arrival stream.

This is the same idea as TCP's receive buffer, applied at the application layer to
per-channel message sequences.

## Unread: a last-read pointer, not a count

Storing an unread *count* per user per channel would need updating on every fan-out — a
write amplification nightmare. Instead each user has a **last-read sequence** per
channel, and unread is derived on read: `head_seq - last_read`. Marking read just
advances the pointer, and it never moves backwards (a stale ack from a slow client can't
un-read messages). A cheap subtraction at render time replaces a storm of counter
writes.

## Integer-only, for portability

Sequences and unread math are pure integers, so the six ports produce identical results.
The reorder buffer's decisions (deliver / hold / drop) are exact sequence comparisons;
unread is subtraction with a floor at zero. No floats, no clocks in the decision path —
which is what lets the conformance vectors pin every port byte-for-byte.

## Non-goals

- **Not the transport.** Pulse is the ordering and unread logic, not the WebSocket
  gateway or the fan-out. It assumes messages arrive stamped with a channel sequence;
  delivering them is the gateway's job.
- **Not persistence.** The reorder buffer and read pointers are in-memory. A real system
  persists last-read pointers (so unread survives a reconnect) and the message log; Pulse
  computes over them, it doesn't store them.
- **Per-channel ordering only.** Sequences are per channel, which is the right
  granularity — there's no global order across channels, and users don't expect one.
  This is also what lets channels shard independently.
