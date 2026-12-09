"""Cached native builder for standalone Omega tools under tools/."""

from __future__ import annotations

import hashlib
import os
import pathlib
import platform
import shutil
import subprocess

REPO = pathlib.Path(__file__).resolve().parents[2]


def find_compiler() -> str:
    exe = "omega.exe" if platform.system() == "Windows" else "omega"
    for var in ("OMEGA_BIN", "OMEGA_USER_BIN"):
        raw = os.environ.get(var)
        if raw and pathlib.Path(raw).is_file():
            return str(pathlib.Path(raw).resolve())
    cached = REPO / "build/omega-user/compiler" / exe
    if cached.is_file():
        return str(cached.resolve())
    installed = shutil.which("omega")
    if installed:
        return installed
    repo = pathlib.Path(os.environ.get("OMEGA_REPO", REPO.parent / "Omega"))
    for candidate in (repo / "target/release" / exe, repo / "target/debug" / exe):
        if candidate.is_file():
            return str(candidate.resolve())
    raise RuntimeError("No Omega compiler found to build native Omega tools; set OMEGA_BIN or OMEGA_REPO.")


def library_root(compiler_path: pathlib.Path | str | None = None) -> str | None:
    if os.environ.get("OMEGA_LIBRARY_ROOT"):
        return os.environ["OMEGA_LIBRARY_ROOT"]
    if compiler_path is not None:
        resolved = pathlib.Path(compiler_path).resolve()
        for parent_idx, rel in ((1, "src/source/library"), (2, "source/library")):
            if len(resolved.parents) > parent_idx:
                candidate = resolved.parents[parent_idx] / rel
                if candidate.is_dir():
                    return str(candidate)
    repo = pathlib.Path(os.environ.get("OMEGA_REPO", REPO.parent / "Omega"))
    lib_root = repo / "source/library"
    if lib_root.is_dir():
        return str(lib_root.resolve())
    return None


def omega_env(compiler_path: pathlib.Path | str | None = None) -> dict[str, str]:
    env = os.environ.copy()
    if "OMEGA_LIBRARY_ROOT" not in env:
        lib_root = library_root(compiler_path)
        if lib_root:
            env["OMEGA_LIBRARY_ROOT"] = lib_root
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


def ensure_native_package(
    tool_dir: pathlib.Path,
    cache_name: str,
    compiler: pathlib.Path | str | None = None,
    extra_source_dirs: tuple[pathlib.Path, ...] = (),
    out_dir: pathlib.Path | None = None,
) -> pathlib.Path:
    target, binary_name = host_omega_target()
    pkg_dir = pathlib.Path(tool_dir).resolve()
    build_dir = pathlib.Path(out_dir).resolve() if out_dir is not None else (REPO / "build/tools" / cache_name)
    binary = build_dir / binary_name
    stamp = build_dir / "source.sha256"
    compiler_path = pathlib.Path(compiler if compiler is not None else find_compiler()).resolve()
    lib_root = library_root(compiler_path)
    stat = compiler_path.stat()
    digest = hashlib.sha256()
    digest.update(target.encode("utf-8"))
    digest.update(b"\0")
    digest.update(str(compiler_path).encode("utf-8"))
    digest.update(f"\0{stat.st_size}:{stat.st_mtime_ns}:{stat.st_ino}\0".encode("utf-8"))
    digest.update(str(lib_root or "").encode("utf-8"))
    digest.update(b"\0")
    source_dirs = (pkg_dir, *(pathlib.Path(d).resolve() for d in extra_source_dirs))
    for base in source_dirs:
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*.omg")):
            try:
                rel = path.relative_to(REPO).as_posix()
            except ValueError:
                rel = path.relative_to(base).as_posix()
            digest.update(rel.encode("utf-8"))
            digest.update(b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    expected = digest.hexdigest()
    if binary.is_file() and stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == expected:
        return binary
    build_dir.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            str(compiler_path),
            "--target",
            target,
            "--build-dir",
            str(build_dir),
            str(pkg_dir / "build.omg"),
        ],
        cwd=REPO,
        env=omega_env(compiler_path),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0 or not binary.is_file():
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(f"Failed to build {cache_name}: {detail}")
    stamp.write_text(expected + "\n", encoding="utf-8")
    return binary


def ensure_native_tool(tool_name: str, compiler: pathlib.Path | str | None = None) -> pathlib.Path:
    return ensure_native_package(REPO / "tools/boot-harness-rs" / tool_name, tool_name, compiler=compiler)
