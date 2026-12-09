"""Bootstrap rollback, bounded retry and terminal diagnostics on disposable F5 media."""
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

STAGES = {'display': 0, 'input': 1, 'root': 2}
MODES = {'death': 1, 'stall': 2, 'malformed': 3, 'refusal': 4, 'bad-ready': 5}


def run(source, selected):
    original = source.read_bytes()
    output = harness.BUILD / 'bootstrap' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    runner = omega_tool.ensure_native_tool('qemu-runner')
    font_hex = harness.REPO / 'source/platform/libraries/bitmap-font/font.hex'
    completed = []
    for stage, index in STAGES.items():
        for mode, value in MODES.items():
            for repeat in (False, True):
                case = f'{stage}-{mode}-{"repeat" if repeat else "once"}'
                if selected and case not in selected:
                    continue
                folder = output / case
                folder.mkdir()
                composition = json.loads((harness.WORKSPACE / 'distribution/profile.json').read_text())
                import probe_programs
                initial = composition['startup']['initial']
                desktop_features = ['bootstrap-' + stage]
                if mode != 'death':
                    desktop_features.append('bootstrap-' + mode)
                if repeat:
                    desktop_features.append('bootstrap-repeat')
                probe_programs.desktop(initial, *desktop_features)
                launch = composition['startup']['launches'][index]
                if launch.get('package') == 'cathedral-input-service':
                    probe_programs.input_service(launch, 'bootstrap-probes')
                elif launch.get('package') == 'cathedral-display-service':
                    probe_programs.display_service(launch, 'bootstrap-probes')
                elif launch.get('package') == 'cathedral-stock-matrix':
                    probe_programs.stock_matrix(launch, 'bootstrap-probes')
                else:
                    launch.setdefault('features', []).append('bootstrap-probes')
                profile = folder / 'bootstrap-check.json'
                profile.write_text(json.dumps(composition, indent=2), encoding='utf-8')
                subprocess.run([sys.executable, str(Path(__file__).with_name('run.py')), '--release', '--build-only',
                                '--profile', str(profile)], cwd=harness.REPO, check=True)
                shutil.copytree(harness.BUILD / 'bootstrap-check-interactive/esp', folder / 'esp')
                image = folder / 'guest.raw'
                image.write_bytes(original)
                database_image.prepare(image, harness.seeded_programs(profile, True),
                                       harness.WORKSPACE / 'distribution/migrations/readable-labels.txt', True)
                before = image.read_bytes()
                qemu = harness.find_qemu()
                command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', 'tcg', '-smp', '1', '-m', harness.guest_memory_mib(folder / 'esp')] + harness.QEMU_VIRTIO_TABLET_ARGS
                command += harness.firmware_args(qemu, folder)
                command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
                command += disk_image.arguments(image)
                allow_exit = '1' if (repeat and stage == 'display') else '0'
                spec = f'{stage},{mode},{1 if repeat else 0},{composition["startup"]["dynamic_tasks"]}|{font_hex}'
                subprocess.run(
                    [str(runner), '--run-bootstrap-test', str(folder), '180000', allow_exit, spec, '--', *command],
                    stdin=subprocess.DEVNULL,
                    check=True,
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
                )
                if repeat:
                    assert image.read_bytes() == before, 'failed bootstrap changed storage'
                completed.append(case)
    assert completed, 'no matching cases'
    assert source.read_bytes() == original, 'source fixture changed'
    (output / 'result.json').write_text(json.dumps({'passed': True, 'cases': completed}), encoding='utf-8')
    print(f'PASS: bootstrap suite; {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='one-user fixture; only copies are modified')
    parser.add_argument('--case', action='append', help='e.g. input-stall-once; default: all 30 cases')
    args = parser.parse_args()
    run(args.image, args.case)
