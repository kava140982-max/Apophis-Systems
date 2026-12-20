package ingest

import (
	"testing"
	"time"
)

func TestAllFiveSyntheticFamiliesValidate(t *testing.T) {
	for i := 0; i < 5; i++ {
		e := EnvelopeFor(SyntheticRecord(i), time.Date(2026, 12, 20, 12, 0, 0, 0, time.UTC))
		if len(e.ValidationErrors) != 0 {
			t.Fatalf("family %d rejected: %v", i, e.ValidationErrors)
		}
		if e.ExternalEffect != "none" || e.PayloadExecution {
			t.Fatal("unsafe effect in envelope")
		}
	}
}

func TestMissingUnitFailsClosed(t *testing.T) {
	r := SyntheticRecord(0)
	delete(r.Metadata, "unit")
	e := EnvelopeFor(r, time.Now())
	if e.Status != "not_assessable" {
		t.Fatalf("status=%s", e.Status)
	}
}

func TestReplayIsSafeAndDeterministic(t *testing.T) {
	e := EnvelopeFor(SyntheticRecord(1), time.Now())
	replayed, err := Replay(MarshalEnvelope(e))
	if err != nil || replayed.EvidenceID != e.EvidenceID {
		t.Fatalf("replay failed: %v", err)
	}
}

func TestQueueOverflowIsBoundedAndObservable(t *testing.T) {
	q := NewQueue(1)
	if !q.Push(SyntheticRecord(1)) {
		t.Fatal("first push must be accepted")
	}
	if q.Push(SyntheticRecord(2)) {
		t.Fatal("full queue must reject newest record")
	}
	_, backpressure := q.Stats()
	if backpressure != 1 {
		t.Fatalf("backpressure=%d, want 1", backpressure)
	}
}
