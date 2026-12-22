"""List the files Git tracks, for tests that check the published repository."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def tracked_files(pattern: str) -> list[str]:
    """Return the tracked paths matching a Git pathspec, sorted.

    Untracked and ignored files (local personal notes) are left out.
    """
    result = subprocess.run(
        ["git", "ls-files", pattern],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return sorted(result.stdout.split())
