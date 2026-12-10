# Notes API

A REST API for a personal notes app, built with **FastAPI**, **async SQLAlchemy** and **PostgreSQL** (Supabase, run locally in Docker). Notes can be tagged and paged through with cursors, and every query is scoped to the note's owner, ready for real sign-in.

> **Status: in progress.** I'm building this in stages as part of a structured plan to learn backend engineering, coming from TypeScript, React and React Native. Sign-in is the stage I'm on now: until it's finished, every request acts as one development user, whose id is set in `.env`. The sections below describe what works today. [What's next](#whats-next) lists what I'll build and learn in the coming weeks.

## Highlights

- **Keyset pagination.** `GET /notes` pages with an opaque cursor and a composite index, so page 100 is as fast as page 1 and rows never repeat or go missing.
- **Many-to-many tags.** Tags are created on first use, inside the same transaction as the note, and a note can only use its owner's tags.
- **No accidental N+1 queries.** Relationships raise an error unless they're loaded on purpose, and tags are loaded in one extra query per page.
- **Schema as code.** Alembic migrations own the database schema, and database constraints back up the API's validation.
- **Owner-scoped queries.** Every query filters by owner, so another owner's note behaves exactly like one that doesn't exist (404).
- **Typed and tested.** Strict mypy, Ruff and pytest, run on every push by GitHub Actions.

## Tech stack

| Area | Tools |
|---|---|
| Language | Python 3.14, managed with [uv](https://docs.astral.sh/uv/) |
| Web framework | FastAPI, Pydantic v2 |
| Database | PostgreSQL (Supabase, run locally in Docker), SQLAlchemy 2 (async, psycopg 3), Alembic |
| Auth | Supabase Auth (in progress) |
| Quality | pytest, Ruff, mypy (strict), GitHub Actions |

## Architecture

```mermaid
flowchart LR
    client["Client<br/>(curl, /docs)"] --> api["FastAPI"]
    api -- "async SQLAlchemy" --> db[("PostgreSQL")]
    client -. "sign in (next)" .-> auth["Supabase Auth"]
    api -. "verify tokens (next)" .-> auth
```

1. A request reaches a FastAPI route, whose dependencies supply a database session and the owner's id.
2. For now, the owner's id comes from `DEV_OWNER_ID`. Next, it will come from a verified Supabase access token.
3. Queries run through async SQLAlchemy, and every one filters by that owner.

## API

| Method | Path | What it does |
|---|---|---|
| `GET` | `/notes?limit=&cursor=` | Notes, newest first, one page at a time (`items`, `next_cursor`) |
| `POST` | `/notes` | Create a note, with optional tags (201) |
| `GET` | `/notes/{id}` | One note |
| `PATCH` | `/notes/{id}` | Change the title, body or tags |
| `DELETE` | `/notes/{id}` | Delete a note (204) |

Every error has the same shape, `{"error": {"code": "...", "message": "..."}}`, plus a `fields` list on validation errors. Interactive docs are at `/docs`.

## Security so far

- **Owner-scoped queries:** no query can return or change another owner's rows, and a note you don't own gets a 404, so ids can't be probed.
- **No mass assignment:** request models reject unknown fields, so a client can't set `owner_id` or other server-controlled fields.
- **Validation at both levels:** length limits on titles, bodies and tags are enforced by Pydantic and again by database check constraints.
- **Untrusted cursors:** pagination cursors are length-capped and parsed defensively. A bad one gets a 400, not a 500.
- **Secrets stay out of Git:** local settings live in an untracked `.env`, and `.env.example` documents what's needed.
- **Locked-down CI:** the workflow has read-only permissions, and every third-party action is pinned to a commit SHA.
- **Narrow CORS:** only one allowed origin.
- **Local-only tooling:** the seed script refuses to run against a non-local database, and the local Supabase ports listen on `127.0.0.1` only.

## Running it locally

You need [uv](https://docs.astral.sh/uv/), Docker, `psql` and the [Supabase CLI](https://supabase.com/docs/guides/local-development).

```bash
git clone <this repository>
cd notes-api
uv sync

# One-time: a Docker network whose published ports listen on localhost only.
docker network create -o 'com.docker.network.bridge.host_binding_ipv4=127.0.0.1' local-network
supabase start --network-id local-network

uv run alembic upgrade head
cp .env.example .env
```

Create a user in Supabase Studio (`http://localhost:54323`, under **Authentication**), give them a profile, and set `DEV_OWNER_ID` in `.env` to their id:

```bash
DB_URL=postgresql://postgres:postgres@127.0.0.1:54322/postgres
psql "$DB_URL" -c "insert into profiles (id, display_name) select id, 'alice' from auth.users where email = 'alice@example.com';"
psql "$DB_URL" -Atc "select id from auth.users where email = 'alice@example.com'"
```

Then start the API, and optionally fill it with sample notes:

```bash
uv run --env-file .env fastapi dev
uv run --env-file .env python scripts/seed.py
```

The API runs at `http://127.0.0.1:8000`, with docs at `/docs`.

## Tests

```bash
uv run pytest -m "not db"   # no database needed, the same as CI
uv run pytest               # everything, against the local Supabase database
```

- Database tests are marked `db`. They run against the local Postgres as a dedicated `tester@example.com` user, created in Studio, and clean up after themselves.
- Other tests replace the database and owner with FastAPI's `dependency_overrides`, so they run anywhere.
- CI runs `uv sync --locked`, Ruff (lint and format check), strict mypy and the non-database tests on every push and pull request.

## Project structure

```text
src/notes_api/
  main.py            app set-up: logging middleware, CORS, error handlers
  models.py          Pydantic request and response models
  tables.py          SQLAlchemy tables: profiles, notes, tags, note_tags
  db.py              async engine and session dependency
  owner.py           the owner's id, for scoping queries
  cursor.py          pagination cursors
  routers/notes.py   notes CRUD, tags and pagination
migrations/          Alembic migrations
scripts/
  seed.py            sample data for the local database
  peek_token.py      shows what's inside a Supabase token (decodes it, never verifies it)
tests/               pytest suite
.github/workflows/   CI
```

## What's next

The project is ongoing. Here's what's coming, in order, and what each stage will teach me:

1. **Sign-in:** verifying Supabase Auth access tokens (ES256 JWTs) in FastAPI against Supabase's public keys, giving each user their own data, and checking sessions for sensitive routes.
2. **Permissions and validation:** reviewing ownership checks against the OWASP Top 10 entry on broken access control, plus stricter input limits, request size limits and per-user rate limiting.
3. **Configuration and dependencies:** typed settings with pydantic-settings, dependency auditing with pip-audit and Dependabot, and account deletion through Supabase's admin API, with the user's data removed by cascading deletes.
4. **Row-level security:** Postgres roles, grants and policies as a second layer of isolation inside the database. Then testing them by impersonating users, with pgTAP tests in CI, finding and fixing common silent leaks, and running the API's own queries under row-level security.
5. **Testing and deployment:** async integration tests against a real database, a multi-stage Docker image that runs as a non-root user, and deployment to Google Cloud Run. That includes Secret Manager, migrations on every deploy, and Supabase's connection pooler.
6. **Mobile client:** an Expo (React Native) app with email sign-in, its session kept in encrypted storage, and TypeScript types generated from the API's OpenAPI spec.
7. **Security testing:** attacking my own API the way a real attacker would, then turning each attack into a test. That covers sessions and multi-factor authentication, authorisation attacks, resource limits, SQL injection and server-side request forgery, and configuration review, guided by the OWASP API Security Top 10.
