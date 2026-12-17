"""Turn raw HTML or JSON into a :class:`JobPosting` (FR-001, FR-002).

Uses only the standard library HTML parser. Prefers schema.org ``JobPosting``
JSON-LD, which Indeed and most job boards embed for search engines, and falls
back to visible page text.
"""

from __future__ import annotations

import html
import json
import re
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

from .models import JobPosting

MAX_DESCRIPTION_CHARS = 100_000

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}\b")
# North-American and international formats; deliberately conservative.
PHONE_RE = re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\w)")
URL_RE = re.compile(r"\bhttps?://[^\s<>\"')]+", re.IGNORECASE)
TAG_RE = re.compile(r"<[^>]+>")

# Indeed's description container id; other boards are handled by JSON-LD.
DESCRIPTION_IDS = {"jobDescriptionText", "job-description", "jobDescription"}


class _PageParser(HTMLParser):
    """Collects JSON-LD blocks, the <title>, the first <h1> and description text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.json_ld: list[str] = []
        self.title = ""
        self.h1 = ""
        self.description_parts: list[str] = []
        self.links: list[str] = []
        self._in_json_ld = False
        self._in_title = False
        self._in_h1 = False
        self._desc_depth = 0  # >0 while inside a description container
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr = dict(attrs)
        if tag == "script" and (attr.get("type") or "").lower() == "application/ld+json":
            self._in_json_ld = True
            self._buffer = []
        elif tag == "title":
            self._in_title = True
        elif tag == "h1" and not self.h1:
            self._in_h1 = True
        elif tag == "a" and attr.get("href", "").startswith(("http://", "https://")):
            self.links.append(attr["href"] or "")
        if self._desc_depth:
            self._desc_depth += 1
            if tag in {"br", "p", "li", "div"}:
                self.description_parts.append("\n")
        elif attr.get("id") in DESCRIPTION_IDS:
            self._desc_depth = 1

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        # Void elements like <br/> must not change the nesting depth.
        if self._desc_depth and tag == "br":
            self.description_parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self._in_json_ld:
            self.json_ld.append("".join(self._buffer))
            self._in_json_ld = False
        elif tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._in_h1 = False
        if self._desc_depth:
            self._desc_depth -= 1

    def handle_data(self, data: str) -> None:
        if self._in_json_ld:
            self._buffer.append(data)
        elif self._in_title:
            self.title += data
        elif self._in_h1:
            self.h1 += data
        if self._desc_depth:
            self.description_parts.append(data)


def html_to_text(value: str) -> str:
    """Strip tags and entities from an HTML fragment (JSON-LD descriptions are HTML)."""
    value = re.sub(r"(?i)<\s*/?\s*(br|p|li|div)\b[^>]*>", "\n", value)
    text = html.unescape(TAG_RE.sub(" ", value))
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{2,}", "\n", text).strip()


def _find_job_posting(node: Any) -> dict[str, Any] | None:
    """Depth-first search for a dict whose @type is JobPosting."""
    if isinstance(node, dict):
        node_type = node.get("@type")
        types = node_type if isinstance(node_type, list) else [node_type]
        if "JobPosting" in types:
            return node
        for value in node.values():
            found = _find_job_posting(value)
            if found:
                return found
    elif isinstance(node, list):
        for item in node:
            found = _find_job_posting(item)
            if found:
                return found
    return None


def _text_of(value: Any) -> str:
    if isinstance(value, dict):
        return str(value.get("name") or value.get("value") or "")
    return "" if value is None else str(value)


def _location_of(value: Any) -> str:
    items = value if isinstance(value, list) else [value]
    out = []
    for item in items:
        if isinstance(item, dict):
            address = item.get("address", item)
            if isinstance(address, dict):
                parts = [
                    address.get("addressLocality"),
                    address.get("addressRegion"),
                    (
                        address.get("addressCountry")
                        if isinstance(address.get("addressCountry"), str)
                        else _text_of(address.get("addressCountry"))
                    ),
                ]
                out.append(", ".join(p for p in parts if p))
        elif item:
            out.append(str(item))
    return "; ".join(o for o in out if o)


def _salary_of(value: Any) -> str:
    if not isinstance(value, dict):
        return _text_of(value)
    currency = value.get("currency", "")
    inner = value.get("value", {})
    if isinstance(inner, dict):
        low, high = inner.get("minValue"), inner.get("maxValue")
        unit = inner.get("unitText", "")
        amount = inner.get("value")
        if low is not None and high is not None:
            return f"{currency} {low}-{high} per {unit}".strip()
        if amount is not None:
            return f"{currency} {amount} per {unit}".strip()
    return _text_of(inner)


def from_json_ld(data: dict[str, Any], source_url: str) -> JobPosting:
    """Map a schema.org JobPosting dict to our model."""
    org = data.get("hiringOrganization") or {}
    website: Any = ""
    if isinstance(org, dict):
        website = org.get("sameAs") or org.get("url") or ""
    if isinstance(website, list):
        website = website[0] if website else ""
    return JobPosting(
        source_url=source_url,
        title=_text_of(data.get("title")),
        company=_text_of(org),
        location=_location_of(data.get("jobLocation")),
        salary=_salary_of(data.get("baseSalary")),
        description=html_to_text(_text_of(data.get("description"))),
        date_posted=_text_of(data.get("datePosted")),
        company_website=str(website),
    )


def enrich_contacts(posting: JobPosting) -> JobPosting:
    """Fill emails, phones and links found in the description; truncate huge text."""
    if len(posting.description) > MAX_DESCRIPTION_CHARS:
        posting.description = posting.description[:MAX_DESCRIPTION_CHARS]
        posting.truncated = True
    text = posting.description
    posting.emails = sorted(
        {e.lower().rstrip(".") for e in EMAIL_RE.findall(text)} | set(posting.emails)
    )
    posting.phones = sorted({p.strip() for p in PHONE_RE.findall(text)} | set(posting.phones))
    links = {u.rstrip(".,;") for u in URL_RE.findall(text)} | set(posting.links)
    posting.links = sorted(links)
    return posting


def parse_html(page: str, source_url: str) -> JobPosting:
    """Parse a job page into a posting."""
    parser = _PageParser()
    parser.feed(page)
    posting: JobPosting | None = None
    for block in parser.json_ld:
        try:
            found = _find_job_posting(json.loads(block))
        except json.JSONDecodeError:
            continue
        if found:
            posting = from_json_ld(found, source_url)
            break
    if posting is None:
        posting = JobPosting(source_url=source_url, title=(parser.h1 or parser.title).strip())
    if not posting.description:
        posting.description = html_to_text("".join(parser.description_parts))
    # Keep only off-site links: links back to the job board itself are noise.
    board_host = urlparse(source_url).hostname or ""
    posting.links = [u for u in parser.links if (urlparse(u).hostname or "") != board_host]
    return enrich_contacts(posting)


def parse_record(record: dict[str, Any]) -> JobPosting:
    """Build a posting from a JSON record (our own format or raw JSON-LD)."""
    if _find_job_posting(record):
        found = _find_job_posting(record) or {}
        posting = from_json_ld(found, str(record.get("url") or found.get("url") or ""))
    else:
        posting = JobPosting.from_dict(record)
    return enrich_contacts(posting)
