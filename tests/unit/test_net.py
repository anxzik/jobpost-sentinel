"""Polite HTTP client: robots.txt, delays, block detection."""

import httpx
import pytest

from conftest import make_client

from jobpost_sentinel.net import DEFAULT_USER_AGENT, BlockedError, RobotsDisallowedError

ROBOTS = "User-agent: *\nDisallow: /jobs\nAllow: /viewjob\n"


def _site(robots_status=200, robots_text=ROBOTS, page=None):
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(robots_status, text=robots_text)
        return page(request) if page else httpx.Response(200, text="<html>ok</html>")

    return handle


def test_disallowed_url_is_never_fetched():
    """FR-009 / SC-005: a robots-disallowed URL is refused without a request."""
    client, _, seen = make_client(_site())
    with pytest.raises(RobotsDisallowedError):
        client.get("https://www.indeed.example/jobs?q=clerk")
    assert [r.url.path for r in seen] == ["/robots.txt"]


def test_allowed_urls_are_spaced_by_delay():
    """FR-009 / US3-2: requests to one host are at least `delay` seconds apart."""
    client, clock, seen = make_client(_site(), delay=5)
    client.get("https://www.indeed.example/viewjob?jk=1")
    client.get("https://www.indeed.example/viewjob?jk=2")
    assert [r.url.path for r in seen] == ["/robots.txt", "/viewjob", "/viewjob"]
    assert clock.sleeps == [5, 5]
    assert seen[1].headers["user-agent"] == DEFAULT_USER_AGENT


def test_crawl_delay_from_robots_is_honoured():
    """FR-009: a longer Crawl-delay in robots.txt wins over our default."""
    client, clock, _ = make_client(_site(robots_text="User-agent: *\nCrawl-delay: 12\n"), delay=5)
    client.get("https://a.example/x")
    client.get("https://a.example/y")
    assert clock.sleeps[-1] == 12


@pytest.mark.parametrize(("status", "allowed"), [(404, True), (403, True), (500, False)])
def test_robots_status_semantics(status, allowed):
    """FR-009: RFC 9309 - 4xx robots means allow, 5xx means disallow."""
    client, _, _ = make_client(_site(robots_status=status))
    assert client.robots_allowed("https://a.example/page") is allowed


def test_robots_unreachable_means_disallow():
    """FR-009: if robots.txt cannot be fetched at all, assume disallow."""

    def handle(_request):
        raise httpx.ConnectError("down")

    client, _, _ = make_client(handle)
    assert client.robots_allowed("https://a.example/") is False


@pytest.mark.parametrize(
    "page",
    [
        lambda r: httpx.Response(429),
        lambda r: httpx.Response(200, text="<title>hCaptcha challenge</title>"),
        lambda r: httpx.Response(200, text="Please verify you are human"),
    ],
)
def test_blocks_stop_the_host(page):
    """FR-009 / US3-3: CAPTCHAs and blocks stop further requests to the host."""
    client, _, seen = make_client(_site(page=page))
    with pytest.raises(BlockedError):
        client.get("https://a.example/viewjob?jk=1")
    count = len(seen)
    with pytest.raises(BlockedError):
        client.get("https://a.example/viewjob?jk=2")
    assert len(seen) == count  # nothing more was sent


def test_login_redirect_is_a_block():
    """FR-009: being redirected to a login page counts as a block."""

    def page(request):
        if request.url.path == "/viewjob":
            return httpx.Response(302, headers={"location": "https://a.example/account/login"})
        return httpx.Response(200, text="login form")

    client, _, _ = make_client(_site(page=page))
    with pytest.raises(BlockedError, match="login"):
        client.get("https://a.example/viewjob?jk=1")


def test_api_calls_can_skip_robots():
    """FR-009: API calls (RDAP, SEC) are throttled but not robots-checked."""
    client, _, seen = make_client(_site(page=lambda r: httpx.Response(200, json={})))
    client.get("https://rdap.example/domain/x", check_robots=False, delay=1)
    assert [r.url.path for r in seen] == ["/domain/x"]
    client.close()
