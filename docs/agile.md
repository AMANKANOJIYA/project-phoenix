# Ways of working

A lightweight Agile process for a team of one (D-003), run as if a team and an interviewer were watching.

## Cadence

| When | What | Output |
|---|---|---|
| Monday, 30 min | Sprint planning: pick stories from [backlog.md](backlog.md) into the milestone, size them in hours, stop at 22h | Milestone filled on GitHub |
| Every work session, 5 min | Standup note to yourself: yesterday, today, blocked | One line in the sprint file |
| Sunday, 45 min | Review (demo the sprint goal, record it), retro (keep / change / try), explanation gate | `docs/sprints/sprint-N.md` |

## GitHub Projects board

One user-owned project, **Phoenix**, linked to this repository. `scripts/setup-github.sh` creates it, with the fields, labels, milestones and week-1 issues.

| Field | Type | Values |
|---|---|---|
| Status | Single select | Backlog, Ready, In progress, In review, Done |
| Iteration | Iteration | Weekly, starting 2026-12-28; one per sprint |
| Estimate | Number | Hours |
| Tier | Single select | Core, Assisted, Scaffold (D-004) |
| Service | Single select | ingestion-gateway, extraction-workers, core, agent-workers, knowledge-indexer, erp-connector, mcp, frontend, platform (CI, Compose, docs, simulators, generator) |

| View | Layout | Shows |
|---|---|---|
| Sprint board | Board by Status | Current iteration only |
| Backlog by epic | Table grouped by parent issue | Everything not Done |
| Roadmap | Roadmap by Iteration | All sprints |

**Epics** are parent issues (E1 to E8 in [backlog.md](backlog.md)); their stories are sub-issues, so progress rolls up to the epic.

Milestones: one per sprint, `Sprint 1` to `Sprint 8`, due on the sprint's Sunday. Labels:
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

## Branching and releases

Trunk-based development (D-033).

**Branches**
- `main` is protected and always deployable. Every change arrives through a PR, even solo; self-review the diff before merging.
- Branches are short-lived (a day or two) and named `<type>/<issue#>-<slug>`, for example `feat/12-core-schema`.
- One story per PR, squash merged, so `main` has one commit per story and a linear history.
- The one required check is `ci-ok`. It passes when every CI job passed or was skipped by path filtering. No approval is required, because GitHub does not let you approve your own PR.

**Commits**
- Conventional commits: `feat(core): …`, `fix(ingestion): …`, `docs: …`, `chore(ci): …`. The PR title follows the same format, so the squashed commit can use it.

**Releases**
- Each service is released on its own with a tag `<service>/vX.Y.Z`, for example `ingestion-gateway/v0.1.0`.

| GitHub Environment | Deployed from | Approval |
|---|---|---|
| `staging` | every merge to `main`, automatically | none |
| `prod` | a release tag | manual |

The environments and deploy workflows do not exist yet; they arrive with the deployment work in weeks 7–8 (D-005).
