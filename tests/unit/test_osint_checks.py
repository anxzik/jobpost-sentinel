"""OSINT checks with mocked network and DNS."""

import json

import httpx

from conftest import NOW, make_client, mx_resolver, rdap_body

from jobpost_sentinel.models import CheckStatus, JobPosting
from jobpost_sentinel.osint import checks
from jobpost_sentinel.osint.checks import OsintContext


def _posting(**kwargs) -> JobPosting:
    base = dict(source_url="https://www.indeed.com/viewjob?jk=1", company="Acme Widgets Inc.")
    base.update(kwargs)
    return JobPosting(**base)


def _handler(routes: dict):
    def handle(request: httpx.Request) -> httpx.Response:
        for prefix, response in routes.items():
            if str(request.url).startswith(prefix):
                return response(request) if callable(response) else response
        return httpx.Response(404)

    return handle


def _ctx(routes, env=None, cache=None, resolver=None) -> OsintContext:
    client, _, _ = make_client(_handler(routes), delay=0)
    return OsintContext(
        client=client, cache=cache, env=env or {}, now=NOW, mx_resolver=resolver or mx_resolver()
    )


def test_recent_domain_flagged_with_rdap_source():
    """FR-004, FR-008: a 12-day-old domain is flagged and cites the RDAP URL."""
    ctx = _ctx(
        {
            "https://rdap.org/domain/acme.example": httpx.Response(
                200, json=rdap_body("2026-12-05T00:00:00Z")
            )
        }
    )
    results, findings = checks.check_domain_age(
        ctx, _posting(company_website="https://acme.example")
    )
    assert results[0].status == CheckStatus.OK
    assert findings[0].indicator_id == "domain_recently_registered"
    assert findings[0].sources[0].url == "https://rdap.org/domain/acme.example"
    assert "12 days" in findings[0].evidence


def test_domain_age_bands():
    """FR-004: young and established domains get the matching indicators."""
    routes = {
        "https://rdap.org/domain/young.example": httpx.Response(
            200, json=rdap_body("2026-06-01T00:00:00Z")
        ),
        "https://rdap.org/domain/old.example": httpx.Response(
            200, json=rdap_body("2010-01-01T00:00:00Z")
        ),
        "https://rdap.org/domain/mid.example": httpx.Response(
            200, json=rdap_body("2024-01-01T00:00:00Z")
        ),
        "https://rdap.org/domain/nodate.example": httpx.Response(200, json={"events": []}),
    }
    ctx = _ctx(routes)
    ids = {}
    for name in ("young", "old", "mid", "nodate"):
        _, found = checks.check_domain_age(ctx, _posting(company_website=f"{name}.example"))
        ids[name] = [f.indicator_id for f in found]
    assert ids == {
        "young": ["domain_young"],
        "old": ["domain_established"],
        "mid": [],
        "nodate": [],
    }


def test_rdap_failure_is_unavailable_not_fatal():
    """FR-006 / US2-2: a failing provider is recorded as unavailable."""
    ctx = _ctx({"https://rdap.org/": httpx.Response(503)})
    results, findings = checks.check_domain_age(ctx, _posting(company_website="acme.example"))
    assert results[0].status == CheckStatus.UNAVAILABLE and findings == []

    def boom(_request):
        raise httpx.ConnectTimeout("timeout")

    ctx = _ctx({"https://rdap.org/": boom})
    results, _ = checks.check_domain_age(ctx, _posting(company_website="acme.example"))
    assert results[0].status == CheckStatus.UNAVAILABLE and "ConnectTimeout" in results[0].summary


def test_rdap_answers_are_cached(cache):
    """FR-012: a second run reuses the cached RDAP answer."""
    calls = []

    def rdap(request):
        calls.append(request)
        return httpx.Response(200, json=rdap_body("2026-12-05T00:00:00Z"))

    ctx = _ctx({"https://rdap.org/": rdap}, cache=cache)
    posting = _posting(company_website="acme.example")
    first = checks.check_domain_age(ctx, posting)
    second = checks.check_domain_age(ctx, posting)
    assert len(calls) == 1
    assert first[1][0].sources[0].retrieved_at == second[1][0].sources[0].retrieved_at


def test_mx_checks():
    """FR-004: domains without MX are flagged; DNS failures are 'unavailable'."""
    ctx = _ctx({}, resolver=mx_resolver(no_mail={"nomail.example"}, failing={"broken.example"}))
    posting = _posting(
        emails=["a@nomail.example", "b@broken.example", "c@fine.example", "d@gmail.com"]
    )
    results, findings = checks.check_mx(ctx, posting)
    status = {r.target: r.status for r in results}
    assert status == {
        "broken.example": CheckStatus.UNAVAILABLE,
        "fine.example": CheckStatus.OK,
        "nomail.example": CheckStatus.OK,
    }
    assert [f.indicator_id for f in findings] == ["no_mx_records"]
    assert findings[0].sources[0].url.startswith("https://dns.google/")


def test_contacts_freemail_mismatch_lookalike():
    """FR-004 / US2-1: free-mail, mismatched and look-alike domains are flagged."""
    posting = _posting(
        company="Amazon Hiring",
        emails=["recruiter@gmail.com", "hr@amazon-careers-hr.example"],
        company_website="https://amazon-careers-hr.example",
    )
    _, findings = checks.check_contacts(OsintContext(client=None, env={}), posting)
    ids = {f.indicator_id for f in findings}
    assert {"freemail_contact", "lookalike_domain"} <= ids
    # matching a look-alike website must not count as a legitimacy signal
    assert "corporate_email_matches" not in ids

    mismatch = _posting(emails=["hr@other.example"], company_website="acme.example")
    _, findings = checks.check_contacts(OsintContext(client=None, env={}), mismatch)
    assert [f.indicator_id for f in findings] == ["email_domain_mismatch"]

    match = _posting(emails=["hr@acme.example"], company_website="www.acme.example")
    _, findings = checks.check_contacts(OsintContext(client=None, env={}), match)
    assert [f.indicator_id for f in findings] == ["corporate_email_matches"]


def test_not_applicable_when_nothing_to_check(offline_ctx):
    """Edge case: postings without contacts give not_applicable, not failures."""
    results, findings = checks.run_all(offline_ctx, JobPosting(source_url="u"))
    assert findings == []
    assert all(r.status == CheckStatus.NOT_APPLICABLE for r in results)


def test_offline_skips_network_checks(offline_ctx):
    """FR-014: offline mode marks every network check as skipped."""
    posting = _posting(emails=["hr@acme.example"], company_website="acme.example")
    results, _ = checks.run_all(offline_ctx, posting)
    network = [r for r in results if r.provider != "contact-analysis"]
    assert network and all(r.status == CheckStatus.SKIPPED for r in network)


def test_website_checks():
    """FR-004: reachable, erroring, unreachable and robots-blocked websites."""
    robots_ok = httpx.Response(200, text="User-agent: *\nAllow: /\n")
    ctx = _ctx(
        {"https://up.example/robots.txt": robots_ok, "https://up.example": httpx.Response(200)}
    )
    results, findings = checks.check_website(ctx, _posting(company_website="up.example"))
    assert results[0].summary == "reachable" and findings == []

    ctx = _ctx(
        {"https://err.example/robots.txt": robots_ok, "https://err.example": httpx.Response(500)}
    )
    _, findings = checks.check_website(ctx, _posting(company_website="https://err.example"))
    assert findings[0].indicator_id == "website_unreachable"

    def down(request):
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        raise httpx.ConnectError("refused")

    ctx = _ctx({"https://down.example": down})
    _, findings = checks.check_website(ctx, _posting(company_website="down.example"))
    assert findings[0].indicator_id == "website_unreachable"

    deny = httpx.Response(200, text="User-agent: *\nDisallow: /\n")
    ctx = _ctx({"https://private.example/robots.txt": deny})
    results, findings = checks.check_website(ctx, _posting(company_website="private.example"))
    assert results[0].status == CheckStatus.SKIPPED and findings == []


def test_sec_edgar_requires_contact_and_matches():
    """FR-004: SEC lookup needs a contact address and matches normalised names."""
    tickers = {"0": {"cik_str": 320193, "ticker": "ACME", "title": "ACME WIDGETS, INC."}}
    seen_headers = []

    def sec(request):
        seen_headers.append(request.headers.get("user-agent"))
        return httpx.Response(200, json=tickers)

    routes = {"https://www.sec.gov/": sec}
    results, _ = checks.check_sec_edgar(_ctx(routes), _posting())
    assert results[0].status == CheckStatus.SKIPPED and "JPS_CONTACT_EMAIL" in results[0].summary

    ctx = _ctx(routes, env={"JPS_CONTACT_EMAIL": "analyst@example.org"})
    results, findings = checks.check_sec_edgar(ctx, _posting())
    assert findings[0].indicator_id == "registry_match"
    assert "CIK=320193" in findings[0].sources[0].url
    assert "analyst@example.org" in seen_headers[0]

    results, findings = checks.check_sec_edgar(ctx, _posting(company="Unknown Co"))
    assert results[0].summary == "no exact match" and findings == []


def test_opencorporates_key_never_leaks():
    """FR-013: the API token is used for the request but never stored or reported."""
    token = "secret-token-123"
    body = {
        "results": {
            "companies": [
                {
                    "company": {
                        "name": "Acme Widgets Inc",
                        "jurisdiction_code": "us_de",
                        "current_status": "Active",
                        "opencorporates_url": "https://opencorporates.com/companies/us_de/1",
                    }
                }
            ]
        }
    }
    requested = []

    def oc(request):
        requested.append(str(request.url))
        return httpx.Response(200, json=body)

    ctx = _ctx({"https://api.opencorporates.com/": oc}, env={"OPENCORPORATES_API_TOKEN": token})
    results, findings = checks.check_opencorporates(ctx, _posting())
    assert token in requested[0]
    dumped = json.dumps([r.__dict__ for r in results], default=str) + json.dumps(
        [f.__dict__ for f in findings], default=str
    )
    assert token not in dumped
    assert findings[0].indicator_id == "registry_match"

    def fail(request):
        raise httpx.ConnectError(f"failed for {request.url}")

    ctx = _ctx({"https://api.opencorporates.com/": fail}, env={"OPENCORPORATES_API_TOKEN": token})
    results, _ = checks.check_opencorporates(ctx, _posting())
    assert results[0].status == CheckStatus.UNAVAILABLE and token not in results[0].summary


def test_opencorporates_skipped_without_key():
    """US2-3: providers needing an absent API key are listed as skipped."""
    results, _ = checks.check_opencorporates(_ctx({}), _posting())
    assert results[0].status == CheckStatus.SKIPPED and "no API key" in results[0].summary


def test_crashing_check_is_contained(monkeypatch, offline_ctx):
    """FR-006: an exception inside a check is reported, not raised."""

    def explode(_ctx, _posting):
        raise RuntimeError("bug")

    monkeypatch.setattr(checks, "ALL_CHECKS", (explode,))
    results, _ = checks.run_all(offline_ctx, _posting())
    assert results[0].status == CheckStatus.UNAVAILABLE and "bug" in results[0].summary
