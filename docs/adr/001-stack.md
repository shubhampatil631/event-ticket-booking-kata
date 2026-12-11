# ADR-001: Stack and Database Choice

## Context
The assessment allows Node.js/TypeScript, Python (Django/FastAPI), or Ruby on Rails, with a real database (PostgreSQL, MongoDB, or SQLite). We also need strict type checking, clean migrations, and row-level locking for concurrent ticket bookings.

## Options
1. **Python 3.12 + FastAPI + SQLAlchemy 2 + Alembic + PostgreSQL**
2. **Node.js + Express + Prisma + PostgreSQL**
3. **Python + FastAPI + SQLite**

## Decision
Use **Python 3.12, FastAPI, SQLAlchemy 2, Alembic, and PostgreSQL 16** (with Pydantic v2, pytest, httpx, ruff, mypy). Use **React + Vite + TypeScript + Tailwind** on the frontend.

## Consequences
- PostgreSQL gives us real `NUMERIC(10,2)` money types, `TIMESTAMPTZ` UTC timestamps, `CHECK` constraints, and `SELECT ... FOR UPDATE` row locking to prevent overselling.
- FastAPI + Pydantic v2 + mypy catch schema and type mismatches early.
- Requires running PostgreSQL (via Docker Compose) for local dev and tests instead of zero-setup SQLite.
