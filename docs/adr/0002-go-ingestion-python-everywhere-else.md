# ADR-0002: Go for ingestion, Python everywhere else

- Status: Accepted (delegated to Claude in discovery; Aman must be able to defend it)
- Date: 2026-12-21
- Register: D-021

## Context
Most AI tooling (LangGraph, MCP SDKs, eval tools) is Python-first. Aman's strongest professional evidence is Go. Invoice volume does not need Go for performance.

## Decision
ingestion-gateway in Go; everything else in Python.

## Consequences
Two toolchains. Trace context must cross languages through Kafka headers, which is a concrete OpenTelemetry skill. Keep the Go service small.

## How to explain it in an interview
Not for speed: the volume doesn't need it. Ingestion is stateless, I/O-bound and bursty, which suits Go, and it gave me a real cross-language tracing problem to solve.
