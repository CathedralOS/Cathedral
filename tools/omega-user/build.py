"""Link a checked Omega process and the reference kernel's native entry adapter.

The compiler emits the component. This tool only assembles the reviewed ABI
adapter and links an ELF at the kernel's existing userspace address. No Rust
application, Linux startup, dynamic loader, or host libc enters the image.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_TOOL = Path(__file__).resolve().parent / 'manifest'
LINKER_TOOL = Path(__file__).resolve().parent / 'linker'
sys.path.insert(0, str(ROOT / 'tools/omega-component'))
sys.path.insert(0, str(ROOT / 'tools/boot-harness-rs'))
spec = importlib.util.spec_from_file_location('omega_component_build', ROOT / 'tools/omega-component/build.py')
component_build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(component_build)
from locking import exclusive
import omega_tool

ABI = ROOT / 'source/platform/libraries/user-runtime/arch/x86_64'
TARGETS = {
    'linux_x86_64': {
        'abi': ROOT / 'source/platform/libraries/user-runtime/arch/x86_64',
        'clang_target': 'x86_64-unknown-none',
        'ld_emulation': 'elf_x86_64',
        'machine': 62,
    },
    'linux_arm64': {
        'abi': ROOT / 'source/platform/libraries/user-runtime/arch/aarch64',
        'clang_target': 'aarch64-unknown-none',
        'ld_emulation': 'aarch64linux',
        'machine': 183,
    },
}


def _find_omega_compiler(explicit=None):
    if explicit is not None and Path(explicit).is_file():
        return str(Path(explicit).resolve())
    for var in ('OMEGA_BIN', 'OMEGA_USER_BIN'):
        raw = os.environ.get(var)
        if raw and Path(raw).is_file():
            return str(Path(raw).resolve())
    installed = shutil.which('omega')
    if installed:
        return installed
    repo = Path(os.environ.get('OMEGA_REPO', Path(__file__).resolve().parents[3] / 'Omega'))
    exe = 'omega.exe' if platform.system() == 'Windows' else 'omega'
    for candidate in (repo / 'target/release' / exe, repo / 'target/debug' / exe):
        if candidate.is_file():
            return str(candidate.resolve())
    raise RuntimeError('No Omega compiler found to run tools/omega-user/manifest; set OMEGA_BIN or OMEGA_REPO.')


def encode_manifest(source_json_path, compiler=None):
    src = Path(source_json_path).resolve()
    tool = omega_tool.ensure_native_package(
        MANIFEST_TOOL, 'omega-user-manifest', compiler=_find_omega_compiler(compiler)
    )
    with tempfile.TemporaryDirectory() as tmp:
        out_bin = Path(tmp) / 'imports.bin'
        result = subprocess.run(
            [str(tool), str(src), str(out_bin)],
            cwd=MANIFEST_TOOL.parents[1],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise ValueError(detail or f'manifest encoding failed for {src}')
        return out_bin.read_bytes()


def encode_manifest_value(value, compiler=None):
    with tempfile.TemporaryDirectory() as tmp:
        payload = Path(tmp) / 'process.json'
        payload.write_text(json.dumps(value), encoding='utf-8')
        return encode_manifest(payload, compiler=compiler)


def validate(data, machine=62, compiler=None):
    return component_build.validate_user_elf(data, machine=machine, compiler=compiler)


def declare_stack(image, size, compiler=None):
    """The image with its one PT_GNU_STACK header's memory size set to `size`."""
    return component_build.declare_stack(image, size, compiler=compiler)


def prepare(source, compiler=None, target='linux_x86_64'):
    if target not in TARGETS:
        raise ValueError(f'unsupported target: {target}')
    abi = TARGETS[target]['abi']
    component, _ = component_build.prepare(source, compiler, target)
    source_resolved = source.resolve()
    rel = source_resolved.relative_to(ROOT / 'source')
    output = (ROOT / 'build/omega-user' / rel if target == 'linux_x86_64'
              else ROOT / 'build/omega-user' / target / rel)
    with exclusive(component / '.prepare.lock'), exclusive(output / '.prepare.lock'):
        output.mkdir(parents=True, exist_ok=True)
        clang, linker = shutil.which('clang'), shutil.which('ld.lld')
        if not clang or not linker:
            raise ValueError('LLVM clang and ld.lld are required to assemble the native entry adapter')
        omega_bin = _find_omega_compiler(compiler)
        manifest_tool = omega_tool.ensure_native_package(
            MANIFEST_TOOL, 'omega-user-manifest', compiler=omega_bin
        )
        elf_tool = omega_tool.ensure_native_package(
            component_build.ELF_TOOL, 'omega-component-elf', compiler=omega_bin
        )
        linker_tool = omega_tool.ensure_native_package(
            LINKER_TOOL, 'omega-user-linker', compiler=omega_bin
        )
        result = subprocess.run(
            [
                str(linker_tool), 'link', target, str(abi), str(component),
                str(source_resolved), str(output), clang, linker,
                str(manifest_tool), str(elf_tool),
            ],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            if 'changed during linking' in detail:
                raise RuntimeError(detail)
            raise ValueError(detail or f'omega-user/linker failed (exit {result.returncode})')
        return output / 'program.elf'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Omega native consumer selecting runtime::entry::Program')
    parser.add_argument('--compiler', type=Path)
    parser.add_argument('--target', default='linux_x86_64', choices=tuple(TARGETS))
    args = parser.parse_args()
    try:
        print(prepare(args.source, args.compiler, args.target))
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'Omega process preparation failed: {error}\n')
