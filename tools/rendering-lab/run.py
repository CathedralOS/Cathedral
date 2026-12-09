#!/usr/bin/env python3
"""Build and run the pure-Omega scalar rendering benchmark and verification suite."""
import argparse
import datetime
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
HOST_DIR = ROOT / "source/distribution/lab/rendering/host"
CORE_DIR = ROOT / "source/distribution/lab/rendering/core"
CLI_BUILD_DIR = ROOT / "build/rendering-lab-cli"

_HARNESS_DIR = str(ROOT / "tools/boot-harness-rs")
if _HARNESS_DIR not in sys.path:
    sys.path.append(_HARNESS_DIR)
import omega_tool


def ensure_binary():
    compiler = omega_tool.find_compiler()
    target, _exe = omega_tool.host_omega_target()
    binary = omega_tool.ensure_native_package(
        HOST_DIR,
        "rendering-lab-cli",
        compiler=compiler,
        extra_source_dirs=(CORE_DIR,),
        out_dir=CLI_BUILD_DIR,
    )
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
        subprocess.run([str(binary), "--test"], cwd=ROOT, stdin=subprocess.DEVNULL, check=True)
        return
    command = [
        str(binary),
        "--output", str(args.output),
        "--compiler", str(compiler),
        "--target", target,
        "--platform", platform.platform(),
        "--processor", platform.processor(),
        "--utc", datetime.datetime.now(datetime.timezone.utc).isoformat(),
    ]
    git_exe = shutil.which("git")
    if git_exe:
        command.extend(["--git", str(Path(git_exe).resolve())])
    subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL, check=True)


if __name__ == "__main__":
    main()
