"""Dependabot keeps every package in poetry.lock up to date (#197).

By default Dependabot version updates cover only the dependencies declared in
the manifest; lock-only (transitive) packages drift until something forces
them all at once (#95: two had no cp315 wheel and blocked Python 3.15).
``allow: dependency-type: all`` covers "also the dependencies of direct
dependencies" for ``pip``, the ecosystem Poetry projects use
(https://docs.github.com/en/code-security/dependabot/working-with-dependabot/dependabot-options-reference#allow).
"""

from pathlib import Path

import yaml

DEPENDABOT = Path(__file__).resolve().parent.parent / ".github" / "dependabot.yml"


def _pip_update():
    config = yaml.safe_load(DEPENDABOT.read_text(encoding="utf-8"))
    return next(u for u in config["updates"] if u["package-ecosystem"] == "pip")


def test_dependabot_updates_lock_only_dependencies():
    """``all`` keeps direct dependencies covered and adds the transitive ones.

    An ``allow`` list is exclusive ("exactly which dependencies to maintain"),
    so any narrower entry would drop direct or transitive packages.
    """
    assert _pip_update().get("allow") == [{"dependency-type": "all"}]
