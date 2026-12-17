"""End-to-end assessment of one or many postings."""

from __future__ import annotations

import re

from . import indicators, scoring
from .analyzers import text as text_analyzer
from .models import Assessment, Finding, JobPosting, OsintResult, Source
from .osint import checks
from .osint.checks import OsintContext, normalise_company

DUPLICATE_THRESHOLD = 0.8
SHINGLE_SIZE = 5


def assess(
    posting: JobPosting, ctx: OsintContext, extra_findings: list[Finding] | None = None
) -> Assessment:
    """Analyse one posting and return its scored assessment."""
    findings = text_analyzer.analyze(posting)
    osint: list[OsintResult]
    osint, osint_findings = checks.run_all(ctx, posting)
    findings.extend(osint_findings)
    findings.extend(extra_findings or [])
    score, contribs = scoring.score(findings)
    band = scoring.band_for(score)
    return Assessment(
        posting=posting,
        score=score,
        band=band,
        confidence=scoring.confidence(osint, ctx.offline),
        findings=findings,
        osint=osint,
        contributions=contribs,
        explanation=scoring.explain(score, band, contribs),
        model_version=indicators.MODEL_VERSION,
    )


def _shingles(text: str) -> set[tuple[str, ...]]:
    words = re.findall(r"[a-z0-9']+", text.lower())
    return {
        tuple(words[i : i + SHINGLE_SIZE]) for i in range(max(0, len(words) - SHINGLE_SIZE + 1))
    }


def jaccard(left: set, right: set) -> float:
    """Similarity of two sets, 0..1."""
    if not left or not right:
        return 0.0
    return len(left & right) / len(left | right)


def duplicate_findings(postings: list[JobPosting]) -> dict[int, list[Finding]]:
    """Find near-identical descriptions posted under different company names.

    Returns findings keyed by the posting's index in ``postings``.
    """
    ind = indicators.get("duplicate_text_other_company")
    shingles = [_shingles(p.description) for p in postings]
    result: dict[int, list[Finding]] = {}
    for i, left in enumerate(postings):
        for j in range(i + 1, len(postings)):
            right = postings[j]
            if normalise_company(left.company) == normalise_company(right.company):
                continue
            similarity = jaccard(shingles[i], shingles[j])
            if similarity < DUPLICATE_THRESHOLD:
                continue
            for me, other in ((i, right), (j, left)):
                evidence = (
                    f"{similarity:.0%} identical to a posting by "
                    f"'{other.company or 'unknown'}' ({other.source_url})"
                )
                source = Source(
                    "Other posting in this batch", other.source_url or "-", other.retrieved_at
                )
                result.setdefault(me, []).append(
                    Finding(ind.id, ind.title, ind.category, ind.weight, evidence, [source])
                )
    return result


def assess_batch(postings: list[JobPosting], ctx: OsintContext) -> list[Assessment]:
    """Assess many postings, adding cross-posting duplicate detection (FR-015)."""
    dupes = duplicate_findings(postings)
    return [assess(p, ctx, dupes.get(i)) for i, p in enumerate(postings)]
