"""Build and cache Cathedral's pure-Omega UEFI x86-64 kernel image.

Delegates SHA-256 hashing, source-tree fingerprinting, `OMGINST1` assumption
synthesis, and the two-step UEFI kernel build directly to the standalone native
pure-Omega `omega-kernel` executable (bound for all six hosted targets).

Set `CATHEDRAL_OMEGA_EFI` to reuse a prebuilt UEFI image directly.
"""
import os
from pathlib import Path
import shutil
import subprocess

import elf_trim
import omega_tool

REPO = Path(__file__).resolve().parents[2]
KERNEL_ENTRY = REPO / "source/kernel/boot/uefi/build.omg"
KERNEL_SOURCES = REPO / "source/kernel"
DEFAULT_WORK = REPO / "build/boot-harness-rs/omega-kernel"

_omega_env = omega_tool.omega_env


def _run_kernel_tool(*args) -> str:
    tool = omega_tool.ensure_native_tool("omega-kernel")
    result = subprocess.run(
        [str(tool), *(str(a) for a in args)],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"omega-kernel {args[0]} failed (exit {result.returncode})")
    return result.stdout.strip()


def sha256_file(path: Path | str) -> str:
    return _run_kernel_tool("--sha256", Path(path).resolve())


def sha256_str(text: str) -> str:
    return _run_kernel_tool("--sha256-str", text)


def kernel_source_digest() -> str:
    return _run_kernel_tool("--digest-tree", REPO.resolve(), KERNEL_SOURCES.resolve())


def synthesize_records(psi_path: Path, boot_rec: Path, deliv_rec: Path) -> None:
    """Synthesize `OMGINST1` bootstrap and interrupt-delivery assumption records."""
    _run_kernel_tool(
        "--synthesize",
        Path(psi_path).resolve(),
        Path(boot_rec).resolve(),
        Path(deliv_rec).resolve(),
    )


def db_receipt_plan(
    sidecar: Path,
    label_migration: Path | None,
    app_close: bool,
    spec_tsv: Path,
    out_desired: Path,
    out_known: Path,
) -> bool:
    """Return True if the sidecar receipt already matches the requested installation."""
    mig = str(Path(label_migration).resolve()) if label_migration is not None else "-"
    out = _run_kernel_tool(
        "--db-receipt-plan",
        Path(sidecar).resolve(),
        mig,
        "1" if app_close else "0",
        Path(spec_tsv).resolve(),
        Path(out_desired).resolve(),
        Path(out_known).resolve(),
    )
    return out == "UNCHANGED"


def db_receipt_commit(desired_json: Path, install_log: Path, sidecar: Path) -> None:
    """Merge `REALM_PROGRAM` digests from `install_log` into `desired_json` and write `sidecar`."""
    _run_kernel_tool(
        "--db-receipt-commit",
        Path(desired_json).resolve(),
        Path(install_log).resolve(),
        Path(sidecar).resolve(),
    )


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
    lib_root = env.get("OMEGA_LIBRARY_ROOT")
    if not lib_root:
        raise RuntimeError("OMEGA_LIBRARY_ROOT is not set and could not be discovered")

    work.mkdir(parents=True, exist_ok=True)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)

    tool = omega_tool.ensure_native_tool("omega-kernel")
    subprocess.run(
        [
            str(tool),
            "--build",
            str(Path(compiler).resolve()),
            str(REPO),
            str(work),
            lib_root,
        ],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        check=True,
    )

    if not efi.is_file():
        raise RuntimeError(f"Omega kernel build did not produce {efi}")
    stamp.write_text(expected + "\n", encoding="utf-8")
    return efi
