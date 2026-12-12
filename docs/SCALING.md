# Scaling Architecture (10x and 100x)

The current system is a modular monolith (`React SPA -> FastAPI -> PostgreSQL 16`) with atomic SQL updates, `Idempotency-Key` deduplication, and in-process rate limiting. Below is how I would evolve it as traffic grows, along with the trigger, trade-off, and why each piece is intentionally deferred today.

```mermaid
flowchart LR
  SPA[React SPA / CDN] --> LB[Load Balancer]
  LB --> API1[FastAPI Worker 1]
  LB --> API2[FastAPI Worker N]
  API1 --> Redis[(Redis Cache & Rate Limits)]
  API2 --> Redis
  API1 --> Primary[(Postgres Primary)]
  API1 --> Replica[(Postgres Read Replica)]
  Primary --> Outbox[Outbox Worker / Queue]
  Outbox --> Email[Email / Notification Service]
```

## Scaling Playbook

| Capability | Trigger to Introduce | Trade-off | Why Not Built Now |
| --- | --- | --- | --- |
| **PostgreSQL Read Replicas** | Search/list read QPS saturates primary CPU (>70% sustained) | Eventual consistency (replication lag can show stale `seats_available` on the browse page) | Single Postgres primary handles catalog reads + booking writes easily at kata scale |
| **Sharding by `event_id`** | Write TPS on `events`/`bookings` exceeds vertical scaling of one primary | Cross-shard queries (`GET /bookings/me`) require scatter-gather or secondary index service | Premature complexity; single-node Postgres handles thousands of TPS |
| **Queue + Transactional Outbox** | Sending confirmation emails/webhooks synchronously slows `POST /book` p95 | At-least-once delivery requires idempotent consumers and worker monitoring | No external email/payment provider is in scope yet |
| **Waiting Room for Flash Sales** | Viral on-sale spikes (>10k concurrent buyers on one `event_id`) cause DB lock contention | Extra queue UX + token handoff between waiting room and booking API | Atomic `UPDATE` handles normal/moderate contention without queue infrastructure |
| **CDN + Object Storage** | Event posters/banners added; serving media from API wastes compute and bandwidth | Asset invalidation and signed upload URLs | Events currently have no binary image uploads |
| **Redis (Shared Rate Limits & Caching)** | Running >1 API worker makes in-process `InMemoryFixedWindowLimiter` per-instance | Extra stateful dependency to operate and secure; cache invalidation on seat changes | Single-instance in-memory limiter behind `RateLimiterProtocol` keeps local dev zero-dependency |
| **Retries with Backoff & Circuit Breakers** | Integrating external payment gateways or email providers | Risk of retry storms without jitter; circuit-breaker tuning | No outbound HTTP calls exist in the current monolith |
| **SLOs & Alerting** | Production deployment with real users (e.g. `p99 < 300ms`, `5xx < 0.1%`, DB pool saturation) | Alert fatigue if thresholds aren't tuned to real traffic | Structured JSON logs + `/health` + `/ready` already emit the base signals |

## Flash-Sale Path at 100x

```mermaid
sequenceDiagram
  participant U as User
  participant WR as Waiting Room / Redis
  participant API as FastAPI
  participant DB as Postgres Shard (event_id)
  participant Q as Outbox + Worker

  U->>WR: Request slot
  WR-->>U: Short-lived admission token
  U->>API: POST /api/events/:id/book (Idempotency-Key)
  API->>DB: BEGIN; UPDATE events ... WHERE seats >= n; INSERT booking + outbox; COMMIT
  DB-->>API: Confirmed
  API-->>U: 201 Created
  Q->>DB: Poll/stream outbox
  Q-->>U: Async confirmation email
```
