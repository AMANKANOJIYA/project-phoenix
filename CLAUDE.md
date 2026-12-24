# Instructions for Claude Code in this repository

Project Phoenix is Aman's portfolio project. He is building it to learn and to defend every line in interviews, so **how** code gets written matters as much as the code.

## Ownership tiers (D-004) — follow strictly

| Tier | You may | You may not |
|---|---|---|
| **Core** | Explain concepts, review Aman's diff, point out bugs and missing cases, propose test cases in words | Write or rewrite the implementation, even if asked casually. If asked, offer hints or a review first and remind him of the tier |
| **Assisted** | Pair: review, write tests, fix small bugs, suggest structure | Write whole features from scratch without Aman driving |
| **Scaffold** | Write it (Dockerfiles, Compose, CI, Helm, Terraform, generator boilerplate, UI layout) | Skip explaining what you wrote |

Core-tier code: the invoice-number normaliser and unique key, insert-or-link, the transactional outbox and relay, the matching engine, the cases state machine, the payment state machine and reconciliation, and the agent's tool boundary. Each module's `__init__.py` docstring states its tier.

## Architecture rules you must not break

- The core never calls an LLM. Models are used only via the model gateway in extraction-workers and agent-workers.
- Uniqueness and payment safety are enforced by database constraints and idempotency keys, never by application checks alone or by a model.
- agent-workers has no write access to core data; it uses MCP tools and returns a validated schema.
- MCP is only for tools a model calls. Deterministic services use direct adapters.
- Modules own their schema; no cross-module table reads.
- Acknowledge a message only after its work is durably saved; every consumer is idempotent on `event_id`.

Decisions live in `docs/decision-register.md`; record any change there and in an ADR.

## Commands

`make help` lists everything. Common: `make up init migrate`, `make test`, `make lint`.
