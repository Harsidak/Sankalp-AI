# Sankalp — Console Application (Java)

A menu-driven mood and habit tracker for the terminal, written in plain Java with no
framework. It stores its data in MySQL through JDBC.

Course: Programming in Java (25CSE0202).

## Problem

People who try to build healthy routines rarely see *why* a day went well or badly: moods,
habits and thoughts end up scattered across notes apps and memory. Sankalp keeps a daily
mood and energy check-in, daily habits and a tagged journal in one place, and reports simple
patterns, such as the average mood on the days a habit was done.

## Features

| Area | What it does |
|---|---|
| Accounts | Register and log in; passwords are stored only as SHA-256 hashes |
| Check-ins | One mood and energy rating (1–5) per day; saving again the same day updates it |
| CSV import | Loads past check-ins from a `date,mood,energy,note` file |
| Habits | Add, delete, tick or untick for today, with the current streak in days |
| Journal | Write, search, read and delete entries, each with any number of tags |
| Export | Writes every journal entry to `journal_export.txt` |
| Tags | Lists tags with how many entries use each one, and deletes them |
| Report | 30-day averages, average mood on the days each habit was done, entries this month |

## Design

```
Keyboard ─► Input ─► Main (menus) ─► DAO classes ─► JDBC ─► MySQL (sankalp_java)
                                          │
                                          └─► returns model objects (User, CheckIn, Habit, Tag, JournalEntry)
```

`Main` never contains SQL and the DAO classes never read the keyboard.

```
src/
  Main.java              menus and program flow
  com/model/             Showable, Entity and the five data classes
  com/dao/               one class per table group; all SQL lives here
  com/util/              Db (connection), Input (keyboard), AppException
lib/                     MySQL Connector/J (the JDBC driver)
```

The database is created by [`../dbms/sankalp_java.sql`](../dbms/sankalp_java.sql): seven tables
and sample data for three users. `users` has many `checkins`, `habits`, `journal` entries and
`tags`; `habits` has many `habit_logs`; `journal` and `tags` are many-to-many through
`journal_tags`. Every foreign key uses `ON DELETE CASCADE`.

## Java concepts used

| Concept | Where |
|---|---|
| Interface, abstract class, inheritance, polymorphism | `Showable`, `Entity`, and each model's `show()` |
| Encapsulation | private, mostly `final` fields set through constructors |
| Collections and generics | `ArrayList<Habit>`, `ArrayList<JournalEntry>`, … |
| Exception handling | the custom `AppException`, plus `SQLException` and `IOException`, handled in `Main` |
| try-with-resources | every `PreparedStatement`, `ResultSet`, reader and writer is closed automatically |
| JDBC | `Connection`, `PreparedStatement` (no SQL is built from user input), `ResultSet`, generated keys |
| File I/O | `BufferedReader` for CSV import, `BufferedWriter` for export, `Properties` for the configuration |
| Packages | `com.model`, `com.dao`, `com.util` |

## Running it

Requirements: JDK 17 or newer and MySQL 8.

1. Create the database (this also resets it):

   ```bash
   mysql -u root -p < ../dbms/sankalp_java.sql
   ```

2. Copy `db.properties.example` to `db.properties` and set your MySQL password.
   `db.properties` is ignored by git, so the password never reaches the repository.

3. Compile and start: `run.bat` on Windows, `./run.sh` on macOS or Linux.

4. Log in as `demo@sankalp.app` / `demo1234`, or register a new account. Option 3 can import
   [`sample_checkins.csv`](sample_checkins.csv).

The other sample accounts are `priya@sankalp.app` / `priya1234` and `rahul@sankalp.app` / `rahul1234`.
