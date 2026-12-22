package pulse

import "testing"

func TestChannelMonotonic(t *testing.T) {
	c := NewChannel()
	if c.Append() != 1 || c.Append() != 2 || c.HeadSeq() != 2 {
		t.Fatal("sequence assignment wrong")
	}
}

func TestReorderHoldsGap(t *testing.T) {
	b := NewReorderBuffer(1)
	if len(b.Receive(2)) != 0 || len(b.Receive(3)) != 0 {
		t.Fatal("out-of-order should be held")
	}
	got := b.Receive(1)
	if len(got) != 3 || got[0] != 1 || got[2] != 3 {
		t.Fatalf("gap fill should flush 1,2,3, got %v", got)
	}
}

func TestReorderDropsDuplicates(t *testing.T) {
	b := NewReorderBuffer(1)
	b.Receive(1)
	if len(b.Receive(1)) != 0 {
		t.Fatal("duplicate should deliver nothing")
	}
}

func TestUnread(t *testing.T) {
	ut := NewUnreadTracker()
	if ut.Unread("a", "c", 10) != 10 {
		t.Fatal("never-read should be full")
	}
	ut.MarkRead("a", "c", 7)
	if ut.Unread("a", "c", 10) != 3 {
		t.Fatal("unread after read wrong")
	}
	ut.MarkRead("a", "c", 4) // stale
	if ut.Unread("a", "c", 10) != 3 {
		t.Fatal("stale mark should be ignored")
	}
}
