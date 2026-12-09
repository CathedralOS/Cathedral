"""Exercise refused programs, crashing apps and dying user startup on copied F5 media."""
import argparse
from datetime import datetime, timezone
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
    output = harness.BUILD / 'lifecycle' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    here = Path(__file__).resolve().parent
    subprocess.run([sys.executable, str(here / 'run.py'), '--release', '--build-only'], cwd=harness.REPO, check=True)
    # Capture test-only programs separately; the default kernel/ESP remains normal.
    fault_images = {}
    for target, package, feature in [('early', 'cathedral-notes', 'startup-fault'),
                                     ('notes', 'cathedral-notes', 'admitted-fault'),
                                     ('user', 'cathedral-stock-matrix', 'startup-fault')]:
        entry = {'package': package, 'target': 'x86_64-unknown-none',
                 'entry': 'distribution/applications/notes/native/main.omg' if package == 'cathedral-notes'
                 else 'distribution/matrix/native/main.omg'}
        if package == 'cathedral-notes':
            probe_programs.notes(entry, feature)
        else:
            probe_programs.stock_matrix(entry, feature)
        built = program_build.build(entry, True, entry.get('features', []))
        image = output / f'{target}-fault.elf'
        elf_trim.trim(built, image, None)
        fault_images[target] = image
    bad = output / 'bad-program.bin'
    bad.write_bytes(b'This executable entry contains no ELF program.')
    programs = harness.seeded_programs(harness.WORKSPACE / 'distribution/profile.json', True)
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = harness.REPO / 'source/platform/libraries/bitmap-font/font.hex'
    for mode, target, program in [('bad-program', 'notes', bad), ('early-fault', 'notes', fault_images['early']),
                                  ('app-fault', 'notes', fault_images['notes']),
                                  ('user-fault', 'user', fault_images['user'])]:
        folder = output / mode
        folder.mkdir()
        shutil.copytree(harness.BUILD / 'interactive/esp', folder / 'esp')
        image = folder / 'guest.raw'
        shutil.copyfile(source, image)
        database_image.prepare(image, programs, harness.WORKSPACE / 'distribution/migrations/readable-labels.txt', True)
        volume_cli.failure_fixture(image, database_image.OFFSET, database_image.VOLUME_BYTES, target, program)
        qemu = harness.find_qemu()
        command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(folder / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
        command += harness.firmware_args(qemu, folder)
        command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
        command += disk_image.arguments(image)
        subprocess.run(
            [str(runner), '--run-lifecycle-test', str(folder), '180000', f'{mode}|{font_hex}', '--', *command],
            stdin=subprocess.DEVNULL,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
    assert source.read_bytes() == source_before, 'source image changed'
    print(f'PASS: repeated admission refusals, app crashes, user-startup death, surviving launcher and healthy app saves; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user desktop fixture; only copies are modified')
    run(parser.parse_args().image)
