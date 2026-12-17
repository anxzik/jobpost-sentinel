"""Rule-based analysis of the posting text (FR-003).

Each text indicator in the registry carries regular expressions. A match
produces a finding whose evidence is the quoted sentence fragment, and whose
source is the posting itself.
"""

from __future__ import annotations

import re

from .. import indicators
from ..models import Finding, JobPosting, Source

SHORT_DESCRIPTION_CHARS = 350
CONTEXT_CHARS = 60


def _quote(text: str, match: re.Match[str]) -> str:
    """Return the match with a little surrounding context, on one line."""
    start = max(0, match.start() - CONTEXT_CHARS)
    end = min(len(text), match.end() + CONTEXT_CHARS)
    snippet = " ".join(text[start:end].split())
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(text) else ""
    return f"{prefix}{snippet}{suffix}"


def _posting_source(posting: JobPosting, section: str) -> Source:
    url = posting.source_url or "posting (local input)"
    return Source(label=f"Job posting – {section}", url=url, retrieved_at=posting.retrieved_at)


def _finding(posting: JobPosting, indicator_id: str, evidence: str, section: str) -> Finding:
    ind = indicators.get(indicator_id)
    return Finding(
        indicator_id=ind.id,
        title=ind.title,
        category=ind.category,
        weight=ind.weight,
        evidence=evidence,
        sources=[_posting_source(posting, section)],
    )


def _pattern_findings(posting: JobPosting) -> list[Finding]:
    text = f"{posting.title}\n{posting.salary}\n{posting.description}"
    findings = []
    for ind in indicators.all_indicators():
        if ind.kind != "text" or not ind.patterns:
            continue
        for pattern in ind.compiled():
            match = pattern.search(text)
            if match:
                findings.append(
                    _finding(posting, ind.id, f'"{_quote(text, match)}"', "description")
                )
                break  # one finding per indicator
    return findings


def _style_findings(posting: JobPosting) -> list[Finding]:
    findings = []
    text = posting.description
    letters = [c for c in text if c.isalpha()]
    caps_ratio = sum(1 for c in letters if c.isupper()) / len(letters) if letters else 0.0
    exclaims = text.count("!")
    if (len(letters) > 80 and caps_ratio > 0.35) or exclaims >= 5:
        findings.append(
            _finding(
                posting,
                "shouting_style",
                f"{caps_ratio:.0%} capital letters, {exclaims} exclamation marks",
                "description",
            )
        )
    if 0 < len(text.strip()) < SHORT_DESCRIPTION_CHARS:
        findings.append(
            _finding(
                posting,
                "very_short_description",
                f"Description is only {len(text.strip())} characters long",
                "description",
            )
        )
    return findings


def analyze(posting: JobPosting) -> list[Finding]:
    """Return all text-based findings for ``posting``."""
    return _pattern_findings(posting) + _style_findings(posting)
