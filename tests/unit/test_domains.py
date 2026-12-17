"""Offline domain helpers."""

import pytest

from jobpost_sentinel.osint import domains


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("https://jobs.example.co.uk/path", "example.co.uk"),
        ("hr@mail.example.com", "example.com"),
        ("www.example.com", "example.com"),
        ("localhost", "localhost"),
    ],
)
def test_registrable_domain(value, expected):
    """FR-004: registrable domains are derived from URLs, emails and hosts."""
    assert domains.registrable_domain(value) == expected


def test_freemail():
    """FR-004: free web-mail providers are recognised."""
    assert domains.is_freemail("someone@gmail.com")
    assert domains.is_freemail("hotmail.co.uk")
    assert not domains.is_freemail("hr@northwind.example")


@pytest.mark.parametrize(
    ("domain", "context", "brand"),
    [
        ("amazon-careers-hr.example", "", "amazon"),
        ("walmartjobs.example", "", "walmart"),
        ("amazon.xyz", "", "amazon"),
        ("arnazon.example", "Join Amazon today", "amazon"),
        ("amazon.jobs", "", None),
        ("ample.example", "", None),  # near 'apple' but no brand context
        ("gmail.com", "amazon", None),
        ("northwind.example", "", None),
    ],
)
def test_lookalike(domain, context, brand):
    """FR-004: look-alike brand domains are detected without obvious false positives."""
    assert domains.lookalike_brand(domain, context) == brand


def test_levenshtein():
    """FR-004: edit distance used for typosquat detection."""
    assert domains.levenshtein("amazon", "arnazon") == 2
    assert domains.levenshtein("", "abc") == 3
