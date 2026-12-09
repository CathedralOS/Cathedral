#!/usr/bin/env python3
"""Prove shared volume decoding and byte IO over the guest's granted ATA disk."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import disk_image
import protocol_test
import run as harness
import volume_cli

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BLOCK = 4096
SIZE = 4 * 1024 * 1024


def command(*args, cwd=ROOT):
    return subprocess.run(args, cwd=cwd, check=True, text=True, capture_output=True)


def seed(executable, output, size=SIZE, cow=True):
    del executable, cow
    path = output / 'guest.raw'
    expected = output / 'expected.raw'
    volume_cli.format_lab(path, size, '1')
    shutil.copyfile(path, expected)
    return path, expected


def run(args):
    profile = HERE / 'profiles/volume.json'
    build = [sys.executable, str(HERE / 'run.py'), '--profile', str(profile), '--build-only']
    if args.release:
        build.append('--release')
    subprocess.run(build, cwd=ROOT, check=True)
    volume_cli.ensure_binary()
    output = harness.BUILD / 'volume' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)  # Every run owns a new image; never reset a session disk.
    shutil.copytree(harness.BUILD / 'volume-interactive/esp', output / 'esp')
    path, expected = seed(None, output, cow=True)
    qemu = harness.find_qemu()
    boot = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')]
    boot += harness.firmware_args(qemu, output)
    boot += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
    boot += disk_image.arguments(path)
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

    def observe(name, marker):
        protocol_test.run(boot, output, args.timeout, flags, f'Cathedral volume: {marker}', abrupt=True)
        for log in ('serial.log', 'qemu.log'):
            shutil.copyfile(output / log, output / f'{name}-{log}')
        try:
            volume_cli.compare_exact(expected, path)
        except RuntimeError as error:
            raise RuntimeError(f'{name}: {error}') from error

    volume_cli.patch_lab('write-expect', expected, SIZE)
    observe('write', 'flushed')
    observe('cold-boot', 'reopened')
    # Damage only disposable fixtures. A single damaged envelope is tolerated;
    # losing both copies is refused before any writes, with the whole image checked.
    volume_cli.patch_lab('flip-copy0', expected, SIZE)
    volume_cli.patch_lab('flip-copy0', path, SIZE)
    observe('single-copy', 'reopened')
    volume_cli.patch_lab('flip-copy1-gen2', expected, SIZE)
    volume_cli.patch_lab('flip-copy1-gen2', path, SIZE)
    observe('both-copies', 'refused')
    # Reopen an intact post-guest volume in the pure-Omega host CoW volume CLI.
    verified = output / 'host-reopen.raw'
    shutil.copyfile(expected, verified)
    volume_cli.patch_lab('restore-both', verified, SIZE)
    reopened = volume_cli.open_volume(verified, BLOCK, SIZE)
    (output / 'host-open.txt').write_text(reopened, encoding='utf-8')
    sources = [profile, Path(__file__), HERE / 'disk_image.py', HERE / 'protocol_test.py', HERE / 'run.py',
               HERE / 'volume_cli.py',
               * (ROOT / 'tools/volume-cli').glob('*.omg'),
               * (ROOT / 'source/distribution/lab/volume').rglob('*.omg'),
               * (ROOT / 'source/platform/drivers/ata-pio').rglob('*.omg'),
               * (ROOT / 'source/platform/libraries/storage-volume').rglob('*.omg'),
               * (ROOT / 'source/platform/libraries/storage-engine').rglob('*.omg'),
               ROOT / 'source/kernel/boot/uefi/build.omg']
    context = {'revision': command('git', 'rev-parse', 'HEAD').stdout.strip(), 'release': args.release,
               'omega': command(harness.elf_trim._find_compiler(), '--version', cwd=ROOT).stdout.strip(),
               'qemu': command(qemu, '--version').stdout.strip(),
               'boot_sha256': hashlib.sha256((output / 'esp/EFI/BOOT/BOOTX64.EFI').read_bytes()).hexdigest(),
               'checks': ['guest flush', 'cold reboot', 'single-copy recovery', 'both-copy refusal', 'exact image comparison', 'host engine reopen'],
               'source_sha256': {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
               'limits': 'Guest exercises envelope and block transport, not redb transactions. Killing QEMU does not simulate host cache or physical power loss.'}
    (output / 'context.json').write_text(json.dumps(context, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: guest volume transport and cold reboot; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', action='store_true')
    parser.add_argument('--timeout', type=float, default=90, help='seconds per boot')
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error('timeout must be positive')
    run(args)
