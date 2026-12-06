"""Pure-Omega host CoW volume CLI facade (`tools/volume-cli`).

Builds the standalone native `cathedral_volume_cli` executable once from
`tools/volume-cli/build.omg` (rebuilding automatically when the CLI or the
underlying Omega storage-volume / storage-engine / blake3 sources change) and
exposes `format_cow`, `inspect`, `open_volume`, and `verify_unchanged`.
"""
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = ROOT / 'tools/volume-cli'
BUILD_DIR = ROOT / 'build/tools/volume-cli'
SOURCE_DIRS = (
    TOOL_DIR,
    ROOT / 'source/platform/contracts/storage',
    ROOT / 'source/platform/libraries/storage-volume',
    ROOT / 'source/platform/libraries/storage-engine',
    ROOT / 'source/platform/libraries/blake3',
    ROOT / 'source/platform/libraries/content-layout',
    ROOT / 'source/platform/libraries/database-objects/format',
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
        raise RuntimeError(f'Unsupported host for tools/volume-cli: {system} {machine}')
    return target


def _source_digest():
    digest = hashlib.sha256()
    for base in SOURCE_DIRS:
        if not base.is_dir():
            continue
        for path in sorted(base.rglob('*.omg')):
            digest.update(path.relative_to(ROOT).as_posix().encode('utf-8'))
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
    raise RuntimeError('No Omega compiler found to build tools/volume-cli; set OMEGA_BIN or OMEGA_REPO.')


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
        [compiler, 'build', '--target', target, '--build-dir', str(BUILD_DIR), str(TOOL_DIR / 'build.omg')],
        cwd=ROOT,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not binary.is_file():
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f'Failed to build tools/volume-cli: {detail}')
    stamp.write_text(expected + '\n', encoding='utf-8')
    return binary


def run(*args):
    binary = ensure_binary()
    str_args = [str(arg) for arg in args]
    needs_file = (
        any(any(ch.isspace() for ch in arg) or arg == '' for arg in str_args)
        or sum(len(arg.encode('utf-8')) + 1 for arg in str_args) > 2048
    )
    if needs_file:
        if any('\n' in arg or '\r' in arg for arg in str_args):
            raise ValueError('volume-cli arguments may not contain newlines')
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode='w', encoding='utf-8', prefix='volume-cli-args-', suffix='.txt', delete=False
            ) as fh:
                fh.write('\n'.join(str_args) + '\n')
                tmp_path = fh.name
            cmd = [str(binary), '@args-file', tmp_path]
            result = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
            )
        finally:
            if tmp_path is not None:
                Path(tmp_path).unlink(missing_ok=True)
    else:
        result = subprocess.run(
            [str(binary), *str_args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or f'volume-cli exited {result.returncode}'
        raise RuntimeError(detail)
    return result.stdout


def format_cow(destination, volume_bytes, volume_id_hex='1'):
    return run('format-cow', destination, volume_bytes, volume_id_hex)


def inspect(image, offset, volume_bytes):
    return run('inspect', image, offset, volume_bytes)


def open_volume(image, offset, volume_bytes):
    return run('open', image, offset, volume_bytes)


def verify_unchanged(before, after, offset, volume_bytes):
    return run('verify-unchanged', before, after, offset, volume_bytes)


def compact(image, offset, volume_bytes):
    return run('compact', image, offset, volume_bytes)


def grow(image, offset, old_bytes, new_bytes):
    return run('grow', image, offset, old_bytes, new_bytes)


def verify_guest(image, offset, volume_bytes, revision):
    return run('verify-guest', image, offset, volume_bytes, revision)


def verify_objects(image, offset, volume_bytes, revision):
    return run('verify-objects', image, offset, volume_bytes, revision)


def verify_retention(image, offset, volume_bytes, revision):
    return run('verify-retention', image, offset, volume_bytes, revision)


def verify_colors(image, offset, volume_bytes, last0, last1):
    return run('verify-colors', image, offset, volume_bytes, last0, last1)


def verify_notes(image, offset, volume_bytes, last0, last1):
    return run('verify-notes', image, offset, volume_bytes, last0, last1)


def failure_fixture(image, offset, volume_bytes, target, content_path):
    return run('failure-fixture', image, offset, volume_bytes, target, content_path)


def startup_path_fixture(image, offset, volume_bytes, mode):
    return run('startup-path-fixture', image, offset, volume_bytes, mode)


def capacity_fixture(image, offset, volume_bytes):
    return run('capacity-fixture', image, offset, volume_bytes)


def configure_fixture(image, offset, volume_bytes, mode):
    return run('configure-fixture', image, offset, volume_bytes, mode)


def seed(image, offset, volume_bytes, programs):
    args = ['seed', image, offset, volume_bytes]
    for parent, path in programs:
        args.extend((parent, path))
    return run(*args)


def upgrade_hierarchy(image, offset, volume_bytes, additions=()):
    args = ['upgrade-hierarchy', image, offset, volume_bytes]
    args.extend(additions)
    return run(*args)


def install(image, offset, volume_bytes, migration, app_close, programs, additions=()):
    args = [
        'install',
        image,
        offset,
        volume_bytes,
        migration,
        'true' if app_close in (True, 'true') else 'false',
        len(programs),
    ]
    for parent, path in programs:
        args.extend((parent, path))
    args.extend(additions)
    return run(*args)


def verify_desktop(image, offset, volume_bytes, programs, additions=()):
    args = ['verify-desktop', image, offset, volume_bytes]
    for parent, path in programs:
        args.extend((parent, path))
    for name, source in additions:
        args.extend((name, source))
    return run(*args)


