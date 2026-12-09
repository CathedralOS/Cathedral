"""Pure-Omega host CoW volume CLI facade (`tools/volume-cli`).

Builds the standalone native `cathedral_volume_cli` executable once from
`tools/volume-cli/build.omg` (rebuilding automatically when the CLI or the
underlying Omega storage-volume / storage-engine / blake3 sources change) and
exposes `format_cow`, `format_guarded`, `inspect`, `open_volume`, and `verify_unchanged`.
"""
from pathlib import Path
import subprocess
import sys

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.append(_HERE)
import omega_tool

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = ROOT / 'tools/volume-cli'
EXTRA_SOURCE_DIRS = (
    ROOT / 'source/platform/contracts/storage',
    ROOT / 'source/platform/libraries/storage-volume',
    ROOT / 'source/platform/libraries/storage-engine',
    ROOT / 'source/platform/libraries/blake3',
    ROOT / 'source/platform/libraries/content-layout',
    ROOT / 'source/platform/libraries/database-objects/format',
)


def ensure_binary():
    return omega_tool.ensure_native_package(
        TOOL_DIR,
        'volume-cli',
        extra_source_dirs=EXTRA_SOURCE_DIRS,
    )


def run(*args):
    binary = ensure_binary()
    result = subprocess.run(
        [str(binary), *(str(arg) for arg in args)],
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


def format_guarded(destination, volume_bytes, volume_id_hex='1'):
    return run('format-guarded', destination, volume_bytes, volume_id_hex)


def format_lab(destination, volume_bytes, volume_id_hex='1'):
    return run('format-lab', destination, volume_bytes, volume_id_hex)


def inspect(image, offset, volume_bytes):
    return run('inspect', image, offset, volume_bytes)


def open_volume(image, offset, volume_bytes):
    return run('open', image, offset, volume_bytes)


def verify_unchanged(before, after, offset, volume_bytes):
    return run('verify-unchanged', before, after, offset, volume_bytes)


def verify_guards(before, after, offset, volume_bytes):
    return run('verify-guards', before, after, offset, volume_bytes)


def compare_exact(expected, actual):
    return run('compare-exact', expected, actual)


def patch_lab(op, image, volume_bytes):
    return run('patch-lab', op, image, volume_bytes)


def verify_lab_serial(kind, serial_log, boot_stage):
    return run('verify-lab-serial', kind, serial_log, boot_stage)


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
