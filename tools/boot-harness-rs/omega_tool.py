"""Cached native builder for standalone Omega tools under tools/."""

from __future__ import annotations

import hashlib
import os
import pathlib
import platform
import shutil
import subprocess
import sysconfig

REPO = pathlib.Path(__file__).resolve().parents[2]
_HOST_OMEGA_TARGET: tuple[str, str] | None = None


def _detect_host_omega_target() -> tuple[str, str]:
    system = platform.system()
    machine = platform.machine().lower()
    if system == "Windows" and not machine:
        plat = sysconfig.get_platform().lower()
        if "amd64" in plat or "x86_64" in plat:
            machine = "amd64"
        elif "arm64" in plat:
            machine = "arm64"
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


def default_omega_repo(repo_root: pathlib.Path | None = None) -> pathlib.Path:
    if repo_root is None:
        repo_root = REPO
    raw = os.environ.get("OMEGA_REPO")
    if raw:
        return pathlib.Path(raw).resolve()
    direct = repo_root.parent / "Omega"
    if direct.is_dir():
        return direct.resolve()
    git_entry = repo_root / ".git"
    if git_entry.is_file():
        for line in git_entry.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("gitdir:"):
                gitdir = pathlib.Path(line.split(":", 1)[1].strip())
                if not gitdir.is_absolute():
                    gitdir = (repo_root / gitdir).resolve()
                # Worktree gitdir is <main>/.git/worktrees/<name>; resolve sibling ../Omega of <main>.
                if gitdir.parent.name == "worktrees" and gitdir.parent.parent.name == ".git":
                    main_sibling = gitdir.parent.parent.parent.parent / "Omega"
                    if main_sibling.is_dir():
                        return main_sibling.resolve()
    return direct.resolve()


def find_compiler(explicit: pathlib.Path | str | None = None) -> str:
    if explicit is not None and str(explicit).strip():
        return str(pathlib.Path(explicit).resolve())
    for var in ("OMEGA_BIN", "OMEGA_USER_BIN"):
        raw = os.environ.get(var)
        if raw:
            candidate = pathlib.Path(raw).resolve()
            if not candidate.is_file():
                raise RuntimeError(f"{var} does not point to a compiler binary: {candidate}")
            return str(candidate)
    exe = "omega.exe" if platform.system() == "Windows" else "omega"
    repo = default_omega_repo()
    release_bin = repo / "target/release" / exe
    if release_bin.is_file():
        return str(release_bin.resolve())
    raise RuntimeError(
        f"No Omega release compiler found at {release_bin}; "
        f"build it in {repo} with 'mbx build --release -p omega' or set OMEGA_BIN / OMEGA_REPO."
    )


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
    lib_root = default_omega_repo() / "source/library"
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
    global _HOST_OMEGA_TARGET
    if _HOST_OMEGA_TARGET is None:
        _HOST_OMEGA_TARGET = _detect_host_omega_target()
    return _HOST_OMEGA_TARGET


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
