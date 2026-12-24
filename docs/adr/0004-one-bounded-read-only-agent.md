# ADR-0004: One bounded, read-only agent; MCP only for the agent

- Status: Accepted
- Date: 2026-12-21
- Register: D-011, D-024, D-026, D-027

## Context
Agents read untrusted vendor text that can contain prompt injection. Money, tax and records must not depend on a model.

## Decision
- Only the internal investigation is autonomous. Extraction, reply parsing and drafting are AI-assisted with validators. Payment release, IMS rejection and disputed outcomes are human.
- The case lifecycle is a plain state machine in the core; LangGraph is used only for the agent's reasoning loop.
- agent-workers has no write access to core data. Case context arrives in the job; knowledge access is read-only; tools are MCP servers; output is a validated schema.
- MCP is used only for tools a model calls. Deterministic services use direct adapters.

## Consequences
If the agent is compromised, the worst it can do is write a bad report. Vendor email sending goes through a human approval and then email-mcp.

## How to explain it in an interview
Safety comes from the architecture, not the prompt. The agent can't approve anything because it has no tool that writes, and a case closes only when a matching credit-note document arrives.
