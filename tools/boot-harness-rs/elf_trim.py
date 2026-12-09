"""Reduce an ELF to what the kernel loads via the pure-Omega `tools/elf-trim` CLI.

Debug information and section headers are dropped. An optional distribution
display title follows the ELF; it is not loaded code or authority metadata.
The chooser reads this 32-byte footer through storage."""
import hashlib
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = ROOT / 'tools/elf-trim'
BUILD_DIR = ROOT / 'build/tools/elf-trim'
TITLE_ERROR = 'display_title must be 1..13 printable ASCII characters without outer spaces'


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
        raise RuntimeError(f'Unsupported host for tools/elf-trim: {system} {machine}')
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
    raise RuntimeError('No Omega compiler found to build tools/elf-trim; set OMEGA_BIN or OMEGA_REPO.')


def _ensure_binary():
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
        raise RuntimeError(f'Failed to build tools/elf-trim: {detail}')
    stamp.write_text(expected + '\n', encoding='utf-8')
    return binary


def _run_tool(args):
    binary = _ensure_binary()
    result = subprocess.run(
        [str(binary), *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        message = (result.stderr or result.stdout).strip() or f'elf-trim failed with exit {result.returncode}'
        raise ValueError(message)
    return result.stdout.strip()


def _encode_title_hex(title):
    if not isinstance(title, str) or not title:
        raise ValueError(TITLE_ERROR)
    try:
        raw = title.encode('ascii')
    except UnicodeEncodeError as error:
        raise ValueError(TITLE_ERROR) from error
    return raw, raw.hex()


def title_record(title):
    if title is None:
        return b''
    raw, encoded = _encode_title_hex(title)
    _run_tool(['--check-title-hex', encoded])
    return b'CTHTIT01' + raw.ljust(24, b'\0')


def loadable_bytes(source):
    with tempfile.TemporaryDirectory(prefix='elf-trim-') as directory:
        destination = Path(directory) / 'trimmed.elf'
        _run_tool([str(source), str(destination)])
        return destination.read_bytes()


def trim(source, destination, title=None):
    args = []
    if title is not None:
        _, encoded = _encode_title_hex(title)
        args.extend(['--title-hex', encoded])
    args.extend([str(source), str(destination)])
    return int(_run_tool(args))
