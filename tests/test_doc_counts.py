"""Suite counts and speed-up claims live in one place, or nowhere (#207).

The README metrics hook (scripts/validate_readme_metrics.py) keeps the counts
of the README and its translations accurate. A count written anywhere else has
nobody to update it: three places still described the suite of December 2025
after it had grown several times over. So the docs link to the README instead of
repeating a number, and no page claims a parallel speed-up, which depends on
the machine and on the Grid's session limit.

Only tracked files are checked (``git ls-files``): personal notes are not
published. A count has two digits or more, so that a policy limit such as
"at most 3 tests in quarantine" is not taken for the size of the suite.
"""

import re

import pytest

from scripts import validate_readme_metrics as validator
from tests.helpers.tracked_files import ROOT, tracked_files

DOCS = tracked_files("docs/*.md")
READMES = {validator.README: validator.EN, **validator.TRANSLATIONS}

SUITE_COUNT = re.compile(
    r"\b\d{2,}\s+(?:unit|integration|e2e|bdd|behave|pytest|"
    r"unit[áa]ri[oa]s?|de integra(?:ção|ción)|"
    r"tests?|scenarios?|testes?|cenários?|pruebas?|escenarios?)\b",
    re.IGNORECASE,
)
SPEED_UP = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:%|x)\s+(?:faster|mais rápid[oa]|más rápid[oa])",
    re.IGNORECASE,
)


def _read(relative):
    return (ROOT / relative).read_text(encoding="utf-8")


def _without_hook_counts(text, locale):
    """Drop the summary lines whose numbers the hook rewrites."""
    for _, template in locale.summary:
        pattern = r"\d+".join(re.escape(part) for part in template.split("{n}"))
        text = re.sub(pattern, "", text, count=1)
    return text


def test_docs_are_found():
    assert "docs/PARALLEL_TESTING.md" in DOCS


@pytest.mark.parametrize("relative", DOCS)
def test_docs_do_not_repeat_suite_counts(relative):
    stale = SUITE_COUNT.findall(_read(relative))
    assert not stale, f"link to the README counts instead of repeating {stale}"


@pytest.mark.parametrize("relative", READMES)
def test_readme_counts_are_all_kept_by_the_hook(relative):
    text = _without_hook_counts(_read(relative), READMES[relative])
    stale = SUITE_COUNT.findall(text)
    assert not stale, f"the metrics hook does not update {stale}"


@pytest.mark.parametrize("relative", [*READMES, *DOCS])
def test_no_page_claims_a_measured_speed_up(relative):
    claims = SPEED_UP.findall(_read(relative))
    assert not claims, f"a speed-up nobody re-measures goes stale: {claims}"
