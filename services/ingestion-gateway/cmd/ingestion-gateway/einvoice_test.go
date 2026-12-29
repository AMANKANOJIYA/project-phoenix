package main

import (
	"context"
	"errors"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

// fakeStore keeps files in memory. A map holds one value per key, like object storage.
type fakeStore struct {
	files map[string]string
	err   error
}

func (s *fakeStore) saveEInvoice(_ context.Context, hash string, raw []byte) (string, error) {
	if s.err != nil {
		return "", s.err
	}
	key := "einvoices/" + hash + ".json"
	s.files[key] = string(raw)
	return key, nil
}

func (s *fakeStore) savePDF(_ context.Context, hash string, raw []byte) (string, error) {
	if s.err != nil {
		return "", s.err
	}
	key := "emails/" + hash + ".pdf"
	s.files[key] = string(raw)
	return key, nil
}

// fakePublisher remembers the events it was given.
type fakePublisher struct {
	events []submissionReceived
	err    error
}

func (p *fakePublisher) publish(_ context.Context, event submissionReceived) error {
	if p.err != nil {
		return p.err
	}
	p.events = append(p.events, event)
	return nil
}

func postEInvoice(store *fakeStore, pub *fakePublisher, body string) int {
	g := &gateway{store: store, publisher: pub, entityID: "ENT-1"}
	rec := httptest.NewRecorder()
	newMux(g).ServeHTTP(rec, httptest.NewRequest(http.MethodPost, "/v1/einvoices", strings.NewReader(body)))
	return rec.Code
}

// W1-07 acceptance: same payload posted twice = one object, two events with the same hash.
func TestSamePayloadTwice(t *testing.T) {
	store, pub := &fakeStore{files: map[string]string{}}, &fakePublisher{}
	body := `{"invoice": "INV-1"}`

	for range 2 {
		if code := postEInvoice(store, pub, body); code != http.StatusAccepted {
			t.Fatalf("status = %d, want 202", code)
		}
	}

	if len(store.files) != 1 {
		t.Fatalf("files = %d, want 1", len(store.files))
	}
	if len(pub.events) != 2 {
		t.Fatalf("events = %d, want 2", len(pub.events))
	}
	first, second := pub.events[0], pub.events[1]
	if first.FileSHA256 != second.FileSHA256 {
		t.Error("the two events have different hashes")
	}
	if first.SubmissionID == second.SubmissionID || first.EventID == second.EventID {
		t.Error("each copy needs its own submission_id and event_id")
	}
	if store.files[first.ObjectKey] != body {
		t.Errorf("stored file = %q, want the exact bytes sent", store.files[first.ObjectKey])
	}
}

func TestStorageDownPublishesNothing(t *testing.T) {
	store, pub := &fakeStore{err: errors.New("storage down")}, &fakePublisher{}

	if code := postEInvoice(store, pub, `{}`); code != http.StatusServiceUnavailable {
		t.Fatalf("status = %d, want 503", code)
	}
	if len(pub.events) != 0 {
		t.Error("an event was published for a file that was never stored")
	}
}

func TestKafkaDownIsNotAccepted(t *testing.T) {
	store, pub := &fakeStore{files: map[string]string{}}, &fakePublisher{err: errors.New("kafka down")}

	if code := postEInvoice(store, pub, `{}`); code != http.StatusServiceUnavailable {
		t.Fatalf("status = %d, want 503", code)
	}
}

func TestBadBodyIsRejected(t *testing.T) {
	bodies := map[string]string{
		"empty":     "",
		"not JSON":  "{bad",
		"too large": `"` + strings.Repeat("x", 5<<20) + `"`,
	}
	for name, body := range bodies {
		t.Run(name, func(t *testing.T) {
			store, pub := &fakeStore{files: map[string]string{}}, &fakePublisher{}
			if code := postEInvoice(store, pub, body); code != http.StatusBadRequest {
				t.Fatalf("status = %d, want 400", code)
			}
			if len(store.files) != 0 || len(pub.events) != 0 {
				t.Error("a rejected body was stored or published")
			}
		})
	}
}
