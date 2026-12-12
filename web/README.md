# Sankalp — Web Application

A React single-page app and a FastAPI backend over MySQL. People check in their mood and
energy each day, keep a tagged journal, track habits, and see which of their habits and
weekdays go with better days.

![Dashboard](screenshots/dashboard.webp)

| Insights | Daily check-in |
|---|---|
| ![Insights](screenshots/insights.webp) | ![Check-in](screenshots/checkin.webp) |
| **Journal** | **Habits** |
| ![Journal](screenshots/journal.webp) | ![Habits](screenshots/habits.webp) |

## Features

- **Accounts** — registration, login, JWT access tokens with rotating refresh tokens, profile,
  password change, a full JSON export, and account deletion.
- **Daily check-in** — mood and energy on a 1–5 scale, for today or any past day, with a
  35-day calendar strip and streaks.
- **Journal** — entries with any number of tags, search over title and text, tag filters and
  pagination.
- **Habits** — a two-week grid to tick days off, current and longest streaks, weekly targets,
  archiving.
- **Dashboard** — mood and energy trend over 7, 30 or 90 days, habit completion rings and the
  most-used tags.
- **Insights** — average mood on days each habit was kept versus missed, mood by weekday and by
  journal tag, and a one-line summary of the strongest pattern. It stays silent when the data
  is too thin to mean anything.
- **Reflect** — a short, streamed reply from an AI companion, with safety rules kept on the
  server.
- Light and dark themes, responsive layout, and per-page titles and SEO metadata.

## Architecture

```
React (Vite) ──HTTP/JSON──► FastAPI routers ─► services ─► SQLAlchemy (async) ─► MySQL
   pages, hooks,              validation and      business logic     models          schema in
   axios client               authentication      and SQL queries                    dbms/sankalp.sql
```

**Backend** ([`backend/app`](backend/app))

- `routers/` handle HTTP only; `services/` hold the logic and all database access.
- Every response uses one envelope: `{ "success": true, "data": … }`, and errors are
  `{ "success": false, "error": { "code", "message" } }`.
- The dashboard and insights numbers are computed by SQL aggregate queries, not in Python.
  The same queries are written out as plain SQL in [`dbms/queries.sql`](../dbms/queries.sql).
- Rules such as one check-in per day are database constraints; see [`dbms/`](../dbms).
- Passwords are hashed with bcrypt. Refresh tokens rotate on each use and are stored only as
  SHA-256 hashes. Login and registration are rate limited per client.

**Frontend** ([`frontend/src`](frontend/src))

- `api/` wraps axios. On a `401` it refreshes the access token once and retries the request;
  parallel requests share a single refresh.
- `context/` holds authentication and theme state; `routes/` guards the signed-in pages.
- The charts are hand-written SVG, without a chart library.

## Running locally

Requirements: Python 3.12, Node.js 20.19 or newer, MySQL 8.

**1. Database**

```bash
mysql -u root -p < dbms/sankalp.sql
```

**2. Backend** (from `web/backend`)

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env              # then set DATABASE_URL and JWT_SECRET_KEY
python -m app.scripts.seed        # demo account with 60 days of history
uvicorn app.main:app --reload --port 8000
```

The API documentation is served at http://localhost:8000/docs.

**3. Frontend** (from `web/frontend`)

```bash
npm install
npm run dev
```

Open http://localhost:5173 and sign in with **demo@sankalp.app / demo1234**, or use the
"Use the demo account" button on the sign-in page.

## Configuration

Backend variables (`web/backend/.env`, see [`.env.example`](backend/.env.example)):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | `mysql+aiomysql://user:password@host:3306/sankalp` |
| `JWT_SECRET_KEY` | secret used to sign tokens; use a long random value |
| `ACCESS_TOKEN_EXPIRE_MINUTES`, `REFRESH_TOKEN_EXPIRE_DAYS` | token lifetimes |
| `CORS_ORIGINS` | comma-separated origins allowed to call the API |
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | any OpenAI-compatible chat API, for the Reflect page |

Frontend variable (`web/frontend/.env`): `VITE_API_BASE_URL` — empty in development, because
Vite forwards `/api` to the backend; in production, the backend's public URL.

## Tests and checks

```bash
cd web/backend && pytest          # 72 tests on an in-memory SQLite database
cd web/frontend && npm run lint && npm run build
```

The tests cover the API end to end, the services, the insights SQL, the cascading deletes and
a check that `dbms/sankalp.sql` matches the SQLAlchemy models column for column.

## Deployment

The frontend is a static build that suits **Vercel**. The API and MySQL need a host that runs
containers and databases, such as **Railway**.

**API and database on Railway**

1. Create a project from this repository and set the service's root directory to `web/backend`;
   it builds from the `Dockerfile`.
2. Add a MySQL database to the project.
3. Set the service variables:
   - `DATABASE_URL` = `mysql+aiomysql://${{MySQL.MYSQLUSER}}:${{MySQL.MYSQLPASSWORD}}@${{MySQL.MYSQLHOST}}:${{MySQL.MYSQLPORT}}/${{MySQL.MYSQLDATABASE}}`
   - `JWT_SECRET_KEY` = a long random string
   - `CORS_ORIGINS` = the Vercel address, for example `https://sankalp-ai.vercel.app`
   - `LLM_API_KEY` (and `LLM_BASE_URL`, `LLM_MODEL` if not using the defaults)
4. Generate a public domain for the service. The tables are created on first start.
5. Load the demo account once from the service shell (`railway ssh`): `python -m app.scripts.seed`.

**Frontend on Vercel**

1. Import the repository and set the root directory to `web/frontend`; Vite is detected.
2. Set `VITE_API_BASE_URL` to the Railway address, then deploy.

[`vercel.json`](frontend/vercel.json) sends every route to the single-page app. The build
writes `robots.txt`, `sitemap.xml` and the canonical and Open Graph URLs from the production
domain Vercel provides, or from a `SITE_URL` variable if it is set.
