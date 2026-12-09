#!/usr/bin/env python3
"""Build Cathedral with Omega, then boot only that invocation's UEFI image."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def compiler_command(binary, repository):
    if binary:
        return [str(Path(binary).resolve())], ROOT
    # A checkout is deliberately preferred to a possibly stale installed release.
    if (repository / 'Cargo.toml').is_file():
        # Run from Omega so its Rust toolchain and build settings apply.
        return (['mbx', 'run', '--locked', '--manifest-path',
                 str(repository / 'Cargo.toml'), '-p', 'omega', '--'], repository)
    installed = shutil.which('omega')
    if installed:
        return [installed], ROOT
    raise ValueError('No Omega compiler: set OMEGA_BIN or OMEGA_REPO.')


def run_checked(command, *, cwd=ROOT):
    print('+ ' + subprocess.list2cmdline([str(word) for word in command]), flush=True)
    subprocess.run(command, cwd=cwd, stdin=subprocess.DEVNULL, check=True)


def create_run_directory(parent):
    parent.mkdir(parents=True, exist_ok=True)
    # Retain diagnostics, but never share mutable ESP, firmware or serial
    # files between concurrent invocations of the harness.
    return Path(tempfile.mkdtemp(prefix='run-', dir=parent))


def build_image(command, entry, target, directory, *, compiler_directory=ROOT):
    # A fresh directory prevents a successful check-only invocation or a failed
    # build from accidentally booting an image left by an earlier compiler.
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='compile-', dir=directory) as temporary:
        output = Path(temporary)
        run_checked(command + ['--build-dir', str(output), '--target', target, str(entry)],
                    cwd=compiler_directory)
        image = output / 'omega-program.exe'
        if not image.is_file():
            raise ValueError('Omega returned success without publishing omega-program.exe.')
        destination = directory / 'esp/EFI/BOOT/BOOTX64.EFI'
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(image, destination)
        return destination


def firmware_arguments(qemu, directory):
    combined = os.environ.get('OVMF')
    if combined:
        firmware = Path(combined).resolve()
        if not firmware.is_file():
            raise ValueError(f'OVMF does not name a firmware file: {firmware}')
        return ['-bios', str(firmware)]
    candidates = [
        (qemu.parent / 'share/edk2-x86_64-code.fd', qemu.parent / 'share/edk2-i386-vars.fd'),
        (qemu.parent / '../share/qemu/edk2-x86_64-code.fd',
         qemu.parent / '../share/qemu/edk2-i386-vars.fd'),
        (Path('/usr/share/OVMF/OVMF_CODE.fd'), Path('/usr/share/OVMF/OVMF_VARS.fd')),
        (Path('/usr/share/edk2/x64/OVMF_CODE.fd'), Path('/usr/share/edk2/x64/OVMF_VARS.fd')),
        (ROOT / 'reference_code/rust-osdev/ovmf-prebuilt/OVMF_CODE.fd',
         ROOT / 'reference_code/rust-osdev/ovmf-prebuilt/OVMF_VARS.fd'),
    ]
    for code, variables in candidates:
        if code.is_file() and variables.is_file():
            code_copy = directory / 'ovmf_code.fd'
            variable_copy = directory / 'ovmf_vars.fd'
            shutil.copyfile(code, code_copy)
            shutil.copyfile(variables, variable_copy)
            return ['-drive', f'if=pflash,format=raw,readonly=on,file={code_copy}',
                    '-drive', f'if=pflash,format=raw,file={variable_copy}']
    raise ValueError('OVMF firmware unavailable; set OVMF or install QEMU firmware.')


def _harness_cli():
    boot_harness_rs = str(ROOT / 'tools/boot-harness-rs')
    if boot_harness_rs not in sys.path:
        sys.path.append(boot_harness_rs)
    import omega_tool  # noqa: E402
    return omega_tool.ensure_native_package(Path(__file__).resolve().parent / 'harness-cli', 'boot-harness-cli')


def _run_serial_check(flag, output):
    tool = _harness_cli()
    with tempfile.TemporaryDirectory(prefix='boot-check-') as tmp:
        log_path = Path(tmp) / 'serial.log'
        log_path.write_bytes(output)
        result = subprocess.run(
            [str(tool), flag, str(log_path)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or f'harness-cli {flag} failed (exit {result.returncode})')


def check_boot_milestones(output):
    _run_serial_check('--check-milestones', output)


def check_boot_output(output):
    # Keep the startup-only checker usable at the pre-Work observation cut.
    # Normal smoke acceptance additionally requires the authored timer result.
    _run_serial_check('--check-smoke', output)


def check_firmware_arrival(output):
    _run_serial_check('--check-arrival', output)


def main(arguments=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', default=os.environ.get('OMEGA_BIN'))
    parser.add_argument('--omega-repo', type=Path,
                        default=Path(os.environ.get('OMEGA_REPO', ROOT.parent / 'Omega')))
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--prepare', action='store_true',
                        help='run omega packages update for dependency review before building')
    parser.add_argument('--bootstrap-assumptions', type=Path,
                        default=os.environ.get('OMEGA_BOOTSTRAP_ASSUMPTIONS'),
                        help='pass a reviewed bootstrap condition record to Omega')
    parser.add_argument('--interrupt-delivery-assumptions', type=Path,
                        default=os.environ.get('OMEGA_INTERRUPT_DELIVERY_ASSUMPTIONS'),
                        help='pass a reviewed installed-delivery condition record to Omega')
    parser.add_argument('--build-dir', type=Path, default=ROOT / 'build/boot-harness')
    observation = parser.add_mutually_exclusive_group()
    observation.add_argument('--firmware-arrival', action='store_true',
                             help='boot the typed physical-entry fixture and observe its EFI status in OVMF')
    observation.add_argument('--smoke', action='store_true',
                        help='require all ordered boot milestones and exactly eight timer wakes')
    parser.add_argument('--timings', action='store_true',
                        help='print compiler stage durations during the fresh build')
    parser.add_argument('--timeout', type=float, default=30)
    options = parser.parse_args(arguments)
    if options.timeout <= 0:
        parser.error('--timeout must be positive')
    try:
        if options.firmware_arrival:
            entry = Path(__file__).resolve().parent / 'firmware-arrival/build.omg'
            target = 'uefi_x86_64'
        else:
            profile = json.loads((ROOT / 'source/distribution/profile.json').read_text())
            entry = (ROOT / 'source' / profile['boot_entry']).resolve()
            target = profile['target']
        command, compiler_directory = compiler_command(options.compiler, options.omega_repo.resolve())
        if options.prepare:
            run_checked(command + ['packages', 'update', '--project', str(entry.parent), '--target', target],
                        cwd=compiler_directory)
        command = command + ['build']
        if options.timings:
            command = command + ['--timings']
        # Keep platform assumptions explicit. Omega checks the selected records
        # against this compilation; the harness does not infer them from QEMU.
        for flag, record in [
            ('--bootstrap-assumptions', options.bootstrap_assumptions),
            ('--interrupt-delivery-assumptions', options.interrupt_delivery_assumptions),
        ]:
            if record is not None and not options.firmware_arrival:
                command = command + [flag, str(record.resolve())]
        directory = create_run_directory(options.build_dir.resolve())
        print(f'Run directory: {directory}', flush=True)
        image = build_image(command, entry, target, directory,
                            compiler_directory=compiler_directory)
        print(f'Fresh image: {image}', flush=True)
        if options.build_only:
            return 0
        qemu_name = shutil.which('qemu-system-x86_64')
        qemu = Path(qemu_name or 'C:/Program Files/qemu/qemu-system-x86_64.exe')
        if not qemu.is_file():
            raise ValueError('qemu-system-x86_64 unavailable; use --build-only or install QEMU.')
        serial = directory / 'serial.log'
        headless = options.smoke or options.firmware_arrival
        invocation = [str(qemu), '-machine', 'q35', '-cpu', 'Haswell', '-m', '256M', '-smp', '1',
                      *firmware_arguments(qemu, directory),
                      '-drive', f'format=raw,snapshot=on,file=fat:{directory / "esp"}',
                      '-net', 'none', '-no-reboot', '-monitor', 'none',
                      '-serial', f'file:{serial}' if headless else 'stdio',
                      '-debugcon', f'file:{directory / "ovmf-debug.log"}',
                      '-global', 'isa-debugcon.iobase=0x402']
        if headless:
            invocation += ['-display', 'none']
        # Record the exact VM configuration, including the single virtual CPU,
        # before launch. This does not establish source-level CPU authority.
        (directory / 'qemu-command.json').write_text(
            json.dumps(invocation, indent=2) + '\n', encoding='utf-8')
        if not headless:
            run_checked(invocation)
            return 0
        serial.write_bytes(b'')
        # Each headless mode requires its own serial evidence before passing.
        try:
            subprocess.run(invocation, stdin=subprocess.DEVNULL, check=True,
                           timeout=options.timeout)
        except subprocess.TimeoutExpired:
            pass
        output = serial.read_bytes()
        try:
            if options.firmware_arrival:
                check_firmware_arrival(output)
            else:
                check_boot_output(output)
        except ValueError as error:
            raise ValueError(f'{error} Inspect {serial}') from error
        if options.firmware_arrival:
            print(f'OVMF observed the validated physical entry return EFI_NOT_READY: {serial}')
        else:
            print(f'Boot milestones and eight timer wakes observed: {serial}')
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f'Cathedral Omega boot failed: {error}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
