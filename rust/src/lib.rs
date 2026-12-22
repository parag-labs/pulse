//! Pulse: real-time collaboration primitives — per-channel message ordering (sequence
//! assignment and a reorder buffer) and per-user unread counters. Integer sequence
//! arithmetic, so every language port agrees byte-for-byte (see conformance/).

use std::collections::{HashMap, HashSet};

pub struct Channel {
    next_seq: i64,
}

impl Default for Channel {
    fn default() -> Self {
        Self { next_seq: 1 }
    }
}

impl Channel {
    pub fn new() -> Self {
        Self::default()
    }
    pub fn append(&mut self) -> i64 {
        let seq = self.next_seq;
        self.next_seq += 1;
        seq
    }
    pub fn head_seq(&self) -> i64 {
        self.next_seq - 1
    }
}

pub struct ReorderBuffer {
    expected: i64,
    pending: HashSet<i64>,
    delivered: HashSet<i64>,
}

impl ReorderBuffer {
    pub fn new(start_seq: i64) -> Self {
        Self {
            expected: start_seq,
            pending: HashSet::new(),
            delivered: HashSet::new(),
        }
    }

    pub fn receive(&mut self, seq: i64) -> Vec<i64> {
        if seq < self.expected || self.delivered.contains(&seq) {
            return vec![];
        }
        self.pending.insert(seq);
        let mut delivered = Vec::new();
        while self.pending.remove(&self.expected) {
            self.delivered.insert(self.expected);
            delivered.push(self.expected);
            self.expected += 1;
        }
        delivered
    }

    pub fn expected(&self) -> i64 {
        self.expected
    }
    pub fn gap(&self) -> bool {
        !self.pending.is_empty()
    }
}

#[derive(Default)]
pub struct UnreadTracker {
    last_read: HashMap<(String, String), i64>,
}

impl UnreadTracker {
    pub fn new() -> Self {
        Self::default()
    }

    pub fn unread(&self, user: &str, channel: &str, head_seq: i64) -> i64 {
        let last = *self
            .last_read
            .get(&(user.to_string(), channel.to_string()))
            .unwrap_or(&0);
        (head_seq - last).max(0)
    }

    pub fn mark_read(&mut self, user: &str, channel: &str, up_to_seq: i64) {
        let key = (user.to_string(), channel.to_string());
        let entry = self.last_read.entry(key).or_insert(0);
        if up_to_seq > *entry {
            *entry = up_to_seq;
        }
    }

    pub fn total_unread(&self, user: &str, heads: &HashMap<String, i64>) -> i64 {
        heads
            .iter()
            .map(|(ch, head)| self.unread(user, ch, *head))
            .sum()
    }
}
