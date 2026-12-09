"""Cached native builder for standalone Omega tools under tools/boot-harness-rs/."""

from __future__ import annotations

import hashlib
import os
import pathlib
import platform
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
_BOOT_HARNESS = str(REPO / "tools/boot-harness")
if _BOOT_HARNESS not in sys.path:
    sys.path.append(_BOOT_HARNESS)
import elf_trim  # noqa: E402


def omega_env() -> dict[str, str]:
    env = os.environ.copy()
    if "OMEGA_LIBRARY_ROOT" not in env:
        repo = pathlib.Path(os.environ.get("OMEGA_REPO", REPO.parent / "Omega"))
        lib_root = repo / "source/library"
        if lib_root.is_dir():
            env["OMEGA_LIBRARY_ROOT"] = str(lib_root.resolve())
    return env


def host_omega_target() -> tuple[str, str]:
    system = platform.system()
    machine = platform.machine().lower()
    mapping = {
        ("Windows", "amd64"): ("windows_x86_64", "omega-program.exe"),
        ("Windows", "x86_64"): ("windows_x86_64", "omega-program.exe"),
        ("Windows", "arm64"): ("windows_arm64", "omega-program.exe"),
        ("Linux", "x86_64"): ("linux_x86_64", "omega-program"),
        ("Linux", "aarch64"): ("linux_arm64", "omega-program"),
        ("Darwin", "arm64"): ("macos_arm64", "omega-program"),
        ("Darwin", "x86_64"): ("macos_x86_64", "omega-program"),
    }
    target = mapping.get((system, machine))
    if target is None:
        raise RuntimeError(f"unsupported host for native Omega tools: {system} {machine}")
    return target


def ensure_native_tool(tool_name: str) -> pathlib.Path:
    target, binary_name = host_omega_target()
    tool_dir = REPO / "tools/boot-harness-rs" / tool_name
    out_dir = REPO / "build/tools" / tool_name
    binary = out_dir / binary_name
    stamp = out_dir / "source.sha256"
    compiler = pathlib.Path(elf_trim._find_compiler()).resolve()
    digest = hashlib.sha256()
    digest.update(target.encode("utf-8"))
    digest.update(b"\0")
    digest.update(compiler.read_bytes())
    digest.update(b"\0")
    for path in sorted(tool_dir.rglob("*.omg")):
        digest.update(path.relative_to(REPO).as_posix().encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    expected = digest.hexdigest()
    if binary.is_file() and stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == expected:
        return binary
    out_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            str(compiler),
            "--target",
            target,
            "--build-dir",
            str(out_dir),
            str(tool_dir / "build.omg"),
        ],
        cwd=REPO,
        env=omega_env(),
        stdin=subprocess.DEVNULL,
        check=True,
    )
    stamp.write_text(expected + "\n", encoding="utf-8")
    return binary
