package main

import (
	"context"
	"strings"
	"testing"
	"time"

	"github.com/twmb/franz-go/pkg/kgo"
)

// recordSpy keeps the last record handed to the Kafka client, so no broker is needed.
type recordSpy struct{ last *kgo.Record }

func (s *recordSpy) OnProduceRecordBuffered(r *kgo.Record) { s.last = r }

func TestPublishSendsTraceIDInHeader(t *testing.T) {
	t.Setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
	if _, err := setupTracing(context.Background()); err != nil {
		t.Fatal(err)
	}
	spy := &recordSpy{}
	client, err := kgo.NewClient(
		kgo.SeedBrokers("127.0.0.1:1"),
		kgo.RecordDeliveryTimeout(time.Second),
		kgo.WithHooks(spy),
	)
	if err != nil {
		t.Fatal(err)
	}
	defer client.Close()

	ctx, span := tracer.Start(context.Background(), "test")
	defer span.End()
	// The broker does not exist, so publish fails; only the record matters here.
	_ = (&publisher{client: client}).publish(ctx, submissionReceived{SubmissionID: "s-1"})

	if spy.last == nil {
		t.Fatal("no record was produced")
	}
	for _, h := range spy.last.Headers {
		if h.Key == "traceparent" && strings.Contains(string(h.Value), span.SpanContext().TraceID().String()) {
			return
		}
	}
	t.Fatalf("no traceparent with our trace ID in headers: %v", spy.last.Headers)
}
