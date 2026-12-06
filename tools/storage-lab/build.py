#!/usr/bin/env python3
"""Build and cache the pure-Omega `tools/storage-lab` native host CLI."""

import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = Path(__file__).resolve().parent
BUILD_DIR = ROOT / 'build/storage-lab'

SHARED_DIRS = (
    ROOT / 'source/platform/libraries/blake3',
    ROOT / 'source/platform/libraries/storage-volume',
    ROOT / 'source/platform/libraries/storage-engine/format',
    ROOT / 'source/platform/libraries/content-layout',
    ROOT / 'source/platform/libraries/database-objects/format',
    ROOT / 'source/platform/contracts/storage',
)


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
        raise RuntimeError(f'Unsupported host for tools/storage-lab: {system} {machine}')
    return target


def _find_compiler():
    exe = 'omega.exe' if platform.system() == 'Windows' else 'omega'
    for var in ('OMEGA_BIN', 'OMEGA_USER_BIN'):
        raw = os.environ.get(var)
        if raw and Path(raw).is_file():
            return str(Path(raw).resolve()), var
    cached = ROOT / 'build/omega-user/compiler' / exe
    if cached.is_file():
        return str(cached.resolve()), 'CACHED'
    installed = shutil.which('omega')
    if installed:
        return installed, 'PATH'
    repo = Path(os.environ.get('OMEGA_REPO', ROOT.parent / 'Omega'))
    for candidate in (repo / 'target/release' / exe, repo / 'target/debug' / exe):
        if candidate.is_file():
            return str(candidate.resolve()), 'OMEGA_REPO'
    raise RuntimeError('No Omega compiler found to build tools/storage-lab; set OMEGA_BIN or OMEGA_USER_BIN.')


def _library_root(compiler_path, source_kind):
    if os.environ.get('OMEGA_LIBRARY_ROOT'):
        return os.environ['OMEGA_LIBRARY_ROOT']
    sibling = Path(compiler_path).resolve().parents[1] / 'src/source/library'
    if sibling.is_dir():
        return str(sibling)
    repo = Path(os.environ.get('OMEGA_REPO', ROOT.parent / 'Omega'))
    lib_root = repo / 'source/library'
    if lib_root.is_dir():
        return str(lib_root.resolve())
    return None


def _input_digest(compiler_path, lib_root):
    digest = hashlib.sha256()
    digest.update(str(compiler_path).encode('utf-8'))
    digest.update(b'\0')
    stat = Path(compiler_path).stat()
    digest.update(f'{stat.st_size}:{stat.st_mtime_ns}\0'.encode('utf-8'))
    digest.update(str(lib_root or '').encode('utf-8'))
    digest.update(b'\0')
    for path in sorted(TOOL_DIR.glob('*.omg')):
        digest.update(path.relative_to(ROOT).as_posix().encode('utf-8'))
        digest.update(b'\0')
        digest.update(path.read_bytes())
        digest.update(b'\0')
    for shared in SHARED_DIRS:
        if shared.is_dir():
            for path in sorted(shared.rglob('*.omg')):
                digest.update(path.relative_to(ROOT).as_posix().encode('utf-8'))
                digest.update(b'\0')
                digest.update(path.read_bytes())
                digest.update(b'\0')
    return digest.hexdigest()


def ensure_binary():
    target, exe_name = _host_target()
    binary = BUILD_DIR / exe_name
    stamp = BUILD_DIR / 'source.sha256'
    compiler, source_kind = _find_compiler()
    lib_root = _library_root(compiler, source_kind)
    expected = _input_digest(compiler, lib_root)
    if binary.is_file() and stamp.is_file() and stamp.read_text(encoding='utf-8').strip() == expected:
        return binary
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    if lib_root:
        env['OMEGA_LIBRARY_ROOT'] = lib_root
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
        raise RuntimeError(f'Failed to build tools/storage-lab: {detail}')
    stamp.write_text(expected + '\n', encoding='utf-8')
    return binary


if __name__ == '__main__':
    print(ensure_binary())
