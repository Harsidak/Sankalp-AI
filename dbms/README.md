# Sankalp — Database

SQL for the two MySQL 8 databases behind the project.

| File | Database | Used by |
|---|---|---|
| [`sankalp.sql`](sankalp.sql) | `sankalp` | the web application ([`web/backend`](../web/backend)) |
| [`queries.sql`](queries.sql) | `sankalp` | the reporting queries behind the dashboard and insights pages |
| [`sankalp_java.sql`](sankalp_java.sql) | `sankalp_java` | the console application ([`java`](../java)), with sample data for three users |

Both schema files drop and recreate their database, so they can be run again at any time:

```bash
mysql -u root -p < dbms/sankalp.sql
mysql -u root -p < dbms/sankalp_java.sql
```

## Entity–relationship diagram

The web database. The console database has the same shape with integer keys and without the
token, colour and archive columns.

```mermaid
erDiagram
    users ||--o{ refresh_tokens : "signs in with"
    users ||--o{ checkins : records
    users ||--o{ journal_entries : writes
    users ||--o{ tags : owns
    users ||--o{ habits : tracks
    journal_entries ||--o{ entry_tags : "is tagged by"
    tags ||--o{ entry_tags : "labels"
    habits ||--o{ habit_logs : "is done on"

    users {
        char36 id PK
        varchar email UK
        varchar hashed_password
        varchar full_name
        datetime created_at
        datetime updated_at
    }
    refresh_tokens {
        char36 id PK
        char36 user_id FK
        varchar token_hash UK
        boolean is_revoked
        datetime expires_at
    }
    checkins {
        char36 id PK
        char36 user_id FK
        date checkin_date
        smallint mood_score
        smallint energy_score
        text note
    }
    journal_entries {
        char36 id PK
        char36 user_id FK
        varchar title
        text content
        datetime created_at
    }
    tags {
        char36 id PK
        char36 user_id FK
        varchar name
        varchar color
    }
    entry_tags {
        char36 entry_id PK, FK
        char36 tag_id PK, FK
    }
    habits {
        char36 id PK
        char36 user_id FK
        varchar name
        smallint target_per_week
        boolean is_archived
    }
    habit_logs {
        char36 id PK
        char36 habit_id FK
        date completed_date
    }
```

## Design decisions

**Rules live in the database, not only in application code.** Each of these is enforced by
MySQL, so no client — the web API, the console app or a hand-written query — can break it:

| Rule | Constraint |
|---|---|
| One check-in per user per day | `UNIQUE (user_id, checkin_date)` |
| A habit is done at most once a day | `UNIQUE (habit_id, completed_date)` |
| Tag names are unique per user, not globally | `UNIQUE (user_id, name)` |
| Mood and energy are on a 1–5 scale | `CHECK (mood_score BETWEEN 1 AND 5)` |
| A weekly target is 1–7 days | `CHECK (target_per_week BETWEEN 1 AND 7)` |
| Deleting a user deletes everything they own | `ON DELETE CASCADE` on every foreign key |

**Journal entries and tags are many-to-many.** `entry_tags` resolves the relationship. Its
primary key is the pair `(entry_id, tag_id)`, which identifies the row and also prevents the
same tag being attached twice, so it needs no surrogate id. Deleting a tag removes only its
links; the entries stay.

**Habit completion is the presence of a row.** Marking a habit done inserts a `habit_logs` row
and undoing it deletes the row, instead of updating a boolean per day. Streaks and completion
counts are then plain date queries over that table.

**Check-ins and journal entries are separate tables.** They have different cardinality (at
most one check-in a day, any number of entries) and different columns. One combined table
would need nullable columns and a type flag.

**Normalisation.** Every table is in third normal form: each non-key column depends only on
its table's key. Nothing derived is stored — averages, streaks and counts are computed by
queries when they are needed.

**Indexes.** Every `UNIQUE` constraint is also an index, and its leading column already serves
the common lookups (a user's check-ins or tags, a habit's logs), so no separate index duplicates
it. The extra indexes are
`journal_entries (user_id, created_at)` for the newest-first journal list,
`habits (user_id, is_archived)` for the active-habit list, and `refresh_tokens (user_id)`.

**Keys.** The web database uses UUIDs stored as `CHAR(36)`, since MySQL has no UUID column
type; ids can be created by the application and are not guessable from the URL. The console
database uses `AUTO_INCREMENT` integers, because a person types them into its menus.

**Security.** Passwords are stored as bcrypt hashes in the web database and as SHA-256 hashes
in the console database. Refresh tokens are stored only as SHA-256 hashes, so a leaked
database does not contain usable tokens.

## Queries

[`queries.sql`](queries.sql) contains the analytics the web app runs, as plain SQL against the
demo account:

1. Daily mood trend with missing days kept, using a recursive CTE as a calendar
2. Window averages
3. Check-in streaks with a window function (`ROW_NUMBER`, the "gaps and islands" technique)
4. Habit completions, keeping habits with zero logs through a `LEFT JOIN`
5. Mood on days a habit was kept versus missed, by conditional aggregation over a `LEFT JOIN`
6. Mood by weekday
7. Distribution of mood scores, including scores that never occurred
8. Mood by journal tag, across four tables
9. Tags used together, a self-join on the join table
10. Every row an account owns, which is what the cascade removes on account deletion
