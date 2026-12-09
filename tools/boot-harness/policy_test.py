#!/usr/bin/env python3
"""Run the hosted Cathedral boot policies in Psi and as native programs via the
standalone pure-Omega `tools/boot-harness/harness-cli/` executable."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from run import ROOT, compiler_command

_BOOT_HARNESS_RS = str(ROOT / "tools/boot-harness-rs")
if _BOOT_HARNESS_RS not in sys.path:
    sys.path.append(_BOOT_HARNESS_RS)
import omega_tool  # noqa: E402

FIXTURES = ("root-geometry", "paging-profile", "firmware-root", "table-walk", "table-clone",
            "handoff-storage", "inactive-tables", "storage-layout")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", default=os.environ.get("OMEGA_BIN"))
    parser.add_argument("--omega-repo", type=Path,
                        default=os.environ.get("OMEGA_REPO", ROOT.parent / "Omega"))
    args = parser.parse_args()
    target, _exe = omega_tool.host_omega_target()
    command, _cwd = compiler_command(args.compiler, args.omega_repo.resolve())
    if len(command) != 1:
        parser.error("Set --compiler / OMEGA_BIN to a built omega binary to run native boot-harness-cli")
    compiler = Path(command[0]).resolve()
    tool = omega_tool.ensure_native_package(
        Path(__file__).resolve().parent / "harness-cli", "boot-harness-cli", compiler=compiler
    )
    env = omega_tool.omega_env()
    output = ROOT / "build" / "boot-policy"
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        cli_args = [str(tool), "--run-policies", str(compiler), str(ROOT), target, str(Path(tmp).resolve())]
        if env.get("OMEGA_LIBRARY_ROOT"):
            cli_args.append(env["OMEGA_LIBRARY_ROOT"])
        subprocess.run(cli_args, cwd=ROOT, stdin=subprocess.DEVNULL, check=True)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Boot policy check failed: {error}")
