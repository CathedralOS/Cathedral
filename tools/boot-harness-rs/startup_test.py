"""Missing paths, invalid/crashing Login and manual recovery on copied F5 media."""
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
    source_before = source.read_bytes()
    output = harness.BUILD / 'startup' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile = output / 'startup-check.json'
    shutil.copyfile(harness.WORKSPACE / 'distribution/profile.json', profile)
    subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                    '--profile', str(profile)], cwd=harness.REPO, check=True)
    shutil.copytree(harness.BUILD / 'startup-check-interactive/esp', output / 'esp')
    base = output / 'base.raw'
    base.write_bytes(source_before)
    database_image.prepare(base, harness.seeded_programs(profile, True),
                           harness.WORKSPACE / 'distribution/migrations/readable-labels.txt', True)
    probe = {'package': 'cathedral-chooser', 'target': 'x86_64-unknown-none',
             'entry': 'distribution/applications/chooser/native/main.omg'}
    probe_programs.chooser(probe, 'picker-startup-fault')
    built = program_build.build(probe, True, [])
    fault = output / 'picker-fault.elf'
    elf_trim.trim(built, fault, None)
    bad = output / 'invalid.bin'
    bad.write_bytes(b'Not an executable.')
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = harness.REPO / 'source/platform/libraries/bitmap-font/font.hex'
    for mode in ('missing-login', 'missing-users', 'bad-login', 'picker-fault', 'transient'):
        folder = output / mode
        folder.mkdir()
        if mode == 'transient':
            composition = json.loads(profile.read_text())
            probe_programs.desktop(composition['startup']['initial'], 'login-recovery-probe')
            transient = output / 'startup-transient.json'
            transient.write_text(json.dumps(composition, indent=2), encoding='utf-8')
            subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                            '--profile', str(transient)], cwd=harness.REPO, check=True)
            shutil.copytree(harness.BUILD / 'startup-transient-interactive/esp', folder / 'esp')
        else:
            shutil.copytree(output / 'esp', folder / 'esp')
        image = folder / 'guest.raw'
        shutil.copyfile(base, image)
        if mode.startswith('missing-'):
            volume_cli.startup_path_fixture(image, database_image.OFFSET, database_image.VOLUME_BYTES,
                                            mode.removeprefix('missing-'))
        elif mode in ('bad-login', 'picker-fault'):
            volume_cli.failure_fixture(image, database_image.OFFSET, database_image.VOLUME_BYTES, 'login',
                                       bad if mode == 'bad-login' else fault)
        before = folder / 'before.raw'
        shutil.copyfile(image, before)
        qemu = harness.find_qemu()
        command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(folder / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
        command += harness.firmware_args(qemu, folder)
        command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
        command += disk_image.arguments(image)
        subprocess.run(
            [str(runner), '--run-startup-test', str(folder), '180000', f'{mode}|{font_hex}', '--', *command],
            stdin=subprocess.DEVNULL,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
        if mode != 'transient':
            volume_cli.verify_unchanged(before, image, database_image.OFFSET, database_image.VOLUME_BYTES)
    assert source.read_bytes() == source_before, 'source fixture changed'
    (output / 'result.json').write_text(json.dumps({'source': str(source), 'cases': 5, 'passed': True}), encoding='utf-8')
    print(f'PASS: root startup recovery, preserved data and successful manual retry; {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user desktop image; only copies are modified')
    run(parser.parse_args().image)
