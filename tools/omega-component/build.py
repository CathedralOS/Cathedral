"""Compile one pure Omega application export for the Rust reference host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import SimpleNamespace
from locking import exclusive
import process
import compiler_cli

ROOT = Path(__file__).resolve().parents[2]
ELF_TOOL = Path(__file__).resolve().parent / 'elf'


def _omega_env():
    env = os.environ.copy()
    if 'OMEGA_LIBRARY_ROOT' not in env:
        repo = Path(os.environ.get('OMEGA_REPO', Path(__file__).resolve().parents[3] / 'Omega'))
        lib_root = repo / 'source/library'
        if lib_root.is_dir():
            env['OMEGA_LIBRARY_ROOT'] = str(lib_root.resolve())
    return env


def _find_omega_compiler(explicit=None):
    local = Path(__file__).resolve().parents[2] / 'build/omega-user/compiler' / ('omega.exe' if os.name == 'nt' else 'omega')
    selected = explicit or os.environ.get('OMEGA_BIN') or (local if local.is_file() else shutil.which('omega'))
    if not selected:
        raise ValueError('build the qualified producer in tools/omega-user/README.md or set OMEGA_BIN')
    return str(Path(selected).resolve())


def _run_elf_tool(args, readonly_dir, readwrite_dir=None, compiler=None):
    cmd = [
        _find_omega_compiler(compiler),
        'run',
        '--psi-work-budget',
        '100000000',
        '--run-directories-readonly',
        f'{Path(readonly_dir).resolve()}::/in',
    ]
    if readwrite_dir is not None:
        cmd.extend(['--run-directories-readwrite', f'{Path(readwrite_dir).resolve()}::/out'])
    cmd.extend([str(ELF_TOOL / 'build.omg'), '--', *args])
    result = subprocess.run(
        cmd,
        cwd=ELF_TOOL.parents[1],
        env=_omega_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or 'omega-component/elf check failed')
    return [line for line in result.stdout.splitlines() if line != 'Psi exit 0']


def elf_needed(source, kind, machine=62, compiler=None):
    if isinstance(source, (bytes, bytearray)):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'input.elf'
            p.write_bytes(source)
            lines = _run_elf_tool(['needed', '/in/input.elf', str(kind), str(machine)], tmp, compiler=compiler)
    else:
        p = Path(source).resolve()
        lines = _run_elf_tool(['needed', f'/in/{p.name}', str(kind), str(machine)], p.parent, compiler=compiler)
    return [line.encode('utf-8') for line in lines if line]


def component(source, machine=62, compiler=None):
    with tempfile.TemporaryDirectory() as out_tmp:
        out_dir = Path(out_tmp)
        if isinstance(source, (bytes, bytearray)):
            in_path = out_dir / 'input.so'
            in_path.write_bytes(source)
            lines = _run_elf_tool(['component', '/in/input.so', '/out/app.bin', str(machine)], out_dir, out_dir, compiler=compiler)
        else:
            p = Path(source).resolve()
            lines = _run_elf_tool(['component', f'/in/{p.name}', '/out/app.bin', str(machine)], p.parent, out_dir, compiler=compiler)
        if not lines or '\t' not in lines[-1]:
            raise ValueError(f'unexpected component output: {lines!r}')
        symbol, offset = lines[-1].split('\t', 1)
        return (out_dir / 'app.bin').read_bytes(), (symbol, int(offset))


def validate_user_elf(source, machine=62, compiler=None):
    if isinstance(source, (bytes, bytearray)):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'input.elf'
            p.write_bytes(source)
            lines = _run_elf_tool(['validate-user', '/in/input.elf', str(machine)], tmp, compiler=compiler)
    else:
        p = Path(source).resolve()
        lines = _run_elf_tool(['validate-user', f'/in/{p.name}', str(machine)], p.parent, compiler=compiler)
    loads = [tuple(int(tok) for tok in line.split()) for line in lines if line]
    return SimpleNamespace(loads=loads)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


MACHINES = {'linux_x86_64': 62, 'linux_arm64': 183}


def prepare(source, compiler=None, target='linux_x86_64'):
    if target not in MACHINES:
        raise ValueError(f'unsupported target: {target}')
    source = source.resolve()
    rel = source.relative_to(ROOT / 'source')
    output = (ROOT / 'build/omega-component' / rel if target == 'linux_x86_64'
              else ROOT / 'build/omega-component' / target / rel)
    with exclusive(output / '.prepare.lock'):
        return prepare_locked(source, compiler, output, target)


def prepare_locked(source, compiler, output, target='linux_x86_64'):
    machine = MACHINES[target]
    local = ROOT / 'build/omega-user/compiler' / ('omega.exe' if os.name == 'nt' else 'omega')
    selected = compiler or os.environ.get('OMEGA_BIN') or (local if local.is_file() else shutil.which('omega'))
    if not selected:
        raise ValueError('build the qualified producer in tools/omega-user/README.md or set OMEGA_BIN')
    compiler = Path(selected).resolve()
    cli = compiler_cli.identify(compiler)
    # The native consumer and app plus their explicit local package dependencies.
    import re
    roots, pending = set(), [source]
    while pending:
        root = pending.pop().resolve()
        if root in roots:
            continue
        if not root.is_relative_to(ROOT / 'source'):
            raise ValueError(f'package outside checked-in source: {root}')
        roots.add(root)
        manifest = (root / 'build.omg').read_text(encoding='utf-8')
        pending.extend(root / path for path in re.findall(r'location:\s*"([^"]+)"', manifest))
    paths = {compiler, Path(__file__), *sorted(ELF_TOOL.glob('*.omg')), Path(__file__).with_name('locking.py'), Path(__file__).with_name('process.py'), Path(compiler_cli.__file__)}
    for root in roots:
        paths.update(p for p in root.rglob('*.omg') if 'build' not in p.relative_to(root).parts[:-1])
    inputs = lambda: {str(path): digest(path) for path in sorted(paths)}
    before = inputs()
    receipt = output / 'receipt.json'
    if receipt.is_file():
        saved = json.loads(receipt.read_text())
        if saved['inputs'] == before and saved.get('target', 'linux_x86_64') == target and all((output / name).is_file() and digest(output / name) == value for name, value in saved['outputs'].items()):
            return output, roots | paths
    output.mkdir(parents=True, exist_ok=True)
    native = output / 'native'
    if native.exists():
        shutil.rmtree(native)
    # Cathedral's x86-64 kernel saves/restores 512-byte SSE2 FX state with
    # CR4.OSXSAVE=0, so Ring-3 userspace components must stay free of VEX AVX.
    disable_opts = ('SelectedPackedVectorPromotion',) if target == 'linux_x86_64' else ()
    steps = (
        (('compile', cli.compile(source, native, target=target, disable_optimizations=disable_opts)),)
        if cli.build_manifest
        else (
            ('review', [*cli.update, '--project', str(source), '--target', target, '--offline']),
            ('compile', cli.compile(source, native, target=target, disable_optimizations=disable_opts)),
        )
    )
    for step, args in steps:
        log = output / (step + '.log')
        with log.open('w', encoding='utf-8') as stream:
            result = process.run([str(compiler), *args], cwd=source, stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode:
            raise RuntimeError(f'{step} failed: {log}')
    program = native / 'omega-program'
    if program.is_file():
        needed = elf_needed(program, 2, machine, compiler=compiler)
        dependency = needed[0].decode() if len(needed) == 1 else ''
        filename = dependency.removeprefix('$ORIGIN/')
        if not filename or Path(filename).name != filename or dependency != '$ORIGIN/' + filename:
            raise ValueError('app must select exactly one local component')
        binary = native / filename
    else:
        libraries = sorted(native.glob('*.so'))
        if len(libraries) != 1:
            raise ValueError('shared-library consumer must emit exactly one local .so component')
        binary = libraries[0]
    body, (symbol, entry) = component(binary, machine, compiler=compiler)
    blob = output / 'app.bin'
    blob.write_bytes(body)
    align = 4096 if target == 'linux_arm64' else 16
    (output / 'component.S').write_text('\n'.join([
        '.section .text.omega_app,"ax",@progbits', f'.balign {align}',
        'omega_app_base:', f'.incbin "{blob.as_posix()}"',
        '.global omega_app_step', f'.set omega_app_step, omega_app_base + {entry}', '',
    ]))
    (output / 'component.rs').write_text(f'pub const ENTRY: usize = {entry};\npub static BYTES: &[u8] = include_bytes!(r#"{blob.as_posix()}"#);\n')
    if inputs() != before:
        raise RuntimeError('source/compiler changed during compilation; retry')
    receipt.write_text(json.dumps({'inputs': before, 'target': target, 'profile': cli.profile, 'symbol': symbol,
        'component_sha256': digest(binary), 'entry': entry, 'bytes': len(body),
        'outputs': {name: digest(output / name) for name in ('app.bin', 'component.S', 'component.rs')}}, indent=2) + '\n')
    return output, roots | paths


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='native consumer package')
    parser.add_argument('--compiler', type=Path)
    parser.add_argument('--target', default='linux_x86_64', choices=tuple(MACHINES))
    parser.add_argument('--cargo', action='store_true')
    args = parser.parse_args()
    try:
        output, paths = prepare(args.source, args.compiler, args.target)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Omega application preparation failed: {error}\n')
    if args.cargo:
        for path in sorted(paths):
            print(f'cargo:rerun-if-changed={path}')
    print(output)
