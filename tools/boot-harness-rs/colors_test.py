"""Launch Colors first on a copy of an existing desktop disk, save and cold-open.

Retained images matter: accumulated upgrade garbage exposed a collection stall
that a newly formatted desktop never exercised. The supplied image is untouched.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import database_image
import disk_image
import omega_tool
import run as harness


def run(args):
    root = harness.REPO
    output = harness.BUILD / 'colors' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile = output / 'colors-check.json'
    shutil.copyfile(root / 'source/distribution/profile.json', profile)
    build = [sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only']
    esp = harness.BUILD / 'colors-check-interactive/esp'
    if args.recovery:
        import probe_programs
        composition = json.loads(profile.read_text())
        startup = composition['startup']
        for program in [startup['initial'], *startup['programs']]:
            if program.get('package') == 'cathedral-desktop':
                probe_programs.desktop(program, 'notes-probes')
        startup['launches'][3]['entry'] = 'platform/services/storage/native-probes/main.omg'
        startup['launches'][3].pop('features', None)
        profile = output / 'colors-recovery.json'
        profile.write_text(json.dumps(composition, indent=2), encoding='utf-8')
        esp = harness.BUILD / 'colors-recovery-interactive/esp'
    build += ['--profile', str(profile)]
    subprocess.run(build, cwd=root, check=True)
    shutil.copytree(esp, output / 'esp')
    path = output / 'guest.raw'
    shutil.copyfile(args.image, path)
    database_image.prepare(path, harness.seeded_programs(profile, True),
                           root / 'source/distribution/migrations/readable-labels.txt', app_close=True,
                           realm_programs=harness.realm_programs(profile, True))
    qemu = harness.find_qemu()
    command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
    command += harness.firmware_args(qemu, output)
    command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none',
                '-no-reboot', '-display', 'none'] + disk_image.arguments(path)
    runner = omega_tool.ensure_native_tool('qemu-runner')
    saved = None
    latencies = []
    for boot in (1, 2):
        spec = f'{args.users},{args.user},{saved or "-"},{1 if args.recovery else 0}'
        proc = subprocess.run(
            [str(runner), '--run-colors-test', str(output), '180000', spec, '--', *command],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
        if proc.returncode != 0:
            raise RuntimeError((proc.stderr or proc.stdout).strip() or f'colors boot {boot} failed; {output}')
        for line in proc.stdout.splitlines():
            if line.startswith('COLORS_RESULT '):
                parts = line.split()
                saved = parts[1]
                latencies.append(float(parts[2]))
        for name in ('serial.log', 'display.png'):
            shutil.copyfile(output / name, output / f'boot-{boot}-{name}')
    (output / 'result.json').write_text(json.dumps({'image': str(args.image.resolve()),
        'user': args.user, 'recovery': args.recovery, 'launch_seconds_after_click': latencies,
        'saved_color': saved}, indent=2), encoding='utf-8')
    print(f'PASS: Colors first launch, save, close, reopen and cold boot; launch seconds {latencies}; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--users', type=int, choices=(1, 2, 3), default=1)
    parser.add_argument('--user', type=int, choices=(1, 2, 3), default=1)
    parser.add_argument('--recovery', action='store_true', help='lose one committed save reply; keep the user alive and reconcile')
    args = parser.parse_args()
    if args.user > args.users:
        parser.error('selected user must exist')
    run(args)
