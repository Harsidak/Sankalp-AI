# SankalpAI

A mental-wellness companion. You check in your mood and energy each day, keep a tagged journal
and track small habits; SankalpAI then shows which habits and weekdays go with your better days.

![SankalpAI home page](web/screenshots/landing.webp)

## Repository

The project is built three ways, one per folder:

| Folder | What it is | Built with |
|---|---|---|
| [`web/`](web) | The full web application: a single-page frontend and a REST API | React 19, Vite, FastAPI, SQLAlchemy |
| [`java/`](java) | A console version of the same tracker | Java 17, JDBC |
| [`dbms/`](dbms) | Schemas, ER diagram and reporting queries for both databases | MySQL 8 |

Each folder has its own README with the design and the setup steps.

```
Sankalp-AI/
├── web/
│   ├── backend/         FastAPI app: routers, services, models, tests
│   ├── frontend/        React app: pages, components, hooks, API client
│   └── screenshots/
├── java/
│   ├── src/             Main menu, DAO, model and utility classes
│   └── lib/             MySQL JDBC driver
└── dbms/
    ├── sankalp.sql      schema of the web app's database
    ├── sankalp_java.sql schema and sample data of the console app's database
    └── queries.sql      the dashboard and insights queries in plain SQL
```

## Features

- Daily mood and energy check-in, one per day, with streaks
- Journal with many-to-many tags, search and filters
- Habit tracking with a two-week grid, streaks and weekly targets
- Dashboard: mood trend, habit completion and most-used tags
- Insights: mood on days a habit was kept versus missed, by weekday and by tag
- A streamed AI reflection on what the person writes, with server-side safety rules
- Account export to JSON and account deletion that cascades through every table

## Quick start

```bash
# 1. Databases
mysql -u root -p < dbms/sankalp.sql
mysql -u root -p < dbms/sankalp_java.sql

# 2. Web app, in two terminals (set up web/backend/.env first, see web/README.md)
cd web/backend  && pip install -r requirements-dev.txt && python -m app.scripts.seed && uvicorn app.main:app --port 8000
cd web/frontend && npm install && npm run dev        # then open http://localhost:5173

# 3. Console app: copy java/db.properties.example to java/db.properties first
java/run.bat                                         # macOS/Linux: java/run.sh
```

Demo account for both apps: **demo@sankalp.app / demo1234**.

## Tests

```bash
cd web/backend && pytest
cd web/frontend && npm run lint && npm run build
```
