package main

import (
	"context"
	"encoding/json"
	"strings"
	"time"

	"github.com/twmb/franz-go/pkg/kgo"
	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/propagation"
)

type publisher struct {
	client *kgo.Client
}

func newPublisher(cfg config) (*publisher, error) {
	client, err := kgo.NewClient(
		kgo.SeedBrokers(strings.Split(cfg.KafkaBrokers, ",")...),
		kgo.RecordDeliveryTimeout(5*time.Second),
	)
	if err != nil {
		return nil, err
	}
	return &publisher{client: client}, nil
}

func (n *publisher) publish(ctx context.Context, event submissionReceived) error {
	value, err := json.Marshal(event)
	if err != nil {
		return err
	}
	record := &kgo.Record{
		Topic: "submission.received",
		Key:   []byte(event.SubmissionID),
		Value: value,
	}
	carrier := propagation.MapCarrier{}
	otel.GetTextMapPropagator().Inject(ctx, carrier)
	for key, value := range carrier {
		record.Headers = append(record.Headers, kgo.RecordHeader{Key: key, Value: []byte(value)})
	}
	return n.client.ProduceSync(ctx, record).FirstErr()
}
