"""Release-age gate: no lock change may bring a release younger than the cooldown.

Dependabot's ``cooldown`` does not cover lock-only Poetry dependencies (#209,
https://github.com/dependabot/dependabot-core/issues/16854): its update checker
filters young versions, but the updater then runs
``poetry update <dep> --lock`` without pinning the chosen version, so Poetry
resolves to the newest release. #208 brought python-discovery 1.9.11 minutes
after it reached PyPI. The ``release-age`` job closes that gap for every lock
change, whoever made it; ``solver.min-release-age`` in poetry.toml applies the
same rule to a local ``poetry lock`` / ``poetry update``.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import yaml

from scripts.check_release_age import (
    EXEMPT_LABEL,
    changed_packages,
    cooldown_days,
    main,
    too_recent,
    upload_time,
)

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"
NOW = datetime(2026, 12, 9, 0, 13, tzinfo=UTC)


def _lock(*packages, source=None):
    """Build a minimal poetry.lock text with the given (name, version) pairs."""
    blocks = []
    for name, version in packages:
        block = f'[[package]]\nname = "{name}"\nversion = "{version}"\n'
        if source and name == source:
            block += '\n[package.source]\ntype = "git"\nurl = "https://example.invalid/x.git"\n'
        blocks.append(block)
    return "\n".join(blocks)


def _pypi(uploads):
    """Fake PyPI JSON API: {(name, version): [upload ISO times]}."""

    def fetch(name, version):
        times = uploads[(name, version)]
        return {"urls": [{"upload_time_iso_8601": t} for t in times]}

    return fetch


class TestCooldownDays:
    """The minimum age is read from poetry.toml and must be a usable number."""

    def test_reads_min_release_age_from_poetry_toml(self):
        assert cooldown_days("[solver]\nmin-release-age = 7\n") == 7

    def test_missing_setting_is_an_error(self):
        """No setting would mean no cooldown: fail instead of passing everything."""
        with pytest.raises(ValueError, match="min-release-age"):
            cooldown_days("[virtualenvs]\nin-project = true\n")

    @pytest.mark.parametrize("value", ["0", '"7"', "-1"])
    def test_non_positive_or_non_integer_is_an_error(self, value):
        with pytest.raises(ValueError, match="min-release-age"):
            cooldown_days(f"[solver]\nmin-release-age = {value}\n")


class TestChangedPackages:
    """Only releases the lock change brings are checked."""

    def test_bumped_and_added_packages(self):
        base = _lock(("click", "8.3.1"), ("idna", "3.20"))
        head = _lock(("click", "8.5.1"), ("idna", "3.20"), ("trio", "0.35.0"))
        assert changed_packages(base, head) == [("click", "8.5.1"), ("trio", "0.35.0")]

    def test_removed_and_unchanged_packages_are_ignored(self):
        base = _lock(("click", "8.3.1"), ("idna", "3.20"))
        assert changed_packages(base, _lock(("idna", "3.20"))) == []

    def test_package_not_from_pypi_is_an_error(self):
        """Its age cannot be checked on PyPI: unknown is not safe."""
        head = _lock(("mylib", "1.0"), source="mylib")
        with pytest.raises(ValueError, match="mylib"):
            changed_packages(_lock(), head)


class TestUploadTime:
    """A release's time is when its first file reached PyPI."""

    def test_earliest_file_upload_is_the_release_time(self):
        fetch = _pypi({("x", "1"): ["2026-12-05T10:00:00Z", "2026-12-04T09:00:00.5Z"]})
        assert upload_time("x", "1", fetch) == datetime(
            2026, 12, 4, 9, 0, 0, 500000, tzinfo=UTC
        )

    def test_release_without_files_is_an_error(self):
        with pytest.raises(ValueError, match="x 1"):
            upload_time("x", "1", _pypi({("x", "1"): []}))


class TestTooRecent:
    """A release passes once it is at least the cooldown old."""

    def test_flags_only_releases_younger_than_the_cooldown(self):
        """The #208 case: python-discovery published minutes before the PR."""
        fetch = _pypi(
            {
                ("python-discovery", "1.9.11"): ["2026-12-09T00:03:37Z"],
                ("virtualenv", "21.16.0"): ["2026-12-05T04:00:00Z"],
                ("click", "8.5.1"): ["2026-11-01T00:00:00Z"],
            }
        )
        packages = [
            ("click", "8.5.1"),
            ("python-discovery", "1.9.11"),
            ("virtualenv", "21.16.0"),
        ]
        flagged = too_recent(packages, NOW, 7, fetch)
        assert [line.split(":")[0] for line in flagged] == [
            "python-discovery 1.9.11",
            "virtualenv 21.16.0",
        ]
        assert "0.0 days" in flagged[0]

    def test_exactly_the_cooldown_passes(self):
        published = (NOW - timedelta(days=7)).isoformat()
        assert not too_recent([("x", "1")], NOW, 7, _pypi({("x", "1"): [published]}))

    def test_just_under_the_cooldown_fails(self):
        published = (NOW - timedelta(days=7) + timedelta(seconds=1)).isoformat()
        assert too_recent([("x", "1")], NOW, 7, _pypi({("x", "1"): [published]}))


class TestMain:
    """Exit 0 only when every changed release is old enough or the PR is exempt."""

    @pytest.fixture
    def files(self, tmp_path):
        """poetry.toml with a 7-day cooldown and a lock that bumps x 1 -> 2."""
        (tmp_path / "poetry.toml").write_text(
            "[solver]\nmin-release-age = 7\n", encoding="utf-8"
        )
        (tmp_path / "base.lock").write_text(_lock(("x", "1")), encoding="utf-8")
        (tmp_path / "head.lock").write_text(_lock(("x", "2")), encoding="utf-8")
        return tmp_path

    def _run(self, files, published, labels=""):
        fetch = _pypi({("x", "2"): [published]})
        args = [
            str(files / "base.lock"),
            str(files / "head.lock"),
            str(files / "poetry.toml"),
        ]
        return main(args, {"LABELS": labels}, now=NOW, fetch_json=fetch)

    def test_old_enough_passes(self, files, capsys):
        assert self._run(files, "2026-11-01T00:00:00Z") == 0
        assert "OK" in capsys.readouterr().out

    def test_too_recent_fails_and_names_the_release(self, files, capsys):
        assert self._run(files, "2026-12-08T00:00:00Z") == 1
        err = capsys.readouterr().err
        assert "x 2" in err
        assert EXEMPT_LABEL in err, "the error must say how to exempt an urgent fix"

    def test_exempt_label_passes_but_still_lists_the_release(self, files, capsys):
        labels = f"dependencies\n{EXEMPT_LABEL}\n"
        assert self._run(files, "2026-12-08T00:00:00Z", labels) == 0
        assert "x 2" in capsys.readouterr().out

    def test_label_containing_the_word_does_not_exempt(self, files):
        """Label names may hold spaces (``priority: P1``): one name per line."""
        assert self._run(files, "2026-12-08T00:00:00Z", f"not {EXEMPT_LABEL}") == 1

    def test_similar_label_does_not_exempt(self, files):
        assert self._run(files, "2026-12-08T00:00:00Z", f"not-{EXEMPT_LABEL}") == 1


def _job():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["release-age"]


class TestWorkflow:
    """The release-age job compares the PR's lock with master's (merge commit)."""

    def test_checkout_keeps_the_merge_commit_parent(self):
        """On a PR the checkout is the merge commit; HEAD^1 is master's tip."""
        checkout = _job()["steps"][0]
        assert checkout["uses"].startswith("actions/checkout@")
        assert checkout["with"]["fetch-depth"] == 2
        assert checkout["with"]["persist-credentials"] is False

    def test_check_runs_only_on_pull_requests(self):
        """A push to master was already checked as a PR; the job still succeeds."""
        steps = [
            s for s in _job()["steps"] if "check_release_age.py" in s.get("run", "")
        ]
        assert len(steps) == 1
        assert steps[0]["if"] == "github.event_name == 'pull_request'"
        assert "git show HEAD^1:poetry.lock" in steps[0]["run"]

    def test_labels_are_read_at_run_time(self):
        """Re-running the job after adding the label must see it. A re-run
        keeps the original event ("the same GITHUB_SHA ... and GITHUB_REF",
        GitHub docs, "Re-running workflows and jobs"), so the labels are read
        from the API, not from the event."""
        step = next(
            s for s in _job()["steps"] if "check_release_age.py" in s.get("run", "")
        )
        assert (
            'labels="$(gh api "repos/$GITHUB_REPOSITORY/pulls/$PR_NUMBER" '
            "--jq '.labels[].name')\"" in step["run"]
        )
        assert 'LABELS="$labels" python3 scripts/check_release_age.py' in step["run"]
        assert _job()["permissions"] == {"contents": "read", "pull-requests": "read"}


def test_dependabot_cooldown_matches_poetry_min_release_age():
    """One number for both: Dependabot's cooldown and the gate's minimum age."""
    poetry_days = cooldown_days((ROOT / "poetry.toml").read_text(encoding="utf-8"))
    config = yaml.safe_load(
        (ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8")
    )
    pip = next(u for u in config["updates"] if u["package-ecosystem"] == "pip")
    assert pip["cooldown"]["default-days"] == poetry_days
