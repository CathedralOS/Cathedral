"""Changed-file Omega source formatting helper for Cathedral.

Scopes `omega source format` strictly to `.omg` files under `source/` that were
added or modified relative to a Git base revision (default: `origin/main`), so
formatting is adopted gradually without bulk-reformatting untouched files.
"""

from __future__ import annotations

from pathlib import Path
import subprocess

import omega_tool


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {detail}")
    return result.stdout


def _is_checked_omega_path(relative: str) -> bool:
    normalized = relative.replace("\\", "/")
    return (
        normalized.startswith("source/")
        and normalized.endswith(".omg")
        and "/tests/fixtures/" not in normalized
    )


def changed_omega_files(repo: Path, base: str = "origin/main") -> list[Path]:
    """Return sorted existing `.omg` files under `source/` edited since `base`."""
    commit = _git(repo, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}").strip()
    ancestor = _git(repo, "merge-base", commit, "HEAD").strip()
    tracked = _git(
        repo,
        "diff",
        "--name-only",
        "-z",
        "--diff-filter=ACMT",
        "--no-renames",
        ancestor,
        "--",
        "*.omg",
    )
    untracked = _git(
        repo,
        "ls-files",
        "--others",
        "--exclude-standard",
        "-z",
        "--",
        "*.omg",
    )

    relatives = sorted(
        {
            entry
            for raw in (tracked, untracked)
            for entry in raw.split("\0")
            if entry and _is_checked_omega_path(entry)
        }
    )
    files: list[Path] = []
    for relative in relatives:
        candidate = repo / relative
        if candidate.is_file() and not candidate.is_symlink():
            files.append(candidate)
    return files


def run_format(
    repo: Path,
    *,
    check: bool,
    base: str = "origin/main",
    compiler: str | None = None,
) -> int:
    """Format (or `--check`) edited `.omg` files under `source/` relative to `base`."""
    files = changed_omega_files(repo, base=base)
    if not files:
        print(f"source format: no edited .omg files under source/ relative to {base}", flush=True)
        return 0
    omega = omega_tool.find_compiler(compiler)
    cmd = [omega, "source", "format"]
    if check:
        cmd.append("--check")
    cmd.append("--")
    cmd.extend(str(path) for path in files)
    result = subprocess.run(cmd, cwd=repo, stdin=subprocess.DEVNULL)
    return result.returncode
