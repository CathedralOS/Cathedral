"""Lose live storage under the ordinary F5 desktop; retain drafts on copied media."""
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

CASES = ('precommit', 'postcommit', 'exhausted', 'readiness-stall', 'nested', 'deep')


def run(source, cases):
    original = source.read_bytes()
    output = harness.BUILD / 'provider-live' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = harness.REPO / 'source/platform/libraries/bitmap-font/font.hex'
    for mode in cases:
        folder = output / mode
        folder.mkdir()
        composition = json.loads((harness.WORKSPACE / 'distribution/profile.json').read_text())
        import probe_programs
        feature = {'precommit': 'storage-live-probes', 'postcommit': 'storage-live-postcommit',
                   'exhausted': 'storage-live-repeat', 'readiness-stall': 'storage-live-readiness-stall', 'nested': 'storage-live-nested', 'deep': 'storage-live-deep'}[mode]
        probe_programs.desktop(composition['startup']['initial'], feature)
        composition['startup']['launches'][3]['entry'] = 'platform/services/storage/native-probes/main.omg'
        composition['startup']['launches'][3].pop('features', None)
        profile = folder / 'provider-live.json'
        profile.write_text(json.dumps(composition, indent=2), encoding='utf-8', newline='\n')
        subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                        '--profile', str(profile)], cwd=harness.REPO, check=True)
        shutil.copytree(harness.BUILD / 'provider-live-interactive/esp', folder / 'esp')
        image = folder / 'guest.raw'
        image.write_bytes(original)
        database_image.prepare(image, harness.seeded_programs(profile, True),
                               harness.WORKSPACE / 'distribution/migrations/readable-labels.txt', True,
                               realm_programs=harness.realm_programs(profile, True))
        qemu = harness.find_qemu()
        command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(folder / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
        command += harness.firmware_args(qemu, folder)
        command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
        command += disk_image.arguments(image)
        for boot in (1, 2):
            spec = f'{mode},{boot}|{font_hex}'
            subprocess.run(
                [str(runner), '--run-provider-live-test', str(folder), '240000', spec, '--', *command],
                stdin=subprocess.DEVNULL,
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
            )
            for name in ('serial.log', 'display.png'):
                shutil.copyfile(folder / name, folder / f'boot-{boot}-{name}')
        print(f'PASS: live storage {mode}, retained draft, close protection and cold persistence; {folder}', flush=True)
    assert source.read_bytes() == original, 'source image changed'
    (output / 'result.json').write_text(json.dumps({'cases': cases, 'source_unchanged': True}), encoding='utf-8')
    print(f'PASS: live provider suite; {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user default-layout fixture; only copies change')
    parser.add_argument('--case', choices=CASES, action='append')
    args = parser.parse_args()
    run(args.image, args.case or CASES)
