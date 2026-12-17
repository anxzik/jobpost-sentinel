#!/usr/bin/env python3
"""Fail a merge request that changes behaviour without touching docs.

If any file under CODE_PATHS changed between the base and HEAD, at least one
file under DOC_PATHS must also have changed (wiki page, README, CHANGELOG or a
spec). A reviewer can waive the rule when a change really has no user-visible
effect, by either:

* adding the MR label ``docs::not-needed`` (GitLab exposes labels to CI), or
* writing ``[docs-not-needed]`` in a commit message in the range.

Usage:
    python tools/docs_impact.py --base origin/main
"""

from __future__ import annotations

import argparse
import os

# Only ever runs git with fixed arguments (see _git).
import subprocess  # nosec B404
import sys

CODE_PATHS = ("src/", "tools/", "pyproject.toml", ".gitlab-ci.yml")
DOC_PATHS = ("docs/", "README.md", "CHANGELOG.md", "specs/", "CONTRIBUTING.md", "SECURITY.md")
WAIVER_LABEL = "docs::not-needed"
WAIVER_TAG = "[docs-not-needed]"


def _git(*args: str) -> str:
    return subprocess.run(  # nosec B603 B607
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def evaluate(changed: list[str], labels: str, messages: str) -> tuple[bool, str]:
    """Return (ok, reason) for a set of changed paths."""
    code = [p for p in changed if p.startswith(CODE_PATHS)]
    docs = [p for p in changed if p.startswith(DOC_PATHS)]
    if not code:
        return True, "no code changes"
    if docs:
        return True, f"{len(code)} code file(s) changed with {len(docs)} doc file(s)"
    if WAIVER_LABEL in [label.strip() for label in labels.split(",")]:
        return True, f"waived by MR label {WAIVER_LABEL}"
    if WAIVER_TAG in messages:
        return True, f"waived by {WAIVER_TAG} in a commit message"
    listing = "\n  ".join(code[:20])
    return False, (
        f"code changed but no documentation did:\n  {listing}\n"
        "Update the wiki page(s), README or CHANGELOG that describe this behaviour, or "
        f"add the MR label '{WAIVER_LABEL}' if the change is not user-visible."
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Require docs changes alongside code changes.")
    parser.add_argument(
        "--base",
        default=os.environ.get("CI_MERGE_REQUEST_DIFF_BASE_SHA", "origin/main"),
        help="git ref to compare against (default: MR diff base or origin/main)",
    )
    args = parser.parse_args(argv)
    span = f"{args.base}...HEAD"
    changed = [line for line in _git("diff", "--name-only", span).splitlines() if line]
    messages = _git("log", "--format=%B", f"{args.base}..HEAD")
    ok, reason = evaluate(changed, os.environ.get("CI_MERGE_REQUEST_LABELS", ""), messages)
    print(("OK: " if ok else "FAIL: ") + reason)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
