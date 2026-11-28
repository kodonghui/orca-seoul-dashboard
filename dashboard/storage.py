"""SQLite initialization for the collector and API."""
import sqlite3
from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parent.parent / 'db' / 'migrations'


def connect(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=5)
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA journal_mode=WAL')
    db.row_factory = sqlite3.Row
    return db


def initialize(path):
    db = connect(path)
    try:
        # The first migration owns schema_version, so apply it as one transaction.
        exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'").fetchone()
        version = db.execute('SELECT COALESCE(MAX(version),0) FROM schema_version').fetchone()[0] if exists else 0
        for migration in sorted(MIGRATIONS.glob('[0-9][0-9][0-9][0-9]_*.sql')):
            number = int(migration.name[:4])
            if number <= version:
                continue
            sql = migration.read_text(encoding='utf-8')
            db.executescript('BEGIN IMMEDIATE;\n' + sql + '\nCOMMIT;')
            if not db.execute('SELECT 1 FROM schema_version WHERE version=?', (number,)).fetchone():
                raise RuntimeError('migration did not record its version')
            version = number
        return db
    except BaseException:
        db.close()
        raise
