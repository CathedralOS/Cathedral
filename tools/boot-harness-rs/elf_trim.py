"""Reduce an ELF to what the kernel loads via the pure-Omega `tools/elf-trim` CLI.

Debug information and section headers are dropped. An optional distribution
display title follows the ELF; it is not loaded code or authority metadata.
The chooser reads this 32-byte footer through storage."""
from pathlib import Path
import subprocess
import sys
import tempfile

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.append(_HERE)
import omega_tool

ROOT = Path(__file__).resolve().parents[2]
TOOL_DIR = ROOT / 'tools/elf-trim'
TITLE_ERROR = 'display_title must be 1..13 printable ASCII characters without outer spaces'


def _find_compiler():
    return omega_tool.find_compiler()


def _ensure_binary():
    return omega_tool.ensure_native_package(TOOL_DIR, 'elf-trim', compiler=_find_compiler())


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
