"""Render an :class:`Assessment` as Markdown, JSON, HTML and a submission packet.

All formats are produced from :func:`report_dict`, which is the documented
contract (``specs/001-job-fraud-detection/contracts/report.schema.json``), so
they cannot disagree with each other.
"""

from __future__ import annotations

import csv
import hashlib
import html
import io
import json
import re
from pathlib import Path
from typing import Any

from .. import __version__, indicators
from ..models import Assessment

SCHEMA_VERSION = "1.0"
SUBMISSION_MAX_CHARS = 1500
DISCLAIMER = (
    "This report is an automated, indicator-based risk estimate produced by "
    "JobPost Sentinel. It is not a finding of fact or an accusation. The "
    "posting, company or people named may be legitimate. Every finding cites "
    "its source so that a human reviewer can verify it before acting."
)
SUBMISSION_GUIDE = (
    "Submit manually: open the posting on Indeed, choose 'Report job', pick the "
    "closest reason (e.g. 'It's a scam' / 'Fraudulent'), and paste the summary "
    "below. Attach or link the full report if Indeed's support team asks for it."
)


def report_dict(assessment: Assessment) -> dict[str, Any]:
    """The canonical JSON structure for a report."""
    data = assessment.to_dict()
    return {
        "schema_version": SCHEMA_VERSION,
        "tool": {"name": "jobpost-sentinel", "version": __version__},
        "model_version": assessment.model_version,
        "generated_at": assessment.generated_at,
        "score": assessment.score,
        "band": assessment.band,
        "confidence": assessment.confidence,
        "explanation": assessment.explanation,
        "posting": data["posting"],
        "findings": data["findings"],
        "contributions": data["contributions"],
        "osint": data["osint"],
        "methodology": methodology_text(),
        "disclaimer": DISCLAIMER,
    }


def methodology_text() -> str:
    """Short description of the scoring model, kept in step with the registry."""
    bands = ", ".join(f"{label} ≥ {low}" for low, label in indicators.BANDS)
    return (
        f"Scoring model {indicators.MODEL_VERSION}. The posting text is matched against "
        "a registry of documented fraud indicators, and its contact details, domains "
        "and company name are cross-checked with public sources (RDAP domain records, "
        "DNS, the company's website, SEC EDGAR and, when configured, OpenCorporates). "
        "Each indicator has a weight in log-odds; weights within a category are capped; "
        f"the total is added to a prior of {indicators.PRIOR_LOG_ODDS} and converted to "
        f"0–100 with the logistic function. Bands: {bands}. Confidence reflects how many "
        "OSINT checks completed and is reported separately from the score."
    )


def _md_escape(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def to_markdown(assessment: Assessment) -> str:
    """Human-readable report."""
    p = assessment.posting
    lines = [
        f"# Job Fraud Assessment: {p.title or 'Untitled posting'}",
        "",
        f"**Fraud-likelihood score: {assessment.score}/100 ({assessment.band})**  ",
        f"**Confidence:** {assessment.confidence}  ",
        f"**Generated:** {assessment.generated_at} by jobpost-sentinel {__version__}"
        f" (model {assessment.model_version})",
        "",
        "> Score scale: 0 = very highly unlikely to be fraudulent, "
        "100 = extremely highly likely to be fraudulent.",
        "",
        "## Summary",
        "",
        assessment.explanation,
        "",
        "## Posting",
        "",
        "| Field | Value |",
        "|---|---|",
    ]
    for label, value in (
        ("URL", p.source_url),
        ("Company", p.company),
        ("Location", p.location),
        ("Salary", p.salary),
        ("Date posted", p.date_posted),
        ("Company website", p.company_website),
        ("Emails", ", ".join(p.emails)),
        ("Phones", ", ".join(p.phones)),
        ("Retrieved", p.retrieved_at),
    ):
        lines.append(f"| {label} | {_md_escape(value) or '—'} |")
    if p.truncated:
        lines += ["", "_The description was longer than 100 kB and was truncated for analysis._"]

    lines += ["", "## Findings", ""]
    if not assessment.findings:
        lines.append("No indicators were observed.")
    contrib = {c.indicator_id: c.log_odds for c in assessment.contributions}
    for n, f in enumerate(assessment.findings, 1):
        effect = contrib.get(f.indicator_id)
        effect_txt = f"{effect:+.2f}" if effect is not None else "not scored (duplicate)"
        lines += [
            f"### {n}. {f.title}",
            "",
            f"- **Indicator:** `{f.indicator_id}` (category: {f.category}, weight {f.weight:+.2f}, "
            f"applied {effect_txt})",
            f"- **Evidence:** {f.evidence}",
            "- **Sources:**",
        ]
        lines += [f"  - [{s.label}]({s.url}) — retrieved {s.retrieved_at}" for s in f.sources]
        lines.append("")

    lines += [
        "## Investigation results (OSINT)",
        "",
        "| Check | Target | Status | Result | Source |",
        "|---|---|---|---|---|",
    ]
    for r in assessment.osint:
        src = f"[link]({r.source.url})" if r.source else "—"
        lines.append(
            f"| {r.provider} | {_md_escape(r.target)} | {r.status.value} | "
            f"{_md_escape(r.summary)} | {src} |"
        )
    lines += [
        "",
        "## How this score was calculated",
        "",
        methodology_text(),
        "",
        "| Indicator | Applied log-odds |",
        "|---|---|",
    ]
    lines += [f"| {c.title} | {c.log_odds:+.2f} |" for c in assessment.contributions]
    lines += [
        f"| _Prior (baseline)_ | {indicators.PRIOR_LOG_ODDS:+.2f} |",
        "",
        "## Disclaimer",
        "",
        DISCLAIMER,
        "",
    ]
    return "\n".join(lines)


def to_json(assessment: Assessment) -> str:
    """Machine-readable report matching the published JSON schema."""
    return json.dumps(report_dict(assessment), indent=2, ensure_ascii=False)


_CSS = (
    "body{font-family:system-ui,sans-serif;max-width:60rem;margin:2rem auto;"
    "padding:0 1rem;line-height:1.5}\n"
    "table{border-collapse:collapse;width:100%}"
    "td,th{border:1px solid #ccc;padding:.4rem;vertical-align:top;text-align:left}"
)


def to_html(assessment: Assessment) -> str:
    """Self-contained HTML (no external assets, everything escaped)."""
    esc = html.escape
    p = assessment.posting
    rows = "".join(
        f"<tr><td>{esc(f.title)}</td><td>{esc(f.evidence)}</td><td>"
        + "<br>".join(
            f'<a href="{esc(s.url)}" rel="noopener noreferrer">{esc(s.label)}</a>'
            for s in f.sources
        )
        + "</td></tr>"
        for f in assessment.findings
    )
    osint = "".join(
        f"<tr><td>{esc(r.provider)}</td><td>{esc(r.target)}</td><td>{esc(r.status.value)}</td>"
        f"<td>{esc(r.summary)}</td></tr>"
        for r in assessment.osint
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Job fraud assessment: {esc(p.title)}</title>
<style>{_CSS}
.score{{font-size:1.6rem;font-weight:700}}</style></head><body>
<h1>Job fraud assessment: {esc(p.title or 'Untitled posting')}</h1>
<p class="score">{assessment.score}/100 – {esc(assessment.band)}</p>
<p><strong>Confidence:</strong> {esc(assessment.confidence)}</p>
<p><strong>Posting:</strong> <a href="{esc(p.source_url)}">{esc(p.source_url)}</a> –
{esc(p.company)} – {esc(p.location)}</p>
<h2>Summary</h2><p>{esc(assessment.explanation)}</p>
<h2>Findings</h2><table><tr><th>Indicator</th><th>Evidence</th><th>Sources</th></tr>{rows}</table>
<h2>Investigation results (OSINT)</h2>
<table><tr><th>Check</th><th>Target</th><th>Status</th><th>Result</th></tr>{osint}</table>
<h2>Method</h2><p>{esc(methodology_text())}</p>
<h2>Disclaimer</h2><p>{esc(DISCLAIMER)}</p>
</body></html>
"""


def to_submission(assessment: Assessment) -> str:
    """Short text for Indeed's 'Report job' form; always ≤ SUBMISSION_MAX_CHARS."""
    p = assessment.posting
    top = [c for c in assessment.contributions if c.log_odds > 0][:4]
    reasons = "\n".join(f"- {c.title}" for c in top) or "- (no strong indicators)"
    sources = []
    for f in assessment.findings:
        for s in f.sources:
            if s.url.startswith("http") and s.url != p.source_url and s.url not in sources:
                sources.append(s.url)
    head = (
        "REQUIRES HUMAN REVIEW BEFORE SENDING\n\n"
        f"Suspected fraudulent job posting: {p.source_url}\n"
        f"Title: {p.title} | Company: {p.company}\n"
        f"Automated fraud-likelihood score: {assessment.score}/100 ({assessment.band}); "
        f"confidence: {assessment.confidence.split(' (')[0]}.\n"
        f"Main reasons:\n{reasons}\n"
    )
    tail = (
        "Indicator-based estimate, not a finding of fact. Full sourced report available on request."
    )
    text = head
    if sources:
        text += "Sources: " + " ".join(sources[:3]) + "\n"
    text += tail
    if len(text) > SUBMISSION_MAX_CHARS:
        text = head[: SUBMISSION_MAX_CHARS - len(tail) - 2] + "…\n" + tail
    return text


def slug_for(assessment: Assessment) -> str:
    """Stable, filesystem-safe folder name for one posting's report."""
    p = assessment.posting
    base = re.sub(r"[^a-z0-9]+", "-", f"{p.company} {p.title}".lower()).strip("-")[:60] or "posting"
    digest = hashlib.sha256((p.source_url or p.description).encode()).hexdigest()[:8]
    return f"{base}-{digest}"


def write_reports(
    assessment: Assessment,
    out_dir: Path,
    formats: set[str],
    threshold: int,
    force_submission: bool = False,
) -> dict[str, Path]:
    """Write the requested formats into ``out_dir/<slug>/``; return the paths."""
    folder = out_dir / slug_for(assessment)
    folder.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}
    renderers = {
        "md": ("report.md", to_markdown),
        "json": ("report.json", to_json),
        "html": ("report.html", to_html),
    }
    for fmt, (name, renderer) in renderers.items():
        if fmt in formats:
            path = folder / name
            path.write_text(renderer(assessment), encoding="utf-8")
            written[fmt] = path
    if assessment.score >= threshold or force_submission:
        path = folder / "submission.txt"
        path.write_text(to_submission(assessment), encoding="utf-8")
        written["submission"] = path
    return written


def write_index(rows: list[tuple[Assessment, dict[str, Path]]], out_dir: Path) -> dict[str, Path]:
    """Batch summary sorted by score, as Markdown and CSV (FR-015)."""
    ordered = sorted(rows, key=lambda r: (-r[0].score, r[0].posting.source_url))
    md = [
        "# JobPost Sentinel batch summary",
        "",
        "| Score | Band | Title | Company | Posting | Report |",
        "|---|---|---|---|---|---|",
    ]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["score", "band", "confidence", "title", "company", "url", "report"])
    for assessment, paths in ordered:
        p = assessment.posting
        report = paths.get("md") or paths.get("json") or paths.get("html")
        rel = report.relative_to(out_dir).as_posix() if report else ""
        md.append(
            f"| {assessment.score} | {assessment.band} | {_md_escape(p.title)} | "
            f"{_md_escape(p.company)} | {p.source_url} | [{rel}]({rel}) |"
        )
        writer.writerow(
            [
                assessment.score,
                assessment.band,
                assessment.confidence,
                p.title,
                p.company,
                p.source_url,
                rel,
            ]
        )
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path, csv_path = out_dir / "index.md", out_dir / "index.csv"
    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    csv_path.write_text(buffer.getvalue(), encoding="utf-8")
    return {"md": md_path, "csv": csv_path}
