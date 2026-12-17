"""Scoring model."""

from jobpost_sentinel import indicators, scoring
from jobpost_sentinel.models import CheckStatus, Finding, OsintResult, Source

SRC = [Source("test", "https://example.test")]


def _f(indicator_id: str, sources=SRC) -> Finding:
    ind = indicators.get(indicator_id)
    return Finding(ind.id, ind.title, ind.category, ind.weight, "e", list(sources))


def test_no_findings_is_baseline():
    """FR-005: with no evidence the score equals the prior and is 'Very unlikely'."""
    value, contribs = scoring.score([])
    assert value == 12 and contribs == []
    assert scoring.band_for(value) == "Very unlikely"


def test_bands():
    """FR-005: band boundaries."""
    assert [scoring.band_for(s) for s in (0, 19, 20, 40, 59, 60, 80, 99)] == [
        "Very unlikely",
        "Very unlikely",
        "Unlikely",
        "Uncertain",
        "Uncertain",
        "Likely",
        "Very likely",
        "Very likely",
    ]


def test_category_cap_and_dedup():
    """FR-005: duplicates count once and a category cannot exceed its cap."""
    findings = [
        _f("upfront_payment"),
        _f("upfront_payment"),
        _f("check_or_overpayment"),
        _f("irreversible_payment_method"),
        _f("reshipping"),
    ]
    _, contribs = scoring.score(findings)
    assert len(contribs) == 4
    total = sum(c.log_odds for c in contribs)
    assert abs(total - indicators.CATEGORY_CAPS["payment"]) < 0.01


def test_unsourced_findings_do_not_count():
    """FR-008 / principle I: a finding without a source never moves the score."""
    value, contribs = scoring.score([_f("upfront_payment", sources=[])])
    assert value == 12 and contribs == []


def test_legitimacy_lowers_score_with_negative_cap():
    """FR-005: legitimacy signals lower the score, limited by their cap."""
    value, _ = scoring.score(
        [_f("domain_established"), _f("corporate_email_matches"), _f("registry_match")]
    )
    assert value < 12
    _, contribs = scoring.score(
        [_f("domain_established"), _f("corporate_email_matches"), _f("registry_match")]
    )
    assert sum(c.log_odds for c in contribs) >= indicators.CATEGORY_CAPS["legitimacy"] - 1e-9


def test_score_clamped_and_deterministic():
    """FR-005: scores stay within 1..99 and identical input gives identical output."""
    everything = [_f(i.id) for i in indicators.all_indicators() if i.weight > 0]
    assert scoring.score(everything)[0] == 99
    assert scoring.score(everything) == scoring.score(list(everything))
    legit = [_f(i.id) for i in indicators.all_indicators() if i.weight < 0]
    assert scoring.score(legit)[0] >= 1


def test_confidence_levels():
    """FR-006: confidence depends on completed OSINT checks, not on the score."""
    ok = OsintResult("a", "t", CheckStatus.OK, "")
    bad = OsintResult("b", "t", CheckStatus.UNAVAILABLE, "")
    na = OsintResult("c", "t", CheckStatus.NOT_APPLICABLE, "")
    assert scoring.confidence([], offline=True).startswith("Low (offline")
    assert scoring.confidence([na], offline=False).startswith("Low (the posting")
    assert scoring.confidence([ok, ok, ok, ok, bad], offline=False).startswith("High")
    assert scoring.confidence([ok, bad], offline=False).startswith("Medium")
    assert scoring.confidence([ok, bad, bad], offline=False).startswith("Low")


def test_explanation_names_top_signals():
    """FR-011: the explanation names raising and lowering indicators and the method."""
    value, contribs = scoring.score([_f("upfront_payment"), _f("domain_established")])
    text = scoring.explain(value, scoring.band_for(value), contribs)
    assert "Asks the applicant to pay up front (+2.50)" in text
    assert "Domain registered more than 5 years ago (-1.00)" in text
    assert "baseline of 12/100" in text and "not a finding of fact" in text
    assert "No fraud indicators" in scoring.explain(12, "Very unlikely", [])
