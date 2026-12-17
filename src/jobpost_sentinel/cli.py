"""Command-line interface.

``build_parser()`` is also used by ``tools/gen_docs.py`` to generate the CLI
reference page, so help texts here are the documentation.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from . import __version__, indicators
from .cache import Cache
from .models import JobPosting
from .net import PoliteClient
from .osint.checks import OsintContext
from .pipeline import assess_batch
from .report.render import write_index, write_reports
from .sources import files, indeed

log = logging.getLogger("jobpost_sentinel")
FORMATS = ("md", "json", "html")
EXIT_OK, EXIT_ERROR, EXIT_NOTHING = 0, 1, 2


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--out", type=Path, default=Path("reports"), help="output directory (default: reports)"
    )
    parser.add_argument(
        "--format",
        default="all",
        help="comma-separated report formats: md,json,html or 'all' (default: all)",
    )
    parser.add_argument(
        "--threshold",
        type=int,
        default=60,
        help="write submission.txt when the score is at least this (default: 60)",
    )
    parser.add_argument(
        "--force-submission-packet",
        action="store_true",
        help="write submission.txt regardless of score",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="no network access: text and offline contact analysis only",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=5.0,
        help="minimum seconds between requests to the same host (default: 5)",
    )
    parser.add_argument(
        "--cache-ttl",
        type=int,
        default=7 * 24 * 3600,
        help="seconds to reuse cached OSINT answers (default: 604800)",
    )
    parser.add_argument(
        "-v", "--verbose", action="count", default=0, help="more logging (-v info, -vv debug)"
    )


def build_parser() -> argparse.ArgumentParser:
    """Return the top-level argument parser."""
    parser = argparse.ArgumentParser(
        prog="jobpost-sentinel",
        description="Score job postings for fraud using text analysis and OSINT, and write "
        "sourced reports for manual submission to Indeed.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    analyze = sub.add_parser(
        "analyze",
        help="analyse postings from files or posting URLs",
        description="Analyse one or more postings given as local files (.json, .jsonl, "
        ".html) or posting URLs.",
    )
    analyze.add_argument(
        "--input",
        "-i",
        type=Path,
        action="append",
        default=[],
        help="local posting file; repeatable",
    )
    analyze.add_argument(
        "--url",
        "-u",
        action="append",
        default=[],
        help="posting URL to fetch (robots.txt is respected); repeatable",
    )
    _add_common(analyze)

    crawl = sub.add_parser(
        "crawl",
        help="expand a search-results URL into postings and analyse them",
        description="Fetch a search results page (only if robots.txt allows it), "
        "then fetch and analyse each listed posting.",
    )
    crawl.add_argument("search_url", help="search results URL")
    crawl.add_argument("--max", type=int, default=10, help="maximum postings (default: 10)")
    _add_common(crawl)

    sub.add_parser("indicators", help="print the indicator registry as a Markdown table")

    cache = sub.add_parser("cache", help="manage the local OSINT cache")
    cache.add_argument("action", choices=["purge", "path"], help="purge the cache or show its path")
    return parser


def _formats(value: str) -> set[str]:
    chosen = set(FORMATS) if value == "all" else {v.strip() for v in value.split(",") if v.strip()}
    unknown = chosen - set(FORMATS)
    if unknown:
        raise SystemExit(f"unknown format(s): {', '.join(sorted(unknown))}")
    return chosen


def _configure_logging(verbosity: int) -> None:
    level = logging.WARNING - 10 * min(verbosity, 2)
    logging.basicConfig(level=level, format="%(levelname)s %(name)s: %(message)s")
    # httpx logs full request URLs at INFO, which could include API keys in
    # query strings (FR-013). Keep it at WARNING whatever our verbosity.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def indicators_table() -> str:
    """Markdown table of every indicator; used by the CLI and the docs generator."""
    lines = [
        "| ID | Title | Category | Weight | Source | Why it matters |",
        "|---|---|---|---|---|---|",
    ]
    for ind in indicators.all_indicators():
        origin = "posting text" if ind.kind == "text" else "OSINT / contact data"
        lines.append(
            f"| `{ind.id}` | {ind.title} | {ind.category} | {ind.weight:+.1f} | "
            f"{origin} | {ind.rationale} |"
        )
    return "\n".join(lines)


def _run_analysis(args: argparse.Namespace, postings: list[JobPosting], client) -> int:
    cache = None if args.offline else Cache(ttl_seconds=args.cache_ttl)
    ctx = OsintContext(client=client, cache=cache)
    formats = _formats(args.format)
    rows = []
    for assessment in assess_batch(postings, ctx):
        paths = write_reports(
            assessment, args.out, formats, args.threshold, args.force_submission_packet
        )
        rows.append((assessment, paths))
        print(f"{assessment.score:3d}/100 {assessment.band:<13} {assessment.posting.source_url}")
    if len(rows) > 1:
        index = write_index(rows, args.out)
        print(f"batch summary: {index['md']}")
    if cache:
        cache.close()
    return EXIT_OK if rows else EXIT_NOTHING


def _fetch_all(client: PoliteClient, urls: list[str]) -> list[JobPosting]:
    postings = []
    for url, result in indeed.crawl(client, urls):
        if isinstance(result, Exception):
            print(f"skipped {url}: {result}", file=sys.stderr)
        else:
            postings.append(result)
    return postings


def _collect_postings(args: argparse.Namespace, client) -> list[JobPosting] | None:
    """Load or fetch the postings for ``analyze``/``crawl``; None on a usage error."""
    needs_network = args.command == "crawl" or bool(getattr(args, "url", []))
    if needs_network and client is None:
        what = "crawl" if args.command == "crawl" else "--url"
        print(f"{what} needs network access; remove --offline", file=sys.stderr)
        return None
    if args.command == "crawl":
        urls = indeed.expand_search(client, args.search_url, args.max)
        return _fetch_all(client, urls)
    postings = [p for path in args.input for p in files.load(path)]
    if args.url:
        postings += _fetch_all(client, args.url)
    return postings


def main(argv: list[str] | None = None) -> int:
    """Entry point for the ``jobpost-sentinel`` command."""
    args = build_parser().parse_args(argv)
    if args.command == "indicators":
        print(indicators_table())
        return EXIT_OK
    if args.command == "cache":
        cache = Cache()
        if args.action == "path":
            print(cache.path)
        else:
            print(f"removed {cache.purge()} cached entries from {cache.path}")
        cache.close()
        return EXIT_OK

    _configure_logging(args.verbose)
    client = None if args.offline else PoliteClient(delay=args.delay)
    try:
        postings = _collect_postings(args, client)
        if postings is None:
            return EXIT_ERROR
        if not postings:
            print("no postings to analyse", file=sys.stderr)
            return EXIT_NOTHING
        return _run_analysis(args, postings, client)
    except Exception as exc:  # pylint: disable=broad-exception-caught
        log.debug("fatal error", exc_info=True)
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    finally:
        if client is not None:
            client.close()


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
