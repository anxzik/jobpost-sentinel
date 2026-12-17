"""Posting extraction from HTML and JSON."""

import json

from conftest import FIXTURES

from jobpost_sentinel.extract import MAX_DESCRIPTION_CHARS, html_to_text, parse_html, parse_record
from jobpost_sentinel.sources import files


def test_json_ld_is_preferred():
    """FR-002: schema.org JobPosting JSON-LD fields are extracted, even inside @graph."""
    page = (FIXTURES / "indeed_viewjob.html").read_text()
    posting = parse_html(page, "https://www.indeed.com/viewjob?jk=1")
    assert posting.title == "Remote Payroll Assistant"
    assert posting.company == "Example Corp"
    assert posting.company_website == "https://example-corp.example"
    assert posting.location == "Denver, CO, US"
    assert posting.salary == "USD 25-30 per HOUR"
    assert posting.date_posted == "2026-12-01"
    assert "mobile deposit the check" in posting.description
    assert "Visible text" not in posting.description
    assert posting.emails == ["payroll@example-corp-jobs.example"]
    # links back to the job board are dropped, off-site links kept
    assert posting.links == ["https://apply.example-corp-jobs.example/form"]


def test_html_fallback_and_contacts():
    """FR-002: without JSON-LD, the description container, emails and phones are used."""
    posting = parse_html((FIXTURES / "plain_job.html").read_text(), "file:///plain.html")
    assert posting.title == "Data Entry Clerk"
    assert "Telegram" in posting.description
    assert "Starter kit fee" in posting.description
    assert posting.emails == ["jobs.clerk@gmail.com"]
    assert any("555" in p for p in posting.phones)


def test_html_to_text_handles_entities_and_breaks():
    """FR-002: HTML descriptions become readable text."""
    assert html_to_text("A&amp;B<br>line<p>para</p>") == "A&B\nline\npara"


def test_parse_record_accepts_raw_json_ld():
    """FR-001: raw JobPosting JSON-LD records are accepted."""
    record = {
        "@type": "JobPosting",
        "title": "Driver",
        "url": "https://x.example/job",
        "hiringOrganization": {"name": "Acme"},
        "description": "Drive.",
    }
    posting = parse_record(record)
    assert (posting.title, posting.company, posting.source_url) == (
        "Driver",
        "Acme",
        "https://x.example/job",
    )


def test_long_description_truncated():
    """FR-002 / edge case: very long descriptions are truncated and flagged."""
    posting = parse_record({"source_url": "u", "description": "a" * (MAX_DESCRIPTION_CHARS + 10)})
    assert posting.truncated and len(posting.description) == MAX_DESCRIPTION_CHARS


def test_file_loaders(tmp_path):
    """FR-001: .json (object and list), .jsonl and .html inputs load."""
    one = {"source_url": "a", "title": "One", "description": "x"}
    (tmp_path / "one.json").write_text(json.dumps(one))
    (tmp_path / "many.json").write_text(json.dumps([one, {**one, "title": "Two"}]))
    (tmp_path / "lines.jsonl").write_text(json.dumps(one) + "\n\n" + json.dumps(one) + "\n")
    (tmp_path / "page.html").write_text((FIXTURES / "plain_job.html").read_text())
    assert len(files.load(tmp_path / "one.json")) == 1
    assert [p.title for p in files.load(tmp_path / "many.json")] == ["One", "Two"]
    assert len(files.load(tmp_path / "lines.jsonl")) == 2
    assert files.load(tmp_path / "page.html")[0].title == "Data Entry Clerk"


def test_unsupported_file_type(tmp_path):
    """FR-001: unsupported inputs give a clear error."""
    path = tmp_path / "x.txt"
    path.write_text("hi")
    try:
        files.load(path)
    except ValueError as exc:
        assert ".json" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected ValueError")
