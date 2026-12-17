"""Load postings from local files (FR-001).

Supported:
* ``.json``  - one posting object, a list of postings, or raw schema.org JobPosting JSON-LD
* ``.jsonl`` - one posting object per line
* ``.html``/``.htm`` - a saved job page
"""

from __future__ import annotations

import json
from pathlib import Path

from ..extract import parse_html, parse_record
from ..models import JobPosting


def load(path: Path) -> list[JobPosting]:
    """Return the postings contained in ``path``."""
    suffix = path.suffix.lower()
    text = path.read_text(encoding="utf-8")
    if suffix in {".html", ".htm"}:
        return [parse_html(text, path.resolve().as_uri())]
    if suffix == ".jsonl":
        return [parse_record(json.loads(line)) for line in text.splitlines() if line.strip()]
    if suffix == ".json":
        data = json.loads(text)
        records = data if isinstance(data, list) else [data]
        return [parse_record(r) for r in records]
    raise ValueError(f"Unsupported input type {suffix!r}; use .json, .jsonl or .html")
