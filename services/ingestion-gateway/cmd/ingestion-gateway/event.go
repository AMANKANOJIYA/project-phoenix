package main

import (
	"time"

	"github.com/google/uuid"
)

var submissionNamespace = uuid.MustParse("01d04d0e-3199-4408-81ee-a94c11720e86")

type submissionReceived struct {
	EntityID      string     `json:"entity_id"`
	ObjectKey     string     `json:"object_key"`
	EventID       string     `json:"event_id"`
	SubmissionID  string     `json:"submission_id"`
	CorrelationID string     `json:"correlation_id"`
	SchemaVersion int        `json:"schema_version"`
	OccurredAt    time.Time  `json:"occurred_at"`
	FileSHA256    string     `json:"file_sha256"`
	Source        string     `json:"source"`
	MessageID     *string    `json:"message_id"`
	MessageTime   *time.Time `json:"message_time"`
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

func emailSubmissionID(messageID, hash string) string {
	return uuid.NewSHA1(submissionNamespace, []byte(messageID+"\n"+hash)).String()
}

func newEmailSubmission(entityID, hash, objectKey, messageID string, messageTime time.Time) submissionReceived {
	event := newSubmissionReceived(entityID, hash, objectKey)
	event.SubmissionID = emailSubmissionID(messageID, hash)
	event.Source = "EMAIL"
	event.MessageID = &messageID
	event.MessageTime = &messageTime
	return event
}
