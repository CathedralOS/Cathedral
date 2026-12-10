"""Build a profile executable with the standalone Omega user compiler.

All shipping userspace executables and probes are standalone Omega `.omg`
packages built into ELF64 images for the pure-Omega UEFI kernel. Capture and
resource checks remain with the boot harness.
"""
import os
from pathlib import Path
import shutil
import subprocess

import omega_tool

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'build/boot-harness-rs'


def omega_source(program):
    if Path(program['entry']).suffix != '.omg':
        return None
    entry = (ROOT / 'source' / program['entry']).resolve()
    if not any(entry.is_relative_to(ROOT / 'source' / owner)
               for owner in ('distribution', 'platform/services')):
        raise ValueError('Omega profile entry must belong to distribution or platform services')
    if entry.name != 'main.omg' or not entry.is_file() or not entry.with_name('build.omg').is_file():
        raise ValueError('Omega profile entry must name a native package main.omg')
    if program['target'] != 'x86_64-unknown-none':
        raise ValueError('standalone Omega programs currently require the x86-64 ELF target')
    return entry.parent


def image(program, release):
    source = omega_source(program)
    if source is None:
        raise ValueError(f"profile executable must be an Omega .omg package: {program.get('entry')!r}")
    return ROOT / 'build/omega-user' / source.relative_to(ROOT / 'source') / 'program.elf'


def build(program, release, features):
    source = omega_source(program)
    if source is None:
        raise ValueError(f"profile executable must be an Omega .omg package: {program.get('entry')!r}")
    if features:
        raise ValueError('Cargo features cannot configure an Omega executable; select its native package')
    explicit = os.environ.get('OMEGA_USER_BIN') or os.environ.get('OMEGA_BIN')
    compiler = Path(explicit).resolve() if explicit else Path(omega_tool.find_compiler()).resolve()
    clang, ld_lld = shutil.which('clang'), shutil.which('ld.lld')
    if not clang or not ld_lld:
        raise ValueError('LLVM clang and ld.lld are required to assemble the native entry adapter')
    builder = omega_tool.ensure_native_package(ROOT / 'tools/omega-user/builder', 'omega-user-builder', compiler=compiler)
    packager = omega_tool.ensure_native_package(ROOT / 'tools/omega-component/packager', 'omega-component-packager', compiler=compiler)
    elf_tool = omega_tool.ensure_native_package(ROOT / 'tools/omega-component/elf', 'omega-component-elf', compiler=compiler)
    manifest_tool = omega_tool.ensure_native_package(ROOT / 'tools/omega-user/manifest', 'omega-user-manifest', compiler=compiler)
    linker_tool = omega_tool.ensure_native_package(ROOT / 'tools/omega-user/linker', 'omega-user-linker', compiler=compiler)
    lib_root = omega_tool.library_root(compiler) or '-'
    subprocess.run(
        [
            str(builder), 'build-user', str(ROOT.resolve()), str(compiler), 'linux_x86_64',
            str(source.resolve()), clang, ld_lld, str(packager), str(elf_tool),
            str(manifest_tool), str(linker_tool), lib_root,
        ],
        cwd=ROOT,
        stdin=subprocess.DEVNULL,
        check=True,
    )
    return image(program, release)
