package main

import (
	"bytes"
	"context"
	"net"
	"testing"

	"github.com/emersion/go-imap/v2"
	"github.com/emersion/go-imap/v2/imapclient"
	"github.com/emersion/go-imap/v2/imapserver"
	"github.com/emersion/go-imap/v2/imapserver/imapmemserver"
)

// testInbox starts an in-memory mail server holding the given emails, all unread, and opens its inbox.
func testInbox(t *testing.T, emails ...[]byte) *imapclient.Client {
	t.Helper()
	user := imapmemserver.NewUser("ap", "ap-dev")
	if err := user.Create("INBOX", nil); err != nil {
		t.Fatal(err)
	}
	for _, raw := range emails {
		if _, err := user.Append("INBOX", bytes.NewReader(raw), &imap.AppendOptions{}); err != nil {
			t.Fatal(err)
		}
	}
	mem := imapmemserver.New()
	mem.AddUser(user)
	server := imapserver.New(&imapserver.Options{
		NewSession: func(*imapserver.Conn) (imapserver.Session, *imapserver.GreetingData, error) {
			return mem.NewSession(), nil, nil
		},
		Caps:         imap.CapSet{imap.CapIMAP4rev1: {}},
		InsecureAuth: true,
	})
	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	go func() { _ = server.Serve(listener) }()
	t.Cleanup(func() { _ = server.Close() })

	client, err := openInbox(config{IMAPAddr: listener.Addr().String(), IMAPUser: "ap", IMAPPassword: "ap-dev"})
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { _ = client.Close() })
	return client
}

func wantUnread(t *testing.T, client *imapclient.Client, want int) {
	t.Helper()
	uids, err := unreadEmails(client)
	if err != nil {
		t.Fatal(err)
	}
	if len(uids) != want {
		t.Errorf("unread = %v, want %d", uids, want)
	}
}

// W1-08 acceptance: an email that was not finished stays unread and is safely done again.
func TestProcessInboxRetriesUnfinishedEmail(t *testing.T) {
	client := testInbox(t, testEmail(idLine+dateLine, "%PDF-one", "%PDF-two"))
	store, pub := &fakeStore{files: map[string]string{}}, &failOnce{failAt: 2}
	g := &gateway{store: store, publisher: pub, entityID: "ENT-1"}

	for _, unread := range []int{1, 0} {
		if err := g.processInbox(context.Background(), client); err != nil {
			t.Fatal(err)
		}
		wantUnread(t, client, unread)
	}

	submissions := map[string]bool{}
	for _, event := range pub.events {
		submissions[event.SubmissionID] = true
	}
	if len(submissions) != 2 || len(store.files) != 2 {
		t.Errorf("submissions = %d, files = %d, want 2 and 2", len(submissions), len(store.files))
	}
}

func TestProcessInboxBrokenEmailDoesNotBlockOthers(t *testing.T) {
	client := testInbox(t, testEmail(dateLine, "%PDF-broken"), testEmail(idLine+dateLine, "%PDF-one"))
	pub := &fakePublisher{}
	g := &gateway{store: &fakeStore{files: map[string]string{}}, publisher: pub, entityID: "ENT-1"}

	if err := g.processInbox(context.Background(), client); err != nil {
		t.Fatal(err)
	}
	if len(pub.events) != 1 {
		t.Errorf("events = %d, want 1 from the good email", len(pub.events))
	}
	wantUnread(t, client, 1)
}
