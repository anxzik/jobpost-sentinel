#!/usr/bin/env python3
"""Every functional requirement in every spec must be covered by a test.

Requirement IDs (``FR-001``) are read from ``specs/*/spec.md``. A requirement
is covered when its ID appears in a test file under ``tests/`` (by convention,
in the test's docstring). Prints a coverage matrix; exits 1 when any
requirement is uncovered, or when a test cites an ID that no spec defines.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFINE_RE = re.compile(r"\*\*(FR-\d{3})\*\*")
CITE_RE = re.compile(r"\bFR-\d{3}\b")


def defined_requirements(specs: Path) -> dict[str, str]:
    """Map requirement ID -> spec file that defines it."""
    found: dict[str, str] = {}
    for spec in sorted(specs.glob("*/spec.md")):
        for req in DEFINE_RE.findall(spec.read_text(encoding="utf-8")):
            found[req] = spec.parent.name
    return found


def cited_requirements(tests: Path) -> dict[str, set[str]]:
    """Map requirement ID -> set of test files that cite it."""
    cited: dict[str, set[str]] = {}
    for path in sorted(tests.rglob("*.py")):
        for req in CITE_RE.findall(path.read_text(encoding="utf-8")):
            cited.setdefault(req, set()).add(path.name)
    return cited


def main() -> int:
    """CLI entry point."""
    defined = defined_requirements(ROOT / "specs")
    cited = cited_requirements(ROOT / "tests")
    missing = [r for r in defined if r not in cited]
    unknown = sorted(set(cited) - set(defined))
    for req in sorted(defined):
        files = ", ".join(sorted(cited.get(req, []))) or "-- NOT COVERED --"
        print(f"{req}  [{defined[req]}]  {files}")
    if unknown:
        print(f"\nTests cite undefined requirements: {', '.join(unknown)}")
    if missing:
        print(f"\nUncovered requirements: {', '.join(missing)}")
    if missing or unknown:
        return 1
    print(f"\nall {len(defined)} requirements are covered by tests")
    return 0


if __name__ == "__main__":
    sys.exit(main())
