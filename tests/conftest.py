"""Shared fixtures. No test touches the real network (constitution V)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import httpx
import pytest

from jobpost_sentinel.cache import Cache
from jobpost_sentinel.models import JobPosting
from jobpost_sentinel.net import PoliteClient
from jobpost_sentinel.osint.checks import NoMailError, OsintContext

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "examples" / "postings"
FIXTURES = Path(__file__).parent / "fixtures"
NOW = datetime(2026, 12, 17, tzinfo=timezone.utc)


@pytest.fixture(autouse=True)
def _no_real_network(monkeypatch):
    """Fail loudly if any code path builds a real transport."""

    def refuse(*_args, **_kwargs):
        raise AssertionError("tests must not open real network connections")

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", refuse)


class FakeClock:
    """Deterministic clock: sleeping advances time instead of waiting."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def make_client(
    handler: Callable[[httpx.Request], httpx.Response], delay: float = 5.0
) -> tuple[PoliteClient, FakeClock, list[httpx.Request]]:
    """Build a PoliteClient over a MockTransport, recording every request."""
    seen: list[httpx.Request] = []

    def recording(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    clock = FakeClock()
    inner = httpx.Client(transport=httpx.MockTransport(recording), follow_redirects=True)
    client = PoliteClient(inner, delay=delay, sleep=clock.sleep, clock=clock)
    return client, clock, seen


def rdap_body(registered: str) -> dict:
    return {"events": [{"eventAction": "registration", "eventDate": registered}]}


def mx_resolver(no_mail: set[str] | None = None, failing: set[str] | None = None):
    no_mail, failing = no_mail or set(), failing or set()

    def resolve(domain: str) -> list[str]:
        if domain in failing:
            raise ConnectionError("DNS timeout")
        if domain in no_mail:
            raise NoMailError("NoAnswer")
        return [f"mx1.{domain}"]

    return resolve


@pytest.fixture
def cache(tmp_path) -> Cache:
    c = Cache(tmp_path / "cache.sqlite3")
    yield c
    c.close()


@pytest.fixture
def offline_ctx() -> OsintContext:
    return OsintContext(client=None, env={}, now=NOW)


def load_sample(name: str) -> JobPosting:
    from jobpost_sentinel.extract import parse_record

    return parse_record(json.loads((SAMPLES / name).read_text()))
