"""Deterministic score calculation (constitution principle IV).

score = round(100 * sigmoid(PRIOR + sum of capped category contributions))

Each indicator counts at most once. Within a category, contributions are
summed and then clipped to the category cap, so a cluster of similar weak
signals cannot dominate the result. Clipping is shared proportionally across
the category's findings so the explanation still adds up.
"""

from __future__ import annotations

import math
from collections import defaultdict

from . import indicators
from .models import CheckStatus, Contribution, Finding, OsintResult

SCORE_FLOOR = 1
SCORE_CEILING = 99


def sigmoid(value: float) -> float:
    """Logistic function."""
    return 1.0 / (1.0 + math.exp(-value))


def band_for(value: int) -> str:
    """Return the human label for a 0-100 score."""
    for lower, label in indicators.BANDS:
        if value >= lower:
            return label
    return indicators.BANDS[-1][1]


def contributions(findings: list[Finding]) -> list[Contribution]:
    """Return per-finding log-odds contributions after de-duplication and caps."""
    seen: set[str] = set()
    by_category: dict[str, list[Finding]] = defaultdict(list)
    for finding in findings:
        if finding.indicator_id in seen or not finding.sources:
            # Principle I: unsourced findings never count; duplicates count once.
            continue
        seen.add(finding.indicator_id)
        by_category[finding.category].append(finding)

    result: list[Contribution] = []
    for category, items in by_category.items():
        total = sum(f.weight for f in items)
        cap = indicators.CATEGORY_CAPS.get(category)
        scale = 1.0
        if cap is not None and total != 0:
            if 0 < cap < total or total < cap < 0:
                scale = cap / total
        for finding in items:
            result.append(
                Contribution(finding.indicator_id, finding.title, round(finding.weight * scale, 3))
            )
    # Largest absolute effect first; id as tie-breaker keeps output stable.
    result.sort(key=lambda c: (-abs(c.log_odds), c.indicator_id))
    return result


def score(findings: list[Finding]) -> tuple[int, list[Contribution]]:
    """Return the 0-100 score and the contributions that produced it."""
    contribs = contributions(findings)
    log_odds = indicators.PRIOR_LOG_ODDS + sum(c.log_odds for c in contribs)
    value = int(round(100 * sigmoid(log_odds)))
    # An automated, indicator-based estimate is never certain either way, so the
    # reported score is clamped to 1..99 (documented in Scoring-Methodology).
    return max(SCORE_FLOOR, min(SCORE_CEILING, value)), contribs


def confidence(osint: list[OsintResult], offline: bool) -> str:
    """Describe how complete the evidence is, independent of the score (FR-006)."""
    if offline:
        return "Low (offline: text analysis only, no OSINT cross-checks)"
    applicable = [r for r in osint if r.status != CheckStatus.NOT_APPLICABLE]
    if not applicable:
        return "Low (the posting gave nothing to cross-check)"
    done = sum(1 for r in applicable if r.status == CheckStatus.OK)
    ratio = done / len(applicable)
    label = "High" if ratio >= 0.8 else "Medium" if ratio >= 0.5 else "Low"
    return f"{label} ({done} of {len(applicable)} applicable OSINT checks completed)"


def explain(score_value: int, band: str, contribs: list[Contribution]) -> str:
    """Plain-language explanation of how the score was reached (FR-011)."""
    prior_pct = int(round(100 * sigmoid(indicators.PRIOR_LOG_ODDS)))
    raising = [c for c in contribs if c.log_odds > 0][:3]
    lowering = [c for c in contribs if c.log_odds < 0][:3]
    parts = [
        f"The posting scored {score_value}/100 ({band}). Scoring starts from a "
        f"baseline of {prior_pct}/100 and each observed indicator adds or removes "
        "weight in log-odds, with similar indicators capped per category."
    ]
    if raising:
        names = "; ".join(f"{c.title} (+{c.log_odds:.2f})" for c in raising)
        parts.append(f"The strongest signals raising the score were: {names}.")
    else:
        parts.append("No fraud indicators were observed.")
    if lowering:
        names = "; ".join(f"{c.title} ({c.log_odds:.2f})" for c in lowering)
        parts.append(f"Signals lowering the score were: {names}.")
    parts.append(
        "This is an indicator-based estimate, not a finding of fact; a human "
        "reviewer should verify the cited sources."
    )
    return " ".join(parts)
