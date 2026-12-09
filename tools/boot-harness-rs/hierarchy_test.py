"""On copies of a one-user desktop fixture, rename its launcher and test missing paths."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import subprocess
import sys
import database_image
import disk_image
import omega_tool
import run as harness
import volume_cli


def run(source):
    root = harness.REPO
    here = Path(__file__).resolve().parent
    subprocess.run([sys.executable, str(here / 'run.py'), '--release', '--build-only'], cwd=root, check=True)
    output = harness.BUILD / 'hierarchy' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    program_list = harness.seeded_programs(root / 'source/distribution/profile.json', True)
    executable = database_image.oracle()
    runner = omega_tool.ensure_native_tool('qemu-runner')
    for mode in ('renamed', 'missing'):
        folder = output / mode
        folder.mkdir()
        shutil.copytree(harness.BUILD / 'interactive/esp', folder / 'esp')
        image = folder / 'guest.raw'
        shutil.copyfile(source, image)
        database_image.prepare(image, program_list, root / 'source/distribution/migrations/readable-labels.txt', True)
        volume_cli.configure_fixture(image, database_image.OFFSET, database_image.VOLUME_BYTES, mode)
        # An installer rerun must preserve the owner's edited hierarchy/configuration.
        subprocess.run([str(executable), 'engines', 'volume', 'upgrade-hierarchy', str(image),
                        str(database_image.OFFSET), str(database_image.VOLUME_BYTES)], check=True)
        qemu = harness.find_qemu()
        command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(folder / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
        command += harness.firmware_args(qemu, folder)
        command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
        command += disk_image.arguments(image)
        subprocess.run(
            [str(runner), '--run-hierarchy-test', str(folder), '180000', mode, '--', *command],
            stdin=subprocess.DEVNULL,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
    print(f'PASS: saved launcher path survives rename, extension does not grant type, missing path returns to picker; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user desktop fixture; opened only through copies')
    run(parser.parse_args().image)
