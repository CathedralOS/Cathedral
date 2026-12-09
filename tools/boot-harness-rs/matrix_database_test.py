#!/usr/bin/env python3
"""Save through recursive matrix capabilities and cold-open the database desktop."""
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
import omega_tool
import run as harness
import database_image
import volume_cli

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(args):
    name = 'notes-recovery' if args.notes_recovery else 'notes' if args.notes else 'matrix-database-recovery' if args.recovery else 'matrix-desktop'
    profile = HERE / f'profiles/{name}.json'
    build = [sys.executable, str(HERE / 'run.py'), '--profile', str(profile), '--build-only']
    if args.release: build.append('--release')
    if args.notes or args.recovery: build.append('--trace-storage')
    subprocess.run(build, cwd=ROOT, check=True)
    volume_cli.ensure_binary()
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = ROOT / 'source/platform/libraries/bitmap-font/font.hex'
    output = harness.BUILD / 'matrix-database' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    shutil.copytree(harness.BUILD / f'{name}-interactive/esp', output / 'esp')
    path = output / "guest.raw"
    database_image.prepare(path)
    original = path.read_bytes()
    qemu = harness.find_qemu()
    command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
    command += harness.firmware_args(qemu, output)
    command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
    command += disk_image.arguments(path)
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    timeout_ms = str(int(args.timeout * 1000))
    for boot in (1, 2):
        reboot_flag = '1' if boot == 2 else '0'
        if args.notes:
            rec_flag = '1' if args.notes_recovery else '0'
            runner_cmd = [str(runner), '--run-notes-db-test', str(output), timeout_ms, f'{reboot_flag},{rec_flag}|{font_hex}', '--', *command]
        else:
            runner_cmd = [str(runner), '--run-matrix-db-test', str(output), timeout_ms, reboot_flag, '--', *command]
        subprocess.run(runner_cmd, stdin=subprocess.DEVNULL, check=True, creationflags=flags)
        serial = (output / 'serial.log').read_text(encoding='utf-8', errors='replace')
        expected_providers = 5 if args.recovery and boot == 1 else 2 if args.notes_recovery and boot == 1 else 1
        assert serial.count('shared storage control established') == expected_providers, serial
        # Boot 1 of recovery consumes the shared source endpoint during storage
        # stall proofs, then retires and rebuilds a fresh tree before handing an
        # untouched source to physical input (matching matrix_desktop_test.py).
        expected_trees = 2 if args.recovery and boot == 1 else 1
        assert serial.count('brokered startup and input wake ready') == expected_trees, serial
        expected_children = 7 if args.recovery and boot == 1 else 4 if args.recovery else 3
        assert serial.count('shared child control ready') == expected_children, serial
        if not args.notes:
            expected_colors = 5 if args.recovery and boot == 1 else 3 if args.recovery else 2
            assert serial.count('Colors probe: shared interaction and storage ready') == expected_colors, serial
            assert serial.count('Colors probe: notification input wake ready') == expected_colors, serial
        for marker in ('shared root control ready', 'shared bootstrap display ready'):
            assert serial.count(marker) == expected_trees, (marker, serial)
        for name in ('serial.log', 'qemu.log', 'display.png'):
            shutil.copyfile(output / name, output / f'boot-{boot}-{name}')
        if args.recovery or args.notes:
            harness.summarize_storage_timing(output, boot)
        if args.recovery and boot == 1:
            serial = (output / 'serial.log').read_text(encoding='utf-8', errors='replace').replace('Cathedral Rust lab: ', '')
            assert 'live stall watchdog restored grants' in serial
            assert 'uncertain CREATE reconciled without duplication' in serial
            assert 'precommit and lost-reply replacement preserved live siblings and exact revisions' in serial
        actual = path.read_bytes()
        database_image.prepare(path)
        assert path.read_bytes() == actual  # Ordinary relaunch never reformats.
        assert len(actual) == len(original)
        assert actual[:4096] == original[:4096]
        assert actual[4096 + database_image.VOLUME_BYTES:] == original[4096 + database_image.VOLUME_BYTES:]
        # Host opens a copy, leaving the next guest to recover its own dirty engine.
        snapshot = output / f'host-reopen-{boot}.raw'
        with snapshot.open('xb') as file: file.write(actual)
        # Final revision of each root's single object after the workload above;
        # the recovery probe's extra cuts and reconciliations land on root 0.
        if args.notes:
            out = volume_cli.verify_notes(snapshot, 4096, database_image.VOLUME_BYTES, 4, 2)
        elif args.recovery:
            out = volume_cli.verify_colors(snapshot, 4096, database_image.VOLUME_BYTES, 4, 2)
        else:
            out = volume_cli.verify_colors(snapshot, 4096, database_image.VOLUME_BYTES, 2, 2)
        (output / f'host-{boot}.txt').write_text(out, encoding='utf-8')
        print(out, end='')
    sources = [profile, Path(__file__), *(HERE / 'qemu-runner').glob('*.omg'), *(HERE / 'desktop-timing').glob('*.omg'), HERE / 'database_image.py', HERE / 'volume_cli.py', ROOT / 'source/kernel/boot/uefi/build.omg',
               *(ROOT / 'tools/volume-cli').glob('*.omg'),
               *(ROOT / 'source/distribution/applications/notes').rglob('*.omg'),
               *(ROOT / 'source/distribution/desktop/lab').rglob('*.omg'),
               *(ROOT / 'source/distribution/matrix/process').rglob('*.omg'),
               *(ROOT / 'source/platform/libraries/matrix/world').rglob('*.omg'),
               *(ROOT / 'source/platform/services/input').rglob('*.omg'),
               *(ROOT / 'source/platform/libraries/database-objects').rglob('*.omg'),
               *(ROOT / 'source/platform/services/storage').rglob('*.omg')]
    context = {'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
               'release': args.release, 'recovery': args.recovery, 'notes': args.notes, 'notes_recovery': args.notes_recovery,
               'qemu': subprocess.check_output([qemu, '--version'], text=True).splitlines()[0],
               'efi_sha256': hashlib.sha256((output / 'esp/EFI/BOOT/BOOTX64.EFI').read_bytes()).hexdigest(),
               'source_sha256': {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
               'limits': 'Two private object roots, ordinary matrix IPC. QMP quit leaves the guest database open; it does not emulate physical cache loss.'}
    (output / 'context.json').write_text(json.dumps(context, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: matrix-scoped database persistence and cold desktop restoration; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', action='store_true', required=True,
                        help='required for matrix storage response deadlines under TCG')
    parser.add_argument('--notes-recovery', action='store_true', help='notes post-commit stall and draft-preserving reconciliation')
    parser.add_argument('--notes', action='store_true', help='physical scratchpad edits, atomic saves and exact cold restoration')
    parser.add_argument('--recovery', action='store_true', help='kill/restart provider across ambiguous writes and collect timing')
    parser.add_argument('--timeout', type=float, default=180)
    args = parser.parse_args()
    args.notes = args.notes or args.notes_recovery
    if args.notes and args.recovery: parser.error('notes and recovery select separate compositions')
    if args.timeout <= 0: parser.error('timeout must be positive')
    run(args)
