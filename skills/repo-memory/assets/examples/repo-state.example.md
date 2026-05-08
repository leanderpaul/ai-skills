# Repo State

> Compact agent memory. Read this before scanning the repo. Verify freshness before relying on it.

## Freshness

<!-- script-managed: refresh_repo_memory.py overwrites this section -->
- Last updated: 2026-05-08T14:32:11+00:00
- Root: /Users/dev/work/payments-api
- Git head: a1b2c3d
- Git branch: feature/refund-webhook
- Dirty files: 3
- Dirty fingerprint: 4e9a1c8b7d6f2a35
- Deleted files: 0
- Scan: 412 files scanned

## Repo Purpose

<!-- preserved across refreshes; safe to edit -->
- Public-facing payments API. Handles charge, refund, and webhook delivery for merchant integrations.
- Owned by the Payments team. Stripe is the only upstream processor today; Adyen integration is on the 2026 H2 roadmap.

## Stack And Tools

<!-- script-managed: refresh_repo_memory.py overwrites this section -->
- Node/JavaScript package manifest
- pnpm lockfile
- TypeScript config
- Docker Compose config
- common extensions: .ts (218), .json (37), .md (14), .yml (9), .sql (8)

## Commands

<!-- script-managed: refresh_repo_memory.py overwrites this section -->
- `pnpm run build` from package.json
- `pnpm run dev` from package.json
- `pnpm run lint` from package.json
- `pnpm run test` from package.json
- `pnpm run test:integration` from package.json
- `pnpm run typecheck` from package.json

## Directory Map

<!-- script-managed: refresh_repo_memory.py overwrites this section -->
- src/ (184 files)
- test/ (97 files)
- migrations/ (22 files)
- scripts/ (11 files)
- docs/ (6 files)
- root files: .env.example, .gitignore, CLAUDE.md, README.md, docker-compose.yml, package.json, pnpm-lock.yaml, tsconfig.json

## Key Files

<!-- script-managed: refresh_repo_memory.py overwrites this section -->
- CLAUDE.md
- README.md
- docker-compose.yml (Docker Compose config)
- package.json (Node/JavaScript package manifest)
- pnpm-lock.yaml (pnpm lockfile)
- src/index.ts
- tsconfig.json (TypeScript config)

## Architecture And Conventions

<!-- preserved across refreshes; safe to edit -->
- Hexagonal layout: `src/domain` is pure; `src/adapters/{http,db,stripe}` wraps I/O. Never import adapters from domain.
- All money is `bigint` cents — never `number`. The `Money` type lives at `src/domain/money.ts`.
- Webhook handlers must be idempotent on `(provider_id, event_id)`; see `src/adapters/stripe/idempotency.ts`.
- Migrations are forward-only. Never edit a merged migration file — add a new one.

## Current Work

<!-- preserved across refreshes; safe to edit -->
- Adding `refund.failed` webhook handling. Stripe sends this when async ACH refunds bounce 1–3 business days post-issue.
- Schema change in migration `0042_refund_failure_reason.sql` adds `refund.failure_reason` and `failure_code`.
- Frontend hand-off blocked on confirming the `failure_code` enum values with the dashboard team (slack DM with @maria, 2026-05-07).

## Known Issues

<!-- preserved across refreshes; safe to edit -->
- `pnpm run test:integration` is flaky on CI when Postgres container is cold-started — passes on rerun. Tracked in INFRA-2210.
- Stripe webhook signature check uses raw body; ensure any new middleware does not parse JSON before the verifier runs.

## Recently Touched

<!-- script-managed: refresh_repo_memory.py overwrites this section -->
-  M src/adapters/stripe/webhooks/refund.ts
-  M src/domain/refund.ts
- ?? migrations/0042_refund_failure_reason.sql

## Manual Notes

<!-- preserved across refreshes; safe to edit -->
- Production Stripe account uses restricted keys; local dev uses test mode keys from 1Password vault "Payments-Dev".
- The `legacy_refunds` table is read-only; do not write to it. New refund records go in `refunds` only.
