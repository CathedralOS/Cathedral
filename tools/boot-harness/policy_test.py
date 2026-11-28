#!/usr/bin/env python3
"""Run the hosted Cathedral boot policies in Psi and as native programs."""

import argparse
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

from run import ROOT, compiler_command, run_checked


FIXTURES = ("root-geometry", "paging-profile", "firmware-root", "table-walk", "table-clone",
            "handoff-storage", "inactive-tables", "storage-layout")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default=os.environ.get("OMEGA_BIN"))
    parser.add_argument("--omega-repo", type=Path,
                        default=os.environ.get("OMEGA_REPO", ROOT.parent / "Omega"))
    args = parser.parse_args()
    system = platform.system()
    architecture = platform.machine().lower()
    target = {
        ("Linux", "x86_64"): "linux_x86_64",
        ("Darwin", "arm64"): "macos_arm64",
        ("Windows", "amd64"): "windows_x86_64",
    }.get((system, architecture))
    if target is None:
        parser.error(f"These fixtures have no shared native entry for {system} {architecture}")
    command, cwd = compiler_command(args.compiler, args.omega_repo.resolve())
    output = ROOT / "build" / "boot-policy"
    output.mkdir(parents=True, exist_ok=True)
    executable = "omega-program.exe" if system == "Windows" else "omega-program"
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        for name in FIXTURES:
            project = Path(__file__).resolve().parent / name
            entry = project / "build.omg"
            run_checked(command + ["packages", "update", "--target", target,
                                   "--project", str(project)], cwd=cwd)
            run_checked(command + ["run", "--target", target, str(entry)], cwd=cwd)
            native = Path(tmp) / name
            run_checked(command + ["build", "--target", target, "--build-dir",
                                   str(native), str(entry)], cwd=cwd)
            run_checked([native / executable])
            print(f"PASS {name} on {target} (Psi and native)", flush=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Boot policy check failed: {error}")
