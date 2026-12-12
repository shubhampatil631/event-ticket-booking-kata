# Working Rules & Conventions

## Hard rules
1. Fresh git repo, first commit dated now. Never backdate, rewrite, or squash history.
2. Strict TDD for backend behaviour: commit a failing test first (run it, confirm it fails for the right reason), then the minimal code to pass, then a refactor commit when it is worth it.
3. Every commit body says in plain words what was done and what was decided or changed.
4. Never fabricate results: no invented test output, coverage numbers, screenshots, or history. Only report what you actually ran.
5. Do not copy code from other repos or earlier Incubyte katas.
6. Stack: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL (real DB, never in-memory/SQLite), Pydantic v2, pytest + pytest-cov + httpx, ruff, mypy. Frontend: React + Vite + TypeScript + Tailwind, React Router, Vitest + React Testing Library, Playwright for one smoke test. Docker + docker-compose, GitHub Actions CI.
7. Quality with pragmatism. Do not over-engineer. Build what the assessment asks plus the few system-design extras listed. Everything else goes in docs as a roadmap.

## Human style
Write everything the way a careful, experienced developer would, not like generated output.

Code:
- Comments explain WHY, never restate WHAT. No docstring on trivial functions. No banner comments, no "Step 1/Step 2" comments, no TODO spam.
- Natural, specific names. No "Manager/Helper/Handler/Util" soup. Small functions. No speculative abstractions or unused parameters.
- Do not add error handling or config for situations that cannot happen.

Commits:
- Short imperative subject, lowercase after the type prefix (e.g. `test: reject booking when tickets exceed seats`, `feat: ...`, `refactor: ...`, `fix: ...`).
- Small, focused commits (one behaviour each). Body only when the why is not obvious. No emoji. No "comprehensive", "robust", "seamless", "leverage", "enhance".
- If a real mistake gets caught and fixed, commit it as a real fix with an honest message. Do not invent mistakes.

Docs and README:
- First person, plain sentences, concrete numbers from real runs. Short paragraphs. State trade-offs and limitations openly. No marketing tone, no emoji headers, no filler intro.

UI:
- Distinctive, calm, well-spaced design with a deliberate palette and type pairing. Avoid the generic purple-gradient template look. Real empty states, helpful error text, sensible microcopy.

Honesty:
- Human style is about quality and voice. It is NOT about hiding AI. The "My AI Usage" section and the `prompts/` folder stay complete and truthful.

## Commit format
```text
<type>: <short imperative lowercase subject>

Plain-language body explaining what was done and what was decided or changed.
```

## Part checklist
- [x] Part 0: Context, rules, working style, repo initialization
- [x] Part 1: Spec, ADRs, backend scaffold, Postgres test harness, /health walking skeleton
- [x] Part 2: Authentication, JWT guards, central error format, admin seed CLI
- [x] Part 3: Events CRUD, search, offset pagination, search indexes migration
- [x] Part 4: Bookings, cancellation, add-seats, price snapshot, strict integer validation
- [x] Part 5: Concurrency locking, idempotency keys, rate limiting, operability, 50k-row benchmark
- [x] Part 6: Frontend Part A (auth pages, events dashboard, URL search, booking modal)
- [x] Part 7: Frontend Part B (My Bookings, Admin Console, 404, 401 handling, Playwright E2E)
- [x] Part 8: Documentation (README, SCALING.md, ADR review, SPEC traceability)
- [x] Part 9: Final audit, Playwright E2E + screenshots, prompts/README.md, INTERVIEW_PREP.md
- [ ] Part 10: Pending

## End-of-part gate
After each part passes its gate:
1. Update `docs/PROGRESS.md` with commits, changes, and verified checks.
2. Run:
```bash
git status        # nothing uncommitted should be left
git log --oneline -5
git push origin main
```
