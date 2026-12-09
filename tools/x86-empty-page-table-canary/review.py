#!/usr/bin/env python3
"""Check the detached x86 page-image validators with their production dependencies."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = Path(__file__).resolve().parent / 'reviewer'

_HARNESS_DIR = str(ROOT / 'tools/boot-harness-rs')
if _HARNESS_DIR not in sys.path:
    sys.path.append(_HARNESS_DIR)
import omega_tool


def _resolve_compiler(explicit):
    if explicit:
        found = shutil.which(explicit)
        return str(Path(found or explicit).resolve())
    return omega_tool.find_compiler()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', default=os.environ.get('OMEGA_BIN'))
    parser.add_argument('--target', default='uefi_x86_64')
    parser.add_argument('--exercise-host', choices=('linux_x86_64', 'linux_arm64', 'macos_arm64', 'windows_x86_64'),
                        help='Run the zero-page and dirty-last-slot checks in both Psi and native code on this host.')
    args = parser.parse_args()
    compiler = _resolve_compiler(args.compiler)
    binary = omega_tool.ensure_native_package(TOOL_DIR, 'x86-page-canary-reviewer')
    env = omega_tool.omega_env(compiler)
    forwarded = [
        f'{key}={env[key]}'
        for key in ('HOME', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA', 'OMEGA_LIBRARY_ROOT', 'PATH', 'TMPDIR', 'TEMP', 'TMP')
        if key in env
    ]
    subprocess.run(
        [str(binary), 'review', str(ROOT), compiler, args.target, args.exercise_host or '-', *forwarded],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        check=True,
    )


if __name__ == '__main__':
    main()
