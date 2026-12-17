"""Fetch Indeed postings politely (FR-001, FR-009, user story 3).

Important: Indeed's Terms of Service restrict automated access, and its
robots.txt disallows many paths. This module never works around either. It
checks robots.txt for every URL, waits between requests and stops at the first
block. Operators are responsible for having permission to crawl; for bulk work,
prefer postings obtained through permitted channels and load them with
:mod:`jobpost_sentinel.sources.files`.
"""

from __future__ import annotations

import logging
import re
from typing import Iterator
from urllib.parse import parse_qs, urlparse

from ..extract import parse_html
from ..models import JobPosting
from ..net import PoliteClient

log = logging.getLogger(__name__)

INDEED_HOST_RE = re.compile(r"(^|\.)indeed\.[a-z.]+$", re.IGNORECASE)
# Raw HTML escapes "&" as "&amp;", so accept both separators.
JOB_KEY_RE = re.compile(r"(?:[?&]|&amp;)jk=([0-9a-f]{8,32})", re.IGNORECASE)


def is_indeed_url(url: str) -> bool:
    """True for any regional Indeed host (indeed.com, uk.indeed.com, indeed.co.in...)."""
    return bool(INDEED_HOST_RE.search(urlparse(url).hostname or ""))


def canonical_job_url(url: str) -> str:
    """Normalise any Indeed job link to ``https://<host>/viewjob?jk=<key>``."""
    parts = urlparse(url)
    key = parse_qs(parts.query).get("jk", [""])[0] or parse_qs(parts.query).get("vjk", [""])[0]
    if not key:
        return url
    return f"https://{parts.netloc}/viewjob?jk={key}"


def job_links_from_search(html_text: str, base_url: str) -> list[str]:
    """Extract unique posting URLs from a search results page, in page order."""
    host = urlparse(base_url).netloc
    seen: dict[str, None] = {}
    for key in JOB_KEY_RE.findall(html_text):
        seen.setdefault(f"https://{host}/viewjob?jk={key.lower()}", None)
    return list(seen)


def fetch_posting(client: PoliteClient, url: str) -> JobPosting:
    """Fetch and parse one posting. Raises RobotsDisallowedError / BlockedError."""
    target = canonical_job_url(url) if is_indeed_url(url) else url
    response = client.get(target)
    response.raise_for_status()
    return parse_html(response.text, target)


def expand_search(client: PoliteClient, search_url: str, limit: int) -> list[str]:
    """Return up to ``limit`` posting URLs from a search page (if robots allows it)."""
    response = client.get(search_url)
    response.raise_for_status()
    links = job_links_from_search(response.text, search_url)
    log.info("search page %s listed %d postings", search_url, len(links))
    return links[:limit]


def crawl(client: PoliteClient, urls: list[str]) -> Iterator[tuple[str, JobPosting | Exception]]:
    """Yield ``(url, posting)`` or ``(url, error)`` for each URL, one at a time."""
    for url in urls:
        try:
            yield url, fetch_posting(client, url)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            log.warning("could not fetch %s: %s", url, exc)
            yield url, exc
