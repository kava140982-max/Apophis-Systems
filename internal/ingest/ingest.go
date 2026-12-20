package ingest

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"sync"
	"time"
)

var families = map[string]bool{
	"acoustic_vibration":           true,
	"electromagnetic_optical":      true,
	"machine_logic":                true,
	"physical_chemical_biological": true,
	"temporal_event":               true,
}

type Record struct {
	RecordID       string         `json:"record_id"`
	SourceID       string         `json:"source_id"`
	Family         string         `json:"family"`
	Modality       string         `json:"modality"`
	ObservedAt     string         `json:"observed_at"`
	Payload        any            `json:"payload"`
	Classification string         `json:"classification"`
	Class          string         `json:"class"`
	Metadata       map[string]any `json:"metadata,omitempty"`
}

type Envelope struct {
	Schema           string   `json:"schema"`
	EvidenceID       string   `json:"evidence_id"`
	SourceID         string   `json:"source_id"`
	Family           string   `json:"family"`
	Modality         string   `json:"modality"`
	ObservedAt       string   `json:"observed_at"`
	ReceivedAt       string   `json:"received_at"`
	PayloadDigest    string   `json:"payload_digest"`
	Classification   string   `json:"data_classification"`
	Class            string   `json:"class"`
	Status           string   `json:"status"`
	ValidationErrors []string `json:"validation_errors"`
	PayloadExecution bool     `json:"payload_execution"`
	ExternalEffect   string   `json:"external_effect"`
}

type Metrics struct {
	Generated          int     `json:"generated"`
	Accepted           int     `json:"accepted"`
	Rejected           int     `json:"rejected"`
	ReplayAccepted     int     `json:"replay_accepted"`
	QueueCapacity      int     `json:"queue_capacity"`
	MaxQueueDepth      int     `json:"max_queue_depth"`
	DurationMS         int64   `json:"duration_ms"`
	EventsPerSecond    float64 `json:"events_per_second"`
	P50LatencyUS       int64   `json:"p50_latency_us"`
	P95LatencyUS       int64   `json:"p95_latency_us"`
	P99LatencyUS       int64   `json:"p99_latency_us"`
	BackpressureEvents int     `json:"backpressure_events"`
	ExternalEffect     string  `json:"external_effect"`
	Plausibility       string  `json:"plausibility"`
}

func Digest(payload any) string {
	raw, _ := json.Marshal(payload)
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func Validate(r Record) []string {
	var errors []string
	if r.RecordID == "" {
		errors = append(errors, "missing:record_id")
	}
	if r.SourceID == "" {
		errors = append(errors, "missing:source_id")
	}
	if !families[r.Family] {
		errors = append(errors, "invalid:family")
	}
	if r.Modality == "" {
		errors = append(errors, "missing:modality")
	}
	if r.ObservedAt == "" {
		errors = append(errors, "missing:observed_at")
	} else if _, err := time.Parse(time.RFC3339, r.ObservedAt); err != nil {
		errors = append(errors, "invalid:observed_at")
	}
	if r.Classification == "" || r.Classification == "unknown" {
		errors = append(errors, "classification_required")
	}
	if r.Class == "" {
		errors = append(errors, "class_required")
	}
	switch r.Family {
	case "acoustic_vibration", "physical_chemical_biological":
		if r.Metadata["unit"] == nil {
			errors = append(errors, "unit_required")
		}
	case "machine_logic":
		if r.Metadata["schema_or_protocol"] == nil && r.Metadata["protocol"] == nil {
			errors = append(errors, "protocol_required")
		}
	case "temporal_event":
		if r.Metadata["event_type"] == nil {
			errors = append(errors, "event_type_required")
		}
	}
	return errors
}

func EnvelopeFor(r Record, receivedAt time.Time) Envelope {
	validation := Validate(r)
	status := "unverified"
	if len(validation) > 0 {
		status = "not_assessable"
	}
	return Envelope{Schema: "apophis.ingestion-envelope/v1", EvidenceID: "ingest-" + r.RecordID, SourceID: r.SourceID, Family: r.Family, Modality: r.Modality, ObservedAt: r.ObservedAt, ReceivedAt: receivedAt.UTC().Format(time.RFC3339), PayloadDigest: Digest(r.Payload), Classification: r.Classification, Class: r.Class, Status: status, ValidationErrors: validation, PayloadExecution: false, ExternalEffect: "none"}
}

func MarshalEnvelope(e Envelope) []byte { raw, _ := json.Marshal(e); return raw }

func Replay(raw []byte) (Envelope, error) {
	var e Envelope
	if err := json.Unmarshal(raw, &e); err != nil {
		return e, err
	}
	if e.Schema != "apophis.ingestion-envelope/v1" || e.EvidenceID == "" || e.PayloadDigest == "" {
		return e, errors.New("invalid_replay_envelope")
	}
	if e.ExternalEffect != "none" || e.PayloadExecution {
		return e, errors.New("unsafe_replay_effect")
	}
	return e, nil
}

type Queue struct {
	ch           chan Record
	mu           sync.Mutex
	maxDepth     int
	backpressure int
}

func NewQueue(capacity int) *Queue {
	return &Queue{ch: make(chan Record, capacity)}
}

// Push is bounded: a full queue rejects the newest record and returns false.
// It never blocks indefinitely and never drops silently.
func (q *Queue) Push(r Record) bool {
	select {
	case q.ch <- r:
		q.mu.Lock()
		if len(q.ch) > q.maxDepth {
			q.maxDepth = len(q.ch)
		}
		q.mu.Unlock()
		return true
	default:
		q.mu.Lock()
		q.backpressure++
		q.mu.Unlock()
		return false
	}
}
func (q *Queue) Pop() (Record, bool) {
	r, ok := <-q.ch
	return r, ok
}
func (q *Queue) C() <-chan Record { return q.ch }
func (q *Queue) Close()           { close(q.ch) }
func (q *Queue) Stats() (int, int) {
	q.mu.Lock()
	defer q.mu.Unlock()
	return q.maxDepth, q.backpressure
}

func SyntheticRecord(i int) Record {
	family := []string{"acoustic_vibration", "electromagnetic_optical", "machine_logic", "physical_chemical_biological", "temporal_event"}[i%5]
	metadata := map[string]any{"location_scope": "synthetic"}
	modality := family
	switch family {
	case "acoustic_vibration":
		metadata["unit"] = "mm/s"
		metadata["sample_rate_hz"] = 100
		modality = "seismic"
	case "electromagnetic_optical":
		metadata["sensor_type"] = "SAR"
		metadata["unit_or_band"] = "GHz"
		modality = "radar"
	case "machine_logic":
		metadata["schema_or_protocol"] = "mqtt-envelope"
		modality = "mqtt"
	case "physical_chemical_biological":
		metadata["unit"] = "pH"
		metadata["calibration_ref"] = "synthetic"
		modality = "water-quality"
	case "temporal_event":
		metadata["event_type"] = "heartbeat"
		modality = "log"
	}
	return Record{RecordID: fmt.Sprintf("go-syn-%d", i), SourceID: fmt.Sprintf("go-source-%d", i%5), Family: family, Modality: modality, ObservedAt: "2026-12-20T12:00:00Z", Payload: map[string]any{"value": i}, Classification: "synthetic", Class: "simulated", Metadata: metadata}
}
