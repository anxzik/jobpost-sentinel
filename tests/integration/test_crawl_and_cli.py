"""End-to-end: CLI and the Indeed crawler over a mocked site."""

import json

import httpx
import pytest

from conftest import FIXTURES, SAMPLES, make_client

from jobpost_sentinel import cli
from jobpost_sentinel.sources import indeed

INDEED_ROBOTS = "User-agent: *\nDisallow: /jobs\nAllow: /viewjob\n"


def _indeed_site(search_allowed: bool = True):
    robots = "User-agent: *\nAllow: /\n" if search_allowed else INDEED_ROBOTS

    def handle(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/robots.txt":
            return httpx.Response(200, text=robots)
        if path == "/jobs":
            return httpx.Response(200, text=(FIXTURES / "indeed_search.html").read_text())
        if path == "/viewjob":
            return httpx.Response(200, text=(FIXTURES / "indeed_viewjob.html").read_text())
        return httpx.Response(404)

    return handle


def test_job_link_helpers():
    """FR-001: search pages yield canonical, de-duplicated posting URLs."""
    html = (FIXTURES / "indeed_search.html").read_text()
    links = indeed.job_links_from_search(html, "https://www.indeed.com/jobs?q=x")
    assert links == [
        "https://www.indeed.com/viewjob?jk=abc123def4567890",
        "https://www.indeed.com/viewjob?jk=fedcba9876543210",
    ]
    assert indeed.canonical_job_url("https://uk.indeed.com/rc/clk?jk=ab12cd34&from=x") == (
        "https://uk.indeed.com/viewjob?jk=ab12cd34"
    )
    assert indeed.canonical_job_url("https://example.com/x") == "https://example.com/x"
    assert indeed.is_indeed_url("https://ca.indeed.com/viewjob?jk=1")
    assert not indeed.is_indeed_url("https://notindeed.example/")


def test_crawl_respects_robots_for_search():
    """FR-009 / US3-1: a disallowed search URL is refused and nothing else is fetched."""
    client, _, seen = make_client(_indeed_site(search_allowed=False))
    with pytest.raises(Exception, match="robots.txt disallows"):
        indeed.expand_search(client, "https://www.indeed.com/jobs?q=clerk", limit=5)
    assert [r.url.path for r in seen] == ["/robots.txt"]


def test_crawl_fetches_allowed_postings():
    """FR-001, FR-009: allowed postings are fetched one by one with delays."""
    client, clock, _ = make_client(_indeed_site(search_allowed=True))
    urls = indeed.expand_search(client, "https://www.indeed.com/jobs?q=clerk", limit=5)
    results = list(indeed.crawl(client, urls))
    assert len(results) == 2 and all(not isinstance(r, Exception) for _, r in results)
    assert results[0][1].company == "Example Corp"
    assert len(clock.sleeps) >= 2


def test_crawl_reports_errors_per_url():
    """FR-009: one failing URL does not stop the rest."""

    def handle(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text="User-agent: *\nDisallow: /private\n")
        return httpx.Response(200, text=(FIXTURES / "indeed_viewjob.html").read_text())

    client, _, _ = make_client(handle, delay=0)
    out = list(indeed.crawl(client, ["https://x.example/private/1", "https://x.example/ok"]))
    assert isinstance(out[0][1], Exception) and not isinstance(out[1][1], Exception)


def test_cli_offline_batch(tmp_path, capsys):
    """FR-001, FR-007, FR-014, FR-015: offline batch run writes reports and an index."""
    inputs = [str(p) for p in sorted(SAMPLES.glob("*.json"))]
    argv = ["analyze", "--offline", "--out", str(tmp_path)]
    for path in inputs:
        argv += ["-i", path]
    assert cli.main(argv) == 0
    out = capsys.readouterr().out
    assert "batch summary" in out
    assert (tmp_path / "index.md").exists() and (tmp_path / "index.csv").exists()
    reports = list(tmp_path.glob("*/report.json"))
    assert len(reports) == len(inputs)
    scams = [json.loads(p.read_text()) for p in reports]
    assert any(r["score"] >= 60 for r in scams)
    assert len(list(tmp_path.glob("*/submission.txt"))) == 3


def test_cli_single_format(tmp_path):
    """FR-007: --format limits output formats."""
    sample = str(SAMPLES / "legit_warehouse_associate.json")
    assert (
        cli.main(["analyze", "--offline", "-i", sample, "--format", "json", "--out", str(tmp_path)])
        == 0
    )
    assert [p.name for p in tmp_path.glob("*/*")] == ["report.json"]


def test_cli_errors(tmp_path, capsys):
    """FR-014: network-only actions are refused offline; bad formats are rejected."""
    assert cli.main(["analyze", "--offline", "-u", "https://www.indeed.com/viewjob?jk=1"]) == 1
    assert cli.main(["crawl", "--offline", "https://www.indeed.com/jobs?q=x"]) == 1
    assert cli.main(["analyze", "--offline", "--out", str(tmp_path)]) == 2
    with pytest.raises(SystemExit):
        cli.main(
            [
                "analyze",
                "--offline",
                "-i",
                str(SAMPLES / "scam_upfront_fee.json"),
                "--format",
                "pdf",
            ]
        )
    missing = tmp_path / "missing.json"
    assert cli.main(["analyze", "--offline", "-i", str(missing)]) == 1
    assert "error:" in capsys.readouterr().err


def test_cli_with_mocked_network(tmp_path, monkeypatch):
    """FR-001, FR-009: `analyze --url` and `crawl` run end-to-end over a mocked site."""
    from conftest import mx_resolver
    from jobpost_sentinel.osint import checks

    def handler(request):
        if request.url.host == "rdap.org":
            return httpx.Response(404)
        return _indeed_site()(request)

    def fake_client(delay):
        client, _, _ = make_client(handler, delay=0)
        return client

    monkeypatch.setattr(cli, "PoliteClient", fake_client)
    monkeypatch.setattr(checks.OsintContext, "__init__", _ctx_init_with(mx_resolver()))
    monkeypatch.setenv("JPS_CACHE_DIR", str(tmp_path / "cache"))
    assert (
        cli.main(
            [
                "analyze",
                "-u",
                "https://www.indeed.com/viewjob?jk=abc12345",
                "--out",
                str(tmp_path / "a"),
            ]
        )
        == 0
    )
    assert (
        cli.main(
            ["crawl", "https://www.indeed.com/jobs?q=x", "--max", "1", "--out", str(tmp_path / "b")]
        )
        == 0
    )
    assert len(list((tmp_path / "b").glob("*/report.md"))) == 1


def _ctx_init_with(resolver):
    from jobpost_sentinel.osint.checks import OsintContext

    original = OsintContext.__init__

    def init(self, client, cache=None, **kwargs):
        kwargs.setdefault("mx_resolver", resolver)
        original(self, client, cache, **kwargs)

    return init


def test_cli_cache_and_indicators(tmp_path, monkeypatch, capsys):
    """FR-012: the cache path can be shown and purged; indicators table prints."""
    monkeypatch.setenv("JPS_CACHE_DIR", str(tmp_path))
    assert cli.main(["cache", "path"]) == 0
    assert str(tmp_path) in capsys.readouterr().out
    assert cli.main(["cache", "purge"]) == 0
    assert "removed 0 cached entries" in capsys.readouterr().out
    assert cli.main(["indicators"]) == 0
    assert "`upfront_payment`" in capsys.readouterr().out
