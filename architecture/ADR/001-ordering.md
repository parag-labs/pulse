# ADR-001: A server sequence with a client reorder buffer

Status: accepted
Author: Parag Sawant

## Context

Messages in a channel must appear in the same order for everyone, but they travel over
transports that reorder, duplicate, and delay. A client might get message #3 before #1
(different WebSocket frames, a retry, a reconnect that replays), or get #2 twice. If the
client just renders messages in arrival order, two users see two different
conversations.

What decides order, and where is order enforced?

## Decision

- **The server assigns a monotonic sequence number** per channel — the single source of
  truth for order.
- **Each client runs a reorder buffer** keyed on that sequence: hold early arrivals,
  deliver a contiguous run when the gap fills, drop duplicates and already-delivered
  sequences.

## Why

- **Sequences, not timestamps.** Wall-clock timestamps skew between servers and can
  collide; arrival order is unreliable by definition. A server-assigned monotonic
  sequence is unambiguous and total within a channel — the only thing safe to sort on.
- **Order enforced at the edge.** The server doesn't have to guarantee in-order delivery
  (which would mean per-client ordered queues and head-of-line blocking). It just stamps
  and fans out; each client reassembles order locally. That keeps the server's fan-out
  path simple and fast.
- **Duplicates become free.** The buffer tracks what it has delivered, so a
  redelivered message (after a reconnect, say) is silently dropped. At-least-once
  delivery becomes exactly-once *display* without the transport having to be
  exactly-once.
- **It's a proven pattern.** This is TCP's receive window at the application layer.
  Reusing a well-understood mechanism beats inventing an ordering scheme.

## Trade-offs

- **A gap blocks delivery of later messages** until it fills — deliberate head-of-line
  behavior, because showing #3 before #1 is exactly the bug we're preventing. In
  practice gaps fill in milliseconds (a retransmit); a persistent gap (a truly lost
  message) is resolved by the client requesting a replay from the sequence, which the
  server can serve from the log.
- **Client-side state.** Each client keeps a small buffer and its expected-sequence
  cursor. That's cheap (O(gap size) memory) and the right place for it — the alternative
  (server-side per-client ordering) is far more expensive.
- **Per-channel only.** There's no cross-channel order, which is fine: no user expects a
  message in #general to be ordered relative to one in #random, and per-channel
  sequences are what let channels shard independently.

## Consequences

The server's job shrinks to "assign a sequence and fan out"; ordering correctness lives
in a small, testable client buffer. Unread counts build on the same sequence (last-read
pointer vs head sequence), so one ordering primitive underpins both features.
