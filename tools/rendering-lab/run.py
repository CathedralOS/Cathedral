#!/usr/bin/env python3
"""Build and run the pure-Omega scalar rendering benchmark and verification suite."""
import argparse
import csv
import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
HOST_DIR = ROOT / "source/distribution/lab/rendering/host"
CORE_DIR = ROOT / "source/distribution/lab/rendering/core"
CLI_BUILD_DIR = ROOT / "build/rendering-lab-cli"


def _host_target():
    system = platform.system()
    machine = platform.machine().lower()
    mapping = {
        ("Windows", "amd64"): ("windows_x86_64", "omega-program.exe"),
        ("Windows", "x86_64"): ("windows_x86_64", "omega-program.exe"),
        ("Windows", "arm64"): ("windows_arm64", "omega-program.exe"),
        ("Linux", "x86_64"): ("linux_x86_64", "omega-program"),
        ("Linux", "aarch64"): ("linux_arm64", "omega-program"),
        ("Darwin", "arm64"): ("macos_arm64", "omega-program"),
        ("Darwin", "x86_64"): ("macos_x86_64", "omega-program"),
    }
    target = mapping.get((system, machine))
    if target is None:
        raise RuntimeError(f"Unsupported host for tools/rendering-lab: {system} {machine}")
    return target


def _find_compiler():
    exe = "omega.exe" if platform.system() == "Windows" else "omega"
    for var in ("OMEGA_BIN", "OMEGA_USER_BIN"):
        raw = os.environ.get(var)
        if raw and Path(raw).is_file():
            return str(Path(raw).resolve()), var
    cached = ROOT / "build/omega-user/compiler" / exe
    if cached.is_file():
        return str(cached.resolve()), "CACHED"
    installed = shutil.which("omega")
    if installed:
        return installed, "PATH"
    repo = Path(os.environ.get("OMEGA_REPO", ROOT.parent / "Omega"))
    for candidate in (repo / "target/release" / exe, repo / "target/debug" / exe):
        if candidate.is_file():
            return str(candidate.resolve()), "OMEGA_REPO"
    raise RuntimeError(
        "No Omega compiler found to build source/distribution/lab/rendering/host; "
        "set OMEGA_BIN or OMEGA_USER_BIN."
    )


def _library_root(compiler_path):
    if os.environ.get("OMEGA_LIBRARY_ROOT"):
        return os.environ["OMEGA_LIBRARY_ROOT"]
    sibling = Path(compiler_path).resolve().parents[1] / "src/source/library"
    if sibling.is_dir():
        return str(sibling)
    worktree_lib = Path(compiler_path).resolve().parents[2] / "source/library"
    if worktree_lib.is_dir():
        return str(worktree_lib)
    repo = Path(os.environ.get("OMEGA_REPO", ROOT.parent / "Omega"))
    lib_root = repo / "source/library"
    if lib_root.is_dir():
        return str(lib_root.resolve())
    return None


def _input_digest(compiler_path, lib_root):
    digest = hashlib.sha256()
    digest.update(str(compiler_path).encode("utf-8"))
    digest.update(b"\0")
    stat = Path(compiler_path).stat()
    digest.update(f"{stat.st_size}:{stat.st_mtime_ns}\0".encode("utf-8"))
    digest.update(str(lib_root or "").encode("utf-8"))
    digest.update(b"\0")
    for directory in (CORE_DIR, HOST_DIR):
        for path in sorted(directory.glob("*.omg")):
            digest.update(path.relative_to(ROOT).as_posix().encode("utf-8"))
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    return digest.hexdigest()


def ensure_binary():
    target, exe_name = _host_target()
    binary = CLI_BUILD_DIR / exe_name
    stamp = CLI_BUILD_DIR / "source.sha256"
    compiler, _source_kind = _find_compiler()
    lib_root = _library_root(compiler)
    expected = _input_digest(compiler, lib_root)
    if binary.is_file() and stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == expected:
        return binary, compiler, target
    CLI_BUILD_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    if lib_root:
        env["OMEGA_LIBRARY_ROOT"] = lib_root
    result = subprocess.run(
        [compiler, "--target", target, "--build-dir", str(CLI_BUILD_DIR), str(HOST_DIR / "build.omg")],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not binary.is_file():
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"Failed to build rendering host CLI: {detail}")
    stamp.write_text(expected + "\n", encoding="utf-8")
    return binary, compiler, target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/rendering-lab")
    parser.add_argument(
        "--test",
        "--verify",
        dest="test_only",
        action="store_true",
        help="Run the pure-Omega rendering unit and benchmark-accounting tests only.",
    )
    args = parser.parse_args()
    binary, compiler, target = ensure_binary()
    if args.test_only:
        result = subprocess.run(
            [str(binary), "--test"],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            check=True,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
        print(result.stdout, end="")
        return

    command = [str(binary)]
    result = subprocess.run(
        command,
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        check=True,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    rows = list(csv.DictReader(io.StringIO(result.stdout)))
    if len(rows) != 36:
        raise RuntimeError(f"Incomplete rendering comparison: got {len(rows)} rows, expected 36")
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "measurements.csv").write_text(result.stdout, encoding="utf-8", newline="\n")
    context = {
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "omega": compiler,
        "target": target,
        "revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "working_tree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT)),
        "command": command,
        "samples_per_case": 5,
        "timing": "Median host microseconds: metadata resolution, allocation/zeroing, scalar render and copy. Excludes pixel verification and deallocation.",
        "bytes": "Logical pixel buffer lengths/work, not allocator capacity, RSS or physical memory bus traffic. flat-pages rounds sizes; host storage is not MMU isolated across peers.",
    }
    (args.output / "context.json").write_text(
        json.dumps(context, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(result.stdout, end="")
    print(f"PASS: all 36 outputs verified; measurements and context in {args.output}")


if __name__ == "__main__":
    main()
