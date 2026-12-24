# ingestion-gateway (Go)

Receives invoices: IMAP poll of the AP inbox and an e-invoice webhook. Stores the raw file in object storage (key = sha256) and publishes `submission.received`. Acks only after both succeed. Tier: **assisted**.

```bash
make run-ingestion   # http://localhost:8081/healthz
go test ./...
```

Week 1 stories: W1-07 (webhook), W1-08 (IMAP), W1-10 (trace propagation).
