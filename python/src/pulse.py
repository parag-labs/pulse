"""Pulse: real-time collaboration primitives — per-channel message ordering and
per-user unread counters.

A Slack-style backend fans messages out to many connected clients over unreliable
transports, where messages can arrive out of order, be delivered twice, or be missed
while a user is briefly offline. Two pieces have to be deterministic so every server and
client agrees on what the conversation looks like:

* **Ordering** — the server assigns each message in a channel a monotonic sequence
  number. Clients receive messages possibly out of order (different WebSocket paths,
  retries) and use a `ReorderBuffer` to deliver them in sequence, hold gaps until the
  missing message arrives, and drop duplicates.
* **Unread counters** — each user has a "last read" sequence per channel; the unread
  count is how many messages have a higher sequence. Marking read advances the pointer.

Everything is integer sequence arithmetic, so the Python, Go, Rust, C#, Java, and
TypeScript ports agree byte-for-byte — pinned by the conformance vectors.
"""

from __future__ import annotations


class Channel:
    """Assigns monotonic sequence numbers to messages in one channel. The sequence is
    the single source of truth for order; every client sorts by it."""

    def __init__(self) -> None:
        self._next_seq = 1

    def append(self) -> int:
        """Assign and return the next sequence number for a new message."""
        seq = self._next_seq
        self._next_seq += 1
        return seq

    @property
    def head_seq(self) -> int:
        """The highest sequence assigned so far (0 if empty)."""
        return self._next_seq - 1


class ReorderBuffer:
    """Delivers messages in sequence order despite out-of-order, duplicate, or delayed
    arrivals. A client feeds arriving (seq) numbers; the buffer emits a contiguous run
    starting at the next expected sequence, holding gaps until they fill."""

    def __init__(self, start_seq: int = 1) -> None:
        self._expected = start_seq
        self._pending: set[int] = set()
        self._delivered: set[int] = set()

    def receive(self, seq: int) -> list[int]:
        """Accept an arriving sequence; return the (possibly empty) list of sequences now
        deliverable in order. Duplicates and already-delivered sequences are ignored."""
        if seq < self._expected or seq in self._delivered:
            return []  # duplicate or already past
        self._pending.add(seq)
        delivered: list[int] = []
        while self._expected in self._pending:
            self._pending.discard(self._expected)
            self._delivered.add(self._expected)
            delivered.append(self._expected)
            self._expected += 1
        return delivered

    @property
    def expected(self) -> int:
        return self._expected

    @property
    def gap(self) -> bool:
        """True if messages are buffered waiting on an earlier missing sequence."""
        return bool(self._pending)


class UnreadTracker:
    """Per-user, per-channel unread counts. A user's unread count in a channel is the
    number of messages with a sequence above their last-read pointer."""

    def __init__(self) -> None:
        # (user, channel) -> last read sequence
        self._last_read: dict[tuple[str, str], int] = {}

    def unread(self, user: str, channel: str, head_seq: int) -> int:
        """Unread count = messages above the user's last-read pointer."""
        last = self._last_read.get((user, channel), 0)
        return max(0, head_seq - last)

    def mark_read(self, user: str, channel: str, up_to_seq: int) -> None:
        """Advance the user's last-read pointer (never backwards)."""
        key = (user, channel)
        self._last_read[key] = max(self._last_read.get(key, 0), up_to_seq)

    def total_unread(self, user: str, heads: dict[str, int]) -> int:
        """Total unread across all channels, given each channel's head sequence."""
        return sum(self.unread(user, ch, head) for ch, head in heads.items())
