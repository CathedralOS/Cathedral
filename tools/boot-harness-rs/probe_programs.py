"""Explicit pure-Omega probe variants for mechanisms not implemented by shipping apps.

Only fixture setup calls these selectors. Every selector routes to a standalone
Omega probe ELF under source/, leaving default shipping binaries probe-free.

The canonical selector tables and resolution logic live in
`tools/boot-harness-rs/probe-programs/` (`omega run`).
"""
import os
from pathlib import Path
import shutil
import subprocess

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parents[1]
_MANIFEST = _HERE / 'probe-programs' / 'build.omg'
_TABLES = None


def _omega_command():
    prebuilt = os.environ.get('OMEGA_PROBE_PROGRAMS_BIN')
    if prebuilt:
        return [prebuilt]
    for env_key in ('OMEGA', 'OMEGA_USER_BIN'):
        candidate = os.environ.get(env_key)
        if candidate and Path(candidate).is_file():
            return [candidate, 'run', '--psi-work-budget', '100000000', str(_MANIFEST), '--']
    local = _ROOT / 'build/omega-user/compiler' / ('omega.exe' if os.name == 'nt' else 'omega')
    if local.is_file():
        return [str(local), 'run', '--psi-work-budget', '100000000', str(_MANIFEST), '--']
    found = shutil.which('omega')
    if found:
        return [found, 'run', '--psi-work-budget', '100000000', str(_MANIFEST), '--']
    raise RuntimeError('Omega compiler not found; set OMEGA or OMEGA_PROBE_PROGRAMS_BIN')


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
    single = {
        'notes': {},
        'chooser': {},
        'input_service': {},
        'input_demo': {},
        'capture_demo': {},
        'split': {},
        'display_service': {},
    }
    sets = {'stock_matrix': {}, 'desktop': {}}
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


def _select_single(program, selector, expected_pkg, pkg_err, unknown_prefix, prefix, feature):
    if program.get('package') != expected_pkg:
        raise ValueError(pkg_err)
    single, _ = _load_tables()
    variant = single[selector].get(feature)
    if variant is None:
        raise ValueError(f'{unknown_prefix}: {feature}')
    program['entry'] = f'{prefix}/{variant}/main.omg'
    program.pop('features', None)


def notes(program, feature):
    _select_single(
        program, 'notes', 'cathedral-notes',
        'Notes probe requires a Notes program entry',
        'Unknown Omega Notes probe',
        'distribution/applications/notes/probes', feature,
    )


def chooser(program, feature):
    _select_single(
        program, 'chooser', 'cathedral-chooser',
        'Chooser probe requires a chooser program entry',
        'Unknown Omega chooser probe',
        'distribution/applications/chooser/probes', feature,
    )


def input_service(program, feature):
    _select_single(
        program, 'input_service', 'cathedral-input-service',
        'Input probe requires an input service entry',
        'Unknown Omega input probe',
        'platform/services/input/probes', feature,
    )


def input_demo(program, variant):
    _select_single(
        program, 'input_demo', 'cathedral-input-demo',
        'Input participant probe requires an input-demo program entry',
        'Unknown Omega input-demo probe',
        'distribution/applications/input-demo/probes', variant,
    )


def capture_demo(program, variant):
    _select_single(
        program, 'capture_demo', 'cathedral-capture-demo',
        'Capture viewer probe requires a capture-demo program entry',
        'Unknown Omega capture-demo probe',
        'distribution/applications/capture-demo/probes', variant,
    )


def split(program, variant):
    _select_single(
        program, 'split', 'cathedral-split',
        'Split probe requires a Split program entry',
        'Unknown Omega split probe',
        'distribution/applications/split/probes', variant,
    )


def display_service(program, variant):
    _select_single(
        program, 'display_service', 'cathedral-display-service',
        'Display probe requires a display service entry',
        'Unknown Omega display probe',
        'platform/services/display/probes', variant,
    )


def stock_matrix(program, *features):
    if program.get('package') != 'cathedral-stock-matrix':
        raise ValueError('Stock matrix probe requires a stock matrix program entry')
    if features == ('trace-storage',):
        program['entry'] = 'distribution/matrix/probes/trace-storage/main.omg'
        program.pop('features', None)
        return
    key = frozenset(f for f in features if f not in ('trace-storage', 'trace-input', 'desktop-host'))
    if not key:
        program['entry'] = 'distribution/matrix/native/main.omg'
        program.pop('features', None)
        return
    _, sets = _load_tables()
    variant = sets['stock_matrix'].get(key)
    if variant is None:
        raise ValueError(f'Unknown stock matrix probe: {features}')
    program['entry'] = f'distribution/matrix/probes/{variant}/main.omg'
    program.pop('features', None)


def desktop(program, *requested):
    if program.get('package') != 'cathedral-desktop':
        raise ValueError('Desktop probe requires a desktop shell entry')
    _, sets = _load_tables()
    variant = sets['desktop'].get(frozenset(requested)) if requested else None
    if variant is None:
        raise ValueError(f'Unknown Omega desktop probe: {requested}')
    program['entry'] = f'distribution/desktop/shell/probes/{variant}/main.omg'
    program.pop('features', None)
