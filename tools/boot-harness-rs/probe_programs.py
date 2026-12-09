"""Explicit pure-Omega probe variants for mechanisms not implemented by shipping apps.

Only fixture setup calls these selectors. Every selector routes to a standalone
Omega probe ELF under source/, leaving default shipping binaries probe-free.

The canonical selector tables and resolution logic live in pure Omega at
`tools/boot-harness-rs/probe-programs/`.
"""
import os
from pathlib import Path
import subprocess

import omega_tool

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parents[1]
_TABLES = None


def _omega_command():
    prebuilt = os.environ.get('OMEGA_PROBE_PROGRAMS_BIN')
    if prebuilt:
        return [prebuilt]
    return [str(omega_tool.ensure_native_tool('probe-programs'))]


def _load_tables():
    global _TABLES
    if _TABLES is not None:
        return _TABLES
    raw = subprocess.check_output(
        _omega_command() + ['dump-all'],
        cwd=_ROOT,
        stdin=subprocess.DEVNULL,
        text=True,
    )
    single = {'notes': {}}
    sets = {'desktop': {}}
    for line in raw.splitlines():
        if '|' not in line:
            continue
        selector, feats, variant = line.split('|', 2)
        if selector in single:
            single[selector][feats] = variant
        elif selector in sets:
            sets[selector][frozenset(feats.split(','))] = variant
    _TABLES = (single, sets)
    return _TABLES


def __getattr__(name):
    single, sets = _load_tables()
    if name == 'NOTES_PROBES':
        return single['notes']
    if name == '_DESKTOP_VARIANTS':
        return sets['desktop']
    raise AttributeError(name)


def _resolve(program, selector, *features):
    pkg = str(program.get('package', ''))
    result = subprocess.run(
        _omega_command() + ['resolve', selector, pkg, *(str(f) for f in features)],
        cwd=_ROOT,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or f'Unknown {selector} probe'
        raise ValueError(detail)
    lines = [line for line in result.stdout.splitlines() if line and line != 'Psi exit 0']
    if not lines:
        raise ValueError(f'probe-programs returned empty entry for {selector}')
    program['entry'] = lines[-1]
    program.pop('features', None)


def notes(program, feature):
    _resolve(program, 'notes', feature)


def chooser(program, feature):
    _resolve(program, 'chooser', feature)


def input_service(program, feature):
    _resolve(program, 'input_service', feature)


def input_demo(program, variant):
    _resolve(program, 'input_demo', variant)


def capture_demo(program, variant):
    _resolve(program, 'capture_demo', variant)


def split(program, variant):
    _resolve(program, 'split', variant)


def display_service(program, variant):
    _resolve(program, 'display_service', variant)


def stock_matrix(program, *features):
    _resolve(program, 'stock_matrix', *features)


def desktop(program, *requested):
    _resolve(program, 'desktop', *requested)
