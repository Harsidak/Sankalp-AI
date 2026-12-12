-- Database for the web application (web/backend).
-- Run: mysql -u root -p < dbms/sankalp.sql
-- Drops and recreates the database, so every existing row is lost.

DROP DATABASE IF EXISTS sankalp;
CREATE DATABASE sankalp CHARACTER SET utf8mb4;
USE sankalp;

-- Primary keys are UUIDs stored as CHAR(36). Timestamps are stored in UTC.

CREATE TABLE users (
    id              CHAR(36)     NOT NULL,
    email           VARCHAR(255) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255),
    created_at      DATETIME     NOT NULL,
    updated_at      DATETIME     NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (email)
) ENGINE = InnoDB;

CREATE TABLE refresh_tokens (
    id         CHAR(36)    NOT NULL,
    user_id    CHAR(36)    NOT NULL,
    token_hash VARCHAR(64) NOT NULL,
    is_revoked BOOLEAN     NOT NULL,
    expires_at DATETIME    NOT NULL,
    created_at DATETIME    NOT NULL,
    PRIMARY KEY (id),
    UNIQUE (token_hash),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id);

CREATE TABLE checkins (
    id           CHAR(36) NOT NULL,
    user_id      CHAR(36) NOT NULL,
    checkin_date DATE     NOT NULL,
    mood_score   SMALLINT NOT NULL,
    energy_score SMALLINT NOT NULL,
    note         TEXT,
    created_at   DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_checkins_user_date UNIQUE (user_id, checkin_date),
    CONSTRAINT ck_checkins_mood CHECK (mood_score BETWEEN 1 AND 5),
    CONSTRAINT ck_checkins_energy CHECK (energy_score BETWEEN 1 AND 5),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE journal_entries (
    id         CHAR(36)     NOT NULL,
    user_id    CHAR(36)     NOT NULL,
    title      VARCHAR(255) NOT NULL,
    content    TEXT         NOT NULL,
    created_at DATETIME     NOT NULL,
    updated_at DATETIME     NOT NULL,
    PRIMARY KEY (id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE INDEX ix_journal_user_created ON journal_entries (user_id, created_at);

CREATE TABLE tags (
    id         CHAR(36)    NOT NULL,
    user_id    CHAR(36)    NOT NULL,
    name       VARCHAR(50) NOT NULL,
    color      VARCHAR(7)  NOT NULL,
    created_at DATETIME    NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_tags_user_name UNIQUE (user_id, name),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

-- Resolves the journal_entries <-> tags many-to-many; the pair is the key.
CREATE TABLE entry_tags (
    entry_id CHAR(36) NOT NULL,
    tag_id   CHAR(36) NOT NULL,
    PRIMARY KEY (entry_id, tag_id),
    FOREIGN KEY (entry_id) REFERENCES journal_entries (id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE TABLE habits (
    id              CHAR(36)     NOT NULL,
    user_id         CHAR(36)     NOT NULL,
    name            VARCHAR(100) NOT NULL,
    icon            VARCHAR(50),
    color           VARCHAR(7)   NOT NULL,
    target_per_week SMALLINT     NOT NULL,
    is_archived     BOOLEAN      NOT NULL,
    created_at      DATETIME     NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT ck_habits_target CHECK (target_per_week BETWEEN 1 AND 7),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE = InnoDB;

CREATE INDEX ix_habits_user_archived ON habits (user_id, is_archived);

-- A row means the habit was done that day; un-ticking deletes the row.
CREATE TABLE habit_logs (
    id             CHAR(36) NOT NULL,
    habit_id       CHAR(36) NOT NULL,
    completed_date DATE     NOT NULL,
    created_at     DATETIME NOT NULL,
    PRIMARY KEY (id),
    CONSTRAINT uq_habit_logs_habit_date UNIQUE (habit_id, completed_date),
    FOREIGN KEY (habit_id) REFERENCES habits (id) ON DELETE CASCADE
) ENGINE = InnoDB;
