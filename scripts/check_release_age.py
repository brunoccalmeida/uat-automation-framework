#!/usr/bin/env python3
"""Fail when a poetry.lock change brings a release younger than the cooldown.

Why (#209): Dependabot's ``cooldown`` misses lock-only Poetry dependencies.
Its update checker filters young versions, but the updater then runs
``poetry update <dep> --lock`` without pinning the chosen one, so Poetry takes
the newest release (https://github.com/dependabot/dependabot-core/issues/16854).
This gate checks every lock change, from Dependabot or from a person.

Usage: ``check_release_age.py BASE_LOCK HEAD_LOCK [POETRY_TOML]``

- The minimum age comes from ``[solver] min-release-age`` in poetry.toml, the
  setting Poetry itself applies to a local ``poetry lock`` / ``poetry update``.
- A release's time is its first file upload on PyPI (the JSON API's
  ``upload_time_iso_8601``), when the version became installable.
- An urgent fix (a security update) passes when the PR carries the
  ``cooldown-exempt`` label, given as newline-separated names in ``LABELS``;
  the young releases are still listed in the log.

Runs on the runner's system Python, so it uses the standard library only.
Any error (network, unknown package source) fails: unknown is not safe.

Exit code 0 = every changed release is old enough, or the PR is exempt
Exit code 1 = some changed release is too recent
"""

import json
import os
import sys
import tomllib
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

EXEMPT_LABEL = "cooldown-exempt"
PYPI_JSON = "https://pypi.org/pypi/{name}/{version}/json"

FetchJson = Callable[[str, str], dict]


def cooldown_days(poetry_toml: str) -> int:
    """Return ``[solver] min-release-age``, which must be a positive integer."""
    days = tomllib.loads(poetry_toml).get("solver", {}).get("min-release-age")
    if not isinstance(days, int) or isinstance(days, bool) or days < 1:
        raise ValueError(
            f"poetry.toml needs [solver] min-release-age >= 1, got {days!r}"
        )
    return days


def _packages(lock: str) -> dict[tuple[str, str], dict]:
    return {
        (p["name"], p["version"]): p for p in tomllib.loads(lock).get("package", [])
    }


def changed_packages(base_lock: str, head_lock: str) -> list[tuple[str, str]]:
    """Return the (name, version) pairs in head that base does not have."""
    base = _packages(base_lock)
    changed = sorted(key for key in _packages(head_lock).items() if key[0] not in base)
    not_pypi = [f"{name} {version}" for (name, version), p in changed if "source" in p]
    if not_pypi:
        raise ValueError(f"cannot check the age of releases not from PyPI: {not_pypi}")
    return [key for key, _ in changed]


def upload_time(name: str, version: str, fetch_json: FetchJson) -> datetime:
    """Return the first file upload of a release on PyPI."""
    times = [
        f["upload_time_iso_8601"] for f in fetch_json(name, version).get("urls", [])
    ]
    if not times:
        raise ValueError(f"PyPI lists no files for {name} {version}")
    return min(datetime.fromisoformat(t) for t in times)


def too_recent(
    packages: Sequence[tuple[str, str]],
    now: datetime,
    days: int,
    fetch_json: FetchJson,
) -> list[str]:
    """Describe each release published less than ``days`` before ``now``."""
    flagged = []
    for name, version in packages:
        published = upload_time(name, version, fetch_json)
        age = now - published
        if age < timedelta(days=days):
            flagged.append(
                f"{name} {version}: published {published.isoformat()} "
                f"({age.total_seconds() / 86400:.1f} days ago)"
            )
    return flagged


def fetch_pypi(name: str, version: str) -> dict:
    """Read a release from the PyPI JSON API."""
    request = urllib.request.Request(
        PYPI_JSON.format(name=name, version=version),
        headers={"User-Agent": "release-age-check"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main(
    argv: Sequence[str],
    environ: Mapping[str, str],
    now: datetime | None = None,
    fetch_json: FetchJson = fetch_pypi,
) -> int:
    """Check the releases a lock change brings against the cooldown."""
    base_lock, head_lock, *rest = argv
    poetry_toml = rest[0] if rest else "poetry.toml"
    days = cooldown_days(Path(poetry_toml).read_text(encoding="utf-8"))
    packages = changed_packages(
        Path(base_lock).read_text(encoding="utf-8"),
        Path(head_lock).read_text(encoding="utf-8"),
    )
    flagged = too_recent(packages, now or datetime.now(UTC), days, fetch_json)

    if not flagged:
        print(f"OK: {len(packages)} changed release(s), all at least {days} days old")
        return 0
    listing = "\n".join(f"  {line}" for line in flagged)
    # One name per line: label names may hold spaces ("priority: P1")
    if EXEMPT_LABEL in environ.get("LABELS", "").splitlines():
        print(f"Exempt by the '{EXEMPT_LABEL}' label; under {days} days:\n{listing}")
        return 0
    print(
        f"ERROR: releases younger than the {days}-day cooldown (#209):\n{listing}\n"
        f"Wait until they age, or, for an urgent fix, add the '{EXEMPT_LABEL}' "
        "label and re-run this job.",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.environ))
