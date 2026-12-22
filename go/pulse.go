// Package pulse implements real-time collaboration primitives: per-channel message
// ordering (sequence assignment and a reorder buffer) and per-user unread counters.
// Integer sequence arithmetic, so every language port agrees byte-for-byte (see
// conformance/).
package pulse

// Channel assigns monotonic sequence numbers to messages.
type Channel struct {
	nextSeq int
}

func NewChannel() *Channel { return &Channel{nextSeq: 1} }

// Append assigns and returns the next sequence number.
func (c *Channel) Append() int {
	seq := c.nextSeq
	c.nextSeq++
	return seq
}

// HeadSeq is the highest sequence assigned so far (0 if empty).
func (c *Channel) HeadSeq() int { return c.nextSeq - 1 }

// ReorderBuffer delivers sequences in order despite out-of-order, duplicate, or delayed
// arrivals.
type ReorderBuffer struct {
	expected  int
	pending   map[int]bool
	delivered map[int]bool
}

func NewReorderBuffer(startSeq int) *ReorderBuffer {
	return &ReorderBuffer{
		expected:  startSeq,
		pending:   map[int]bool{},
		delivered: map[int]bool{},
	}
}

// Receive accepts an arriving sequence and returns those now deliverable, in order.
func (b *ReorderBuffer) Receive(seq int) []int {
	if seq < b.expected || b.delivered[seq] {
		return []int{}
	}
	b.pending[seq] = true
	delivered := []int{}
	for b.pending[b.expected] {
		delete(b.pending, b.expected)
		b.delivered[b.expected] = true
		delivered = append(delivered, b.expected)
		b.expected++
	}
	return delivered
}

func (b *ReorderBuffer) Expected() int { return b.expected }

// Gap reports whether messages are buffered waiting on an earlier missing sequence.
func (b *ReorderBuffer) Gap() bool { return len(b.pending) > 0 }

// UnreadTracker holds per-user, per-channel last-read pointers.
type UnreadTracker struct {
	lastRead map[[2]string]int
}

func NewUnreadTracker() *UnreadTracker {
	return &UnreadTracker{lastRead: map[[2]string]int{}}
}

// Unread is the number of messages above the user's last-read pointer.
func (u *UnreadTracker) Unread(user, channel string, headSeq int) int {
	last := u.lastRead[[2]string{user, channel}]
	if headSeq-last < 0 {
		return 0
	}
	return headSeq - last
}

// MarkRead advances the user's last-read pointer (never backwards).
func (u *UnreadTracker) MarkRead(user, channel string, upToSeq int) {
	key := [2]string{user, channel}
	if upToSeq > u.lastRead[key] {
		u.lastRead[key] = upToSeq
	}
}

// TotalUnread sums unread across the given channel heads.
func (u *UnreadTracker) TotalUnread(user string, heads map[string]int) int {
	total := 0
	for ch, head := range heads {
		total += u.Unread(user, ch, head)
	}
	return total
}
