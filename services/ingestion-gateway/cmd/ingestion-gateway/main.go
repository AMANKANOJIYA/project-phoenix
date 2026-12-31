// Command ingestion-gateway receives supplier invoices and hands them to the platform.
//
// Responsibilities (D-021, architecture.md):
//   - poll the AP inbox over IMAP (W1-08)
//   - accept GST e-invoice JSON on a webhook (W1-07)
//   - store the raw file in object storage under its sha256 (idempotent)
//   - publish submission.received to Kafka, with W3C trace context in the headers (W1-10)
//
// Rule: acknowledge (mark the email processed, return 2xx) only after the file
// is stored AND the event is published. Re-processing must be harmless (FT-01).
//
// Tier: assisted. Aman writes the intake logic; this file is only the skeleton.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

type config struct {
	HTTPAddr     string
	KafkaBrokers string
	S3Endpoint   string
	S3Bucket     string
	S3AccessKey  string
	S3SecretKey  string
	IMAPAddr     string
	IMAPUser     string
	IMAPPassword string
	EntityID     string
}

func loadConfig() config {
	return config{
		HTTPAddr:     env("HTTP_ADDR", ":8081"),
		KafkaBrokers: env("KAFKA_BROKERS", "localhost:9092"),
		S3Endpoint:   env("S3_ENDPOINT", "http://localhost:8333"),
		S3Bucket:     env("S3_BUCKET", "phoenix-raw"),
		S3AccessKey:  env("S3_ACCESS_KEY", "phoenix"),
		S3SecretKey:  env("S3_SECRET_KEY", "phoenix-dev-secret"),
		IMAPAddr:     env("IMAP_ADDR", "localhost:3143"),
		EntityID:     env("ENTITY_ID", "ENT-1"),
		IMAPUser:     env("IMAP_USER", "ap"),
		IMAPPassword: env("IMAP_PASSWORD", "ap-dev"),
	}
}

func env(key, fallback string) string {
	if v, ok := os.LookupEnv(key); ok && v != "" {
		return v
	}
	return fallback
}

func newMux(g *gateway) *http.ServeMux {
	mux := http.NewServeMux()
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		writeJSON(w, http.StatusOK, map[string]string{"status": "ok", "service": "ingestion-gateway"})
	})
	// W1-07: POST /v1/einvoices -> store raw JSON (key = sha256) -> publish submission.received.
	mux.HandleFunc("POST /v1/einvoices", g.handleEInvoice)
	return mux
}

func writeJSON(w http.ResponseWriter, status int, body any) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(body)
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	cfg := loadConfig()
	tracing, err := setupTracing(context.Background())
	if err != nil {
		log.Error("tracing setup failed", "err", err)
		os.Exit(1)
	}
	store, err := newRawStore(cfg)
	if err != nil {
		log.Error("object storage setup failed", "err", err)
		os.Exit(1)
	}
	pub, err := newPublisher(cfg)
	if err != nil {
		log.Error("kafka setup failed", "err", err)
		os.Exit(1)
	}
	defer pub.client.Close()
	g := &gateway{store: store, publisher: pub, entityID: cfg.EntityID}
	srv := &http.Server{
		Addr:              cfg.HTTPAddr,
		Handler:           newMux(g),
		ReadHeaderTimeout: 5 * time.Second,
	}

	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()

	// W1-08: start the IMAP poller here, sharing ctx so it stops on shutdown.
	go g.pollInbox(ctx, cfg)

	go func() {
		log.Info("ingestion-gateway listening", "addr", cfg.HTTPAddr, "kafka", cfg.KafkaBrokers, "bucket", cfg.S3Bucket)
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			log.Error("http server failed", "err", err)
			stop()
		}
	}()

	<-ctx.Done()
	shutdownCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := srv.Shutdown(shutdownCtx); err != nil {
		log.Error("shutdown", "err", err)
	}
	if err := tracing.Shutdown(shutdownCtx); err != nil {
		log.Error("tracing shutdown", "err", err)
	}
	log.Info("ingestion-gateway stopped")
}
