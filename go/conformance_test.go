package pulse

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

type unreadOp struct {
	Op      string `json:"op"`
	User    string `json:"user"`
	Channel string `json:"channel"`
	Seq     int    `json:"seq"`
	Head    int    `json:"head"`
}

type vectors struct {
	Arrivals            []int      `json:"arrivals"`
	DeliveredPerArrival [][]int    `json:"delivered_per_arrival"`
	UnreadOps           []unreadOp `json:"unread_ops"`
	UnreadResults       []int      `json:"unread_results"`
}

func TestConformance(t *testing.T) {
	raw, err := os.ReadFile(filepath.Join("..", "conformance", "vectors.json"))
	if err != nil {
		t.Fatalf("read: %v", err)
	}
	var v vectors
	if err := json.Unmarshal(raw, &v); err != nil {
		t.Fatalf("parse: %v", err)
	}

	buf := NewReorderBuffer(1)
	for i, seq := range v.Arrivals {
		got := buf.Receive(seq)
		want := v.DeliveredPerArrival[i]
		if len(got) != len(want) {
			t.Fatalf("arrival %d: delivered %v want %v", i, got, want)
		}
		for j := range got {
			if got[j] != want[j] {
				t.Errorf("arrival %d[%d]=%d want %d", i, j, got[j], want[j])
			}
		}
	}

	ut := NewUnreadTracker()
	idx := 0
	for _, op := range v.UnreadOps {
		if op.Op == "mark_read" {
			ut.MarkRead(op.User, op.Channel, op.Seq)
		} else {
			got := ut.Unread(op.User, op.Channel, op.Head)
			if got != v.UnreadResults[idx] {
				t.Errorf("unread[%d]=%d want %d", idx, got, v.UnreadResults[idx])
			}
			idx++
		}
	}
}
