package main

import (
	"context"
	"errors"
	"strings"
	"testing"
	"time"
)

const (
	idLine   = "Message-ID: <m1@vendor.local>\n"
	dateLine = "Date: Mon, 28 Dec 2026 10:00:00 +0530\n"
)

// testEmail builds a raw email: the given header lines, a text part, then one part per file.
func testEmail(headers string, files ...string) []byte {
	var b strings.Builder
	b.WriteString("From: vendor@vendor.local\n" + headers)
	b.WriteString("MIME-Version: 1.0\nContent-Type: multipart/mixed; boundary=XX\n\n")
	b.WriteString("--XX\nContent-Type: text/plain\n\nInvoice attached\n")
	for _, file := range files {
		// Deliberately not labelled as a PDF: only the contents should matter.
		b.WriteString("--XX\nContent-Type: application/octet-stream\n")
		b.WriteString("Content-Disposition: attachment; filename=scan.bin\n\n" + file + "\n")
	}
	b.WriteString("--XX--\n")
	return []byte(strings.ReplaceAll(b.String(), "\n", "\r\n"))
}

func TestParseEmailFindsPDFsByContent(t *testing.T) {
	got, err := parseEmail(testEmail(idLine+dateLine, "%PDF-one", "not a pdf", "%PDF-two"))
	if err != nil {
		t.Fatal(err)
	}
	if got.messageID != "m1@vendor.local" {
		t.Errorf("messageID = %q", got.messageID)
	}
	if want := time.Date(2026, 12, 28, 4, 30, 0, 0, time.UTC); !got.sentAt.Equal(want) {
		t.Errorf("sentAt = %v, want %v", got.sentAt, want)
	}
	if len(got.pdfs) != 2 || string(got.pdfs[0]) != "%PDF-one" || string(got.pdfs[1]) != "%PDF-two" {
		t.Errorf("pdfs = %q", got.pdfs)
	}
}

func TestParseEmailWithoutPDFIsNotAnError(t *testing.T) {
	got, err := parseEmail(testEmail(idLine + dateLine))
	if err != nil || len(got.pdfs) != 0 {
		t.Errorf("got %d pdfs, err %v", len(got.pdfs), err)
	}
}

func TestParseEmailRejectsMissingHeaders(t *testing.T) {
	for name, headers := range map[string]string{"no Message-ID": dateLine, "no Date": idLine} {
		if _, err := parseEmail(testEmail(headers, "%PDF-one")); err == nil {
			t.Errorf("%s: want an error", name)
		}
	}
}

// failOnce refuses one publish call (counted from 1) and accepts all the others.
type failOnce struct {
	fakePublisher
	failAt, calls int
}

func (p *failOnce) publish(ctx context.Context, event submissionReceived) error {
	p.calls++
	if p.calls == p.failAt {
		return errors.New("kafka down")
	}
	return p.fakePublisher.publish(ctx, event)
}

// PDF 1 is published, PDF 2 fails, then the whole email is processed again.
func TestProcessEmailRetryRepeatsTheSameSubmission(t *testing.T) {
	store, pub := &fakeStore{files: map[string]string{}}, &failOnce{failAt: 2}
	g := &gateway{store: store, publisher: pub, entityID: "ENT-1"}
	raw := testEmail(idLine+dateLine, "%PDF-one", "%PDF-two")

	if err := g.processEmail(context.Background(), raw); err == nil {
		t.Fatal("want an error, so the email stays unread")
	}
	if err := g.processEmail(context.Background(), raw); err != nil {
		t.Fatal(err)
	}

	if len(store.files) != 2 {
		t.Errorf("files = %d, want 2", len(store.files))
	}
	if len(pub.events) != 3 {
		t.Fatalf("events = %d, want 3 (PDF 1 twice, PDF 2 once)", len(pub.events))
	}
	first, again, second := pub.events[0], pub.events[1], pub.events[2]
	if first.SubmissionID != again.SubmissionID {
		t.Error("the retry of PDF 1 got a new submission_id")
	}
	if first.SubmissionID == second.SubmissionID {
		t.Error("two different PDFs share a submission_id")
	}
	if second.Source != "EMAIL" || second.MessageID == nil || *second.MessageID != "m1@vendor.local" {
		t.Errorf("source = %q, message_id = %v", second.Source, second.MessageID)
	}
	if store.files[second.ObjectKey] != "%PDF-two" {
		t.Errorf("stored file = %q, want the exact bytes sent", store.files[second.ObjectKey])
	}
}

func TestProcessEmailStorageDownPublishesNothing(t *testing.T) {
	store, pub := &fakeStore{err: errors.New("storage down")}, &fakePublisher{}
	g := &gateway{store: store, publisher: pub, entityID: "ENT-1"}

	if err := g.processEmail(context.Background(), testEmail(idLine+dateLine, "%PDF-one")); err == nil {
		t.Error("want an error, so the email stays unread")
	}
	if len(pub.events) != 0 {
		t.Error("an event was published for a file that was never stored")
	}
}
