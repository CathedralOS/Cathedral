"""Provider readiness failure/retry through the real F5 owner and recovery UI."""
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


def run(source, cases=None):
    original = source.read_bytes()
    output = harness.BUILD / 'provider-startup' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    modes = {'crash-once': ['storage-startup-fault'],
             'bad-ready-once': ['storage-startup-bad-ready'],
             'bad-setup-once': ['storage-startup-bad-setup'],
             'stall-once': ['storage-startup-stall'],
             'repeat-crash': ['storage-startup-fault', 'storage-startup-repeat'],
             'bad-volume': []}
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = harness.REPO / 'source/platform/libraries/bitmap-font/font.hex'
    completed = []
    for mode, features in modes.items():
        if cases and mode not in cases:
            continue
        folder = output / mode
        folder.mkdir()
        composition = json.loads((harness.WORKSPACE / 'distribution/profile.json').read_text())
        if features:
            import probe_programs
            probe_programs.desktop(composition['startup']['initial'], *features)
            composition['startup']['launches'][3]['entry'] = 'platform/services/storage/native-probes/main.omg'
            composition['startup']['launches'][3].pop('features', None)
        profile = folder / 'provider-startup.json'
        profile.write_text(json.dumps(composition, indent=2), encoding='utf-8')
        subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                        '--profile', str(profile)], cwd=harness.REPO, check=True)
        shutil.copytree(harness.BUILD / 'provider-startup-interactive/esp', folder / 'esp')
        image = folder / 'guest.raw'
        image.write_bytes(original)
        database_image.prepare(image, harness.seeded_programs(profile, True),
                               harness.WORKSPACE / 'distribution/migrations/readable-labels.txt', True)
        if mode == 'bad-volume':
            with image.open('r+b') as stream:
                stream.seek(database_image.OFFSET)
                stream.write(bytes(8192))  # Both envelope headers, on this copy only.
        before = folder / 'before.raw'
        shutil.copyfile(image, before)
        qemu = harness.find_qemu()
        command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(folder / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
        command += harness.firmware_args(qemu, folder)
        command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
        command += disk_image.arguments(image)
        subprocess.run(
            [str(runner), '--run-provider-startup-test', str(folder), '180000', f'{mode}|{font_hex}', '--', *command],
            stdin=subprocess.DEVNULL,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
        if mode in ('repeat-crash', 'bad-volume'):
            assert image.read_bytes() == before.read_bytes(), 'pre-open failure changed disk bytes'
        completed.append(mode)
    assert source.read_bytes() == original, 'source image changed'
    (output / 'result.json').write_text(json.dumps({'cases': completed, 'passed': True}), encoding='utf-8')
    print(f'PASS: provider startup suite; {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user fixture; only copies are modified')
    parser.add_argument('--case', action='append', choices=('crash-once', 'bad-ready-once', 'bad-setup-once', 'stall-once', 'repeat-crash', 'bad-volume'))
    args = parser.parse_args()
    run(args.image, args.case)
