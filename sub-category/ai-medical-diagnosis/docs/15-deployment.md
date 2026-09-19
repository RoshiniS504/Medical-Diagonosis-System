# 15. Deployment

## What is actually running

Local Docker Compose only (`docker-compose.yml`): `frontend`, `backend`,
`db` containers on a shared network, Postgres port published to the host
only for local development inspection — never published in the AWS-ready
target below. No cloud account is provisioned as part of this project; the
architecture below is a documented target, not a live deployment (user's
explicit scope decision).

## AWS-ready target architecture (documented, not deployed)

```
Internet
  ↓ HTTPS
AWS Application Load Balancer (ACM-issued TLS cert)
  ↓
Frontend containers (ECS/Fargate service, auto-scaled)
  ↓
Backend containers (ECS/Fargate service, auto-scaled) — same VPC, private subnets
  ↓
RDS PostgreSQL (private subnet, no public route, security group restricted to backend service only)
```

- Secrets (`DATABASE_URL`, `JWT_SECRET`, `ANTHROPIC_API_KEY`) would be
  injected via AWS Secrets Manager / task-definition secrets, never baked
  into the image.
- Static frontend assets could instead be served via S3 + CloudFront; either
  option keeps PostgreSQL unreachable from the public internet (§57).
- Container images are built from `backend/Dockerfile` and
  `frontend/Dockerfile`, the same images used locally, so "works in Compose"
  implies "deployable to ECS" without a second build path.

## Environment configuration (§58)

All required variables are declared in `.env.example` at the project root:
`DATABASE_URL`, `JWT_SECRET`, `MODEL_PATH`, `CONFIDENCE_THRESHOLD_HIGH`,
`CONFIDENCE_THRESHOLD_MODERATE`, `ANTHROPIC_API_KEY`, `CORS_ORIGINS`,
`ENVIRONMENT`, `LOG_LEVEL`, `NEXT_PUBLIC_API_BASE_URL`. `.env` is git-ignored
and never committed.

## Backup & disaster recovery (§56)

Documented target for this academic project (not yet automated):

- **Backup strategy**: `pg_dump` snapshot of the `db` volume.
- **Frequency**: manual/on-demand during development; daily if ever run
  continuously.
- **Retention**: last 7 daily snapshots (target, not yet automated).
- **Recovery process**: restore via `pg_restore` into a fresh `db` container,
  re-point `DATABASE_URL`, restart `backend`.
- **RPO** (target): 24 hours. **RTO** (target): under 1 hour for a local
  restore.
- No enterprise-grade disaster-recovery capability (multi-region failover,
  automated backup verification) is claimed or implemented — this is
  explicitly a documentation-only target per §56's own instruction not to
  overclaim.

## Monitoring (§59, design only until Phase 25)

Planned signals: input feature-completeness distribution, prediction-class
distribution, confidence-label distribution, and simple latency/error-rate
metrics on the prediction endpoint. No automated retraining is triggered by
any of this without human approval — monitoring surfaces drift, it does not
act on it.
