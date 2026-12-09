"""Build Cathedral's checked-in Omega UI, then package its pure native exports."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

_COMPONENT_DIR = Path(__file__).resolve().parents[1] / 'omega-component'
sys.path.insert(0, str(_COMPONENT_DIR))
_comp_spec = importlib.util.spec_from_file_location('omega_component_build', _COMPONENT_DIR / 'build.py')
_comp_build = importlib.util.module_from_spec(_comp_spec)
_comp_spec.loader.exec_module(_comp_build)
import process
import compiler_cli

ROOT = Path(__file__).resolve().parents[2]
LIBRARY = ROOT / 'source/distribution/libraries/omega-ui'
OUTPUT = ROOT / 'build/omega-ui/component'
# UI source has migrated independently of the still-legacy desktop apps. Give
# its automatic Cargo build an explicit compiler home, without changing theirs.
LOCAL_COMPILER = ROOT / 'build/omega-user/compiler' / ('omega.exe' if os.name == 'nt' else 'omega')


def select_compiler(explicit=None):
    selected = explicit or os.environ.get('OMEGA_BIN')
    if not selected:
        selected = LOCAL_COMPILER if LOCAL_COMPILER.is_file() else shutil.which('omega')
    if not selected:
        raise ValueError('Omega compiler not found; build the supported compiler as described '
                         'in tools/omega-ui/README.md#build or set OMEGA_BIN')
    return Path(selected).resolve()


def _run_packager(*args):
    tool = _comp_build._packager_binary()
    result = subprocess.run(
        [str(tool), *(str(a) for a in args)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or f'omega-component/packager exited {result.returncode}'
        raise ValueError(detail)
    return result.stdout


def digest(path):
    return _run_packager('sha256', Path(path).resolve()).strip()


def _fingerprint_tsv(library, compiler):
    return _run_packager(
        'ui-fingerprint',
        Path(library).resolve(),
        Path(compiler).resolve(),
        Path(__file__).resolve(),
        _COMPONENT_DIR.resolve(),
    )


def fingerprint(library, compiler):
    out = _fingerprint_tsv(library, compiler)
    inputs = {}
    for line in out.splitlines():
        if '\t' in line:
            key, val = line.split('\t', 1)
            inputs[key] = val
    return inputs


def component_description(source, symbol, build_manifest):
    if not build_manifest:
        return source.with_suffix('.so.component')
    manifest = source.parent / 'omega-components.tsv'
    _run_packager('verify-manifest', manifest.resolve(), source.name, symbol)
    return manifest


def prepare(compiler=None):
    library = LIBRARY.resolve()
    required = ('src', 'platform/native', 'tests/native_component/layout/main.omg',
                'tests/native_component/frame/main.omg')
    missing = [name for name in required if not (library / name).exists()]
    if missing:
        raise ValueError(f'Cathedral checkout is missing Omega UI source at {library}; '
                         f'missing: {", ".join(missing)}. Restore the checked-in distribution '
                         'library. See tools/omega-ui/README.md.')
    compiler = select_compiler(compiler)
    try:
        cli = compiler_cli.identify(compiler)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise ValueError(f'cannot read build profile from Omega compiler {compiler}; '
                         'use the supported compiler in tools/omega-ui/README.md#build') from error
    before_tsv = _fingerprint_tsv(library, compiler)
    with tempfile.TemporaryDirectory(prefix='omega-ui-meta-') as meta_tmp:
        meta_dir = Path(meta_tmp)
        tsv_path = meta_dir / 'inputs.tsv'
        tsv_path.write_text(before_tsv, encoding='utf-8')
        cache_probe = subprocess.run(
            [str(_comp_build._packager_binary()), 'ui-check-cache', str(library), str(OUTPUT.resolve()), str(tsv_path)],
            stdin=subprocess.DEVNULL, capture_output=True, text=True,
        )
        if cache_probe.returncode == 0:
            return OUTPUT
        OUTPUT.mkdir(parents=True, exist_ok=True)
        export_rows = []
        for name in ('layout', 'frame'):
            project = library / 'tests/native_component' / name
            directory = OUTPUT / name
            steps = (
                (('compile', cli.compile(project, directory, target='linux_x86_64')),)
                if cli.build_manifest
                else (
                    ('review', [*cli.update, '--project', str(project), '--target', 'linux_x86_64']),
                    ('compile', cli.compile(project, directory, target='linux_x86_64')),
                )
            )
            for step, arguments in steps:
                with (OUTPUT / f'{name}-{step}.log').open('w', encoding='utf-8') as log:
                    result = process.run([str(compiler), *arguments], cwd=project, stdout=log, stderr=subprocess.STDOUT)
                if result.returncode:
                    raise RuntimeError(f'{name} {step} failed; see {OUTPUT / (name + "-" + step + ".log")}')
            dependencies = _comp_build.elf_needed(directory / 'omega-program', 2, compiler=compiler)
            dependency = dependencies[0].decode() if len(dependencies) == 1 else ''
            filename = dependency.removeprefix('$ORIGIN/')
            if not filename or Path(filename).name != filename or dependency != '$ORIGIN/' + filename:
                raise ValueError('the probe must select one local component')
            source = directory / filename
            body, (symbol, entry) = _comp_build.component(source, compiler=compiler)
            (OUTPUT / f'{name}.bin').write_bytes(body)
            desc = component_description(source, symbol, cli.build_manifest)
            export_rows.append(f'{name}\t{symbol}\t{entry}\t{source.resolve()}\t{desc.resolve()}')
        if _fingerprint_tsv(library, compiler) != before_tsv:
            raise RuntimeError('native UI sources or compiler changed during compilation; retry with stable inputs')
        profile_path = meta_dir / 'profile.json'
        profile_path.write_text(json.dumps(cli.profile), encoding='utf-8')
        exports_path = meta_dir / 'exports.tsv'
        exports_path.write_text('\n'.join(export_rows) + '\n', encoding='utf-8')
        _run_packager(
            'ui-finish', library, OUTPUT.resolve(), compiler, profile_path, tsv_path, exports_path,
        )
    return OUTPUT


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path)
    parser.add_argument('--cargo', action='store_true', help='emit exact Cargo rebuild inputs before the output directory')
    arguments = parser.parse_args()
    try:
        directory = prepare(arguments.compiler)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Omega UI preparation failed: {error}\n')
    if arguments.cargo:
        print(_run_packager('ui-cargo', directory.resolve(), Path(__file__).resolve().parent), end='', flush=True)
    print(directory, flush=True)
