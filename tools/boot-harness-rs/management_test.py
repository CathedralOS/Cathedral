"""End a hung app through the F5 launcher; verify scoped authority on copied media."""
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


def run(source):
    before = source.read_bytes()
    output = harness.BUILD / 'management' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile = output / 'management-check.json'
    shutil.copyfile(harness.WORKSPACE / 'distribution/profile.json', profile)
    subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                    '--profile', str(profile)], cwd=harness.REPO, check=True)
    images = {}
    notes_probe = {'package': 'cathedral-notes', 'target': 'x86_64-unknown-none',
                   'entry': 'distribution/applications/notes/native/main.omg'}
    probe_programs.notes(notes_probe, 'management-probes')
    images['notes'] = output / 'notes.elf'
    elf_trim.trim(program_build.build(notes_probe, True, []), images['notes'], None)
    launcher_probe = {'package': 'cathedral-chooser', 'target': 'x86_64-unknown-none',
                      'entry': 'distribution/applications/chooser/native/main.omg'}
    probe_programs.chooser(launcher_probe, 'recovery-probes')
    images['launcher'] = output / 'launcher.elf'
    elf_trim.trim(program_build.build(launcher_probe, True, []), images['launcher'], None)
    modes = ('original', 'recovered', 'revoked')
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = harness.REPO / 'source/platform/libraries/bitmap-font/font.hex'
    for mode in modes:
        folder = output / mode
        folder.mkdir()
        esp = harness.BUILD / 'management-check-interactive/esp'
        if mode == 'revoked':
            composition = json.loads(profile.read_text())
            probe_programs.desktop(composition['startup']['initial'], 'management-revoke-probe')
            owner_profile = folder / 'management-revoke.json'
            owner_profile.write_text(json.dumps(composition), encoding='utf-8', newline='\n')
            subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                            '--profile', str(owner_profile)], cwd=harness.REPO, check=True)
            esp = harness.BUILD / 'management-revoke-interactive/esp'
        shutil.copytree(esp, folder / 'esp')
        image = folder / 'guest.raw'
        shutil.copyfile(source, image)
        database_image.prepare(image, harness.seeded_programs(profile, True),
                               harness.WORKSPACE / 'distribution/migrations/readable-labels.txt', True)
        for target, program in images.items():
            # Upgrading old code and installing two probes can exhaust the small
            # engine's physical history. Compact only this disposable copy.
            volume_cli.compact(image, database_image.OFFSET, database_image.VOLUME_BYTES)
            volume_cli.failure_fixture(image, database_image.OFFSET, database_image.VOLUME_BYTES, target, program)
        qemu = harness.find_qemu()
        command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(folder / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
        command += harness.firmware_args(qemu, folder)
        command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
        command += disk_image.arguments(image)
        for boot in ((1,) if mode == 'revoked' else (1, 2)):
            spec = f'{mode},{boot}|{font_hex}'
            subprocess.run(
                [str(runner), '--run-management-test', str(folder), '240000', spec, '--', *command],
                stdin=subprocess.DEVNULL,
                check=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
            )
            for name in ('serial.log', 'display.png'):
                shutil.copyfile(folder / name, folder / f'boot-{boot}-{name}')
    assert source.read_bytes() == before, 'source fixture changed'
    (output / 'result.json').write_text(json.dumps({'source_unchanged': True, 'modes': modes}), encoding='utf-8', newline='\n')
    print(f'PASS: hung app termination, both Cancel actions, stale/ungranted authority, launcher recovery, replacement apps and cold persistence; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user desktop fixture; only copies are changed')
    run(parser.parse_args().image)
