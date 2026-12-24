# Ways of working

A lightweight Agile process for a team of one (D-003), run as if a team and an interviewer were watching.

## Cadence

| When | What | Output |
|---|---|---|
| Monday, 30 min | Sprint planning: pick stories from [backlog.md](backlog.md) into the milestone, size them in hours, stop at 22h | Milestone filled on GitHub |
| Every work session, 5 min | Standup note to yourself: yesterday, today, blocked | One line in the sprint file |
| Sunday, 45 min | Review (demo the sprint goal, record it), retro (keep / change / try), explanation gate | `docs/sprints/sprint-N.md` |

## Board

GitHub Issues with milestones per sprint and labels:
- `tier:core`, `tier:assisted`, `tier:scaffold` (D-004)
- `epic:intake`, `epic:core`, `epic:ai`, `epic:agent`, `epic:hardening`, `epic:scale`, `epic:k8s`, `epic:cloud`
- `type:story`, `type:bug`, `type:spike`, `type:chore`
- `P0` … `P3`

## Ownership tiers (D-004)

| Tier | Who writes it | Examples | Rule |
|---|---|---|---|
| **Core** | Aman, by hand. Claude Code may review, explain and suggest tests, never write the implementation | Unique key + normaliser, insert-or-link, outbox, matching engine, cases state machine, payment state machine, reconciliation, agent's tool boundary | You must be able to rebuild it without notes |
| **Assisted** | Aman writes; Claude Code pairs (reviews diffs, writes tests, fixes small bugs) | Ingestion gateway, consumers, erp-connector, model gateway, eval harness, LangGraph graph | You must explain every line |
| **Scaffold** | Claude Code may write it; Aman reviews | Dockerfiles, Compose, CI, Helm charts, Terraform modules, generator boilerplate, UI layout | You must explain what it does and why |

## Definition of done

A story is done when:
1. Code merged to `main` through a PR, CI green (lint, type check, tests).
2. Tests cover the acceptance criteria; for core tier, the failure path is tested too.
3. Traces and metrics exist for any new network hop.
4. Docs updated: decision register / ADR if a decision changed, README if a command changed.
5. **Explanation gate passed** for core-tier work: explain it out loud without notes in under 3 minutes (record it if you can; it is interview practice).

## Branches and commits

- `main` is protected by habit: work on `feat/W1-03-core-schema` style branches, open a PR even when solo, self-review the diff before merging.
- Conventional commits: `feat(core): …`, `fix(ingestion): …`, `docs: …`, `chore(ci): …`.
- Small PRs: one story per PR.
