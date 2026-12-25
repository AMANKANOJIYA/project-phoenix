# Local environment

Everything runs in Docker (D-019). The base stack is sized to fit a 16 GB machine; the heavier pieces are opt-in profiles.

## Prerequisites

| Tool | Version | Notes |
|---|---|---|
| Docker | Desktop or Engine with Compose v2 | On Windows use WSL2 and keep the repo inside the WSL filesystem (`~/code`), not `C:\` |
| Go | 1.27+ | ingestion-gateway |
| Python | 3.13 via [uv](https://docs.astral.sh/uv/) | `uv` installs Python for you |
| Node | 22 LTS + pnpm | From Sprint 4 (frontend) |
| make, git | any | |

## First run

```bash
git clone git@github.com:AMANKANOJIYA/project-phoenix.git && cd project-phoenix
make setup          # .env + Python and Go dependencies
make up             # infrastructure, waits until healthy
make init           # Kafka topics + object storage bucket
make test           # Go and Python tests
make run-core       # http://localhost:8000/healthz and /readyz
make run-ingestion  # http://localhost:8081/healthz
```

## What runs where

| Service | URL / port | Login (dev only) |
|---|---|---|
| Postgres + pgvector | `localhost:5432`, DBs `phoenix`, `phoenix_test` | phoenix / phoenix-dev |
| Kafka (KRaft) | `localhost:9092` (containers use `kafka:19092`) | none |
| SeaweedFS S3 | `http://localhost:8333`, bucket `phoenix-raw` | phoenix / phoenix-dev-secret |
| GreenMail | IMAP `localhost:3143`, SMTP `localhost:3025`, API `http://localhost:8025` | ap / ap-dev (AP inbox), vendor / vendor-dev |
| Grafana LGTM | `http://localhost:3000`, OTLP `4317` / `4318` | admin / admin |
| Ollama (`make up-ai`) | `http://localhost:11434` | none |
| core-api | `http://localhost:8000` | |
| ingestion-gateway | `http://localhost:8081` | |

## Memory budget

Container limits in the compose file: Postgres 512 MB, Kafka 1 GB, SeaweedFS 512 MB, GreenMail 384 MB, LGTM 1.5 GB, so about **4 GB** for the base stack. Give Docker Desktop / WSL2 at least 6 GB. Record what you actually see in W1-01:

| Machine | Profile | RAM used | Date |
|---|---|---|---|
| Windows + WSL2, Ryzen 9 8940HX, 16 GB RAM | base | 1.34 GB (WSL VM limit 7.19 GB) | 2026-12-25 |

The WSL VM gets about half of physical RAM by default. Before enabling the `erpnext` or `ai` profiles, raise it in `%UserProfile%\.wslconfig` (`[wsl2]` → `memory=11GB`), then run `wsl --shutdown`.

Run the services you are working on with `make run-*` on the host, and the rest in containers.

## Heavier pieces

- **Local model** (`make up-ai`): start with a ~7–8B instruct model quantised to fit 8 GB VRAM, plus a small embedding model. Pull models with `docker compose -f deploy/compose/docker-compose.yml exec ollama ollama pull <model>`. Pick the exact models in Sprint 3 by eval.
- **ERPNext** (Sprint 2): use the official `frappe_docker` repository's single-machine compose (`pwd.yml`) in a separate folder, on its own ports. It is heavy (several GB); stop LGTM while you seed it if memory is tight. erp-connector talks to its REST API with an API key you create in ERPNext.

## Windows today, Mac later

The stack is the same on both. If you move to a Mac (24 GB+ recommended), images must have arm64 builds; all images here publish multi-arch builds, and ERPNext's needs checking (research item 8).
