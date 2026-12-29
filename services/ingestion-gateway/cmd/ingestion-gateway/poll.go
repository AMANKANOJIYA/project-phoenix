package main

import (
	"context"
	"log/slog"
	"time"
)

func (g *gateway) checkInbox(ctx context.Context, cfg config) error {
	client, err := openInbox(cfg)
	if err != nil {
		return err
	}
	defer client.Close()
	return g.processInbox(ctx, client)
}

func (g *gateway) pollInbox(ctx context.Context, cfg config) {
	for {
		if err := g.checkInbox(ctx, cfg); err != nil {
			slog.Error("cannot check inbox", "err", err)
		}
		select {
		case <-ctx.Done():
			return
		case <-time.After(10 * time.Second):
		}
	}
}
