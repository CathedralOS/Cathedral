#!/usr/bin/env python3
"""Exercise the ordinary F5 composition: make a user, launch its programs, edit, switch and cold-open.

All interactive QMP verification workloads run in native pure Omega via
`tools/boot-harness-rs/desktop-runner/`.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys

import database_image
import disk_image
import probe_programs
import run as harness

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def run(
    timeout,
    trace_storage=False,
    relative_pointer=False,
    service_imports=None,
    nested=False,
    deep=False,
    nested_desktop=False,
    trace_input=False,
    latency=False,
    pointer_stress=False,
    nested_depth=3,
    soak=0,
    collection_pressure=False,
    accel='tcg',
    input_producer=None,
    source_profile=None,
    user_layouts=((8, 80), (8, 80)),
):
    output = harness.BUILD / 'desktop' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output.mkdir(parents=True)
    profile = output / f'desktop-check-{output.name}.json'
    composition = json.loads((source_profile or ROOT / 'source/distribution/profile.json').read_text())
    if input_producer:
        def producer_variant(value):
            if isinstance(value, dict):
                if value.get('package') == 'cathedral-notes':
                    probe_programs.notes(value, 'input-producer-partial' if input_producer == 'partial' else 'input-producer-probe')
                if value.get('package') == 'cathedral-stock-matrix' and input_producer != 'denied':
                    probe_programs.stock_matrix(value, 'input-producer-probe')
                for child in value.values():
                    producer_variant(child)
            elif isinstance(value, list):
                for child in value:
                    producer_variant(child)
        producer_variant(composition)
    profile.write_text(json.dumps(composition, indent=2), encoding='utf-8', newline='\n')
    build = [sys.executable, str(HERE / 'run.py'), '--release', '--build-only', '--profile', str(profile)]
    if trace_storage:
        build.append('--trace-storage')
    if trace_input:
        build.append('--trace-input')
    if collection_pressure:
        build.append('--collection-pressure')
    subprocess.run(build, cwd=ROOT, check=True)
    shutil.copytree(harness.BUILD / f'{profile.stem}-interactive/esp', output / 'esp')
    path = output / 'guest.raw'
    programs = harness.seeded_programs(profile, True)
    if service_imports:
        changed = []
        replacements = 0
        for parent, file in programs:
            if 'cathedral-notes.elf' in file.name:
                data = bytearray(file.read_bytes())
                assert data.count(b'CTHIMP03') == 1
                at = data.index(b'CTHIMP03')
                assert int.from_bytes(data[at + 48:at + 56], 'little') == 2
                if service_imports == 'undeclared':
                    header = int.from_bytes(data[at + 8:at + 16], 'little')
                    data[at + 8:at + 16] = ((header & ~0xff) | 1).to_bytes(8, 'little')
                    data[at + 48:at + 144] = bytes(96)
                else:
                    data[at + 56:at + 64] = (2).to_bytes(8, 'little')
                    data[at + 64:at + 72] = (2).to_bytes(8, 'little')
                file = output / file.name
                file.write_bytes(data)
                replacements += 1
            changed.append((parent, file))
        assert replacements == 1
        programs = changed
    migration = ROOT / 'source/distribution/migrations/readable-labels.txt'
    database_image.prepare(path, programs, migration, app_close=True, realm_programs=harness.realm_programs(profile, True))
    qemu = harness.find_qemu()
    command = [qemu, '-machine', 'q35', '-cpu', harness.QEMU_X86_64_CPU, '-accel', accel, '-smp', '1', '-m', harness.guest_memory_mib(output / 'esp')]
    if not relative_pointer:
        command += harness.QEMU_VIRTIO_TABLET_ARGS
    command += harness.firmware_args(qemu, output)
    command += ['-drive', harness.QEMU_ESP_DRIVE, '-nic', 'none', '-monitor', 'none', '-no-reboot', '-display', 'none']
    command += disk_image.arguments(path)

    if soak:
        workload = 'soak'
        arg1 = f'{int(soak)},{int(nested_depth)},{int(bool(collection_pressure))}'
        with_timing, helper_tool, healthy_fc = False, 'desktop-soak', True
    elif latency:
        workload = 'latency'
        arg1 = str(int(nested_depth))
        with_timing, helper_tool, healthy_fc = True, None, False
    elif nested_desktop:
        workload = 'nested-desktop'
        arg1 = str(int(nested_depth))
        with_timing, helper_tool, healthy_fc = False, None, True
    elif nested:
        workload = 'split'
        arg1 = 'deep' if deep else ''
        with_timing, helper_tool, healthy_fc = False, None, False
    elif service_imports:
        workload = 'service-imports'
        arg1 = service_imports
        with_timing, helper_tool, healthy_fc = False, None, False
    else:
        workload = 'default'
        arg1 = ''
        with_timing, helper_tool, healthy_fc = True, None, False

    for boot in (1, 2):
        harness.run_desktop_runner(
            output,
            timeout,
            workload,
            command,
            reboot=(boot == 2),
            expected_abs=(not relative_pointer),
            user_layout=user_layouts[boot - 1],
            pointer_stress=pointer_stress,
            healthy_fc=healthy_fc,
            arg1=arg1,
            with_timing=with_timing,
            helper_tool=helper_tool,
        )
        if input_producer:
            expected = {
                'complete': 'acquired isolated connection and closed',
                'partial': 'partial acquisition retained',
                'denied': 'undelegated acquisition refused',
            }[input_producer]
            producer_log = (output / 'serial.log').read_text(errors='replace')
            assert producer_log.count(f'Cathedral producer: {expected}') >= 2
            assert producer_log.count('Cathedral Notes probe: shared data connections ready') >= 2
            if input_producer == 'partial' and boot == 1:
                assert 'Cathedral producer: capacity refused; broker retained' in producer_log
        for name in ('serial.log', 'qemu.log', 'display.png', 'boot-timing.json'):
            shutil.copyfile(output / name, output / f'boot-{boot}-{name}')
        contents = path.read_bytes()
        database_image.prepare(path, programs, migration, app_close=True, realm_programs=harness.realm_programs(profile, True))
        assert contents == path.read_bytes(), 'relaunch must not reformat storage or reinstall unchanged programs'

    if soak:
        harness.report_desktop_soak(output)
        print(f'PASS: {soak} soak cycles through {nested_depth} nested desktops, exact saved text, bounded provider heap and cold reopen; artifacts: {output}')
        return
    if latency:
        harness.report_desktop_timing(output)
        print(f'PASS: outer and {nested_depth} nested desktop latency, saved text and cold reopen; artifacts: {output}')
        return
    if nested_desktop:
        print(f'PASS: nested desktop login, recursive close, confined persistence and cold reopen; artifacts: {output}')
        return
    if nested:
        print(f'PASS: F5 nested Split matrix across cold reboot; artifacts: {output}')
        return
    if service_imports:
        print(f'PASS: scoped service acquisition with {service_imports} storage across cold reboot; artifacts: {output}')
        return
    snapshot = output / 'host-reopen.raw'
    snapshot.write_bytes(contents)
    verify_cmd = [
        str(database_image.oracle()), 'engines', 'volume', 'verify-desktop', str(snapshot),
        str(database_image.OFFSET), str(database_image.VOLUME_BYTES),
        *[str(item) for parent, file in programs for item in (parent, file)],
        *[str(item) for pair in harness.realm_programs(profile, True) for item in pair],
    ]
    if sum(len(arg) + 3 for arg in verify_cmd) > 3000:
        arg_file = output / 'verify-desktop-args.txt'
        arg_file.write_text('\n'.join(verify_cmd[4:]) + '\n', encoding='utf-8')
        verify_cmd = [*verify_cmd[:4], f'@{arg_file}']
    result = subprocess.run(verify_cmd, cwd=ROOT / 'tools/storage-lab', check=True, capture_output=True, text=True)
    (output / 'host.txt').write_text(result.stdout, encoding='utf-8')
    print(result.stdout, end='')
    label = f'desktop profile {source_profile}' if source_profile is not None else 'default F5 desktop'
    print(f'PASS: {label}, a copied user, duplicated notes and saved state after cold reboot; artifacts: {output}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', type=Path, help='test an explicit alternative composition')
    parser.add_argument('--omega-desktop', action='store_true', help='test the shared Omega matrix composition used by the ordinary launcher')
    parser.add_argument('--timeout', type=float, default=180)
    parser.add_argument('--accel', choices=('tcg', 'whpx'), default='tcg')
    parser.add_argument('--relative-pointer', action='store_true', help='disable VM port and verify PS/2 fallback')
    parser.add_argument('--input-producer', choices=('complete', 'partial', 'denied'))
    parser.add_argument('--service-imports', choices=('undeclared', 'incompatible'))
    parser.add_argument('--nested-desktop', action='store_true', help='exercise the installed nested login and desktop')
    parser.add_argument('--nested-depth', type=int, choices=(1, 2, 3, 4), default=3)
    parser.add_argument('--soak', type=int, default=0, metavar='CYCLES')
    parser.add_argument('--collection-pressure', action='store_true')
    parser.add_argument('--latency', action='store_true')
    parser.add_argument('--nested', action='store_true', help='exercise the installed alternative Split matrix')
    parser.add_argument('--deep', action='store_true', help='also enter Split inside Split and check bounded admission')
    parser.add_argument('--trace-storage', action='store_true')
    parser.add_argument('--trace-input', action='store_true')
    parser.add_argument('--pointer-stress', action='store_true')
    args = parser.parse_args()
    if args.omega_desktop:
        if args.profile:
            parser.error('--omega-desktop and --profile select different compositions')
        selected = harness.BUILD / 'omega-desktop-profiles' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        args.profile = harness.compose_omega_desktop(selected)
    if args.timeout <= 0:
        parser.error('timeout must be positive')
    if args.latency and (args.service_imports or args.nested or args.deep or args.nested_desktop):
        parser.error('--latency uses the ordinary desktop without other workload variants')
    if args.nested_depth != 3 and not (args.nested_desktop or args.latency or args.soak):
        parser.error('--nested-depth requires --nested-desktop, --latency or --soak')
    if (args.nested_desktop or args.latency) and args.nested_depth not in (3, 4):
        parser.error('--nested-desktop and --latency run at depth 3 or 4')
    if args.soak and (args.soak < 1 or args.latency or args.nested_desktop or args.nested or args.deep or args.service_imports):
        parser.error('--soak takes a positive cycle count and runs alone')
    if args.collection_pressure and not (args.soak and args.trace_storage):
        parser.error('--collection-pressure requires --soak with --trace-storage')
    if args.pointer_stress and (not (args.nested_desktop or args.soak) or args.relative_pointer):
        parser.error('--pointer-stress requires --nested-desktop or --soak with absolute input')
    if args.input_producer and (args.service_imports or args.nested or args.deep or args.nested_desktop or args.latency or args.soak):
        parser.error('--input-producer requires the ordinary desktop workflow')
    run(
        args.timeout,
        args.trace_storage,
        args.relative_pointer,
        args.service_imports,
        args.nested or args.deep,
        args.deep,
        args.nested_desktop,
        args.trace_input,
        args.latency,
        args.pointer_stress,
        args.nested_depth,
        args.soak,
        args.collection_pressure,
        accel=args.accel,
        input_producer=args.input_producer,
        source_profile=args.profile,
    )
