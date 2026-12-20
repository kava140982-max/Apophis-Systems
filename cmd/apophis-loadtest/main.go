package main

import (
	"encoding/json"
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"sync"
	"sync/atomic"
	"time"

	"apophis/european-platform/internal/ingest"
)

func percentile(values []int64, p float64) int64 {
	if len(values) == 0 {
		return 0
	}
	sorted := append([]int64(nil), values...)
	sort.Slice(sorted, func(i, j int) bool { return sorted[i] < sorted[j] })
	index := int(float64(len(sorted)-1) * p)
	return sorted[index]
}

func run(total, workers, queueCapacity int) (ingest.Metrics, error) {
	q := ingest.NewQueue(queueCapacity)
	var accepted, rejected, replayAccepted atomic.Int64
	var mu sync.Mutex
	latencies := make([]int64, 0, total)
	replay := make([][]byte, 0, total)
	start := time.Now()
	var wg sync.WaitGroup
	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func(worker int) {
			defer wg.Done()
			for r := range q.C() {
				received := time.Now()
				e := ingest.EnvelopeFor(r, received)
				if len(e.ValidationErrors) == 0 {
					accepted.Add(1)
				} else {
					rejected.Add(1)
				}
				raw := ingest.MarshalEnvelope(e)
				mu.Lock()
				replay = append(replay, raw)
				latencies = append(latencies, time.Since(received).Microseconds())
				mu.Unlock()
			}
		}(w)
	}
	for i := 0; i < total; i++ {
		if !q.Push(ingest.SyntheticRecord(i)) {
			rejected.Add(1)
		}
	}
	q.Close()
	wg.Wait()
	for _, raw := range replay {
		if _, err := ingest.Replay(raw); err == nil {
			replayAccepted.Add(1)
		}
	}
	elapsed := time.Since(start)
	maxDepth, backpressure := q.Stats()
	metrics := ingest.Metrics{Generated: total, Accepted: int(accepted.Load()), Rejected: int(rejected.Load()), ReplayAccepted: int(replayAccepted.Load()), QueueCapacity: queueCapacity, MaxQueueDepth: maxDepth, DurationMS: elapsed.Milliseconds(), EventsPerSecond: float64(total) / elapsed.Seconds(), P50LatencyUS: percentile(latencies, .50), P95LatencyUS: percentile(latencies, .95), P99LatencyUS: percentile(latencies, .99), BackpressureEvents: backpressure, ExternalEffect: "none", Plausibility: "not_run"}
	return metrics, nil
}

func main() {
	total := flag.Int("events", 10000, "synthetic events")
	workers := flag.Int("workers", 4, "consumer workers")
	queue := flag.Int("queue", 1024, "bounded queue capacity")
	out := flag.String("out", "build/v0.2/go-load-report.json", "report path")
	flag.Parse()
	metrics, err := run(*total, *workers, *queue)
	if err != nil {
		panic(err)
	}
	report := map[string]any{"schema": "apophis-go-load-report/v1", "runtime": "go", "mode": "synthetic", "metrics": metrics, "limits": []string{"Synthetic only; no live connectors; no dashboard; plausibility not run."}}
	raw, _ := json.MarshalIndent(report, "", "  ")
	raw = append(raw, '\n')
	if err := os.MkdirAll(filepath.Dir(*out), 0755); err != nil {
		panic(err)
	}
	if err := os.WriteFile(*out, raw, 0644); err != nil {
		panic(err)
	}
	fmt.Printf("events=%d accepted=%d rejected=%d replay=%d eps=%.0f p95_us=%d backpressure=%d\n", metrics.Generated, metrics.Accepted, metrics.Rejected, metrics.ReplayAccepted, metrics.EventsPerSecond, metrics.P95LatencyUS, metrics.BackpressureEvents)
}
