package com.pulse;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Pulse: real-time collaboration primitives — per-channel message ordering (sequence
 * assignment and a reorder buffer) and per-user unread counters. Integer sequence
 * arithmetic, so every language port agrees byte-for-byte (see conformance/).
 */
public final class Pulse {

    private Pulse() {
    }

    public static final class Channel {
        private int nextSeq = 1;

        public int append() {
            return nextSeq++;
        }

        public int headSeq() {
            return nextSeq - 1;
        }
    }

    public static final class ReorderBuffer {
        private int expected;
        private final Set<Integer> pending = new HashSet<>();
        private final Set<Integer> delivered = new HashSet<>();

        public ReorderBuffer(int startSeq) {
            this.expected = startSeq;
        }

        public List<Integer> receive(int seq) {
            List<Integer> out = new ArrayList<>();
            if (seq < expected || delivered.contains(seq)) return out;
            pending.add(seq);
            while (pending.remove(expected)) {
                delivered.add(expected);
                out.add(expected);
                expected++;
            }
            return out;
        }

        public int expected() {
            return expected;
        }

        public boolean gap() {
            return !pending.isEmpty();
        }
    }

    public static final class UnreadTracker {
        private final Map<String, Integer> lastRead = new HashMap<>();

        private static String key(String user, String channel) {
            return user + "\u0000" + channel;
        }

        public int unread(String user, String channel, int headSeq) {
            int last = lastRead.getOrDefault(key(user, channel), 0);
            return Math.max(0, headSeq - last);
        }

        public void markRead(String user, String channel, int upToSeq) {
            String k = key(user, channel);
            lastRead.put(k, Math.max(lastRead.getOrDefault(k, 0), upToSeq));
        }

        public int totalUnread(String user, Map<String, Integer> heads) {
            int total = 0;
            for (Map.Entry<String, Integer> e : heads.entrySet()) {
                total += unread(user, e.getKey(), e.getValue());
            }
            return total;
        }
    }
}
