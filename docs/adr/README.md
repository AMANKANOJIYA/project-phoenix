# Architecture decision records

One file per significant decision, numbered in order. Template: [0000-template.md](0000-template.md). The [decision register](../decision-register.md) is the index of every decision, including small ones without an ADR.

| ADR | Title | Register | Status |
|---|---|---|---|
| [0001](0001-modular-monolith-core-with-satellites.md) | Modular-monolith core with satellite services | D-022 | Accepted |
| [0002](0002-go-ingestion-python-everywhere-else.md) | Go for ingestion, Python everywhere else | D-021 | Accepted |
| [0003](0003-duplicate-guarantee-in-the-database.md) | Duplicate guarantee in the database | D-012, D-014 | Accepted |
| [0004](0004-one-bounded-read-only-agent.md) | One bounded, read-only agent; MCP only for the agent | D-011, D-024, D-026, D-027 | Accepted |
| [0005](0005-kafka-as-broker.md) | Kafka as the message broker | D-013 | Proposed (default, 24 Dec) |
| [0006](0006-model-gateway-and-hybrid-models.md) | Model gateway and hybrid model strategy | D-018 | Proposed (default, 24 Dec) |
| [0007](0007-payment-state-machine.md) | Payment state machine with OUTCOME_UNKNOWN | D-028 | Accepted |
