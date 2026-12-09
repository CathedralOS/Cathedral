"""Edit saved matrix layout through F5; verify cancel, live apply, retained drafts and clone isolation."""
import probe_programs
import argparse
import json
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


def run(source, recovery=False, render_race=False, source_profile=None):
    here = Path(__file__).resolve().parent
    output = harness.BUILD / 'settings' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile = source_profile or harness.REPO / 'source/distribution/profile.json'
    esp = harness.BUILD / 'interactive/esp'
    build = [sys.executable, str(here / 'run.py'), '--release', '--build-only']
    if source_profile is not None and not (recovery or render_race):
        build += ['--profile', str(profile)]
        esp = harness.BUILD / (profile.stem + '-interactive/esp')
    if recovery or render_race:
        composition = json.loads(profile.read_text(encoding='utf-8'))
        startup = composition['startup']
        if recovery:
            for program in [startup['initial'], *startup['programs']]:
                if program.get('package') == 'cathedral-desktop':
                    probe_programs.desktop(program, 'notes-probes')
            startup['launches'][3]['entry'] = 'platform/services/storage/native-probes/main.omg'
            startup['launches'][3].pop('features', None)
        else:
            for program in startup['programs']:
                if program.get('package') == 'cathedral-notes':
                    probe_programs.notes(program, 'render-probes')
        profile = output / ('settings-recovery.json' if recovery else 'settings-render-race.json')
        profile.write_text(json.dumps(composition, indent=2), encoding='utf-8', newline='\n')
        build += ['--profile', str(profile), '--trace-storage']
        esp = harness.BUILD / (profile.stem + '-interactive/esp')
    subprocess.run(build, cwd=harness.REPO, check=True)
    shutil.copytree(esp, output / 'esp')
    image = output / 'guest.raw'
    shutil.copyfile(source, image)
    programs = harness.seeded_programs(profile, True)
    migration = harness.REPO / 'source/distribution/migrations/readable-labels.txt'
    database_image.prepare(image, programs, migration, True)
    qemu = harness.find_qemu()
    command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
    command += harness.firmware_args(qemu, output)
    command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
    command += disk_image.arguments(image)
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = harness.REPO / 'source/platform/libraries/bitmap-font/font.hex'
    for boot in ((1,) if render_race else (1, 2) if recovery else (1, 2, 3)):
        spec = f'{boot},{1 if recovery else 0},{1 if render_race else 0}|{font_hex}'
        subprocess.run(
            [str(runner), '--run-settings-test', str(output), '180000', spec, '--', *command],
            stdin=subprocess.DEVNULL,
            check=True,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
        for name in ('serial.log', 'display.png'):
            shutil.copyfile(output / name, output / f'boot-{boot}-{name}')
        before = image.read_bytes()
        database_image.prepare(image, programs, migration, True)
        assert image.read_bytes() == before, 'installation overwrote the saved arrangement'
    if render_race:
        print(f'PASS: two forced render invalidations, retained document and working input; artifacts: {output}')
        return
    print(f'PASS: cancel, saved/live layout, running apps, cold persistence; '
          f'{"lost save reply reconciled" if recovery else "independent user defaults"}; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user desktop fixture, opened only through copies')
    parser.add_argument('--profile', type=Path, help='desktop composition, including an Omega matrix profile')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--render-race', action='store_true', help='resize Notes during creation and bitmap publication')
    mode.add_argument('--recovery', action='store_true', help='lose one committed settings-save reply, then reconcile')
    args = parser.parse_args()
    run(args.image, args.recovery, args.render_race, args.profile)
