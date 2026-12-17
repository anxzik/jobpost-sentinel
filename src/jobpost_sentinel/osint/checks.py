"""OSINT cross-checks (FR-004).

Each check takes an :class:`OsintContext` and a posting and returns
``(results, findings)``: ``results`` records what was looked up and how it went
(shown in the report even when nothing suspicious was found); ``findings``
are scored indicators with their sources.

Network calls go through the injected :class:`PoliteClient` and DNS resolver,
so every check can be tested offline.
"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Mapping
from urllib.parse import quote, urlencode

import httpx

from .. import indicators
from ..cache import Cache
from ..models import CheckStatus, Finding, JobPosting, OsintResult, Source, utc_now_iso
from ..net import BlockedError, PoliteClient, RobotsDisallowedError
from . import domains

log = logging.getLogger(__name__)

RDAP_URL = "https://rdap.org/domain/{domain}"
SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
OPENCORPORATES_URL = "https://api.opencorporates.com/v0.4/companies/search"
DNS_VIEW_URL = "https://dns.google/query?name={domain}&rr_type=MX"
API_DELAY_SECONDS = 1.0  # spacing between calls to the same OSINT API host

MxResolver = Callable[[str], list[str]]


class NoMailError(Exception):
    """The resolver found that the domain has no MX records."""


def dns_mx_resolver(domain: str) -> list[str]:
    """Default resolver using dnspython. Raises NoMailError when no MX exists."""
    import dns.exception  # pylint: disable=import-outside-toplevel
    import dns.resolver  # pylint: disable=import-outside-toplevel

    try:
        answer = dns.resolver.resolve(domain, "MX", lifetime=8.0)
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer) as exc:
        raise NoMailError(str(exc)) from exc
    except dns.exception.DNSException as exc:
        raise ConnectionError(str(exc)) from exc
    return sorted(str(r.exchange).rstrip(".") for r in answer)


@dataclass
class OsintContext:
    """Everything the checks need from the outside world."""

    client: PoliteClient | None  # None means offline
    cache: Cache | None = None
    mx_resolver: MxResolver = dns_mx_resolver
    env: Mapping[str, str] = field(default_factory=lambda: dict(os.environ))
    now: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def offline(self) -> bool:
        """True when no network access is allowed."""
        return self.client is None

    def cached(self, key: str, producer: Callable[[], dict]) -> dict:
        """Return a cached value for ``key`` or compute, store and return it."""
        if self.cache is not None:
            hit = self.cache.get(key)
            if hit is not None:
                return hit
        value = producer()
        if self.cache is not None and not value.get("_error"):
            self.cache.set(key, value)
        return value


def _finding(indicator_id: str, evidence: str, source: Source) -> Finding:
    ind = indicators.get(indicator_id)
    return Finding(ind.id, ind.title, ind.category, ind.weight, evidence, [source])


def _candidate_domains(posting: JobPosting) -> tuple[str, list[str]]:
    """Return (company website domain, distinct non-freemail email domains)."""
    site = domains.registrable_domain(posting.company_website) if posting.company_website else ""
    mail = sorted(
        {domains.registrable_domain(e) for e in posting.emails if not domains.is_freemail(e)}
    )
    return site, mail


def _posting_source(posting: JobPosting, label: str) -> Source:
    return Source(label, posting.source_url or "posting (local input)", posting.retrieved_at)


# ---------------------------------------------------------------- offline checks
def check_contacts(_ctx: OsintContext, posting: JobPosting):
    """Free-mail use, email/website consistency and look-alike brand domains."""
    results: list[OsintResult] = []
    findings: list[Finding] = []
    source = _posting_source(posting, "Job posting – contact details")
    if not posting.emails and not posting.company_website:
        results.append(
            OsintResult("contact-analysis", "-", CheckStatus.NOT_APPLICABLE, "No email or website")
        )
        return results, findings

    free = [e for e in posting.emails if domains.is_freemail(e)]
    if free:
        findings.append(_finding("freemail_contact", ", ".join(free), source))

    site, mail_domains = _candidate_domains(posting)
    context = f"{posting.company} {posting.title} {posting.description}"
    targets = sorted({d for d in [site, *mail_domains] if d} | _link_domains(posting))
    lookalikes: set[str] = set()
    for domain in targets:
        brand = domains.lookalike_brand(domain, context)
        if brand:
            lookalikes.add(domain)
            findings.append(
                _finding("lookalike_domain", f"{domain} imitates the {brand} brand", source)
            )

    if site and mail_domains:
        mismatched = [d for d in mail_domains if d != site]
        if mismatched:
            findings.append(
                _finding(
                    "email_domain_mismatch",
                    f"website {site}; email domain(s) {', '.join(mismatched)}",
                    source,
                )
            )
        elif site not in lookalikes:
            # Matching a look-alike domain is consistency, not legitimacy.
            findings.append(_finding("corporate_email_matches", f"email on {site}", source))

    summary = f"{len(posting.emails)} email(s), website: {site or 'none'}"
    target = posting.company or posting.source_url or "-"
    results.append(OsintResult("contact-analysis", target, CheckStatus.OK, summary, source=source))
    return results, findings


def _link_domains(posting: JobPosting) -> set[str]:
    return {domains.registrable_domain(u) for u in posting.links if u}


# ---------------------------------------------------------------- network checks
def _registration_date(rdap: dict) -> datetime | None:
    for event in rdap.get("events", []):
        if event.get("eventAction") == "registration" and event.get("eventDate"):
            raw = str(event["eventDate"]).replace("Z", "+00:00")
            try:
                parsed = datetime.fromisoformat(raw)
            except ValueError:
                return None
            return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
    return None


def _fetch_json(ctx: OsintContext, url: str, headers: dict[str, str] | None = None) -> dict:
    assert ctx.client is not None  # nosec B101
    try:
        response = ctx.client.get(url, check_robots=False, delay=API_DELAY_SECONDS, headers=headers)
    except (httpx.HTTPError, BlockedError) as exc:
        return {"_error": f"{type(exc).__name__}: {exc}"}
    if response.status_code == 404:
        return {"_not_found": True, "_retrieved_at": utc_now_iso()}
    if response.status_code >= 400:
        return {"_error": f"HTTP {response.status_code}"}
    try:
        data = response.json()
    except ValueError:
        return {"_error": "response was not JSON"}
    if isinstance(data, list):
        data = {"items": data}
    data["_retrieved_at"] = utc_now_iso()
    return data


def check_domain_age(ctx: OsintContext, posting: JobPosting):
    """RDAP registration date for the website and email domains."""
    results: list[OsintResult] = []
    findings: list[Finding] = []
    site, mail = _candidate_domains(posting)
    targets = sorted({d for d in [site, *mail] if d})
    if not targets:
        return [OsintResult("rdap", "-", CheckStatus.NOT_APPLICABLE, "No company domain")], []
    for domain in targets:
        url = RDAP_URL.format(domain=quote(domain))
        if ctx.offline:
            results.append(OsintResult("rdap", domain, CheckStatus.SKIPPED, "offline mode"))
            continue
        data = ctx.cached(f"rdap:{domain}", lambda u=url: _fetch_json(ctx, u))
        if data.get("_error") or data.get("_not_found"):
            reason = data.get("_error") or "domain not found in RDAP"
            results.append(OsintResult("rdap", domain, CheckStatus.UNAVAILABLE, reason))
            continue
        source = Source(f"RDAP registration record for {domain}", url, data["_retrieved_at"])
        registered = _registration_date(data)
        if registered is None:
            results.append(
                OsintResult("rdap", domain, CheckStatus.OK, "No registration date", source=source)
            )
            continue
        age_days = (ctx.now - registered).days
        summary = f"registered {registered.date().isoformat()} ({age_days} days ago)"
        results.append(
            OsintResult(
                "rdap", domain, CheckStatus.OK, summary, {"age_days": age_days}, source=source
            )
        )
        evidence = f"{domain} {summary}"
        if age_days < 90:
            findings.append(_finding("domain_recently_registered", evidence, source))
        elif age_days < 365:
            findings.append(_finding("domain_young", evidence, source))
        elif age_days > 5 * 365:
            findings.append(_finding("domain_established", evidence, source))
    return results, findings


def check_mx(ctx: OsintContext, posting: JobPosting):
    """Whether each non-freemail contact domain publishes MX records."""
    _, mail = _candidate_domains(posting)
    if not mail:
        return [OsintResult("dns-mx", "-", CheckStatus.NOT_APPLICABLE, "No company email")], []
    results: list[OsintResult] = []
    findings: list[Finding] = []
    for domain in mail:
        if ctx.offline:
            results.append(OsintResult("dns-mx", domain, CheckStatus.SKIPPED, "offline mode"))
            continue
        # A public DNS-over-HTTPS link lets the reviewer re-check the answer in a browser.
        lookup_url = DNS_VIEW_URL.format(domain=quote(domain))
        try:
            hosts = ctx.mx_resolver(domain)
        except NoMailError:
            source = Source(f"DNS MX lookup for {domain}", lookup_url)
            results.append(
                OsintResult("dns-mx", domain, CheckStatus.OK, "no MX records", source=source)
            )
            findings.append(_finding("no_mx_records", f"{domain} has no MX records", source))
            continue
        except (ConnectionError, OSError) as exc:
            results.append(OsintResult("dns-mx", domain, CheckStatus.UNAVAILABLE, str(exc)))
            continue
        source = Source(f"DNS MX lookup for {domain}", lookup_url)
        results.append(
            OsintResult(
                "dns-mx", domain, CheckStatus.OK, f"MX: {', '.join(hosts)}", {"mx": hosts}, source
            )
        )
    return results, findings


def check_website(ctx: OsintContext, posting: JobPosting):
    """Whether the company's stated website responds."""
    if not posting.company_website:
        return [OsintResult("website", "-", CheckStatus.NOT_APPLICABLE, "No website given")], []
    url = posting.company_website
    if "://" not in url:
        url = "https://" + url
    if ctx.offline:
        return [OsintResult("website", url, CheckStatus.SKIPPED, "offline mode")], []
    source = Source(f"Company website {url}", url)
    try:
        response = ctx.client.get(url)  # type: ignore[union-attr]
    except RobotsDisallowedError:
        return [OsintResult("website", url, CheckStatus.SKIPPED, "robots.txt disallows")], []
    except BlockedError as exc:
        return [OsintResult("website", url, CheckStatus.UNAVAILABLE, str(exc))], []
    except httpx.HTTPError as exc:
        result = OsintResult("website", url, CheckStatus.OK, f"unreachable: {exc}", source=source)
        return [result], [_finding("website_unreachable", f"{url}: {exc}", source)]
    if response.status_code >= 400:
        summary = f"HTTP {response.status_code}"
        result = OsintResult("website", url, CheckStatus.OK, summary, source=source)
        return [result], [_finding("website_unreachable", f"{url}: {summary}", source)]
    return [OsintResult("website", url, CheckStatus.OK, "reachable", source=source)], []


_SUFFIXES = (
    r"\b(incorporated|inc|corporation|corp|company|co|llc|ltd|limited|plc|holdings|group|lp|llp)\b"
)


def normalise_company(name: str) -> str:
    """Lower-case, drop punctuation and legal suffixes for name comparison."""
    name = re.sub(r"[^a-z0-9 ]+", " ", name.lower())
    name = re.sub(_SUFFIXES, " ", name)
    return " ".join(name.split())


def check_sec_edgar(ctx: OsintContext, posting: JobPosting):
    """Exact normalised-name match against the SEC EDGAR company list."""
    if not posting.company:
        return [OsintResult("sec-edgar", "-", CheckStatus.NOT_APPLICABLE, "No company name")], []
    if ctx.offline:
        return [OsintResult("sec-edgar", posting.company, CheckStatus.SKIPPED, "offline mode")], []
    contact = ctx.env.get("JPS_CONTACT_EMAIL", "")
    if not contact:
        summary = "skipped (set JPS_CONTACT_EMAIL; SEC fair-access policy requires a contact)"
        return [OsintResult("sec-edgar", posting.company, CheckStatus.SKIPPED, summary)], []
    headers = {"User-Agent": f"JobPostSentinel research {contact}"}
    data = ctx.cached("sec:tickers", lambda: _fetch_json(ctx, SEC_TICKERS_URL, headers))
    if data.get("_error"):
        return [
            OsintResult("sec-edgar", posting.company, CheckStatus.UNAVAILABLE, data["_error"])
        ], []
    wanted = normalise_company(posting.company)
    rows = data.get("items") or [v for k, v in data.items() if not k.startswith("_")]
    match = next(
        (
            r
            for r in rows
            if isinstance(r, dict) and normalise_company(r.get("title", "")) == wanted
        ),
        None,
    )
    if match is None:
        return [OsintResult("sec-edgar", posting.company, CheckStatus.OK, "no exact match")], []
    cik = str(match.get("cik_str", ""))
    url = f"https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK={cik}"
    source = Source(f"SEC EDGAR filer {match.get('title')}", url, data["_retrieved_at"])
    summary = f"matched {match.get('title')} (CIK {cik})"
    return [OsintResult("sec-edgar", posting.company, CheckStatus.OK, summary, source=source)], [
        _finding("registry_match", summary, source)
    ]


def check_opencorporates(ctx: OsintContext, posting: JobPosting):
    """Company search in OpenCorporates; needs OPENCORPORATES_API_TOKEN."""
    if not posting.company:
        return [OsintResult("opencorporates", "-", CheckStatus.NOT_APPLICABLE, "No company")], []
    token = ctx.env.get("OPENCORPORATES_API_TOKEN", "")
    if ctx.offline or not token:
        reason = "offline mode" if ctx.offline else "skipped (no API key)"
        return [OsintResult("opencorporates", posting.company, CheckStatus.SKIPPED, reason)], []
    public_url = f"{OPENCORPORATES_URL}?{urlencode({'q': posting.company})}"
    # The token is added only to the request URL, never to anything we store (FR-013).
    request_url = f"{public_url}&{urlencode({'api_token': token})}"
    data = ctx.cached(f"oc:{posting.company.lower()}", lambda: _fetch_json(ctx, request_url))
    if data.get("_error"):
        error = data["_error"].replace(token, "***")
        return [OsintResult("opencorporates", posting.company, CheckStatus.UNAVAILABLE, error)], []
    companies = data.get("results", {}).get("companies", [])
    wanted = normalise_company(posting.company)
    for item in companies:
        company = item.get("company", {})
        if normalise_company(company.get("name", "")) == wanted:
            url = company.get("opencorporates_url") or public_url
            source = Source(f"OpenCorporates: {company.get('name')}", url, data["_retrieved_at"])
            summary = (
                f"matched {company.get('name')} ({company.get('jurisdiction_code')}, "
                f"status: {company.get('current_status') or 'unknown'})"
            )
            return [
                OsintResult(
                    "opencorporates", posting.company, CheckStatus.OK, summary, source=source
                )
            ], [_finding("registry_match", summary, source)]
    return [OsintResult("opencorporates", posting.company, CheckStatus.OK, "no exact match")], []


ALL_CHECKS = (
    check_contacts,
    check_domain_age,
    check_mx,
    check_website,
    check_sec_edgar,
    check_opencorporates,
)


def run_all(ctx: OsintContext, posting: JobPosting):
    """Run every check; a crash in one check is recorded, never fatal."""
    results: list[OsintResult] = []
    findings: list[Finding] = []
    for check in ALL_CHECKS:
        name = check.__name__.removeprefix("check_")
        try:
            res, found = check(ctx, posting)
        except Exception as exc:  # pylint: disable=broad-exception-caught
            log.exception("OSINT check %s failed", name)
            res, found = [OsintResult(name, "-", CheckStatus.UNAVAILABLE, f"error: {exc}")], []
        results.extend(res)
        findings.extend(found)
    return results, findings
