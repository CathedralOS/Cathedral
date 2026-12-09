"""Boot the stock desktop supervisor over the standalone Omega stock matrix as
the root and as the user template, and check the login, the user matrix's
own configuration, and its display, input, children, presentation and
storage paths through the real display, input and storage services.

The interactive QMP verification driver lives in native pure Omega at
`tools/boot-harness-rs/qemu-runner/qmp_omega_desktop.omg`
(`--run-omega-desktop-test`). This module retains the CLI entry point and
thin shared helpers (`compose`, `failed_children`, `harness`, `ROOT`) imported
by sibling `omega_*_test.py` suites.
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import database_image
import disk_image
import omega_tool
import run as harness

# Shared with the ordinary launcher; fixtures still import these established names.
compose = harness.compose_omega_desktop
ROOT = harness.REPO


def failed_children(text):
    """Unexpected child exits or a matrix's own failure during cleanup."""
    tool = omega_tool.ensure_native_tool('qemu-runner')
    if isinstance(text, Path):
        result = subprocess.run([str(tool), '--check-failed-children', str(text.resolve())],
                                stdin=subprocess.DEVNULL, capture_output=True, text=True)
    else:
        with tempfile.TemporaryDirectory() as td:
            log_path = Path(td) / 'serial.log'
            log_path.write_text(text, encoding='utf-8', errors='replace')
            result = subprocess.run([str(tool), '--check-failed-children', str(log_path)],
                                    stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if result.returncode not in (0, 1):
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f'qemu-runner --check-failed-children failed (exit {result.returncode})')
    return [line for line in result.stdout.splitlines() if line]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile-only', action='store_true',
                        help='write the composition and print its path, for desktop_test.py --profile to measure F5 parity')
    args = parser.parse_args()
    output = harness.BUILD / 'omega-desktop' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile = compose(output)
    if args.profile_only:
        print(profile)
        return
    subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')),
                    '--profile', str(profile), '--release', '--build-only'], cwd=ROOT, check=True)
    shutil.copytree(harness.BUILD / f'{profile.stem}-interactive/esp', output / 'esp')
    data = output / 'guest.raw'
    migration = ROOT / 'source/distribution/migrations/readable-labels.txt'
    database_image.prepare(data, harness.seeded_programs(profile, True), migration, app_close=True,
                           realm_programs=harness.realm_programs(profile, True))
    qemu = harness.find_qemu()
    command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')]
    command += harness.QEMU_VIRTIO_TABLET_ARGS
    command += harness.firmware_args(qemu, output)
    command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
    command += disk_image.arguments(data)
    font_hex = (ROOT / 'source/platform/libraries/bitmap-font/font.hex').resolve()
    harness._run_qemu_helper('--run-omega-desktop-test', output.resolve(), 200_000, font_hex, '--', *command)


if __name__ == '__main__':
    main()
