#!/usr/bin/env python3
"""Check Cathedral's source ownership boundaries via the pure-Omega `tools/source-layout` CLI."""

import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = Path(__file__).resolve().parent
BUILD_DIR = ROOT / 'build/tools/source-layout'


def _host_target():
    system = platform.system()
    machine = platform.machine().lower()
    mapping = {
        ('Windows', 'amd64'): ('windows_x86_64', 'omega-program.exe'),
        ('Windows', 'x86_64'): ('windows_x86_64', 'omega-program.exe'),
        ('Windows', 'arm64'): ('windows_arm64', 'omega-program.exe'),
        ('Linux', 'x86_64'): ('linux_x86_64', 'omega-program'),
        ('Linux', 'aarch64'): ('linux_arm64', 'omega-program'),
        ('Darwin', 'arm64'): ('macos_arm64', 'omega-program'),
        ('Darwin', 'x86_64'): ('macos_x86_64', 'omega-program'),
    }
    target = mapping.get((system, machine))
    if target is None:
        raise RuntimeError(f'Unsupported host for tools/source-layout: {system} {machine}')
    return target


def _source_digest():
    digest = hashlib.sha256()
    for path in sorted(TOOL_DIR.glob('*.omg')):
        digest.update(path.name.encode('utf-8'))
        digest.update(b'\0')
        digest.update(path.read_bytes())
        digest.update(b'\0')
    return digest.hexdigest()


def _find_compiler():
    for var in ('OMEGA_BIN', 'OMEGA_USER_BIN'):
        raw = os.environ.get(var)
        if raw and Path(raw).is_file():
            return str(Path(raw).resolve())
    installed = shutil.which('omega')
    if installed:
        return installed
    repo = Path(os.environ.get('OMEGA_REPO', ROOT.parent / 'Omega'))
    exe = 'omega.exe' if platform.system() == 'Windows' else 'omega'
    for candidate in (repo / 'target/release' / exe, repo / 'target/debug' / exe):
        if candidate.is_file():
            return str(candidate.resolve())
    raise RuntimeError('No Omega compiler found to build tools/source-layout; set OMEGA_BIN or OMEGA_REPO.')


def ensure_binary():
    target, exe_name = _host_target()
    binary = BUILD_DIR / exe_name
    stamp = BUILD_DIR / 'source.sha256'
    expected = _source_digest()
    if binary.is_file() and stamp.is_file() and stamp.read_text(encoding='utf-8').strip() == expected:
        return binary
    compiler = _find_compiler()
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    if 'OMEGA_LIBRARY_ROOT' not in env:
        repo = Path(os.environ.get('OMEGA_REPO', ROOT.parent / 'Omega'))
        lib_root = repo / 'source/library'
        if lib_root.is_dir():
            env['OMEGA_LIBRARY_ROOT'] = str(lib_root.resolve())
    result = subprocess.run(
        [compiler, '--target', target, '--build-dir', str(BUILD_DIR), str(TOOL_DIR / 'build.omg')],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not binary.is_file():
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f'Failed to build tools/source-layout: {detail}')
    stamp.write_text(expected + '\n', encoding='utf-8')
    return binary


def check_edge(source, target):
    """Paths name package roots; public contracts are not implementation imports."""
    binary = ensure_binary()
    result = subprocess.run(
        [str(binary), '--check-edge', source, target],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        message = (result.stderr or result.stdout).strip() or f'source-layout failed with exit {result.returncode}'
        raise ValueError(message)


def main():
    binary = ensure_binary()
    result = subprocess.run(
        [str(binary), '--root', str(ROOT)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    if result.returncode != 0:
        raise ValueError((result.stderr or result.stdout).strip() or f'source-layout failed with exit {result.returncode}')


if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        sys.exit(str(error))
