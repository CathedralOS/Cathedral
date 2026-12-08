"""Link a checked Omega process and the reference kernel's native entry adapter.

The compiler emits the component. This tool only assembles the reviewed ABI
adapter and links an ELF at the kernel's existing userspace address. No Rust
application, Linux startup, dynamic loader, or host libc enters the image.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MANIFEST_TOOL = Path(__file__).resolve().parent / 'manifest'
sys.path.insert(0, str(ROOT / 'tools/omega-component'))
spec = importlib.util.spec_from_file_location('omega_component_build', ROOT / 'tools/omega-component/build.py')
component_build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(component_build)
from elf import Elf
from locking import exclusive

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
    env = os.environ.copy()
    if 'OMEGA_LIBRARY_ROOT' not in env:
        repo = Path(os.environ.get('OMEGA_REPO', Path(__file__).resolve().parents[3] / 'Omega'))
        lib_root = repo / 'source/library'
        if lib_root.is_dir():
            env['OMEGA_LIBRARY_ROOT'] = str(lib_root.resolve())
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp)
        result = subprocess.run(
            [
                _find_omega_compiler(compiler), 'run', '--psi-work-budget', '100000000',
                '--run-directories-readonly', f'{src.parent}::/in',
                '--run-directories-readwrite', f'{out_dir}::/out',
                str(MANIFEST_TOOL / 'build.omg'), '--',
                f'/in/{src.name}', '/out/imports.bin',
            ],
            cwd=MANIFEST_TOOL.parents[1],
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise ValueError(detail or f'manifest encoding failed for {src}')
        return (out_dir / 'imports.bin').read_bytes()


def encode_manifest_value(value, compiler=None):
    with tempfile.TemporaryDirectory() as tmp:
        payload = Path(tmp) / 'process.json'
        payload.write_text(json.dumps(value), encoding='utf-8')
        return encode_manifest(payload, compiler=compiler)


def validate(data, machine=62):
    elf = Elf(data, 2, machine)
    if elf.needed() or elf.dynamic is not None:
        raise ValueError('standalone process must not require a dynamic loader')
    entry, = elf.unpack('<Q', 24)
    if entry != 0x8000000000 or not any(
            base == entry and flags == 5 and files > 0
            for _, base, files, _, flags in elf.loads):
        raise ValueError('process entry must be executable at the reference kernel image base')
    if any(base % 4096 or flags not in (4, 5) for _, base, _, _, flags in elf.loads):
        raise ValueError('prototype process loads must be page-aligned and read-only')
    return elf


def declare_stack(image, size):
    """The image with its one PT_GNU_STACK header's memory size set to `size`."""
    data = bytearray(image)
    offset, = struct.unpack_from('<Q', data, 0x20)
    entry_size, count = struct.unpack_from('<HH', data, 0x36)
    headers = [offset + index * entry_size for index in range(count)
               if struct.unpack_from('<I', data, offset + index * entry_size)[0] == 0x6474e551]
    if len(headers) != 1:
        raise ValueError('the linked image must carry exactly one PT_GNU_STACK header')
    struct.pack_into('<Q', data, headers[0] + 40, size)
    return bytes(data)


def prepare(source, compiler=None, target='linux_x86_64'):
    if target not in TARGETS:
        raise ValueError(f'unsupported target: {target}')
    spec_t = TARGETS[target]
    abi = spec_t['abi']
    component, _ = component_build.prepare(source, compiler, target)
    rel = source.resolve().relative_to(ROOT / 'source')
    output = (ROOT / 'build/omega-user' / rel if target == 'linux_x86_64'
              else ROOT / 'build/omega-user' / target / rel)
    with exclusive(component / '.prepare.lock'), exclusive(output / '.prepare.lock'):
        output.mkdir(parents=True, exist_ok=True)
        clang, linker = shutil.which('clang'), shutil.which('ld.lld')
        if not clang or not linker:
            raise ValueError('LLVM clang and ld.lld are required to assemble the native entry adapter')
        inputs = [Path(__file__), abi / 'entry.S', abi / 'user.ld', component / 'component.S',
                  component / 'app.bin', component / 'receipt.json', MANIFEST_TOOL / 'manifest.omg']
        declaration = source / 'process.json'
        declared_bytes = declaration.read_bytes() if declaration.is_file() else None
        record = encode_manifest(declaration, compiler=compiler) if declared_bytes is not None else None
        if record is not None:
            inputs.append(declaration)
        # The program's own stack need, declared through PT_GNU_STACK; the kernel
        # maps that many pages below the fixed stack top instead of its default.
        link = source / 'link.json'
        stack_pages = None
        if link.is_file():
            inputs.append(link)
            options = json.loads(link.read_text(encoding='utf-8'))
            pages = options.get('stack_pages')
            if set(options) != {'stack_pages'} or type(pages) is not int or not 1 <= pages <= 256:
                raise ValueError('link.json declares stack_pages in 1..256 and nothing else')
            stack_pages = options['stack_pages']
        hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
        if declared_bytes is not None:
            hashes[str(declaration)] = hashlib.sha256(declared_bytes).hexdigest()
        for source_file, object_name in ((abi / 'entry.S', 'entry.o'), (component / 'component.S', 'program.o')):
            subprocess.run([clang, f'--target={spec_t["clang_target"]}', '-c', str(source_file),
                            '-o', str(output / object_name)], check=True)
        objects = [output / 'entry.o', output / 'program.o']
        if record is not None:
            (output / 'imports.bin').write_bytes(record)
            imports_source = output / 'imports.S'
            imports_source.write_bytes(('.section .cathedral.imports,"a",@progbits\n.balign 8\n'
                                       f'.incbin "{(output / "imports.bin").as_posix()}"\n').encode())
            subprocess.run([clang, f'--target={spec_t["clang_target"]}', '-c', str(imports_source),
                            '-o', str(output / 'imports.o')], check=True)
            objects.append(output / 'imports.o')
        image = output / 'program.pending.elf'
        subprocess.run([linker, '-m', spec_t['ld_emulation'], '-z', 'max-page-size=4096',
                        '-T', str(abi / 'user.ld'),
                        '--no-undefined', '-o', str(image), *map(str, objects)], check=True)
        if stack_pages is not None:
            # The linker script names the PT_GNU_STACK header itself, so the
            # size goes into that header after linking rather than through -z.
            image.write_bytes(declare_stack(image.read_bytes(), stack_pages * 4096))
        image_bytes = image.read_bytes()
        elf = validate(image_bytes, spec_t['machine'])
        if record is not None and not any(flags == 4 and files >= len(record)
                and image_bytes[offset:offset + len(record)] == record
                for offset, _, files, _, flags in elf.loads):
            raise ValueError('process imports must begin a read-only load segment')
        if declaration.is_file() != (declared_bytes is not None) or any(
                hashlib.sha256(p.read_bytes()).hexdigest() != hashes[str(p)] for p in inputs):
            raise RuntimeError('entry or component changed during linking; retry')
        final = output / 'program.elf'
        image.replace(final)
        (output / 'receipt.json').write_text(json.dumps({
            'target': target,
            'inputs': hashes,
            'component': json.loads((component / 'receipt.json').read_text(encoding='utf-8')),
            'elf_sha256': hashlib.sha256(final.read_bytes()).hexdigest(),
            'clang': subprocess.check_output([clang, '--version'], text=True).splitlines()[0],
            'linker': subprocess.check_output([linker, '--version'], text=True).strip(),
        }, indent=2) + '\n', encoding='utf-8')
        return final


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
