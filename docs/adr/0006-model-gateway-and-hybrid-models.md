# ADR-0006: Model gateway and hybrid model strategy

- Status: Proposed (default chosen 24 Dec; provider choice in week 3 by eval)
- Date: 2026-12-24
- Register: D-018, D-020

## Context
₹0 development cash (D-017); RTX 5070 laptop GPU with 8 GB VRAM and 16 GB RAM today; ₹5–10 per invoice product target.

## Decision
- One in-process model gateway (a library used by extraction-workers and agent-workers) with per-task routing, a fallback chain, retries, and token and ₹ accounting per invoice.
- Backends: free-tier API models for quality-critical work (extraction evals, the agent); a local ~7–8B model through Ollama for development loops and fallback; a local embedding model.
- Which API provider, and OCR + text LLM vs a vision-language model (D-020), are decided in week 3 from the coverage eval set, not guessed.

## Consequences
Any model is a config change. The eval harness compares models on the same set. The local model is not good enough for PDF extraction during an outage (D-023 handles that by queueing, not by falling back).
