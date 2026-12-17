"""Success criterion SC-001 on the bundled labelled samples, plus determinism."""

import json

import pytest

from conftest import SAMPLES, load_sample

from jobpost_sentinel.pipeline import assess, assess_batch
from jobpost_sentinel.models import JobPosting

LABELLED = {p.name: json.loads(p.read_text())["label"] for p in SAMPLES.glob("*.json")}


@pytest.mark.parametrize(("sample", "label"), sorted(LABELLED.items()))
def test_labelled_samples(sample, label, offline_ctx):
    """FR-005 / SC-001: scams score >= 60 and legitimate postings <= 40."""
    result = assess(load_sample(sample), offline_ctx)
    if label == "scam":
        assert result.score >= 60, result.explanation
        assert len([f for f in result.findings if f.weight > 0]) >= 3
    else:
        assert result.score <= 40, result.explanation


def test_same_input_same_score(offline_ctx):
    """FR-005: analysis is deterministic."""
    first = assess(load_sample("scam_upfront_fee.json"), offline_ctx)
    second = assess(load_sample("scam_upfront_fee.json"), offline_ctx)
    assert (first.score, first.contributions) == (second.score, second.contributions)


def test_duplicate_template_across_companies(offline_ctx):
    """FR-015 / US2: the same description under different company names is flagged."""
    text = (
        "Join our remote team as an administrative assistant. You will manage calendars, "
        "answer emails and prepare weekly reports for the regional director. Training "
        "is provided online and the schedule is flexible for the right candidate."
    )
    postings = [
        JobPosting(source_url="https://a.example/1", company="Alpha Ltd", description=text),
        JobPosting(source_url="https://b.example/2", company="Beta LLC", description=text),
        JobPosting(source_url="https://c.example/3", company="Alpha Ltd.", description=text),
    ]
    results = assess_batch(postings, offline_ctx)
    flagged = [
        any(f.indicator_id == "duplicate_text_other_company" for f in r.findings) for r in results
    ]
    assert flagged == [True, True, True]
    beta = results[1]
    dupe = next(f for f in beta.findings if f.indicator_id == "duplicate_text_other_company")
    assert dupe.sources[0].url in {"https://a.example/1", "https://c.example/3"}
