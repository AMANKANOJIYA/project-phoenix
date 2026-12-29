package main

import (
	"context"
	"errors"
	"log/slog"

	"github.com/emersion/go-imap/v2"
	"github.com/emersion/go-imap/v2/imapclient"
)

func openInbox(cfg config) (*imapclient.Client, error) {
	client, err := imapclient.DialInsecure(cfg.IMAPAddr, nil)
	if err != nil {
		return nil, err
	}
	if err := client.Login(cfg.IMAPUser, cfg.IMAPPassword).Wait(); err != nil {
		client.Close()
		return nil, err
	}
	if _, err := client.Select("INBOX", nil).Wait(); err != nil {
		client.Close()
		return nil, err
	}
	return client, nil
}

func unreadEmails(client *imapclient.Client) ([]imap.UID, error) {
	found, err := client.UIDSearch(&imap.SearchCriteria{NotFlag: []imap.Flag{imap.FlagSeen}}, nil).Wait()
	if err != nil {
		return nil, err
	}
	return found.AllUIDs(), nil
}

func (g *gateway) processInbox(ctx context.Context, client *imapclient.Client) error {
	uids, err := unreadEmails(client)
	if err != nil {
		return err
	}
	for _, uid := range uids {
		raw, err := fetchEmail(client, uid)
		if err != nil {
			return err
		}

		if err := g.processEmail(ctx, raw); err != nil {
			slog.Error("cannot process email", "err", err, "uid", uid)
			continue
		}
		if err := markAsRead(client, uid); err != nil {
			return err
		}
	}
	return nil
}

func fetchEmail(client *imapclient.Client, uid imap.UID) ([]byte, error) {
	whole := &imap.FetchItemBodySection{Peek: true} // Peek: do not mark it as read
	messages, err := client.Fetch(imap.UIDSetNum(uid), &imap.FetchOptions{
		BodySection: []*imap.FetchItemBodySection{whole},
	}).Collect()
	if err != nil {
		return nil, err
	}
	if len(messages) != 1 {
		return nil, errors.New("email not found in the inbox")
	}
	return messages[0].FindBodySection(whole), nil
}

func markAsRead(client *imapclient.Client, uid imap.UID) error {
	return client.Store(imap.UIDSetNum(uid), &imap.StoreFlags{
		Op:    imap.StoreFlagsAdd,
		Flags: []imap.Flag{imap.FlagSeen},
	}, nil).Close()
}
