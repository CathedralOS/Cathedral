#!/usr/bin/env python3
"""Fund a guest heap, reclaim failed workers, and cold-open real redb transactions."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
import disk_image
import protocol_test
import run as harness
import volume_cli
import volume_test

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

def run(args):
    profile = HERE / 'profiles/database.json'
    build = [sys.executable, str(HERE / 'run.py'), '--profile', str(profile), '--build-only']
    if args.release: build.append('--release')
    subprocess.run(build, cwd=ROOT, check=True)
    volume_cli.ensure_binary()
    output = harness.BUILD / 'database' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    shutil.copytree(harness.BUILD / 'database-interactive/esp', output / 'esp')
    path, original = volume_test.seed(None, output, cow=True)
    qemu = harness.find_qemu()
    command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')]
    command += harness.firmware_args(qemu, output)
    command += ['-drive', 'format=raw,file=fat:rw:esp', '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
    command += disk_image.arguments(path)
    flags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    for revision in [1, 2]:
        marker = ('Cathedral database: acknowledged revision 1' if revision == 1 else
                  'Cathedral database: heap reclamation and durable transaction passed')
        protocol_test.run(command, output, args.timeout, flags,
                          marker, abrupt=True)
        serial = (output / 'serial.log').read_text(encoding='utf-8', errors='replace')
        assert serial.count('Cathedral database: worker budget reclaimed') == (2 if revision == 1 else 3)
        for name in ('serial.log', 'qemu.log'):
            shutil.copyfile(output / name, output / f'boot-{revision}-{name}')
        actual = path.read_bytes()
        assert len(actual) == len(original)
        assert actual[:4096] == original[:4096]
        assert actual[4096 + volume_test.SIZE:] == original[4096 + volume_test.SIZE:]
        # Verify a copy so host recovery/close cannot clean up the guest image
        # before the next cold guest opens it.
        snapshot = output / f'host-reopen-{revision}.raw'
        with snapshot.open('xb') as file: file.write(actual)
        out = volume_cli.verify_guest(snapshot, 4096, volume_test.SIZE, revision)
        (output / f'host-{revision}.txt').write_text(out, encoding='utf-8')
        print(out, end='')
    sources = [profile, Path(__file__), HERE / 'volume_cli.py', ROOT / 'source/kernel/boot/uefi/build.omg',
               * (ROOT / 'tools/volume-cli').glob('*.omg'),
               * (ROOT / 'source/distribution/lab/database').rglob('*.omg'),
               * (ROOT / 'source/platform/drivers/ata-pio').rglob('*.omg'),
               * (ROOT / 'source/platform/libraries/storage-engine').rglob('*.omg'),
               * (ROOT / 'source/platform/libraries/storage-volume').rglob('*.omg')]
    context = {'revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
               'release': args.release,
               'omega': subprocess.check_output([harness.elf_trim._find_compiler(), '--version'], cwd=ROOT, text=True).strip(),
               'qemu': subprocess.check_output([qemu, '--version'], text=True).splitlines()[0],
               'efi_sha256': hashlib.sha256((output / 'esp/EFI/BOOT/BOOTX64.EFI').read_bytes()).hexdigest(), 'checks': ['heap exhaustion', 'leaked allocation exit', 'fault reclamation',
               'reservation withdrawal', 'guest commit', 'cold guest reopen', 'independent host records', 'neighbour preservation'],
               'source_sha256': {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},
               'limits': 'Fixed two-boot trace. QEMU kill does not emulate host cache loss or physical power failure.'}
    (output / 'context.json').write_text(json.dumps(context, indent=2) + '\n', encoding='utf-8')
    print(f'PASS: funded heap and durable guest transactions; artifacts: {output}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--release', action='store_true')
    parser.add_argument('--timeout', type=float, default=120)
    args = parser.parse_args()
    if args.timeout <= 0: parser.error('timeout must be positive')
    run(args)
