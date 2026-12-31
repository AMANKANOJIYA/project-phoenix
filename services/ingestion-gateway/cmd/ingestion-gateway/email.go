package main

import (
	"bytes"
	"errors"
	"io"
	"log/slog"
	"time"

	"context"
	"crypto/sha256"
	"encoding/hex"

	_ "github.com/emersion/go-message/charset" // lets it read emails that are not UTF-8
	"github.com/emersion/go-message/mail"
)

type email struct {
	messageID string
	sentAt    time.Time
	pdfs      [][]byte
}

func parseEmail(raw []byte) (email, error) {
	reader, err := mail.CreateReader(bytes.NewReader(raw))
	if err != nil {
		return email{}, err
	}
	messageID, err := reader.Header.MessageID()
	if err != nil {
		return email{}, err
	}
	sentAt, err := reader.Header.Date()
	if err != nil {
		return email{}, err
	}
	if messageID == "" || sentAt.IsZero() {
		return email{}, errors.New("email has no Message-ID or Date")
	}

	result := email{messageID: messageID, sentAt: sentAt}
	for {
		part, err := reader.NextPart()
		if err == io.EOF {
			return result, nil
		}
		if err != nil {
			return email{}, err
		}
		body, err := io.ReadAll(part.Body)
		if err != nil {
			return email{}, err
		}
		if bytes.HasPrefix(body, []byte("%PDF-")) {
			result.pdfs = append(result.pdfs, body)
		}
	}
}
func (g *gateway) processEmail(ctx context.Context, raw []byte) error {
	ctx, span := tracer.Start(ctx, "receive email")
	defer span.End()
	msg, err := parseEmail(raw)
	if err != nil {
		return err
	}
	for _, pdf := range msg.pdfs {
		sum := sha256.Sum256(pdf)
		hash := hex.EncodeToString(sum[:])
		key, err := g.store.savePDF(ctx, hash, pdf)
		if err != nil {
			return err
		}
		submission := newEmailSubmission(g.entityID, hash, key, msg.messageID, msg.sentAt)
		if err := g.publisher.publish(ctx, submission); err != nil {
			slog.Error("cannot publish event", "err", err, "submission_id", submission.SubmissionID)
			return err
		}
	}
	return nil
}
