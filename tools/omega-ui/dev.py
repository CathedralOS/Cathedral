"""Run Cathedral's UI library tests and Windows gallery with the selected compiler.

Source stays in the distribution library; host artifacts stay in build/omega-ui.
Compiler selection is shared with the native component builder.
"""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


from build import LIBRARY, ROOT, compiler_cli, select_compiler
PROJECTS = {
    "gallery": LIBRARY / "examples" / "gallery",
    "headless_test": LIBRARY / "tests" / "headless",
}


def run(command, **options):
    print("+ " + subprocess.list2cmdline([str(value) for value in command]), flush=True)
    return subprocess.run(command, check=True, **options)


_VERIFY_BMP_BUILD = Path(__file__).resolve().parent / "verify-bmp" / "build.omg"


def _find_omega_compiler():
    for var in ("OMEGA_BIN", "OMEGA_USER_BIN"):
        raw = os.environ.get(var)
        if raw and Path(raw).is_file():
            return str(Path(raw).resolve())
    installed = shutil.which("omega")
    if installed:
        return installed
    repo = Path(os.environ.get("OMEGA_REPO", ROOT.parent / "Omega"))
    exe = "omega.exe" if os.name == "nt" else "omega"
    for candidate in (repo / "target/release" / exe, repo / "target/debug" / exe):
        if candidate.is_file():
            return str(candidate.resolve())
    raise RuntimeError("No Omega compiler found to run tools/omega-ui/verify-bmp; set OMEGA_BIN or OMEGA_REPO.")


def _omega_env():
    env = os.environ.copy()
    if "OMEGA_LIBRARY_ROOT" not in env:
        repo = Path(os.environ.get("OMEGA_REPO", ROOT.parent / "Omega"))
        lib = repo / "source" / "library"
        if lib.is_dir():
            env["OMEGA_LIBRARY_ROOT"] = str(lib.resolve())
    return env


def _run_verify_bmp(mount_dir, args):
    result = subprocess.run(
        [
            _find_omega_compiler(),
            "run",
            "--psi-work-budget",
            "100000000",
            "--run-directories-readonly",
            f"{Path(mount_dir).resolve()}::/in",
            str(_VERIFY_BMP_BUILD),
            "--",
            *args,
        ],
        cwd=ROOT,
        env=_omega_env(),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise ValueError(detail or f"verify-bmp {args[0]} failed")
    lines = [line for line in result.stdout.splitlines() if line != "Psi exit 0"]
    return "\n".join(lines)


def verify_reference_execution(output):
    with tempfile.TemporaryDirectory() as directory:
        log = Path(directory) / "run.log"
        log.write_text(output, encoding="utf-8")
        _run_verify_bmp(directory, ["ref-exec", "/in/run.log"])


def verify_bitmap_pair(direct, reference, size):
    d = Path(direct).resolve()
    r = Path(reference).resolve()
    w, h = size
    if d.parent == r.parent:
        _run_verify_bmp(d.parent, ["pair", f"/in/{d.name}", f"/in/{r.name}", str(int(w)), str(int(h))])
    else:
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            shutil.copyfile(d, tmp / "direct.bmp")
            shutil.copyfile(r, tmp / "reference.bmp")
            _run_verify_bmp(tmp, ["pair", "/in/direct.bmp", "/in/reference.bmp", str(int(w)), str(int(h))])


def verify_overlay_background(background, overlay, rectangle):
    bg = Path(background).resolve()
    ov = Path(overlay).resolve()
    left, top, right, bottom = rectangle
    if bg.parent == ov.parent:
        out = _run_verify_bmp(
            bg.parent,
            ["overlay", f"/in/{bg.name}", f"/in/{ov.name}", str(int(left)), str(int(top)), str(int(right)), str(int(bottom))],
        )
    else:
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            shutil.copyfile(bg, tmp / "background.bmp")
            shutil.copyfile(ov, tmp / "overlay.bmp")
            out = _run_verify_bmp(
                tmp,
                ["overlay", "/in/background.bmp", "/in/overlay.bmp", str(int(left)), str(int(top)), str(int(right)), str(int(bottom))],
            )
    parts = out.strip().split()
    return int(parts[0]), int(parts[1])


def snapshot_pairs():
    pairs = [(f"damage_direct_{index:02}.bmp", f"damage_upload_{index:02}.bmp", (1440, 945))
             for index in (0, 8, 16, 24, 30)]
    pairs += [(f"motion_direct_{index:02}.bmp", f"motion_upload_{index:02}.bmp", (1440, 945))
              for index in range(10)]
    pairs += [("snapshot_direct.bmp", "snapshot_upload.bmp", (1440, 945)),
              ("damage_4k_direct.bmp", "damage_4k_upload.bmp", (3840, 2160)),
              ("snapshot_4k_direct.bmp", "snapshot_4k_upload.bmp", (3840, 2160))]
    pairs += [(f"dot_{scale}_fast_{index:02}.bmp", f"dot_{scale}_slow_{index:02}.bmp", size)
              for scale, size in (("d", (1440, 945)), ("4", (3840, 2160)))
              for index in (1, 4)]
    pairs += [(f"search_{scale}_fast_{index}.bmp", f"search_{scale}_slow_{index}.bmp", size)
              for scale, size in (("d", (1440, 945)), ("4", (3840, 2160)))
              for index in (1, 2)]
    pairs += [(f"slider_frame_{index:02}.bmp", f"slider_full_{index:02}.bmp", (1440, 945))
              for index in (6, 20)]
    pairs += [(f"panel_{scale}_{kind}_fast_{index:02}.bmp", f"panel_{scale}_{kind}_slow_{index:02}.bmp", size)
              for scale, size in (("d", (1440, 945)), ("4", (3840, 2160)))
              for kind in range(3) for index in (6, 20, 24)]
    pairs += [(f"fallback_{scale}_good.bmp", f"fallback_{scale}_test.bmp", size)
              for scale, size in (("d", (1440, 945)), ("4", (3840, 2160)))]
    return pairs


def verify_snapshots(directory):
    out = _run_verify_bmp(directory, ["snapshots", "/in"])
    if out:
        print(out, flush=True)
    return len(snapshot_pairs())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("review", "resume", "test", "gallery", "snapshots"))
    parser.add_argument("--compiler", type=Path, help="optimized Omega compiler; defaults to the Cathedral build selection")
    parser.add_argument("--offline", action="store_true", help="review using already acquired package sources")
    parser.add_argument("--project", choices=("headless_test", "gallery"), default="gallery",
                        help="project for review/resume")
    arguments = parser.parse_args()
    if arguments.action in ("gallery", "snapshots") and os.name != "nt":
        parser.error("the gallery host requires Windows; use 'test' for the headless library suite")
    output = ROOT / "build" / "omega-ui"
    output.mkdir(parents=True, exist_ok=True)
    compiler = select_compiler(arguments.compiler)
    cli = compiler_cli.identify(compiler)
    receipt = {"compiler": str(compiler), "sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
               "profile": cli.profile, "built_at_utc": datetime.now(timezone.utc).isoformat()}
    (output / "compiler.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(f"Omega {cli.profile}, sha256 {receipt['sha256']}", flush=True)

    project = PROJECTS["headless_test" if arguments.action == "test" else arguments.project]
    if arguments.action in ("review", "resume"):
        command = [compiler, *cli.update]
        if arguments.offline and arguments.action != "resume":
            command.append("--offline")
        if arguments.action == "resume":
            command.append("--resume")
        run(command, cwd=project)
    elif arguments.action == "test":
        test_args = ["run", "--psi-work-budget", "200000000", "build.omg"] if cli.build_manifest else ["run", "--both", "main.omg"]
        try:
            result = run([compiler, *test_args], cwd=project,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                         text=True, encoding="utf-8", errors="replace")
        except subprocess.CalledProcessError as error:
            print(error.stdout or "", end="", flush=True)
            raise
        print(result.stdout, end="", flush=True)
        if cli.build_manifest:
            if "Psi exit 0" not in result.stdout.splitlines():
                raise ValueError("Library verification requires successful Psi execution")
            with tempfile.TemporaryDirectory(dir=output) as temporary:
                native = Path(temporary)
                run([compiler, *cli.compile(project, native)], cwd=project)
                run([native / ("omega-program.exe" if os.name == "nt" else "omega-program")], cwd=project)
        else:
            verify_reference_execution(result.stdout)
    else:
        project = PROJECTS["gallery"]
        destination = output / "gallery"
        run([compiler, *cli.compile(project, destination, timings=True)], cwd=project)
        shutil.copytree(LIBRARY / "assets" / "fonts" / "inter", destination / "fonts", dirs_exist_ok=True)
        if arguments.action == "snapshots":
            environment = dict(os.environ, OMEGA_HEADLESS="1")
            # A Windows GUI image needs explicit inherited output handles even
            # when this helper's own output is redirected to a log file.
            command = [destination / "omega-program.exe"]
            for direct, reference, _ in snapshot_pairs():
                (destination / direct).unlink(missing_ok=True)
                (destination / reference).unlink(missing_ok=True)
            for name in ("snapshot_palette.bmp", "snapshot_palette_background.bmp"):
                (destination / name).unlink(missing_ok=True)
            print("+ " + subprocess.list2cmdline([str(value) for value in command]), flush=True)
            result = subprocess.run(command, cwd=destination, env=environment,
                                    capture_output=True, text=True, encoding="utf-8", errors="replace")
            print(result.stdout, end="", flush=True)
            print(result.stderr, end="", file=sys.stderr, flush=True)
            result.check_returncode()
            verify_snapshots(destination)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
    except (OSError, ValueError, RuntimeError) as error:
        sys.exit(f"Omega UI development command failed: {error}")
