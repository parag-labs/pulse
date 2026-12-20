"""Pulse core: sequence assignment, reorder-buffer delivery under out-of-order and
duplicate arrivals, and unread counting."""

from __future__ import annotations

from pulse import Channel, ReorderBuffer, UnreadTracker


def test_channel_assigns_monotonic_sequences():
    ch = Channel()
    assert ch.append() == 1
    assert ch.append() == 2
    assert ch.append() == 3
    assert ch.head_seq == 3


def test_reorder_in_order_delivers_immediately():
    buf = ReorderBuffer()
    assert buf.receive(1) == [1]
    assert buf.receive(2) == [2]
    assert buf.receive(3) == [3]


def test_reorder_holds_gap_until_filled():
    buf = ReorderBuffer()
    # 2 and 3 arrive before 1; they must be held.
    assert buf.receive(2) == []
    assert buf.receive(3) == []
    assert buf.gap
    # 1 arrives -> the whole run flushes in order.
    assert buf.receive(1) == [1, 2, 3]
    assert not buf.gap


def test_reorder_drops_duplicates():
    buf = ReorderBuffer()
    assert buf.receive(1) == [1]
    assert buf.receive(1) == []  # duplicate of a delivered seq
    assert buf.receive(2) == [2]
    assert buf.receive(2) == []  # duplicate


def test_reorder_ignores_stale_sequences():
    buf = ReorderBuffer(start_seq=5)
    assert buf.receive(3) == []  # before the buffer's start
    assert buf.receive(5) == [5]


def test_reorder_complex_interleaving():
    buf = ReorderBuffer()
    assert buf.receive(3) == []
    assert buf.receive(1) == [1]
    assert buf.receive(2) == [2, 3]  # 2 fills the gap, 3 was waiting
    assert buf.receive(5) == []
    assert buf.receive(4) == [4, 5]


def test_unread_counts_messages_above_last_read():
    ut = UnreadTracker()
    # head at 10, user never read -> 10 unread.
    assert ut.unread("alice", "general", 10) == 10
    ut.mark_read("alice", "general", 7)
    assert ut.unread("alice", "general", 10) == 3


def test_mark_read_never_goes_backwards():
    ut = UnreadTracker()
    ut.mark_read("bob", "random", 8)
    ut.mark_read("bob", "random", 5)  # stale ack, ignored
    assert ut.unread("bob", "random", 8) == 0


def test_total_unread_across_channels():
    ut = UnreadTracker()
    ut.mark_read("carol", "a", 5)
    heads = {"a": 8, "b": 4, "c": 0}
    # a: 8-5=3, b: 4-0=4, c: 0 -> 7
    assert ut.total_unread("carol", heads) == 7
