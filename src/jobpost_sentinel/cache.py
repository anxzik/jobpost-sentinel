"""Local SQLite cache for OSINT answers (FR-012).

Caching keeps repeated runs deterministic (same answer, same score), reduces
load on free public services, and lets a reviewer re-render a report later.
"""

from __future__ import annotations

import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any

DEFAULT_TTL_SECONDS = 7 * 24 * 3600


def default_cache_path() -> Path:
    """``$JPS_CACHE_DIR`` or ``$XDG_CACHE_HOME/jobpost-sentinel`` or ``~/.cache/...``."""
    base = os.environ.get("JPS_CACHE_DIR") or os.path.join(
        os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "jobpost-sentinel"
    )
    return Path(base) / "osint-cache.sqlite3"


class Cache:
    """Tiny key/value store with expiry. Values are JSON-serialisable."""

    def __init__(self, path: Path | None = None, ttl_seconds: int = DEFAULT_TTL_SECONDS) -> None:
        self.path = path or default_cache_path()
        self.ttl = ttl_seconds
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._db = sqlite3.connect(self.path)
        self._db.execute(
            "CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT, stored REAL)"
        )

    def get(self, key: str) -> Any | None:
        """Return the cached value, or None when missing or expired."""
        row = self._db.execute("SELECT value, stored FROM cache WHERE key = ?", (key,)).fetchone()
        if row is None or (self.ttl >= 0 and time.time() - row[1] > self.ttl):
            return None
        return json.loads(row[0])

    def set(self, key: str, value: Any) -> None:
        """Store ``value`` under ``key``."""
        self._db.execute(
            "INSERT OR REPLACE INTO cache (key, value, stored) VALUES (?, ?, ?)",
            (key, json.dumps(value), time.time()),
        )
        self._db.commit()

    def purge(self) -> int:
        """Delete everything; return the number of rows removed."""
        count = self._db.execute("SELECT COUNT(*) FROM cache").fetchone()[0]
        self._db.execute("DELETE FROM cache")
        self._db.commit()
        return int(count)

    def close(self) -> None:
        """Close the database."""
        self._db.close()
