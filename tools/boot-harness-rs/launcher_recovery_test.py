"""Crash the configured launcher while Notes holds an unsaved draft; copies only."""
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
import elf_trim
import omega_tool
import probe_programs
import program_build
import run as harness
import volume_cli


def run(source, selected=None):
    before = source.read_bytes()
    output = harness.BUILD / 'launcher-recovery' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    # Same composition, separate ESP: do not replace a running F5 guest's boot files.
    profile = output / 'launcher-recovery.json'
    profile.write_text((harness.WORKSPACE / 'distribution/profile.json').read_text(), encoding='utf-8', newline='\n')
    subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                    '--profile', str(profile)], cwd=harness.REPO, check=True)
    images = {}
    for feature in ('recovery-probes', 'launcher-startup-fault'):
        probe = {'package': 'cathedral-chooser', 'target': 'x86_64-unknown-none',
                 'entry': 'distribution/applications/chooser/native/main.omg'}
        probe_programs.chooser(probe, feature)
        built = program_build.build(probe, True, [])
        images[feature] = output / (feature + '.elf')
        elf_trim.trim(built, images[feature], None)
    programs = harness.seeded_programs(profile, True)
    modes = ('recover', 'clean', 'startup', 'owner-stop', 'owner-revoke', 'fallback-clean', 'fallback-fault')
    if selected is not None:
        modes = tuple(selected)
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = harness.REPO / 'source/platform/libraries/bitmap-font/font.hex'
    for mode in modes:
        folder = output / mode
        folder.mkdir()
        esp = harness.BUILD / 'launcher-recovery-interactive/esp'
        if mode.startswith('fallback-'):
            composition = json.loads(profile.read_text())
            composition['startup']['executables'][0]['entry'] = 'distribution/desktop/recovery/native-probes/main.omg'
            fallback_profile = folder / 'launcher-fallback-probes.json'
            fallback_profile.write_text(json.dumps(composition), encoding='utf-8', newline='\n')
            subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                            '--profile', str(fallback_profile)], cwd=harness.REPO, check=True)
            esp = harness.BUILD / 'launcher-fallback-probes-interactive/esp'
        if mode.startswith('owner-'):
            composition = json.loads(profile.read_text())
            probe_programs.desktop(composition['startup']['initial'], 'launcher-' + mode[6:] + '-probe')
            owner_profile = folder / ('launcher-' + mode + '.json')
            owner_profile.write_text(json.dumps(composition), encoding='utf-8', newline='\n')
            subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                            '--profile', str(owner_profile)], cwd=harness.REPO, check=True)
            esp = harness.BUILD / (owner_profile.stem + '-interactive/esp')
        shutil.copytree(esp, folder / 'esp')
        image = folder / 'guest.raw'
        shutil.copyfile(source, image)
        database_image.prepare(image, programs, harness.WORKSPACE / 'distribution/migrations/readable-labels.txt', True)
        volume_cli.failure_fixture(image, database_image.OFFSET, database_image.VOLUME_BYTES, 'launcher',
                                   images['launcher-startup-fault' if mode == 'startup' else 'recovery-probes'])
        qemu = harness.find_qemu()
        command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(folder / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
        command += harness.firmware_args(qemu, folder)
        command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
        command += disk_image.arguments(image)
        for boot in range(2 if mode == 'recover' else 1):
            spec = f'{mode},{boot + 1}|{font_hex}'
            subprocess.run(
                [str(runner), '--run-launcher-recovery-test', str(folder), '180000', spec, '--', *command],
                stdin=subprocess.DEVNULL,
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
            )
            for name in ('serial.log', 'display.png'):
                shutil.copyfile(folder / name, folder / f'boot-{boot + 1}-{name}')
    assert source.read_bytes() == before, 'source fixture changed'
    (output / 'result.json').write_text(json.dumps({'source_unchanged': True, 'modes': modes}), encoding='utf-8')
    print(f'PASS: configured launcher recovery modes={modes}; source unchanged; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user desktop fixture; only copies are changed')
    parser.add_argument('--mode', nargs='+', choices=('recover', 'clean', 'startup', 'owner-stop', 'owner-revoke', 'fallback-clean', 'fallback-fault'))
    args = parser.parse_args()
    run(args.image, args.mode)
