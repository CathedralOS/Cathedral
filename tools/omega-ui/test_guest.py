"""Launch the installed Omega UI in the ordinary desktop and use physical input.

The interactive QMP verification driver lives in native pure Omega at
`tools/boot-harness-rs/desktop-runner/workloads_core.omg` (`omega-ui`).
The disk and ESP are disposable. Existing saved desktops are never opened.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/boot-harness-rs'))
import database_image
import disk_image
import run as harness


def main():
    output = harness.BUILD / 'omega-ui' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile = output / 'omega-ui-desktop.json'
    composition = json.loads((ROOT / 'source/distribution/profile.json').read_text())
    for program in composition['startup']['realm_programs']:
        if program.get('package') == 'cathedral-omega-ui-demo':
            program['entry'] = 'distribution/applications/omega-ui/native-trace/main.omg'
    profile.write_text(json.dumps(composition, indent=2))
    subprocess.run([sys.executable, str(ROOT / 'tools/boot-harness-rs/run.py'),
                    '--release', '--build-only', '--profile', str(profile)], cwd=ROOT, check=True)
    shutil.copytree(harness.BUILD / f'{profile.stem}-interactive/esp', output / 'esp')
    disk = output / 'guest.raw'
    database_image.prepare(disk, harness.seeded_programs(profile, True),
                           ROOT / 'source/distribution/migrations/readable-labels.txt',
                           app_close=True, realm_programs=harness.realm_programs(profile, True))
    qemu = harness.find_qemu()
    command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
    command += harness.firmware_args(qemu, output)
    command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
    command += disk_image.arguments(disk)
    for boot in (1, 2):
        harness.run_desktop_runner(output, 120, 'omega-ui', command, reboot=(boot == 2))
        shutil.copyfile(output / 'serial.log', output / f'boot-{boot}-serial.log')
    print(f'Guest evidence: {output}', flush=True)


if __name__ == '__main__':
    main()
