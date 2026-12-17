"""Report rendering."""

import json

from conftest import load_sample

from jobpost_sentinel.pipeline import assess
from jobpost_sentinel.report import render


def _scam(offline_ctx):
    return assess(load_sample("scam_upfront_fee.json"), offline_ctx)


def test_markdown_has_every_section(offline_ctx):
    """FR-007, FR-011: Markdown contains score, explanation, findings, OSINT, method, disclaimer."""
    md = render.to_markdown(_scam(offline_ctx))
    for heading in (
        "## Summary",
        "## Posting",
        "## Findings",
        "## Investigation results (OSINT)",
        "## How this score was calculated",
        "## Disclaimer",
    ):
        assert heading in md
    assert "Fraud-likelihood score:" in md and "/100" in md
    assert "0 = very highly unlikely" in md


def test_every_scored_finding_has_a_source(offline_ctx):
    """FR-008 / SC-003: every finding in the JSON report cites a source with a timestamp."""
    data = json.loads(render.to_json(_scam(offline_ctx)))
    assert data["findings"]
    for finding in data["findings"]:
        assert finding["sources"]
        assert all(s["url"] and s["retrieved_at"] for s in finding["sources"])


def test_html_is_escaped(offline_ctx):
    """FR-007: HTML output escapes posting content (no script injection)."""
    assessment = _scam(offline_ctx)
    assessment.posting.title = "<script>alert(1)</script>"
    page = render.to_html(assessment)
    assert "<script>" not in page and "&lt;script&gt;" in page


def test_submission_packet_threshold(tmp_path, offline_ctx):
    """FR-010 / US4: submission.txt only at or above the threshold, marked for human review."""
    scam = _scam(offline_ctx)
    paths = render.write_reports(scam, tmp_path, {"md", "json", "html"}, threshold=60)
    assert set(paths) == {"md", "json", "html", "submission"}
    text = paths["submission"].read_text()
    assert text.startswith("REQUIRES HUMAN REVIEW BEFORE SENDING")
    assert scam.posting.source_url in text and len(text) <= render.SUBMISSION_MAX_CHARS

    legit = assess(load_sample("legit_software_engineer.json"), offline_ctx)
    paths = render.write_reports(legit, tmp_path, {"md"}, threshold=60)
    assert "submission" not in paths
    paths = render.write_reports(legit, tmp_path, {"md"}, threshold=60, force_submission=True)
    assert "submission" in paths


def test_submission_is_length_limited(offline_ctx):
    """FR-010: the packet never exceeds the form-friendly limit."""
    scam = _scam(offline_ctx)
    scam.posting.title = "T" * 3000
    assert len(render.to_submission(scam)) <= render.SUBMISSION_MAX_CHARS


def test_index_sorted_by_score(tmp_path, offline_ctx):
    """FR-015: the batch index lists postings by descending score in MD and CSV."""
    rows = []
    for name in ("legit_software_engineer.json", "scam_upfront_fee.json"):
        assessment = assess(load_sample(name), offline_ctx)
        rows.append((assessment, render.write_reports(assessment, tmp_path, {"md"}, 60)))
    index = render.write_index(rows, tmp_path)
    csv_lines = index["csv"].read_text().splitlines()
    assert csv_lines[0].startswith("score,band")
    scores = [int(line.split(",")[0]) for line in csv_lines[1:]]
    assert scores == sorted(scores, reverse=True)
    assert "batch summary" in index["md"].read_text()
