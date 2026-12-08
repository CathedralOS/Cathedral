#!/usr/bin/env python3
"""Compatibility facade delegating port vector validation/comparison to pure Omega.

The canonical pure-Omega implementation lives in `tools/ports/vectors/build.omg`.
"""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

_REPO = Path(__file__).resolve().parents[2]
_VECTORS_BUILD = Path(__file__).resolve().parent / 'vectors' / 'build.omg'


def _find_compiler():
    for var in ('OMEGA_BIN', 'OMEGA_USER_BIN'):
        raw = os.environ.get(var)
        if raw and Path(raw).is_file():
            return str(Path(raw).resolve())
    installed = shutil.which('omega')
    if installed:
        return installed
    repo = Path(os.environ.get('OMEGA_REPO', _REPO.parent / 'Omega'))
    exe = 'omega.exe' if platform.system() == 'Windows' else 'omega'
    for candidate in (repo / 'target/release' / exe, repo / 'target/debug' / exe):
        if candidate.is_file():
            return str(candidate.resolve())
    raise RuntimeError('No Omega compiler found to run tools/ports/vectors; set OMEGA_BIN or OMEGA_REPO.')


def _omega_env():
    env = os.environ.copy()
    if 'OMEGA_LIBRARY_ROOT' not in env:
        repo = Path(os.environ.get('OMEGA_REPO', _REPO.parent / 'Omega'))
        lib = repo / 'source/library'
        if lib.is_dir():
            env['OMEGA_LIBRARY_ROOT'] = str(lib.resolve())
    return env


def _run_vectors_tool(mount_dir, args):
    result = subprocess.run(
        [
            _find_compiler(),
            'run',
            '--psi-work-budget',
            '100000000',
            '--run-directories-readonly',
            f'{Path(mount_dir).resolve()}::/in',
            str(_VECTORS_BUILD),
            '--',
            *args,
        ],
        cwd=_REPO,
        env=_omega_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        if detail.startswith('error: '):
            detail = detail[len('error: '):]
        raise ValueError(detail or 'vector validation failed')
    lines = [line for line in result.stdout.splitlines() if line != 'Psi exit 0']
    return '\n'.join(lines)


def validate(document):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / 'expected.json'
        path.write_text(json.dumps(document), encoding='utf-8')
        _run_vectors_tool(directory, ['/in/expected.json'])
    return document


def compare(expected, observed):
    with tempfile.TemporaryDirectory() as directory:
        exp_path = Path(directory) / 'expected.json'
        obs_path = Path(directory) / 'observed.json'
        exp_path.write_text(json.dumps(expected), encoding='utf-8')
        obs_path.write_text(json.dumps(observed), encoding='utf-8')
        _run_vectors_tool(directory, ['/in/expected.json', '--observed', '/in/observed.json'])
    return len(expected['measurements'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('expected', type=Path)
    parser.add_argument('--observed', type=Path)
    arguments = parser.parse_args()
    try:
        exp = arguments.expected.resolve()
        if arguments.observed:
            obs = arguments.observed.resolve()
            with tempfile.TemporaryDirectory() as directory:
                d = Path(directory)
                shutil.copyfile(exp, d / 'expected.json')
                shutil.copyfile(obs, d / 'observed.json')
                print(_run_vectors_tool(d, ['/in/expected.json', '--observed', '/in/observed.json']))
        else:
            print(_run_vectors_tool(exp.parent, [f'/in/{exp.name}']))
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.exit(1, f'error: {error}\n')


if __name__ == '__main__':
    main()
