"""Build and cache Cathedral's pure-Omega UEFI x86-64 kernel image.

Step 1 emits Terminal Psi (`terminal.psi`) and extracts the exact `(vocab, fp)`
identity and retained static-interrupt installation `OperationId` to synthesize
the `OMGINST1` bootstrap and interrupt-delivery assumption records. Step 2
builds the PE32+ UEFI executable (`omega-program.exe`).

Set `CATHEDRAL_OMEGA_EFI` to reuse a prebuilt UEFI image directly.
"""
import hashlib
import os
from pathlib import Path
import platform
import shutil
import struct
import subprocess

import elf_trim
import omega_tool

REPO = Path(__file__).resolve().parents[2]
KERNEL_ENTRY = REPO / "source/kernel/boot/uefi/build.omg"
KERNEL_SOURCES = REPO / "source/kernel"
DEFAULT_WORK = REPO / "build/boot-harness-rs/omega-kernel"
PROFILE_UEFI_X64 = 5
ENV_DESC = b"QEMU 8.2.2 q35 -cpu qemu64,+nx -m 256M -smp 1 TCG with OVMF.fd\n"

_omega_env = omega_tool.omega_env


def kernel_source_digest() -> str:
    digest = hashlib.sha256()
    for path in sorted(KERNEL_SOURCES.rglob("*.omg")):
        rel = path.relative_to(REPO).as_posix().encode("utf-8")
        digest.update(rel)
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def encode_omginst1(condition: int, vocab: int, fp: bytes, entry_id: int, install_op: int) -> bytes:
    env_sha = hashlib.sha256(ENV_DESC).digest()
    out = bytearray(b"OMGINST1") + struct.pack("<QBH", 1, condition, vocab) + fp
    out += struct.pack("<HQQB", PROFILE_UEFI_X64, entry_id, install_op, 0)
    if condition == 1:
        out += struct.pack("<B", 0)
    out += env_sha
    for text in (b"source/kernel/boot/uefi/build.omg", b"Cathedral pure-Omega UEFI kernel build"):
        out += struct.pack("<Q", len(text)) + text
    return bytes(out)


def extract_psi_identity(psi_path: Path):
    data = psi_path.read_bytes()
    opt_idx = data.rfind(b"PSIOPT\x00\x00")
    if opt_idx < 0:
        raise RuntimeError(f"PSIOPT header not found in {psi_path}")
    vocab = struct.unpack_from("<H", data, opt_idx + 16)[0]
    fp = data[opt_idx + 18 : opt_idx + 50]
    return vocab, fp, opt_idx, data


def extract_install_op(data: bytes, opt_idx: int) -> int:
    window_start = max(0, opt_idx - 2_000_000)
    suffix = b"BootstrapInterruptRegistrar\\)\\)),arguments(),lifetimes())"
    hit = data.find(suffix, window_start, opt_idx)
    if hit < 0:
        raise RuntimeError("BootstrapInterruptRegistrar registration not found in terminal.psi")
    app_start = data.rfind(b"trait-application(declaration(nominal\\(", window_start, hit)
    if app_start < 52:
        raise RuntimeError("Malformed BootstrapInterruptRegistrar registration in terminal.psi")
    _machine_id, op_id = struct.unpack_from("<QQ", data, app_start - 52)
    return op_id


def synthesize_records(psi_path: Path, boot_rec: Path, deliv_rec: Path) -> None:
    """Synthesize `OMGINST1` bootstrap and interrupt-delivery assumption records."""
    if platform.system() in ("Linux", "Darwin"):
        tool = omega_tool.ensure_native_tool("omega-kernel")
        result = subprocess.run(
            [str(tool), "--synthesize", str(Path(psi_path).resolve()),
             str(Path(boot_rec).resolve()), str(Path(deliv_rec).resolve())],
            cwd=REPO,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise RuntimeError(detail or f"omega-kernel --synthesize failed (exit {result.returncode})")
        return
    vocab, fp, opt_idx, data = extract_psi_identity(Path(psi_path))
    install_op = extract_install_op(data, opt_idx)
    Path(boot_rec).write_bytes(encode_omginst1(0, vocab, fp, 1, install_op))
    Path(deliv_rec).write_bytes(encode_omginst1(1, vocab, fp, 1, install_op))


def ensure_efi(work_dir: Path = DEFAULT_WORK) -> Path:
    prebuilt = os.environ.get("CATHEDRAL_OMEGA_EFI")
    if prebuilt:
        path = Path(prebuilt).resolve()
        if not path.is_file():
            raise RuntimeError(f"CATHEDRAL_OMEGA_EFI does not exist: {path}")
        return path

    work = Path(work_dir).resolve()
    out_dir = work / "out"
    efi = out_dir / "omega-program.exe"
    stamp = work / "source.sha256"
    expected = kernel_source_digest()
    if efi.is_file() and stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == expected:
        return efi

    compiler = elf_trim._find_compiler()
    env = _omega_env()
    work.mkdir(parents=True, exist_ok=True)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    if platform.system() in ("Linux", "Darwin") and env.get("OMEGA_LIBRARY_ROOT"):
        tool = omega_tool.ensure_native_tool("omega-kernel")
        subprocess.run(
            [
                str(tool),
                "--build",
                str(Path(compiler).resolve()),
                str(REPO),
                str(work),
                env["OMEGA_LIBRARY_ROOT"],
            ],
            cwd=REPO,
            stdin=subprocess.DEVNULL,
            check=True,
        )
    else:
        psi_path = work / "terminal.psi"
        boot_rec = work / "bootstrap.rec"
        deliv_rec = work / "delivery.rec"
        subprocess.run(
            [compiler, "--emit-psi", str(psi_path), "--target", "uefi_x86_64", str(KERNEL_ENTRY)],
            cwd=REPO,
            env=env,
            stdin=subprocess.DEVNULL,
            check=True,
        )
        synthesize_records(psi_path, boot_rec, deliv_rec)
        subprocess.run(
            [
                compiler,
                "build",
                "--bootstrap-assumptions", str(boot_rec),
                "--interrupt-delivery-assumptions", str(deliv_rec),
                "--build-dir", str(out_dir),
                "--target", "uefi_x86_64",
                str(KERNEL_ENTRY),
            ],
            cwd=REPO,
            env=env,
            stdin=subprocess.DEVNULL,
            check=True,
        )

    if not efi.is_file():
        raise RuntimeError(f"Omega kernel build did not produce {efi}")
    stamp.write_text(expected + "\n", encoding="utf-8")
    return efi
