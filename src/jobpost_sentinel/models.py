"""Core data structures shared by every stage of the pipeline.

All structures are plain dataclasses so they serialise to JSON without extra
libraries (constitution principle VII).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO-8601 string with a ``Z`` suffix."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class CheckStatus(str, Enum):
    """Outcome of one OSINT check."""

    OK = "ok"
    UNAVAILABLE = "unavailable"  # tried, but the source failed or timed out
    SKIPPED = "skipped"  # deliberately not run (offline, missing API key)
    NOT_APPLICABLE = "not_applicable"  # the posting has nothing to check


@dataclass
class Source:
    """Where a piece of evidence came from."""

    label: str
    url: str
    retrieved_at: str = field(default_factory=utc_now_iso)


@dataclass
class JobPosting:
    """One job advert, normalised from whatever input format it arrived in."""

    source_url: str
    title: str = ""
    company: str = ""
    location: str = ""
    salary: str = ""
    description: str = ""
    date_posted: str = ""
    company_website: str = ""
    emails: list[str] = field(default_factory=list)
    phones: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    retrieved_at: str = field(default_factory=utc_now_iso)
    truncated: bool = False

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "JobPosting":
        """Build a posting from a dict, ignoring unknown keys."""
        known = set(cls.__dataclass_fields__)  # pylint: disable=no-member
        return cls(**{k: v for k, v in data.items() if k in known})


@dataclass
class Finding:
    """One fraud (or legitimacy) indicator observed in a posting."""

    indicator_id: str
    title: str
    category: str
    weight: float
    evidence: str
    sources: list[Source]


@dataclass
class OsintResult:
    """The result of running one OSINT check."""

    provider: str
    target: str
    status: CheckStatus
    summary: str
    data: dict[str, Any] = field(default_factory=dict)
    source: Source | None = None


@dataclass
class Contribution:
    """How much one finding moved the score, after category caps."""

    indicator_id: str
    title: str
    log_odds: float


@dataclass
class Assessment:
    """The scored result for one posting."""

    posting: JobPosting
    score: int
    band: str
    confidence: str
    findings: list[Finding]
    osint: list[OsintResult]
    contributions: list[Contribution]
    explanation: str
    model_version: str
    generated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable dict (enums become their values)."""
        raw = asdict(self)
        for item in raw["osint"]:
            item["status"] = CheckStatus(item["status"]).value
        return raw
