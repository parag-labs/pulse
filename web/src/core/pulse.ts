// Pulse: real-time collaboration primitives — per-channel message ordering (sequence
// assignment and a reorder buffer) and per-user unread counters. Integer sequence
// arithmetic, so every language port agrees byte-for-byte (see conformance/).

export class Channel {
  private nextSeq = 1;
  append(): number {
    return this.nextSeq++;
  }
  get headSeq(): number {
    return this.nextSeq - 1;
  }
}

export class ReorderBuffer {
  private expectedSeq: number;
  private pending = new Set<number>();
  private delivered = new Set<number>();
  constructor(startSeq = 1) {
    this.expectedSeq = startSeq;
  }
  receive(seq: number): number[] {
    const out: number[] = [];
    if (seq < this.expectedSeq || this.delivered.has(seq)) return out;
    this.pending.add(seq);
    while (this.pending.has(this.expectedSeq)) {
      this.pending.delete(this.expectedSeq);
      this.delivered.add(this.expectedSeq);
      out.push(this.expectedSeq);
      this.expectedSeq++;
    }
    return out;
  }
  get expected(): number {
    return this.expectedSeq;
  }
  get gap(): boolean {
    return this.pending.size > 0;
  }
}

export class UnreadTracker {
  private lastRead = new Map<string, number>();
  private key(user: string, channel: string): string {
    return `${user}\u0000${channel}`;
  }
  unread(user: string, channel: string, headSeq: number): number {
    const last = this.lastRead.get(this.key(user, channel)) ?? 0;
    return Math.max(0, headSeq - last);
  }
  markRead(user: string, channel: string, upToSeq: number): void {
    const k = this.key(user, channel);
    this.lastRead.set(k, Math.max(this.lastRead.get(k) ?? 0, upToSeq));
  }
  totalUnread(user: string, heads: Record<string, number>): number {
    return Object.entries(heads).reduce((sum, [ch, head]) => sum + this.unread(user, ch, head), 0);
  }
}
