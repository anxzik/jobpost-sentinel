"""The single registry of fraud and legitimacy indicators.

Every indicator the tool can report is declared here, with its weight in
log-odds units. Positive weights push the score towards "fraud likely";
negative weights are legitimacy signals that push it down.

This module is also the source for the generated wiki page
``docs/wiki/Scoring-Indicators.md`` (see ``tools/gen_docs.py``), so changing a
weight here without regenerating the docs fails CI.

Weights are expert-assigned priors, informed by the FTC, FBI IC3 and Better
Business Bureau guidance on employment scams (see ``research.md``). They are
meant to be recalibrated against labelled data.
"""

# Regular expressions are easier to review unbroken, so long lines are allowed here.
# pylint: disable=line-too-long

from __future__ import annotations

import re
from dataclasses import dataclass, field

# Bump when any weight, cap, prior or band changes so reports stay comparable.
MODEL_VERSION = "1.0.0"


@dataclass(frozen=True)
class Indicator:
    """Static definition of one indicator."""

    id: str
    title: str
    category: str
    weight: float
    rationale: str
    kind: str  # "text" (matched in the description) or "osint" (from a lookup)
    patterns: tuple[str, ...] = field(default_factory=tuple)

    def compiled(self) -> list[re.Pattern[str]]:
        """Return the case-insensitive compiled text patterns."""
        return [re.compile(p, re.IGNORECASE) for p in self.patterns]


# Maximum total log-odds any one category may contribute. Stops many similar
# text rules (e.g. five payment phrases) from piling up on one weak theme.
CATEGORY_CAPS: dict[str, float] = {
    "payment": 4.0,
    "communication": 2.0,
    "personal-data": 2.5,
    "compensation": 1.8,
    "process": 1.8,
    "style": 1.0,
    "identity": 4.0,
    "infrastructure": 3.0,
    "legitimacy": -3.0,  # negative cap: legitimacy can lower the score by at most 3.0
}

# Log-odds before any evidence. sigmoid(-2.0) ~= 12, so a posting with no
# signals either way lands in "Very unlikely".
PRIOR_LOG_ODDS = -2.0

# (lower bound inclusive, label). Checked from the top down.
BANDS: tuple[tuple[int, str], ...] = (
    (80, "Very likely"),
    (60, "Likely"),
    (40, "Uncertain"),
    (20, "Unlikely"),
    (0, "Very unlikely"),
)

_INDICATORS: tuple[Indicator, ...] = (
    # ---- text indicators -------------------------------------------------
    Indicator(
        id="upfront_payment",
        title="Asks the applicant to pay up front",
        category="payment",
        weight=2.5,
        rationale="Legitimate employers do not charge applicants for training, "
        "equipment, background checks or starter kits (FTC).",
        kind="text",
        patterns=(
            r"\b(pay|paying|purchase|buy)\b.{0,40}\b(fee|deposit|starter kit|training|equipment|software|background check)\b",
            r"\b(training|registration|application|processing|onboarding)\s+fee\b",
            r"\brefundable\s+(deposit|fee)\b",
        ),
    ),
    Indicator(
        id="check_or_overpayment",
        title="Cheque deposit / overpayment pattern",
        category="payment",
        weight=2.5,
        rationale="Fake-cheque scams send a cheque and ask the victim to forward "
        "part of the money before the cheque bounces (FTC, FBI IC3).",
        kind="text",
        patterns=(
            r"\b(deposit|cash|mobile[- ]deposit)\b.{0,30}\b(check|cheque)\b",
            r"\b(check|cheque)\b.{0,60}\b(send|forward|wire)\b.{0,30}\b(remaining|balance|vendor|rest)\b",
        ),
    ),
    Indicator(
        id="irreversible_payment_method",
        title="Mentions gift cards, crypto or wire transfers",
        category="payment",
        weight=2.0,
        rationale="Gift cards, cryptocurrency and wire services are favoured by "
        "scammers because payments cannot be reversed.",
        kind="text",
        patterns=(
            r"\bgift\s*cards?\b",
            r"\b(bitcoin|btc|usdt|crypto(currency)?|ethereum)\b",
            r"\b(western union|moneygram|wire transfer|cash\s*app|zelle)\b",
        ),
    ),
    Indicator(
        id="reshipping",
        title="Package reshipping or forwarding duties",
        category="payment",
        weight=2.2,
        rationale="'Quality control' or 'package handler' jobs that receive and "
        "reship parcels at home are a known money-mule / stolen-goods scheme.",
        kind="text",
        patterns=(
            r"\bre-?ship(ping)?\b",
            r"\b(receive|accept)\b.{0,30}\bpackages?\b.{0,40}\b(home|residence|address)\b",
            r"\bpackage\s+(forwarding|handler|inspector)\b",
        ),
    ),
    Indicator(
        id="off_platform_messaging",
        title="Moves the conversation to an encrypted chat app",
        category="communication",
        weight=1.5,
        rationale="Recruiters who insist on Telegram, WhatsApp, Signal or similar "
        "avoid the job board's own messaging and its fraud monitoring.",
        kind="text",
        patterns=(
            r"\b(telegram|whats\s?app|signal app|wickr|google hangouts|wire app|threema)\b",
            r"\btext\s+(me|us)\s+(at|on)\b",
        ),
    ),
    Indicator(
        id="sensitive_data_request",
        title="Requests sensitive personal or bank data",
        category="personal-data",
        weight=2.0,
        rationale="Asking for SSN, bank login, routing numbers or ID scans in the "
        "advert or before an offer is a sign of identity theft.",
        kind="text",
        patterns=(
            r"\b(social security number|ssn)\b",
            r"\b(bank|routing|account)\s+(number|details|login|information)\b",
            r"\b(copy|photo|scan)\s+of\s+(your\s+)?(driver'?s licen[cs]e|passport|id card|id)\b",
        ),
    ),
    Indicator(
        id="unrealistic_pay",
        title="Pay looks unrealistic for the work described",
        category="compensation",
        weight=1.2,
        rationale="Very high pay for little experience or a few hours a week is a " "classic lure.",
        kind="text",
        patterns=(
            r"\$\s?\d{3,}(,\d{3})*\s*(per|/|a)\s*(hour|hr)\b",
            r"\$\s?\d{1,3}(,\d{3})+\s*(per|/|a)\s*(day|week|wk)\b",
            r"\bearn\s+up\s+to\s+\$",
        ),
    ),
    Indicator(
        id="no_interview_hiring",
        title="Hiring without an interview",
        category="process",
        weight=1.2,
        rationale="Real employers assess candidates; 'no interview, start today' "
        "skips the steps that would expose a fake company.",
        kind="text",
        patterns=(
            r"\bno\s+interview\b",
            r"\b(hired|hire)\s+(immediately|instantly|on the spot)\b",
            r"\binstant\s+(hire|approval)\b",
        ),
    ),
    Indicator(
        id="urgency_pressure",
        title="Pressure to act quickly",
        category="process",
        weight=0.8,
        rationale="Artificial urgency discourages applicants from checking the " "employer.",
        kind="text",
        patterns=(
            r"\b(act|apply|respond|reply)\s+(now|immediately|asap)\b",
            r"\blimited\s+(slots|positions|spots)\b",
            r"\bwithin\s+(24|48)\s+hours\b",
        ),
    ),
    Indicator(
        id="no_experience_high_reward",
        title="'No experience needed' combined with work-from-home",
        category="compensation",
        weight=0.6,
        rationale="Common together in data-entry and assistant scams; weak alone.",
        kind="text",
        patterns=(
            r"\bno\s+(prior\s+)?experience\s+(needed|required|necessary)\b.{0,200}\b(work from home|remote)\b",
            r"\b(work from home|remote)\b.{0,200}\bno\s+(prior\s+)?experience\s+(needed|required|necessary)\b",
        ),
    ),
    Indicator(
        id="shouting_style",
        title="Excessive capitals or exclamation marks",
        category="style",
        weight=0.4,
        rationale="Weak signal on its own, but typical of mass-produced scam ads.",
        kind="text",
    ),
    Indicator(
        id="very_short_description",
        title="Description is unusually short and vague",
        category="style",
        weight=0.6,
        rationale="Real roles describe duties and requirements; scams often do not.",
        kind="text",
    ),
    # ---- identity / contact indicators -------------------------------------
    Indicator(
        id="freemail_contact",
        title="Recruiter uses a free webmail address",
        category="identity",
        weight=1.2,
        rationale="Established companies recruit from their own domain, not "
        "Gmail, Outlook or Yahoo addresses.",
        kind="osint",
    ),
    Indicator(
        id="email_domain_mismatch",
        title="Contact email domain differs from the company's website",
        category="identity",
        weight=1.0,
        rationale="A different, unrelated domain suggests someone impersonating " "the company.",
        kind="osint",
    ),
    Indicator(
        id="lookalike_domain",
        title="Domain imitates a well-known brand",
        category="identity",
        weight=2.5,
        rationale="Typosquatted or brand-plus-word domains (e.g. "
        "amazon-careers-hr.com) are used to impersonate real employers.",
        kind="osint",
    ),
    Indicator(
        id="duplicate_text_other_company",
        title="Same description posted under a different company",
        category="identity",
        weight=1.5,
        rationale="Scammers reuse one template across many fake company names.",
        kind="osint",
    ),
    Indicator(
        id="domain_recently_registered",
        title="Domain registered in the last 90 days",
        category="infrastructure",
        weight=2.0,
        rationale="Most fraudulent recruiting domains are only days or weeks old.",
        kind="osint",
    ),
    Indicator(
        id="domain_young",
        title="Domain registered less than a year ago",
        category="infrastructure",
        weight=0.8,
        rationale="Young domains are more often abusive, though many new "
        "companies are legitimate.",
        kind="osint",
    ),
    Indicator(
        id="no_mx_records",
        title="Contact email domain has no MX record",
        category="infrastructure",
        weight=1.0,
        rationale="Company domains that recruit by email publish MX records; a "
        "domain without one is unlikely to host a real company mailbox.",
        kind="osint",
    ),
    Indicator(
        id="website_unreachable",
        title="Company website does not respond",
        category="infrastructure",
        weight=0.8,
        rationale="A stated website that does not load gives applicants nothing " "to verify.",
        kind="osint",
    ),
    # ---- legitimacy signals (negative weights) -------------------------------
    Indicator(
        id="domain_established",
        title="Domain registered more than 5 years ago",
        category="legitimacy",
        weight=-1.0,
        rationale="Long-lived domains are rarely throwaway scam infrastructure.",
        kind="osint",
    ),
    Indicator(
        id="corporate_email_matches",
        title="Contact email is on the company's own domain",
        category="legitimacy",
        weight=-0.8,
        rationale="Consistent with genuine company recruiting.",
        kind="osint",
    ),
    Indicator(
        id="registry_match",
        title="Company found in a public company registry",
        category="legitimacy",
        weight=-0.8,
        rationale="The named company exists (SEC EDGAR or OpenCorporates). This "
        "does not rule out impersonation of that company.",
        kind="osint",
    ),
)

INDICATORS: dict[str, Indicator] = {i.id: i for i in _INDICATORS}


def get(indicator_id: str) -> Indicator:
    """Return the indicator with ``indicator_id`` or raise ``KeyError``."""
    return INDICATORS[indicator_id]


def all_indicators() -> tuple[Indicator, ...]:
    """Return every indicator in declaration order."""
    return _INDICATORS
