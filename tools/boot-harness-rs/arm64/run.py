#!/usr/bin/env python3
"""Build and boot the single-CPU ARM64 portability proof on QEMU virt."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import elf_trim


def check_elf_limits(source):
    target = Path(source).resolve()
    env = os.environ.copy()
    if 'OMEGA_LIBRARY_ROOT' not in env:
        repo = Path(os.environ.get('OMEGA_REPO', ROOT.parent / 'Omega'))
        lib_root = repo / 'source/library'
        if lib_root.is_dir():
            env['OMEGA_LIBRARY_ROOT'] = str(lib_root.resolve())
    result = subprocess.run(
        [
            elf_trim._find_compiler(), 'run', '--psi-work-budget', '100000000',
            '--run-directories-readonly', f'{ROOT}::/',
            '--run-directories-readonly', f'{target.parent}::/elf',
            str(ROOT / 'tools/boot-harness-rs/elf-limits/build.omg'), '--',
            '--geometry', '/source-rs/kernel/core/user_tasks/address_space/address_space.rs',
            f'/elf/{target.name}',
        ],
        cwd=ROOT, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    if result.stdout:
        for line in result.stdout.splitlines():
            if line != 'Psi exit 0':
                print(line, flush=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or f'{target}: elf-limits check failed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fault', choices=('guard', 'text-write', 'rodata-write', 'heap-execute', 'stack-execute', 'heap-alias-execute', 'stack-alias-execute', 'stack-exhaustion', 'irq-stack-exhaustion', 'stack-entry'))
    parser.add_argument('--release', action='store_true')
    parser.add_argument('--kernel-only', action='store_true')
    parser.add_argument('--build-only', action='store_true')
    parser.add_argument('--timeout', type=int, default=90)
    parser.add_argument('--qemu', default=shutil.which('qemu-system-aarch64') or
                        'C:/Program Files/qemu/qemu-system-aarch64.exe')
    parser.add_argument('--firmware', type=Path)
    args = parser.parse_args()
    source = ROOT / 'source-rs'
    out = ROOT / 'build/arm64'
    boot = out / 'esp/EFI/BOOT'
    boot.mkdir(parents=True, exist_ok=True)
    mode = 'release' if args.release else 'debug'
    profile = ['--release'] if args.release else []
    env = os.environ.copy()
    features = f'fault-{args.fault}' if args.fault else 'smoke-test'
    if not args.kernel_only:
        omega_user = ROOT / 'tools/omega-user/build.py'
        shared_elf = subprocess.check_output(
            [sys.executable, str(omega_user), '--target', 'linux_arm64',
             str(ROOT / 'source/distribution/lab/shared-memory/native')],
            cwd=ROOT, text=True).strip()
        portability_elf = subprocess.check_output(
            [sys.executable, str(omega_user), '--target', 'linux_arm64',
             str(ROOT / 'source/distribution/lab/portability/native')],
            cwd=ROOT, text=True).strip()
        env['CATHEDRAL_SHARED_MEMORY_ELF'] = shared_elf
        env['CATHEDRAL_ARM64_ELF'] = portability_elf
        check_elf_limits(env['CATHEDRAL_SHARED_MEMORY_ELF'])
        check_elf_limits(env['CATHEDRAL_ARM64_ELF'])
        features += ',bundled-user'
    subprocess.run(['cargo', 'build', '--locked', '-p', 'cathedral-boot-uefi',
                    '--target', 'aarch64-unknown-uefi', '--features', features, *profile],
                   cwd=source, env=env, check=True)
    shutil.copy2(source / 'target/aarch64-unknown-uefi' / mode / 'cathedral-boot-uefi.efi',
                 boot / 'BOOTAA64.EFI')
    if args.build_only:
        return
    firmware_pairs = []
    if args.firmware:
        firmware_pairs.extend([
            (args.firmware / 'edk2-aarch64-code.fd', args.firmware / 'edk2-arm-vars.fd'),
            (args.firmware / 'AAVMF_CODE.fd', args.firmware / 'AAVMF_VARS.fd'),
        ])
    else:
        for base in (Path(args.qemu).resolve().parent / 'share', Path('/usr/share/qemu'), Path('/usr/share/AAVMF')):
            firmware_pairs.extend([
                (base / 'edk2-aarch64-code.fd', base / 'edk2-arm-vars.fd'),
                (base / 'AAVMF_CODE.fd', base / 'AAVMF_VARS.fd'),
            ])
    pair = next(((c, v) for c, v in firmware_pairs if c.is_file() and v.is_file()), None)
    if pair is None:
        raise SystemExit('Supply --firmware with the directory containing edk2-aarch64-code.fd/edk2-arm-vars.fd or AAVMF_CODE.fd/AAVMF_VARS.fd')
    code_fd, vars_fd = pair
    shutil.copy2(vars_fd, out / 'vars.fd')
    command = [args.qemu, '-machine', 'virt,gic-version=2', '-cpu', 'cortex-a57',
               '-m', '128M', '-smp', '1',
               '-drive', f'if=pflash,format=raw,readonly=on,file={code_fd}',
               '-drive', f'if=pflash,format=raw,file={out}/vars.fd',
               '-drive', f'if=none,id=esp,format=raw,file=fat:rw:{out}/esp',
               '-device', 'virtio-blk-pci,drive=esp', '-display', 'none',
               '-serial', f'file:{out}/serial.log', '-monitor', 'none', '-net', 'none',
               '-semihosting-config', 'enable=on,target=native', '-no-reboot']
    (out / 'serial.log').unlink(missing_ok=True)
    try:
        result = subprocess.run(command, timeout=args.timeout, capture_output=True)
    except subprocess.TimeoutExpired:
        raise SystemExit(f'ARM64 boot timed out; see {out}/serial.log')
    log = (out / 'serial.log').read_text(errors='replace')
    print(log[max(0, log.find('Cathedral Rust lab: UEFI entry')):])
    if args.fault:
        marker = 'CATHEDRAL_RS_STACK_ENTRY_OK' if args.fault == 'stack-entry' else 'CATHEDRAL_RS_EXPECTED_FAULT'
        if result.returncode != 0 or marker not in log or 'CATHEDRAL_RS_PANIC' in log:
            raise SystemExit(f'ARM64 expected fault failed ({result.returncode})')
        print(f'PASS: expected ARM64 {args.fault} exception')
        return
    if result.returncode != 0 or 'CATHEDRAL_RS_BOOT_OK' not in log:
        raise SystemExit(f'ARM64 boot failed ({result.returncode}): {result.stderr.decode(errors="replace")}')
    milestones = ['UEFI entry', 'ExitBootServices complete', 'arch=aarch64',
                  'owned page tables and stack', 'AArch64 vectors installed; breakpoint returned',
                  'heap alignment exhaustion and reclamation passed', 'timer ticks=',
                  'cooperative tasks yielded slept woke and reclaimed',
                  'GPR FP/SIMD FPCR FPSR preserved',
                  'stack allocation rollback passed all frame boundaries',
                  'dynamic spawn limit stale IDs and live-peer progress passed',
                  'task stacks unmapped; heap and physical frames returned to baseline']
    if not args.kernel_only:
        milestones += ['session startup heap refusals=', 'exact reclamation passed',
                       'shared objects forwarded without mappings; lifetime and reclamation passed',
                       'child cancellation: submit/poll, unrelated IPC wait and blocking compatibility passed',
                       'Cathedral ARM64: final wait slot and invalid tail passed',
                       'Cathedral ARM64: 32 notification round trips passed',
                       'Cathedral ARM64: 32 shared mailbox payload round trips passed',
                       'Cathedral ARM64: nonblocking endpoint custody passed',
                       'Cathedral ARM64: nonblocking notification custody passed',
                       'ARM64 IPC round=0', 'ARM64 IPC round=1',
                       'ARM64 timer preempted both private EL0 peers',
                       'ARM64 sealed pages rejected writes', 'ARM64 admission rollback passed',
                       'ARM64 portability proof passed']
    milestones.append('CATHEDRAL_RS_BOOT_OK')
    cursor = 0
    for marker in milestones:
        found = log.find(marker, cursor)
        if found < 0:
            raise SystemExit(f'ARM64 boot missed ordered milestone: {marker}')
        cursor = found + len(marker)
    if 'CATHEDRAL_RS_PANIC' in log or 'CATHEDRAL_RS_FAULT' in log:
        raise SystemExit('ARM64 boot reported a kernel failure')
    print('PASS: ARM64 UEFI boot' if args.kernel_only else 'PASS: ARM64 portability proof')


if __name__ == '__main__':
    main()
