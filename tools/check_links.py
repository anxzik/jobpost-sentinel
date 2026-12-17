#!/usr/bin/env python3
"""Check that internal links in the Markdown docs point at files that exist.

* Relative links (``../README.md``, ``contracts/report.schema.json``) must resolve.
* Wiki-style links inside ``docs/wiki`` (``[Usage](Usage)``) must name an
  existing ``docs/wiki/<page>.md``, because that is how GitLab and GitHub wikis
  resolve them.
* External ``http(s)`` links are not fetched here (CI runs lychee on a
  schedule for those), so this check works offline.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK_RE = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FILES = (
    "README.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CHANGELOG.md",
    "docs/**/*.md",
    "specs/**/*.md",
)
SKIP_PREFIXES = ("http://", "https://", "mailto:", "#")


def _strip_code(text: str) -> str:
    """Remove fenced and inline code so example links are not checked."""
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    return re.sub(r"`[^`\n]*`", "", text)


def broken_links(path: Path) -> list[str]:
    """Return the broken link targets in one file."""
    problems = []
    in_wiki = path.parent == ROOT / "docs" / "wiki"
    for target in LINK_RE.findall(_strip_code(path.read_text(encoding="utf-8"))):
        if target.startswith(SKIP_PREFIXES):
            continue
        target = target.split("#", 1)[0]
        if not target:
            continue
        if in_wiki and "/" not in target and "." not in target:
            if not (path.parent / f"{target}.md").exists():
                problems.append(f"{target} (no docs/wiki/{target}.md)")
            continue
        if not (path.parent / target).resolve().exists():
            problems.append(target)
    return problems


def main() -> int:
    """CLI entry point."""
    files: set[Path] = set()
    for pattern in FILES:
        files.update(ROOT.glob(pattern))
    failures = 0
    for path in sorted(files):
        for problem in broken_links(path):
            failures += 1
            print(f"{path.relative_to(ROOT)}: broken link -> {problem}")
    if failures:
        print(f"\n{failures} broken link(s)")
        return 1
    print(f"checked {len(files)} files: no broken internal links")
    return 0


if __name__ == "__main__":
    sys.exit(main())
