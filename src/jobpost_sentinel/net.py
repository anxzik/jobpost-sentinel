"""Polite HTTP access (FR-009, constitution principle II).

* Checks ``robots.txt`` before fetching crawl targets (RFC 9309 semantics:
  a 4xx robots file means "no rules", a 5xx or network error means "disallow").
* Spaces requests to the same host by a configurable delay.
* Sends a truthful User-Agent.
* Detects login walls and CAPTCHAs, stops talking to that host, and raises
  :class:`BlockedError` instead of retrying.

The ``httpx.Client`` is injected so tests can use ``httpx.MockTransport``.
"""

from __future__ import annotations

import logging
import time
from typing import Callable
from urllib import robotparser
from urllib.parse import urlparse

import httpx

from . import __version__

log = logging.getLogger(__name__)

DEFAULT_USER_AGENT = (
    f"JobPostSentinel/{__version__} (+https://git.architsec.com/Anxzik/jobpost-sentinel; "
    "fraud-research crawler; respects robots.txt)"
)
BLOCK_MARKERS = (
    "captcha",
    "verify you are human",
    "are you a robot",
    "cf-challenge",
    "hcaptcha",
    "unusual traffic",
)
LOGIN_PATH_MARKERS = ("/account/login", "/auth", "/signin", "/login")


class RobotsDisallowedError(Exception):
    """The site's robots.txt forbids fetching this URL for our User-Agent."""


class BlockedError(Exception):
    """The site answered with a block, login wall or CAPTCHA."""


class PoliteClient:
    """Rate-limited, robots-aware wrapper around ``httpx.Client``."""

    def __init__(
        self,
        client: httpx.Client | None = None,
        *,
        delay: float = 5.0,
        user_agent: str = DEFAULT_USER_AGENT,
        timeout: float = 15.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.user_agent = user_agent
        self.delay = delay
        self._client = client or httpx.Client(timeout=timeout, follow_redirects=True)
        self._client.headers["User-Agent"] = user_agent
        self._sleep = sleep
        self._clock = clock
        self._last_request: dict[str, float] = {}
        self._robots: dict[str, robotparser.RobotFileParser | bool] = {}
        self.blocked_hosts: set[str] = set()

    # -- robots ---------------------------------------------------------------
    def _robots_for(self, url: str) -> robotparser.RobotFileParser | bool:
        """Return a parser, or True (allow all) / False (deny all)."""
        parts = urlparse(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin in self._robots:
            return self._robots[origin]
        robots_url = f"{origin}/robots.txt"
        result: robotparser.RobotFileParser | bool
        try:
            self._throttle(parts.netloc)
            response = self._client.get(robots_url)
        except httpx.HTTPError as exc:
            log.warning("robots.txt unreachable at %s (%s); treating as disallow", robots_url, exc)
            result = False
        else:
            if response.status_code >= 500:
                result = False
            elif response.status_code >= 400:
                result = True
            else:
                parser = robotparser.RobotFileParser(robots_url)
                parser.parse(response.text.splitlines())
                result = parser
        self._robots[origin] = result
        return result

    def robots_allowed(self, url: str) -> bool:
        """True when robots.txt allows our User-Agent to fetch ``url``."""
        rules = self._robots_for(url)
        if isinstance(rules, bool):
            return rules
        return rules.can_fetch(self.user_agent, url)

    def crawl_delay(self, url: str) -> float:
        """The larger of our configured delay and the site's Crawl-delay."""
        rules = self._robots.get(f"{urlparse(url).scheme}://{urlparse(url).netloc}")
        site_delay = None
        if isinstance(rules, robotparser.RobotFileParser):
            site_delay = rules.crawl_delay(self.user_agent)
        return max(self.delay, float(site_delay or 0))

    # -- throttling -----------------------------------------------------------
    def _throttle(self, host: str, delay: float | None = None) -> None:
        wait_for = self.delay if delay is None else delay
        last = self._last_request.get(host)
        if last is not None:
            remaining = wait_for - (self._clock() - last)
            if remaining > 0:
                self._sleep(remaining)
        self._last_request[host] = self._clock()

    # -- fetching -------------------------------------------------------------
    def get(
        self,
        url: str,
        *,
        check_robots: bool = True,
        delay: float | None = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Fetch ``url`` politely. Raises RobotsDisallowedError or BlockedError."""
        host = urlparse(url).netloc
        if host in self.blocked_hosts:
            raise BlockedError(f"{host} blocked us earlier in this run; not retrying")
        if check_robots:
            if not self.robots_allowed(url):
                raise RobotsDisallowedError(f"robots.txt disallows {url}")
            delay = max(delay or 0, self.crawl_delay(url))
        self._throttle(host, delay)
        response = self._client.get(url, headers=headers)
        if check_robots:
            self._detect_block(url, response)
        return response

    def _detect_block(self, url: str, response: httpx.Response) -> None:
        host = urlparse(url).netloc
        final_path = response.url.path.lower() if response.url else ""
        body = response.text[:20_000].lower() if response.content else ""
        reason = None
        if response.status_code in (401, 403, 429):
            reason = f"HTTP {response.status_code}"
        elif any(final_path.startswith(m) for m in LOGIN_PATH_MARKERS):
            reason = "redirected to a login page"
        elif any(marker in body for marker in BLOCK_MARKERS):
            reason = "CAPTCHA or bot challenge"
        if reason:
            self.blocked_hosts.add(host)
            raise BlockedError(f"{host}: {reason}; stopping requests to this host")

    def close(self) -> None:
        """Close the underlying connection pool."""
        self._client.close()
