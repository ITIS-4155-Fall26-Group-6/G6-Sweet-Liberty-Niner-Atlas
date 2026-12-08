import os
import sqlite3
import subprocess
import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parents[1]


def _run_alembic(database_path, operation):
    environment = os.environ.copy()
    environment["DATABASE_URL"] = f"sqlite:///{database_path.as_posix()}"
    return subprocess.run(
        [sys.executable, "-m", "alembic", "-c", "alembic.ini", *operation],
        cwd=BACKEND_DIR,
        env=environment,
        capture_output=True,
        text=True,
        check=True,
    )


def test_legacy_database_upgrades_and_downgrades(tmp_path):
    database_path = tmp_path / "legacy.db"
    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                username VARCHAR(50) UNIQUE,
                email VARCHAR(50) UNIQUE,
                password VARCHAR(255) NOT NULL
            );
            CREATE TABLE calendar_objects (
                id INTEGER PRIMARY KEY,
                name VARCHAR(50),
                start_time DATETIME,
                end_time DATETIME,
                place VARCHAR(50),
                info VARCHAR(255) NOT NULL,
                type VARCHAR(25),
                owner_id INTEGER REFERENCES users(id)
            );
            INSERT INTO users VALUES (1, 'legacy', 'legacy@example.com', 'salt$hash');
            INSERT INTO calendar_objects VALUES (
                1, 'Legacy Event', '2026-10-14 09:00:00', '2026-10-14 10:00:00',
                'Union', 'Details', 'Event', 1
            );
            """
        )

    _run_alembic(database_path, ["upgrade", "head"])
    with sqlite3.connect(database_path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(calendar_objects)")}
        converted = connection.execute(
            "SELECT start_time, source_kind FROM calendar_objects WHERE id=1"
        ).fetchone()
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"source_kind", "source_id", "source_url"}.issubset(columns)
    assert converted == ("2026-10-14 13:00:00", "custom")
    assert {"notification_preferences", "email_verification_tokens", "notification_deliveries"}.issubset(tables)

    _run_alembic(database_path, ["downgrade", "base"])
    with sqlite3.connect(database_path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(calendar_objects)")}
        restored = connection.execute("SELECT start_time FROM calendar_objects WHERE id=1").fetchone()[0]
    assert "source_kind" not in columns
    assert restored == "2026-10-14 09:00:00"


def test_upgrade_accepts_tables_precreated_by_old_startup_behavior(tmp_path):
    database_path = tmp_path / "partial.db"
    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY,
                username VARCHAR(50) UNIQUE,
                email VARCHAR(50) UNIQUE,
                password VARCHAR(255) NOT NULL
            );
            CREATE TABLE calendar_objects (
                id INTEGER PRIMARY KEY,
                name VARCHAR(50), start_time DATETIME, end_time DATETIME,
                place VARCHAR(50), info VARCHAR(255) NOT NULL, type VARCHAR(25),
                owner_id INTEGER REFERENCES users(id)
            );
            CREATE TABLE notification_preferences (
                user_id INTEGER PRIMARY KEY REFERENCES users(id),
                email_enabled BOOLEAN NOT NULL DEFAULT 0,
                discord_enabled BOOLEAN NOT NULL DEFAULT 0,
                discord_webhook_encrypted TEXT,
                digest_time TIME NOT NULL,
                timezone VARCHAR(64) NOT NULL,
                email_verified_at DATETIME,
                created_at DATETIME NOT NULL,
                updated_at DATETIME NOT NULL
            );
            CREATE TABLE email_verification_tokens (
                id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                token_hash VARCHAR(64) NOT NULL UNIQUE, created_at DATETIME NOT NULL,
                expires_at DATETIME NOT NULL, consumed_at DATETIME
            );
            CREATE TABLE notification_deliveries (
                id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id),
                channel VARCHAR(16) NOT NULL, local_date DATE NOT NULL,
                status VARCHAR(16) NOT NULL, attempts INTEGER NOT NULL,
                next_attempt_at DATETIME, sent_at DATETIME, last_error VARCHAR(255),
                created_at DATETIME NOT NULL, updated_at DATETIME NOT NULL
            );
            """
        )

    _run_alembic(database_path, ["upgrade", "head"])
    with sqlite3.connect(database_path) as connection:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(calendar_objects)")}
        revision = connection.execute("SELECT version_num FROM alembic_version").fetchone()[0]
    assert {"source_kind", "source_id", "source_url"}.issubset(columns)
    assert revision == "20261014_01"
