"""Offline domain helpers: registrable domain, free-mail list, brand look-alikes.

These need no network access, so they also run in ``--offline`` mode.
"""

from __future__ import annotations

import re
from urllib.parse import urlparse

# Second-level labels under which registrations happen one level deeper
# (example.co.uk). A full Public Suffix List is deliberately not bundled
# (constitution VII); this covers the common cases and is documented.
MULTI_PART_SUFFIXES = {
    "co.uk",
    "org.uk",
    "ac.uk",
    "gov.uk",
    "me.uk",
    "com.au",
    "net.au",
    "org.au",
    "co.nz",
    "co.za",
    "co.in",
    "co.jp",
    "com.br",
    "com.mx",
    "com.cn",
    "com.sg",
    "com.tr",
    "com.ar",
}

FREEMAIL_DOMAINS = {
    "gmail.com",
    "googlemail.com",
    "yahoo.com",
    "ymail.com",
    "rocketmail.com",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "msn.com",
    "aol.com",
    "icloud.com",
    "me.com",
    "mac.com",
    "mail.com",
    "gmx.com",
    "gmx.net",
    "proton.me",
    "protonmail.com",
    "pm.me",
    "yandex.com",
    "yandex.ru",
    "zohomail.com",
    "tutanota.com",
    "tuta.io",
    "mail.ru",
    "inbox.com",
    "yopmail.com",
    "guerrillamail.com",
    "mailinator.com",
    "10minutemail.com",
    "qq.com",
    "163.com",
    "hotmail.co.uk",
    "yahoo.co.uk",
    "btinternet.com",
}

# Frequently impersonated employers -> their real recruiting domains.
BRANDS: dict[str, set[str]] = {
    "amazon": {"amazon.com", "amazon.jobs", "amazon.co.uk", "amazon.ca", "aboutamazon.com"},
    "google": {"google.com", "careers.google.com"},
    "microsoft": {"microsoft.com"},
    "apple": {"apple.com"},
    "walmart": {"walmart.com", "walmartcareers.com"},
    "target": {"target.com", "corporate.target.com"},
    "fedex": {"fedex.com"},
    "ups": {"ups.com", "jobs-ups.com"},
    "usps": {"usps.com", "usps.gov"},
    "dhl": {"dhl.com"},
    "pfizer": {"pfizer.com"},
    "deloitte": {"deloitte.com"},
    "netflix": {"netflix.com", "netflixhouse.com"},
    "paypal": {"paypal.com"},
    "costco": {"costco.com"},
    "homedepot": {"homedepot.com", "careers.homedepot.com"},
    "walgreens": {"walgreens.com"},
    "jpmorgan": {"jpmorgan.com", "jpmorganchase.com", "chase.com"},
    "wellsfargo": {"wellsfargo.com"},
    "indeed": {"indeed.com"},
    "meta": {"meta.com", "facebook.com", "metacareers.com"},
}
JOB_WORDS = {
    "career",
    "careers",
    "jobs",
    "job",
    "hr",
    "hiring",
    "recruit",
    "recruiting",
    "staffing",
}


def host_of(value: str) -> str:
    """Return the lower-case host of a URL, e-mail address or bare host."""
    value = value.strip().lower()
    if "@" in value and "://" not in value:
        return value.rsplit("@", 1)[1].strip(".")
    if "://" not in value:
        value = "http://" + value
    return (urlparse(value).hostname or "").strip(".")


def registrable_domain(host: str) -> str:
    """Best-effort registrable domain: ``jobs.example.co.uk`` -> ``example.co.uk``."""
    host = host_of(host)
    labels = host.split(".")
    if len(labels) < 2:
        return host
    if ".".join(labels[-2:]) in MULTI_PART_SUFFIXES and len(labels) >= 3:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def is_freemail(email_or_domain: str) -> bool:
    """True when the address or domain belongs to a free web-mail provider."""
    host = host_of(email_or_domain)
    return host in FREEMAIL_DOMAINS or registrable_domain(host) in FREEMAIL_DOMAINS


def levenshtein(left: str, right: str) -> int:
    """Classic edit distance (small strings only)."""
    if len(left) < len(right):
        left, right = right, left
    previous = list(range(len(right) + 1))
    for i, lch in enumerate(left, 1):
        current = [i]
        for j, rch in enumerate(right, 1):
            current.append(min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + (lch != rch)))
        previous = current
    return previous[-1]


def _label(domain: str) -> str:
    """The registrable label without its suffix: ``amazon-hr.co.uk`` -> ``amazon-hr``."""
    reg = registrable_domain(domain)
    suffix_len = 2 if ".".join(reg.split(".")[-2:]) in MULTI_PART_SUFFIXES else 1
    return ".".join(reg.split(".")[:-suffix_len])


def lookalike_brand(domain: str, context: str = "") -> str | None:
    """Return the brand a domain appears to imitate, or None.

    Two rules:
    1. A hyphen/digit-separated token equals a brand, or a brand followed by a
       job word (``amazon-careers``, ``walmartjobs``), on a non-official domain.
    2. The label is a near-miss of a brand (edit distance 1, or 2 for brands
       of 6+ letters) *and* the posting text mentions that brand; the context
       requirement avoids flagging unrelated words such as ``ample``.
    """
    reg = registrable_domain(domain)
    if not reg or reg in FREEMAIL_DOMAINS:
        return None
    label = _label(reg)
    tokens = [t for t in re.split(r"[-_.\d]+", label) if t]
    context_l = context.lower()
    for brand, official in BRANDS.items():
        if reg in official:
            return None
        if brand in tokens and len(tokens) > 1:
            return brand
        if label == brand:  # e.g. amazon.xyz
            return brand
        if label.startswith(brand) and label[len(brand) :] in JOB_WORDS:
            return brand
        limit = 2 if len(brand) >= 6 else 1
        if label != brand and len(brand) >= 4 and levenshtein(label, brand) <= limit:
            if brand in context_l:
                return brand
    return None
