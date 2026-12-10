#!/usr/bin/env python3
"""Build and boot the pure-Omega Cathedral OS in QEMU/OVMF."""

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import disk_image
import database_image
import elf_trim
import protocol_test
import bundle_v2
import omega_kernel
import omega_tool
import program_build
import source_format

REPO = Path(__file__).resolve().parents[2]
WORKSPACE = REPO / "source"
BUILD = REPO / "build" / "boot-harness-rs"

_omega_env = omega_tool.omega_env
_host_omega_target = omega_tool.host_omega_target
_ensure_native_omega_tool = omega_tool.ensure_native_tool


def check_elf_limits(source):
    target = Path(source).resolve()
    tool = _ensure_native_omega_tool("elf-limits")
    result = subprocess.run(
        [
            str(tool),
            "--geometry",
            str((REPO / "source/kernel/core/user_tasks/elf.omg").resolve()),
            str(target),
        ],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        for line in result.stdout.splitlines():
            if line != "Psi exit 0":
                print(line, flush=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or f"{target}: elf-limits check failed")


def verify_periodic_waits(serial_path):
    target = Path(serial_path).resolve()
    tool = _ensure_native_omega_tool("timing-report")
    result = subprocess.run(
        [str(tool), "--verify-waits-only", str(target)],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or f"{target}: wait verification failed")
    lines = [line for line in result.stdout.splitlines() if line and line != "Psi exit 0"]
    if not lines or not lines[-1].isdigit():
        raise ValueError(f"unexpected timing-report output: {result.stdout!r}")
    return int(lines[-1])


def _run_profile_tool(*args):
    tool = _ensure_native_omega_tool("resource-budgets")
    result = subprocess.run(
        [str(tool), *(str(a) for a in args)],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or "profile validation failed")
    return result.stdout


def validate_resource_budgets(startup):
    with tempfile.TemporaryDirectory() as tmp:
        payload = Path(tmp) / "startup.json"
        payload.write_text(json.dumps(startup), encoding="utf-8")
        stdout = _run_profile_tool(payload)
    parsed = {}
    for line in stdout.splitlines():
        if "=" in line:
            key, val = line.split("=", 1)
            parsed[key] = [int(item) for item in val.split(",")] if val else []
    if "channels" not in parsed or "cpu" not in parsed:
        raise ValueError(f"unexpected resource-budgets output: {stdout!r}")
    return parsed["channels"], parsed["cpu"]


def plan_startup_env(startup):
    with tempfile.TemporaryDirectory() as tmp:
        payload = Path(tmp) / "startup.json"
        payload.write_text(json.dumps(startup), encoding="utf-8")
        stdout = _run_profile_tool("--plan-startup", payload)
    env = {}
    for line in stdout.splitlines():
        if "=" in line:
            key, val = line.split("=", 1)
            env[key] = val
    return env


def capture_artifact(source, directory):
    src = Path(source).resolve()
    out_dir = Path(directory).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    tool = _ensure_native_omega_tool("artifact-capture")
    result = subprocess.run(
        [
            str(tool),
            str(src),
            str(out_dir),
        ],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"{src}: artifact capture failed")
    lines = [line for line in result.stdout.splitlines() if line and line != "Psi exit 0"]
    if not lines:
        raise RuntimeError(f"unexpected artifact-capture output: {result.stdout!r}")
    return (out_dir / lines[-1]).resolve()


def summarize_storage_timing(output, boot):
    out_dir = Path(output).resolve()
    tool = _ensure_native_omega_tool("desktop-timing")
    result = subprocess.run(
        [str(tool), "summarize", str(out_dir / "serial.log"), str(out_dir), str(int(boot))],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        for line in result.stdout.splitlines():
            if line != "Psi exit 0":
                print(line, flush=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"{out_dir}: desktop-timing summarize failed")


def extract_desktop_samples(serial_bytes):
    tool = _ensure_native_omega_tool("desktop-timing")
    with tempfile.TemporaryDirectory() as tmp:
        sample = (Path(tmp) / "delta.log").resolve()
        sample.write_bytes(serial_bytes)
        result = subprocess.run(
            [str(tool), "extract", str(sample)],
            cwd=REPO,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or "desktop-timing extract failed")
    payload = "\n".join(line for line in result.stdout.splitlines() if line != "Psi exit 0").strip()
    return json.loads(payload)


def report_desktop_timing(output):
    out_dir = Path(output).resolve()
    files = sorted(out_dir.glob("boot-*-latency.json"))
    if not files:
        return
    tool = _ensure_native_omega_tool("desktop-timing")
    result = subprocess.run(
        [str(tool), "report", *(str(p) for p in files)],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        for line in result.stdout.splitlines():
            if line != "Psi exit 0":
                print(line, flush=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"{out_dir}: desktop-timing report failed")


def compose_omega_desktop(output, source_profile=None):
    out_dir = Path(output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    src = Path(source_profile or (WORKSPACE / "distribution/profile.json")).resolve()
    out_name = f"omega-desktop-{out_dir.name}.json"
    tool = _ensure_native_omega_tool("desktop-composition")
    result = subprocess.run(
        [str(tool), str(src), str(out_dir / out_name)],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or f"{src}: desktop-composition failed")
    return out_dir / out_name


def apply_pressure_profile(output, mode, source_profile):
    out_dir = Path(output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    src = Path(source_profile).resolve()
    dst = out_dir / f"pressure-{mode}.json"
    tool = _ensure_native_omega_tool("desktop-composition")
    result = subprocess.run(
        [str(tool), "--apply-pressure", mode, str(src), str(dst)],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or f"{src}: desktop-composition --apply-pressure failed")
    return json.loads(dst.read_text(encoding="utf-8"))


def _run_qemu_helper(*args, check_exit_as_system_exit=False, quiet=False):
    tool = _ensure_native_omega_tool("qemu-runner")
    result = subprocess.run(
        [str(tool), *(str(a) for a in args)],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.stdout and not quiet:
        print(result.stdout, end="", flush=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or f"qemu-runner {args[0]} failed"
        if check_exit_as_system_exit:
            raise SystemExit(detail)
        raise RuntimeError(detail)
    return result.stdout


def run_desktop_runner(
    output,
    timeout_s,
    workload,
    command,
    *,
    reboot=False,
    expected_abs=True,
    fill_users=False,
    user_layout=(8, 80),
    pointer_stress=False,
    healthy_fc=False,
    arg1="",
    allowed_panic="",
    with_timing=False,
    helper_tool=None,
):
    tool = _ensure_native_omega_tool("desktop-runner")
    if helper_tool is not None:
        timing_tool = str(_ensure_native_omega_tool(helper_tool).resolve())
    elif with_timing:
        timing_tool = str(_ensure_native_omega_tool("desktop-timing").resolve())
    else:
        timing_tool = "-"
    font_hex = (REPO / "source/platform/libraries/bitmap-font/font.hex").resolve()
    check_frames = 1 if os.environ.get("CATHEDRAL_CHECK_FRAMES") == "1" else 0
    margin, bar = user_layout
    flags = (
        f"{int(bool(reboot))},{int(bool(expected_abs))},{int(bool(fill_users))},"
        f"{int(margin)},{int(bar)},{int(bool(pointer_stress))},{check_frames},{int(bool(healthy_fc))}"
    )
    spec = f"{flags}|{arg1}|{allowed_panic}"
    timeout_ms = max(1, int(round(float(timeout_s) * 1000)))
    result = subprocess.run(
        [
            str(tool),
            "--run",
            str(Path(output).resolve()),
            str(timeout_ms),
            str(font_hex),
            timing_tool,
            workload,
            spec,
            "--",
            *(str(a) for a in command),
        ],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.stdout:
        print(result.stdout, end="", flush=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip() or f"desktop-runner {workload} failed"
        raise RuntimeError(detail)
    return result.stdout


def report_desktop_soak(out_dir):
    files = sorted(Path(out_dir).resolve().glob("soak-boot-*.json"))
    if not files:
        return
    tool = _ensure_native_omega_tool("desktop-soak")
    result = subprocess.run(
        [str(tool), "report", *(str(f) for f in files)],
        cwd=REPO,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"{out_dir}: desktop-soak report failed")
    if result.stdout:
        print(result.stdout, end="", flush=True)


def report_program(trimmed):
    """Print a trimmed program's size against the object limit; refuse one over it."""
    _run_qemu_helper("--check-program-size", Path(trimmed).resolve(), check_exit_as_system_exit=True)


def program_images(profile_path, composition, release):
    """The profile's programs as (parent object, built ELF, trimmed ELF) tuples."""
    with tempfile.TemporaryDirectory() as tmp:
        payload = Path(tmp) / "profile.json"
        payload.write_text(json.dumps(composition), encoding="utf-8")
        stdout = _run_profile_tool("--plan-programs", payload)
    installed = composition.get("startup", {}).get("programs", [])
    stem = Path(profile_path).stem
    images = []
    for line in stdout.splitlines():
        if not line:
            continue
        idx_s, parent_s, folder_s, pkg = line.split("\t")
        index = int(idx_s)
        parent = int(parent_s)
        if folder_s == "1":
            images.append((parent, None, BUILD / "programs" / stem / f"{index}-folder"))
        else:
            built = program_build.image(installed[index], release)
            trimmed = BUILD / "programs" / stem / f"{index}-{pkg}.elf"
            images.append((parent, built, trimmed))
    return images


def seeded_programs(profile_path, release):
    """What a fixture passes to database_image.prepare after a --build-only run."""
    composition = json.loads(Path(profile_path).read_text(encoding="utf-8"))
    return [(parent, trimmed) for parent, _, trimmed in program_images(profile_path, composition, release)]


def realm_programs(profile_path, release):
    """Named entries under each recognized stock user, independent of object IDs."""
    stdout = _run_profile_tool("--plan-realm", Path(profile_path).resolve())
    stem = Path(profile_path).stem
    result = []
    for line in stdout.splitlines():
        if not line:
            continue
        idx_s, name, kind, value = line.split("\t")
        if kind == "dir":
            result.append((name, value))
        else:
            result.append((name, BUILD / "programs" / stem / f"realm-{idx_s}-{value}.elf"))
    return result


def find_qemu():
    candidate = os.environ.get("QEMU") or shutil.which("qemu-system-x86_64")
    if candidate:
        return str(Path(candidate).resolve())
    candidate = Path("C:/Program Files/qemu/qemu-system-x86_64.exe")
    if candidate.is_file():
        return str(candidate)
    raise RuntimeError("QEMU not found. Install qemu-system-x86_64 or set QEMU to its executable path.")


def firmware_args(qemu, output):
    env_ovmf = os.environ.get("OVMF") or "-"
    env_code = os.environ.get("OVMF_CODE") or "-"
    env_vars = os.environ.get("OVMF_VARS") or "-"
    if env_ovmf != "-":
        env_ovmf = str(Path(env_ovmf).resolve())
    if env_code != "-":
        env_code = str(Path(env_code).resolve())
    if env_vars != "-":
        env_vars = str(Path(env_vars).resolve())
    out = _run_qemu_helper(
        "--resolve-ovmf",
        Path(output).resolve(),
        Path(qemu).resolve(),
        env_ovmf,
        env_code,
        env_vars,
        quiet=True,
    )
    return [line for line in out.splitlines() if line]


# Omega's x86-64 backend emits BMI2 variable shifts (shlx/shrx/sarx) and the
# kernel requires NX, so QEMU TCG x86-64 boots use a Haswell-class CPU model.
QEMU_X86_64_CPU = "Haswell"
# Mount the virtual FAT ESP read-only with an ephemeral snapshot overlay so
# OVMF NvVars writes never write back through vvfat and corrupt BUNDLE.BIN.
QEMU_ESP_DRIVE = "format=raw,snapshot=on,file=fat:esp"
# Architectural VirtIO 1.0 PCI tablet device for 1:1 absolute pointer tracking.
QEMU_VIRTIO_TABLET_ARGS = ["-device", "virtio-tablet-pci"]


def guest_memory_mib(esp=None):
    """Return guest RAM size in MiB: 256 for the pure-Omega UEFI kernel, 128 otherwise."""
    if os.environ.get("CATHEDRAL_OMEGA_KERNEL") == "1":
        return "256"
    if esp is not None and (Path(esp) / "EFI/CATHEDRAL/BUNDLE.BIN").is_file():
        return "256"
    return "128"


def main():
    # Binary user diagnostics may decode to replacement characters. Windows
    # terminals with a legacy encoding must still report and validate the boot.
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--matrix-desktop-test", action="store_true", help="Check the visible matrix-owned tree, clipping and physical input")
    mode.add_argument("--admission-test", action="store_true", help="Check executable-authorized dynamic process pools")
    mode.add_argument("--ipc-test", action="store_true", help="Check ordinary app channel creation, endpoint moves and worker replies")
    mode.add_argument("--matrix-storage-test", action="store_true", help="Check recursive private-catalog delegation and revocation")
    mode.add_argument("--matrix-test", action="store_true", help="Check recursive matrix locality and input over isolated processes")
    mode.add_argument("--session-test", action="store_true", help="Exercise persistent apps, attenuated keyboard focus and process-owned child scenes")
    mode.add_argument("--pointer-test", action="store_true", help="Exercise physical and scoped synthetic pointers, capture and recovery")
    mode.add_argument("--compositor-test", action="store_true", help="Run the isolated retained-compositor profile and verify scanout")
    mode.add_argument("--build-only", action="store_true")
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--format", action="store_true", help="Format edited source/**/*.omg files relative to --format-base using ../Omega")
    mode.add_argument("--format-check", action="store_true", help="Check formatting of edited source/**/*.omg files relative to --format-base using ../Omega")
    parser.add_argument("--format-base", default="origin/main", help="Git base revision for --format / --format-check (default: origin/main)")
    parser.add_argument("--fault", choices=("guard", "invalid-opcode", "double-fault", "text-write", "rodata-write", "heap-execute", "stack-execute", "heap-alias-execute", "stack-alias-execute"), help="Expected-fault smoke test (requires --smoke)")
    parser.add_argument("--release", action="store_true")
    parser.add_argument("--startup-probes", action="store_true", help="Include destructive startup probes in the session lab")
    parser.add_argument("--trace-storage", action="store_true", help="Log app/matrix/database/ATA stages; diagnostic timing perturbs execution")
    parser.add_argument("--trace-input", action="store_true", help="Log local matrix input stages (diagnostic timing perturbs execution)")
    parser.add_argument("--collection-pressure", action="store_true", help="Lab only: the storage provider collects before every write inside a tiny workspace")
    parser.add_argument("--pressure", action="store_true", help="Add a pressure peer to the session or matrix desktop")
    parser.add_argument("--kernel-only", action="store_true", help="Build/boot without any platform or distribution executable")
    parser.add_argument("--profile", type=Path, default=WORKSPACE / "distribution/profile.json", help="Host composition profile")
    parser.add_argument("--omega-desktop", action="store_true", help="Use the standalone Omega stock matrix for the root, users and nested desktops")
    parser.add_argument("--omega-kernel", action="store_true", default=True, help="Boot the pure-Omega UEFI kernel with a CATHBND1 v2 bundle (always enabled)")
    parser.add_argument("--window", action="store_true", help="Show QEMU's display during an ordinary interactive boot")
    parser.add_argument("--fresh", action="store_true", help="Back up the desktop disk and install a freshly seeded lab disk")
    parser.add_argument("--timeout", type=float, default=120, help="Smoke boot timeout in seconds (default: 120)")
    parser.add_argument("--memory", type=int, default=256, help="Guest RAM in MiB (default: 256)")
    parser.add_argument("--accel", choices=("tcg", "whpx"), default="tcg", help="QEMU accelerator: tcg emulates the CPU; whpx runs the guest under the Windows hypervisor, with hardware paging and timing (default: tcg)")
    args = parser.parse_args()
    if args.format or args.format_check:
        return source_format.run_format(REPO, check=args.format_check, base=args.format_base)
    fixture_profiles = [Path(__file__).parent / f'profiles/{name}.json' for name in ('volume', 'database', 'objects', 'objects-retention', 'matrix-database-recovery', 'notes-recovery')]
    if args.profile.resolve() in [p.resolve() for p in fixture_profiles] and not args.build_only:
        parser.error('storage fixtures require volume_test.py, database_test.py, objects_test.py or matrix_database_test.py; these profiles are build-only here')
    if args.compositor_test or args.pointer_test or args.session_test or args.matrix_test or args.matrix_desktop_test or args.matrix_storage_test or args.admission_test or args.ipc_test:
        if args.kernel_only:
            parser.error("protocol/display tests require userspace")
        args.profile = Path(__file__).parent / ("profiles/matrix-storage.json" if args.matrix_storage_test else "profiles/admission.json" if args.admission_test else "profiles/matrix-desktop.json" if args.matrix_desktop_test else "profiles/channels.json" if args.ipc_test else "profiles/matrix.json" if args.matrix_test else "profiles/session.json" if args.session_test else "profiles/pointer.json" if args.pointer_test else "profiles/compositor.json")
    default_profile = (WORKSPACE / "distribution/profile.json").resolve()
    desktop = args.profile.resolve() == default_profile and not (args.smoke or args.kernel_only)
    if args.omega_desktop and not desktop:
        parser.error("--omega-desktop requires the default desktop composition")
    if args.fresh and (not desktop or args.build_only):
        parser.error('--fresh requires an ordinary default desktop boot')
    database_desktop = desktop or args.profile.resolve() in [(Path(__file__).parent / f'profiles/{name}.json').resolve() for name in ('matrix-desktop', 'matrix-database-recovery', 'matrix-storage', 'notes', 'notes-recovery')]
    if database_desktop and not args.release:
        parser.error('the database desktop requires --release under TCG')
    if args.timeout <= 0 or args.memory < 64:
        parser.error("timeout must be positive and memory must be at least 64 MiB")
    if args.fault and not args.smoke:
        parser.error("--fault requires --smoke")
    if args.window and (args.smoke or args.compositor_test or args.pointer_test or args.session_test or args.matrix_test or args.matrix_desktop_test or args.matrix_storage_test or args.admission_test or args.ipc_test or args.build_only):
        parser.error("--window requires an ordinary interactive boot")

    if args.kernel_only and args.matrix_storage_test:
        parser.error("the storage fixture requires the distribution")
    custom_profile = args.profile.resolve() != (WORKSPACE / "distribution/profile.json").resolve()
    if custom_profile and args.kernel_only:
        parser.error("--kernel-only does not use a distribution profile")
    if custom_profile and args.smoke:
        parser.error("custom profiles select ordinary startup; smoke uses the standard lab profile")
    composition = ({"target": "uefi_x86_64", "boot_entry": "kernel/boot/uefi/build.omg"}
                   if args.kernel_only else json.loads(args.profile.read_text(encoding="utf-8")))
    if args.omega_desktop:
        args.profile = compose_omega_desktop(BUILD / 'desktop-composition', args.profile)
        composition = json.loads(args.profile.read_text(encoding='utf-8'))
        print('Desktop matrix, kernel, and hardware/storage providers: pure Omega', flush=True)
    if desktop and not args.build_only:
        database_image.require_available(BUILD / "cathedral-storage.raw")
    if args.pressure:
        profile = args.profile.resolve()
        if not args.kernel_only and profile == (Path(__file__).parent / "profiles/matrix-desktop.json").resolve():
            pressure_mode = "matrix-desktop"
        elif not args.kernel_only and profile == (Path(__file__).parent / "profiles/session.json").resolve():
            pressure_mode = "session"
        else:
            parser.error("--pressure requires a session or matrix-desktop profile")
        composition = apply_pressure_profile(BUILD / "desktop-composition", pressure_mode, args.profile)
    _target = composition.get("target", "uefi_x86_64")
    environment = {key: value for key, value in os.environ.items()
                   if not (key.startswith("CATHEDRAL_") and (key.endswith("_ELF") or key in ("CATHEDRAL_INIT_CLOCK", "CATHEDRAL_LINKS", "CATHEDRAL_CHANNEL_LIMITS", "CATHEDRAL_CPU_LIMITS", "CATHEDRAL_DYNAMIC_TASKS") or key.startswith("CATHEDRAL_LAUNCH_") or key.startswith("CATHEDRAL_INIT_") or key.startswith("CATHEDRAL_IMAGE_")))}
    programs = {}
    if not args.kernel_only and not args.smoke:
        startup = composition["startup"]
        try:
            environment.update(plan_startup_env(startup))
            installed = program_images(args.profile, composition, args.release)
        except ValueError as error:
            parser.error(str(error))
        programs["init"] = startup["initial"]
        launches = startup.get("launches", [startup["launch"]] if startup.get("launch") else [])
        images = startup.get("executables", [])
        for index, program in enumerate(startup.get("realm_programs", [])):
            if "package" in program:
                programs[f"realm_{index}"] = program
        for index, program in enumerate(startup.get("programs", [])):
            if "package" in program:
                programs[f"program_{index}"] = program
        for index, image in enumerate(images):
            programs[f"image_{index}"] = image
        for index, child in enumerate(launches):
            programs[f"launch_{index}"] = child
    profile = "release" if args.release else "debug"
    captured = {}
    built_cache = {}
    for name, user in programs.items():
        user_features = list(user.get("features", []))
        if args.startup_probes and user.get('package') == 'cathedral-compositor-lab':
            user = dict(user, entry='distribution/lab/compositor/native-probes/main.omg')
            user.pop('features', None)
            user_features = []
        if args.matrix_desktop_test and user.get("entry") == "distribution/desktop/lab/desktop/native-desktop/main.omg":
            user = dict(user, entry="distribution/desktop/lab/desktop/native-desktop-probes/main.omg")
            user.pop("features", None)
            user_features = []
        if args.matrix_desktop_test and user.get("package") == "cathedral-storage-service":
            user = dict(user, entry="platform/services/storage/native-probes/main.omg")
            user.pop("features", None)
            user_features = []
        if args.trace_storage:
            if user.get("entry") == "distribution/matrix/native/main.omg":
                user = dict(user, entry="distribution/matrix/probes/trace-storage/main.omg")
                user.pop("features", None)
                user_features = []
            elif user.get("entry") == "platform/services/storage/native/main.omg":
                target_entry = (
                    "platform/services/storage/native-trace-pressure/main.omg"
                    if args.collection_pressure
                    else "platform/services/storage/native-trace/main.omg"
                )
                user = dict(user, entry=target_entry)
                user.pop("features", None)
                user_features = []
            elif user.get("entry") == "platform/services/storage/native-probes/main.omg":
                user = dict(user, entry="platform/services/storage/native-probes-trace/main.omg")
                user.pop("features", None)
                user_features = []
        key = (user.get("entry"), tuple(user_features))
        if key not in built_cache:
            user_elf = program_build.build(user, args.release, user_features)
            check_elf_limits(user_elf)
            built_cache[key] = capture_artifact(user_elf, BUILD / 'artifacts')
        captured[name] = built_cache[key]
        environment[f'CATHEDRAL_{name.upper()}_ELF'] = str(captured[name])

    seeded = []
    if not args.kernel_only and not args.smoke:
        for index, (parent, built, trimmed) in enumerate(installed):
            if built is None:
                trimmed.parent.mkdir(parents=True, exist_ok=True)
                trimmed.write_bytes(b"")
            else:
                elf_trim.trim(captured[f'program_{index}'], trimmed, startup["programs"][index].get("display_title"))
                report_program(trimmed)
            seeded.append((parent, trimmed))
    if not args.kernel_only and not args.smoke:
        for index, (_, trimmed) in enumerate(realm_programs(args.profile, args.release)):
            if not isinstance(trimmed, str):
                elf_trim.trim(captured[f'realm_{index}'], trimmed, startup['realm_programs'][index].get('display_title'))
                report_program(trimmed)
    # Keep smoke images and their terminating feature separate from normal boots.
    output = BUILD / (f"fault-{args.fault}" if args.fault else "smoke" if args.smoke else "test" if (args.compositor_test or args.pointer_test or args.session_test or args.matrix_test or args.matrix_desktop_test or args.matrix_storage_test or args.admission_test or args.ipc_test) else "interactive")
    if args.kernel_only:
        output = output.with_name("kernel-" + output.name)
    if custom_profile:
        output = output.with_name(args.profile.stem + "-" + output.name)
    if args.pressure:
        output = output.with_name("pressure-" + output.name)
    bundle_path = output / "esp/EFI/CATHEDRAL/BUNDLE.BIN"
    efi_src = omega_kernel.ensure_efi()
    clear_bundle = "1" if (args.kernel_only or args.smoke) else "0"
    staged_efi = _run_qemu_helper("--stage-esp", output.resolve(), Path(efi_src).resolve(), clear_bundle, quiet=True).strip()
    if not args.kernel_only and not args.smoke:
        bundle_v2.pack_to_file(environment, bundle_path)
    if args.memory < 256:
        args.memory = 256
    print(f"EFI image: {staged_efi}", flush=True)
    if args.build_only:
        return 0

    qemu = find_qemu()
    command = [qemu, "-machine", "q35", "-cpu", QEMU_X86_64_CPU, "-accel", args.accel, "-smp", "1", "-m", str(args.memory)]
    command += QEMU_VIRTIO_TABLET_ARGS
    command += firmware_args(qemu, output)
    command += ["-drive", QEMU_ESP_DRIVE, "-nic", "none",
                "-monitor", "none", "-no-reboot"]
    if not args.kernel_only and not args.smoke and any(child.get("disk", False) for child in launches):
        disposable = args.matrix_storage_test or args.matrix_desktop_test
        # Matrix app schemas must never reinterpret the default distribution's roots.
        persistent = BUILD / ("cathedral-storage.raw" if desktop else "notes-storage.raw" if args.profile.stem == "notes" else "matrix-database-storage.raw")
        data_path = output / "test-storage.raw" if disposable else persistent
        # A disposable proof starts from a freshly formatted object volume;
        # persistent media is created once and never reformatted.
        if disposable and data_path.exists():
            data_path.unlink()
        migration = composition.get("startup", {}).get("label_migration")
        if args.fresh:
            database_image.reset(data_path)
        database_image.prepare(data_path, seeded, WORKSPACE / migration if migration else None,
                               composition.get("startup", {}).get("app_close_migration", False),
                               realm_programs(args.profile, args.release))
        command += disk_image.arguments(data_path)
    if not args.window:
        command += ["-display", "none"]
    # No console helper on Windows; --window explicitly opts into QEMU's GUI.
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    if args.matrix_desktop_test:
        timeout_ms = max(1, int(round(args.timeout * 1000)))
        pressure_flag = "1" if args.pressure else "0"
        _run_qemu_helper("--run-matrix-desktop-test", "boot1", pressure_flag, output.resolve(), timeout_ms, "--", *command)
        shutil.copyfile(output / "serial.log", output / "first-boot-serial.log")
        _run_qemu_helper("--run-matrix-desktop-test", "boot2", "0", output.resolve(), timeout_ms, "--", *command)
        return 0
    if args.admission_test:
        protocol_test.run(command, output, args.timeout, creationflags, "Cathedral admission: executable capabilities, recursive funded pools, load rollback, stale grants and sibling survival passed")
        return 0
    if args.matrix_test or args.matrix_storage_test or args.ipc_test:
        marker = ("Cathedral matrix storage: scoped roots, recursive delegation, revocation, cheap copies, attenuated realms, programs from the realm, launched siblings and replacement passed" if args.matrix_storage_test else "Cathedral IPC: channels, startup bundles, recursive admission and reclamation passed" if args.ipc_test
                  else "Cathedral matrix: two identical worlds, local-only views, attenuated input and recovery passed")
        protocol_test.run(command, output, args.timeout, creationflags, marker)
        if args.matrix_test or args.matrix_storage_test:
            mode = "matrix-storage" if args.matrix_storage_test else "matrix"
            _run_qemu_helper("--verify-matrix", mode, (output / "serial.log").resolve(), quiet=True)
        return 0
    if args.session_test:
        timeout_ms = max(1, int(round(args.timeout * 1000)))
        pressure_flag = "1" if args.pressure else "0"
        font_hex = (REPO / "source/platform/libraries/bitmap-font/font.hex").resolve()
        _run_qemu_helper("--run-session-test", pressure_flag, output.resolve(), timeout_ms, font_hex, "--", *command)
        return 0
    if args.pointer_test:
        timeout_ms = max(1, int(round(args.timeout * 1000)))
        font_hex = (REPO / "source/platform/libraries/bitmap-font/font.hex").resolve()
        _run_qemu_helper("--run-pointer-test", output.resolve(), timeout_ms, font_hex, "--", *command)
        return 0
    if args.compositor_test:
        timeout_ms = max(1, int(round(args.timeout * 1000)))
        font_hex = (REPO / "source/platform/libraries/bitmap-font/font.hex").resolve()
        _run_qemu_helper("--run-compositor-test", output.resolve(), timeout_ms, font_hex, "--", *command)
        return 0
    if not args.smoke:
        tool = _ensure_native_omega_tool("qemu-runner")
        result = subprocess.run(
            [str(tool), "--interactive", str(output.resolve()), "--", *command],
            cwd=REPO,
            creationflags=creationflags,
        )
        return result.returncode

    protocol_test.run(command, output, args.timeout, creationflags, "Ring-3 fault ok")
    _run_qemu_helper("--verify-smoke", (output / "serial.log").resolve())
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
