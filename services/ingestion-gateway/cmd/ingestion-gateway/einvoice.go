package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"log/slog"
	"net/http"
)

type fileStore interface {
	saveEInvoice(ctx context.Context, hash string, raw []byte) (string, error)
	savePDF(ctx context.Context, hash string, raw []byte) (string, error)
}

type eventPublisher interface {
	publish(ctx context.Context, event submissionReceived) error
}

type gateway struct {
	store     fileStore
	publisher eventPublisher
	entityID  string
}

func (g *gateway) handleEInvoice(w http.ResponseWriter, r *http.Request) {
	ctx, span := tracer.Start(r.Context(), "receive e-invoice")
	defer span.End()
	raw, err := io.ReadAll(http.MaxBytesReader(w, r.Body, 5<<20))
	if err != nil {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "cannot read body"})
		return
	}
	if !json.Valid(raw) {
		writeJSON(w, http.StatusBadRequest, map[string]string{"error": "not valid JSON"})
		return
	}
	sum := sha256.Sum256(raw)
	hash := hex.EncodeToString(sum[:])
	key, err := g.store.saveEInvoice(ctx, hash, raw)
	if err != nil {
		slog.Error("cannot store e-invoice", "err", err, "file_sha256", hash)
		writeJSON(w, http.StatusServiceUnavailable, map[string]string{"error": "try again later"})
		return
	}
	event := newSubmissionReceived(g.entityID, hash, key)
	if err := g.publisher.publish(ctx, event); err != nil {
		slog.Error("cannot publish event", "err", err, "submission_id", event.SubmissionID)
		writeJSON(w, http.StatusServiceUnavailable, map[string]string{"error": "try again later"})
		return
	}
	writeJSON(w, http.StatusAccepted, map[string]string{
		"file_sha256":   hash,
		"object_key":    key,
		"submission_id": event.SubmissionID,
	})
}
