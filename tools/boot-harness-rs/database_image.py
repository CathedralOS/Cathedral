"""Persistent database desktop media. Only a missing image may be formatted;
the profile's programs are installed into it as objects, and reinstalled as
new revisions whenever their bytes change. What was installed is recorded in
a sidecar beside the image, so an unchanged set never reopens the image."""
import hashlib
import importlib.util
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile

import volume_cli

# Compacted engine extents need not be powers of two: a later growth doubles
# their usable pages and adds metadata. Keep transaction space separate from
# the 8 MiB retained-record quota, including after offline installation.
VOLUME_BYTES = 32 * 1024 * 1024
LEGACY_VOLUME_BYTES = 4 * 1024 * 1024
OFFSET = 4096
IMAGE_BYTES = OFFSET + VOLUME_BYTES + 4096


def reset(path):
    """Explicit lab reset: set the disk and receipt aside, ready for fresh seeds."""
    path = Path(path)
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise RuntimeError(f'Database image must be a regular file: {path}')
    require_available(path)
    sidecar = path.with_name(path.name + '.programs')
    if sidecar.is_symlink() or (sidecar.exists() and not sidecar.is_file()):
        raise RuntimeError(f'Installation receipt must be a regular file: {sidecar}')
    if not path.exists() and not sidecar.exists():
        return None
    backup = Path(tempfile.mkdtemp(prefix='before-fresh-', dir=path.parent))
    moved = []
    try:
        for source in (path, sidecar):
            if source.exists():
                shutil.move(str(source), str(backup / source.name))
                moved.append(source)
    except Exception:
        for source in reversed(moved):
            shutil.move(str(backup / source.name), str(source))
        raise
    print(f'Fresh Cathedral lab; previous state saved in {backup}', flush=True)
    return backup


def require_available(path):
    """Diagnose Windows sharing conflicts before building or changing boot files.

    This read-only probe is not a reservation; the installer and QEMU still
    enforce their own locks when they open the image.
    """
    if os.name != 'nt':
        return
    import ctypes
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
                                  wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD,
                                  wintypes.HANDLE]
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    # GENERIC_READ, no sharing, OPEN_EXISTING. Never creates or writes the disk.
    handle = kernel.CreateFileW(str(Path(path).resolve()), 0x80000000, 0, None, 3, 0x80, None)
    if handle == wintypes.HANDLE(-1).value:
        error = ctypes.get_last_error()
        if error in (2, 3):  # A missing image is created during installation.
            return
        if error in (32, 33):
            raise RuntimeError(
                f'Cathedral disk is already in use: {path}\n'
                'Close the existing Cathedral QEMU window (save any work first), '
                'or press Ctrl+C in its launch terminal, then press F5 again. '
                'The saved disk has not been changed by this launch.')
        raise ctypes.WinError(error)
    kernel.CloseHandle(handle)


def oracle():
    """Build and cache the pure-Omega host storage lab and return its executable."""
    root = Path(__file__).resolve().parents[2]
    builder = root / 'tools/storage-lab/build.py'
    spec = importlib.util.spec_from_file_location('cathedral_storage_lab_build', builder)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.ensure_binary()


def realm_fingerprint(source):
    """What a realm entry contributes to the installation receipt: a program's bytes or a directive."""
    if isinstance(source, str) and source.startswith('@'):
        return hashlib.sha256(source.encode('utf-8')).hexdigest()
    return hashlib.sha256(Path(source).read_bytes()).hexdigest()


def prepare(path, programs=(), label_migration=None, app_close=False, realm_programs=()):
    """Create the image if missing, then install `programs`: (parent, file) pairs
    that become objects 1.. of root 0 in order, each under an earlier object or
    the root. An existing image keeps its data; only changed programs are
    republished. The stock desktop may also request its explicit readable-label
    migration, which upgrades recognized copied launchers and labels old apps.
    The migration saves a backup and leaves customized code and user data alone.
    app_close refreshes recognized stock Notes/Colors and matrix code. The stock
    migration also installs hierarchy metadata and matrix configuration."""
    if realm_programs and label_migration is None:
        raise ValueError('named realm additions require the explicit stock hierarchy migration')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise RuntimeError(f'Database image must be a regular file: {path}')
    executable = None
    sidecar = path.with_name(path.name + '.programs')
    existing = path.exists()
    if existing:
        previous_bytes = path.stat().st_size - OFFSET - 4096
        if previous_bytes in (LEGACY_VOLUME_BYTES, 8 * 1024 * 1024, 16 * 1024 * 1024):
            # Preserve all records/identity and move the trailing guard. The host
            # locks, backs up and cold-verifies this explicit offline growth.
            volume_cli.grow(path, OFFSET, previous_bytes, VOLUME_BYTES)
        if path.stat().st_size != IMAGE_BYTES:
            raise RuntimeError(f'Unexpected database image size; refusing to replace {path}')
    else:
        sidecar.unlink(missing_ok=True)  # A fresh image holds nothing yet, whatever was recorded.
        with tempfile.TemporaryDirectory(prefix='database-format-', dir=path.parent) as directory:
            volume = Path(directory) / 'volume.raw'
            volume_cli.format_cow(volume, VOLUME_BYTES, '1')
            data = volume.read_bytes()
            assert len(data) == VOLUME_BYTES
            # Exclusive creation cannot overwrite a concurrent creator or old media.
            with path.open('xb') as file:
                file.write(b'\x5a' * OFFSET + data + b'\xa5' * 4096)
                file.flush()
                os.fsync(file.fileno())
    if not programs:
        return
    installed = [[int(parent), hashlib.sha256(Path(file).read_bytes()).hexdigest()] for parent, file in programs]
    if label_migration is not None:
        installed = {'programs': installed, 'readable_labels': hashlib.sha256(Path(label_migration).read_bytes()).hexdigest(), 'app_close': app_close, 'hierarchy': 1, 'realm_programs': [[name, realm_fingerprint(source)] for name, source in realm_programs]}
    previous = json.loads(sidecar.read_text(encoding='utf-8')) if sidecar.exists() else {}
    fingerprint = {k: v for k, v in previous.items() if k != 'realm_manifests'} if isinstance(previous, dict) else previous
    if fingerprint == installed:
        return
    if executable is None:
        executable = oracle()
    lab = Path(__file__).resolve().parents[2] / 'tools/storage-lab'
    # Stage the entire upgrade outside the fixed guest extent.
    # The host backs up the source, verifies the result fits its original
    # capacity and cold-compares every resulting record before returning success.
    known = previous.get('realm_manifests', {}) if isinstance(previous, dict) else {}
    additions = [str(item) for name, file in realm_programs for item in (name, file, known.get(name, '-'))]
    command = [str(executable), 'engines', 'volume', 'install', str(path), str(OFFSET), str(VOLUME_BYTES),
               str(Path(label_migration).resolve()) if label_migration else '-', str(app_close).lower(), str(len(programs))]
    command += [str(item) for parent, file in programs for item in (parent, file)]
    command += additions
    print('Preparing installed programs; saved users remain unchanged until verification passes.', flush=True)
    if sum(len(arg) + 3 for arg in command) > 3000:
        with tempfile.TemporaryDirectory(prefix='storage-lab-args-', dir=path.parent) as arg_dir:
            arg_file = Path(arg_dir) / 'args.txt'
            arg_file.write_text('\n'.join(command[4:]) + '\n', encoding='utf-8')
            result = subprocess.run([*command[:4], f'@{arg_file}'], cwd=lab, check=False, capture_output=True, text=True)
    else:
        result = subprocess.run(command, cwd=lab, check=False, capture_output=True, text=True)
    print(result.stdout, end='', flush=True)
    if result.returncode:
        print(result.stderr, end='', file=sys.stderr)
        result.check_returncode()
    if label_migration is not None:
        installed['realm_manifests'] = dict(line.removeprefix('REALM_PROGRAM ').rsplit(' ', 1)
                                            for line in result.stdout.splitlines() if line.startswith('REALM_PROGRAM '))
    sidecar.write_text(json.dumps(installed), encoding='utf-8')
