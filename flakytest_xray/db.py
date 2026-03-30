from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Iterable, Optional

from .parser import ParsedTestResult


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS test_runs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts_utc TEXT NOT NULL,
  run_id TEXT,
  commit_sha TEXT,
  test_name TEXT NOT NULL,
  status TEXT NOT NULL,
  execution_time REAL NOT NULL,
  message TEXT
);

CREATE INDEX IF NOT EXISTS idx_test_runs_test_name ON test_runs(test_name);
CREATE INDEX IF NOT EXISTS idx_test_runs_ts ON test_runs(ts_utc);
"""


@dataclass(frozen=True)
class RunMetadata:
    ts_utc: str
    run_id: Optional[str] = None
    commit_sha: Optional[str] = None


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.executescript(SCHEMA_SQL)
    return conn


def insert_results(
    conn: sqlite3.Connection,
    meta: RunMetadata,
    results: Iterable[ParsedTestResult],
) -> int:
    rows = [
        (
            meta.ts_utc,
            meta.run_id,
            meta.commit_sha,
            r.test_name,
            r.status,
            float(r.execution_time),
            r.message,
        )
        for r in results
    ]
    cur = conn.cursor()
    cur.executemany(
        """
        INSERT INTO test_runs (ts_utc, run_id, commit_sha, test_name, status, execution_time, message)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()
    return cur.rowcount


def load_history_df(conn: sqlite3.Connection):
    # Imported lazily so CLI can still run in minimal contexts.
    import pandas as pd

    return pd.read_sql_query(
        """
        SELECT
          ts_utc,
          run_id,
          commit_sha,
          test_name,
          status,
          execution_time,
          message
        FROM test_runs
        """,
        conn,
    )

