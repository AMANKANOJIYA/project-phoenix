package main

import (
	"time"

	"github.com/google/uuid"
)

type submissionReceived struct {
	EntityID      string    `json:"entity_id"`
	ObjectKey     string    `json:"object_key"`
	EventID       string    `json:"event_id"`
	SubmissionID  string    `json:"submission_id"`
	CorrelationID string    `json:"correlation_id"`
	SchemaVersion int       `json:"schema_version"`
	OccurredAt    time.Time `json:"occurred_at"`
	FileSHA256    string    `json:"file_sha256"`
	Source        string    `json:"source"`
}

func newSubmissionReceived(entityID, hash, objectKey string) submissionReceived {
	return submissionReceived{
		EntityID:      entityID,
		EventID:       uuid.NewString(),
		SubmissionID:  uuid.NewString(),
		CorrelationID: uuid.NewString(),
		SchemaVersion: 1,
		OccurredAt:    time.Now().UTC(),
		FileSHA256:    hash,
		ObjectKey:     objectKey,
		Source:        "EINVOICE",
	}
}
