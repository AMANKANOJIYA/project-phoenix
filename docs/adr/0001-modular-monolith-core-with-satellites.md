# ADR-0001: Modular-monolith core with satellite services

- Status: Accepted
- Date: 2026-12-21
- Register: D-022

## Context
The brief asks for a scalable, loosely coupled system. The team is one person. The core guarantees (no duplicate invoice, one live payment per invoice) need a single database transaction.

## Options considered
| Option | For | Against |
|---|---|---|
| Many microservices (one per module) | Looks "scalable" | Breaks D-012's transaction; distributed coordination; shared DB would make it a distributed monolith |
| One monolith | Simplest | No failure isolation for LLM work; no security boundary for the agent |
| **Deterministic modular core + satellites with a named reason each** | One transaction boundary for guarantees; each split pays for itself | Event contracts, correlation ids, idempotent consumers, more containers |

## Decision
The core (no LLM) is a modular monolith run as core-api and core-workers, one Postgres schema per module. Satellites exist only with a reason: ingestion-gateway (language, bursty I/O), extraction-workers (resource profile, isolation), agent-workers (security), knowledge-indexer (batch compute), erp-connector (anti-corruption layer), three MCP servers (least privilege), frontend (stack). Notifications is extracted in week 6 as a strangler exercise.

## Consequences
Contract tests per event, correlation ids across services, idempotent consumers everywhere, and a real RAM budget locally.

## How to explain it in an interview
I split where there was a reason I could state in a sentence, and kept everything that shares a guarantee in one transaction. In week 6 I extracted one module when it had a reason to scale and release on its own.
