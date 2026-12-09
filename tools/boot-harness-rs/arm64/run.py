#!/usr/bin/env python3
"""Build ARM64 pure-Omega user portability images and verify ELF limits."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import omega_tool


def check_elf_limits(source):
    target = Path(source).resolve()
    binary = omega_tool.ensure_native_tool('elf-limits')
    result = subprocess.run(
        [
            str(binary),
            '--geometry', str(ROOT / 'source/kernel/core/user_tasks/elf.omg'),
            str(target),
        ],
        cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    if result.stdout:
        print(result.stdout, end='', flush=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or f'{target}: elf-limits check failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fault', choices=('guard', 'text-write', 'rodata-write', 'heap-execute', 'stack-execute', 'heap-alias-execute', 'stack-alias-execute', 'stack-exhaustion', 'irq-stack-exhaustion', 'stack-entry'))
    parser.add_argument('--release', action='store_true')
    parser.add_argument('--kernel-only', action='store_true')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--timeout', type=int, default=90)
    parser.add_argument('--qemu', default='qemu-system-aarch64')
    parser.add_argument('--firmware', type=Path)
    args = parser.parse_args()
    out = ROOT / 'build/arm64'
    boot = out / 'esp/EFI/BOOT'
    boot.mkdir(parents=True, exist_ok=True)
    if not args.kernel_only:
        omega_user = ROOT / 'tools/omega-user/build.py'
        shared_elf = subprocess.check_output(
            [sys.executable, str(omega_user), '--target', 'linux_arm64',
             str(ROOT / 'source/distribution/lab/shared-memory/native')],
            cwd=ROOT, text=True).strip()
        portability_elf = subprocess.check_output(
            [sys.executable, str(omega_user), '--target', 'linux_arm64',
             str(ROOT / 'source/distribution/lab/portability/native')],
            cwd=ROOT, text=True).strip()
        check_elf_limits(shared_elf)
        check_elf_limits(portability_elf)
    raise SystemExit('The Rust ARM64 kernel in source-rs/ has been retired; ARM64 UEFI boot awaits Omega uefi_arm64 kernel target support.')


if __name__ == '__main__':
    main()
