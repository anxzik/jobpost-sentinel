"""The documentation-maintenance tools (constitution principle VI)."""

import importlib.util
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "tools" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # dataclasses look the module up while decorating
    spec.loader.exec_module(module)
    return module


freshness = _load("docs_freshness")
impact = _load("docs_impact")
trace = _load("check_traceability")
links = _load("check_links")
gen = _load("gen_docs")

META = "<!-- doc-meta: owner=@team; last_reviewed={d}; review_every_days=30 -->\n# Page\n"


def _page(tmp_path, monkeypatch, text):
    monkeypatch.setattr(freshness, "ROOT", tmp_path)
    path = tmp_path / "page.md"
    path.write_text(text)
    return path


def test_freshness_states(tmp_path, monkeypatch):
    """Pages are fresh, due soon, overdue, missing metadata, or generated (exempt)."""
    today = date(2026, 12, 17)
    path = _page(tmp_path, monkeypatch, META.format(d="2026-12-10"))
    assert not freshness.check_page(path, today).problem
    assert freshness.check_page(path, today, warn_days=30).warning
    path.write_text(META.format(d="2026-10-01"))
    assert "overdue" in freshness.check_page(path, today).problem
    path.write_text(META.format(d="2027-01-01"))
    assert "future" in freshness.check_page(path, today).problem
    path.write_text("# No meta\n")
    assert "missing doc-meta" in freshness.check_page(path, today).problem
    path.write_text(META.replace("30", "900").format(d="2026-12-10"))
    assert "review_every_days" in freshness.check_page(path, today).problem
    path.write_text(f"{gen.BANNER}\n# Generated\n")
    assert not freshness.check_page(path, today).problem


def test_freshness_bump(tmp_path, monkeypatch):
    """--bump marks a page as reviewed today."""
    path = _page(tmp_path, monkeypatch, META.format(d="2020-01-01"))
    freshness.bump(path, date(2026, 12, 17))
    assert "last_reviewed=2026-12-17" in path.read_text()


def test_repository_docs_are_fresh():
    """Every real doc page in the repository currently passes the freshness check."""
    assert freshness.main([]) == 0


def test_docs_impact_rules():
    """Code changes need doc changes unless waived."""
    assert impact.evaluate(["docs/wiki/Home.md"], "", "")[0]
    assert impact.evaluate(["src/x.py", "CHANGELOG.md"], "", "")[0]
    ok, reason = impact.evaluate(["src/x.py"], "", "")
    assert not ok and "src/x.py" in reason
    assert impact.evaluate(["src/x.py"], "bug, docs::not-needed", "")[0]
    assert impact.evaluate(["src/x.py"], "", "fix typo [docs-not-needed]")[0]


def test_traceability_on_repo():
    """Every FR in the specs is cited by at least one test."""
    assert trace.main() == 0
    defined = trace.defined_requirements(ROOT / "specs")
    assert "FR-001" in defined and len(defined) >= 15


def test_links_and_generated_docs_are_current():
    """Internal links resolve and generated reference pages match the code."""
    assert links.main() == 0
    assert gen.main(["--check"]) == 0


def test_broken_link_detected(tmp_path, monkeypatch):
    """A link to a missing file or wiki page is reported."""
    wiki = tmp_path / "docs" / "wiki"
    wiki.mkdir(parents=True)
    (wiki / "Home.md").write_text("[ok](Home) [bad](Missing) [file](../../nope.md) `[x](y)`")
    monkeypatch.setattr(links, "ROOT", tmp_path)
    problems = links.broken_links(wiki / "Home.md")
    assert problems == ["Missing (no docs/wiki/Missing.md)", "../../nope.md"]
