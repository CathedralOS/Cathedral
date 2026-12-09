"""Boot QEMU with QMP attached, wait for the guest's ready marker, then hand the
stream to a fixture's verification; save_png writes a scanout losslessly via the
native pure-Omega `qemu-runner` executable."""
import json
from pathlib import Path
import subprocess
import tempfile

import omega_tool


class QmpDisconnected(RuntimeError):
    """The QMP stream ended before the response arrived."""


class _NativeQmpRelayStream:
    """Thin byte-line stream adapter over `qemu-runner --capture` stdin/stdout."""

    def __init__(self, proc):
        self._proc = proc

    def write(self, data):
        self._proc.stdin.write(data)

    def flush(self):
        self._proc.stdin.flush()

    def readline(self):
        line = self._proc.stdout.readline()
        if not line or line.strip() == b"__DISCONNECTED__":
            return b""
        return line


def command(stream, name, arguments=None):
    request = {"execute": name}
    if arguments is not None:
        request["arguments"] = arguments
    stream.write((json.dumps(request) + "\n").encode())
    stream.flush()
    while True:
        line = stream.readline()
        if not line:
            raise QmpDisconnected("QMP disconnected")
        reply = json.loads(line)
        if "error" in reply:
            raise RuntimeError(f"QMP {name}: {reply['error']}")
        if "return" in reply:
            return reply["return"]


def finish_capture(stream, process, output):
    if process.poll() is None:
        try:
            command(stream, "quit")
        except (QmpDisconnected, ConnectionError):
            # QEMU can close QMP before delivering the final quit reply.
            pass
    # Wait for host teardown and disk flushing, including after a lost reply.
    status = process.wait(timeout=30)
    if status != 0:
        raise RuntimeError(f"QEMU exited with status {status} (logs in {output})")


def run(qemu_command, output, timeout, creationflags, ready_marker, verify, *, allow_initial_exit=False):
    del creationflags
    tool = omega_tool.ensure_native_tool("qemu-runner")
    timeout_ms = max(1, int(round(timeout * 1000)))
    proc = subprocess.Popen(
        [
            str(tool),
            "--capture",
            str(output),
            str(timeout_ms),
            "1" if allow_initial_exit else "0",
            ready_marker,
            "--",
            *qemu_command,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    finished = False
    try:
        ready_line = proc.stdout.readline()
        if ready_line.strip() != b"READY":
            rc = proc.wait(timeout=10)
            err = proc.stderr.read().decode("utf-8", errors="replace").strip()
            raise RuntimeError(err or f"Capture boot failed (exit {rc}); logs: {output}")
        timing = json.loads((output / "boot-timing.json").read_text(encoding="utf-8"))
        ready_s = timing.get("qmp_to_ready_marker_ms", 0.0) / 1000.0
        print(f"Userspace scene ready after {ready_s:.2f}s from QMP connection", flush=True)
        text = (output / "serial.log").read_text(encoding="utf-8", errors="replace").replace("Cathedral Rust lab: ", "")
        verify(_NativeQmpRelayStream(proc), output, text)
        proc.stdin.write(b"__FINISH__\n")
        proc.stdin.flush()
        proc.stdin.close()
        rc = proc.wait(timeout=35)
        finished = True
        if rc != 0:
            err = proc.stderr.read().decode("utf-8", errors="replace").strip()
            raise RuntimeError(err or f"QEMU exited with status {rc} (logs in {output})")
    finally:
        if not finished:
            if proc.poll() is None:
                try:
                    if proc.stdin and not proc.stdin.closed:
                        proc.stdin.write(b"__ABORT__\n")
                        proc.stdin.flush()
                except OSError:
                    pass
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=5)
        for handle in (proc.stdin, proc.stdout, proc.stderr):
            if handle is not None and not handle.closed:
                try:
                    handle.close()
                except OSError:
                    pass


def save_png(output, width, height, pixels, name="display.png"):
    tool = omega_tool.ensure_native_tool("qemu-runner")
    destination = Path(output) / name
    with tempfile.TemporaryDirectory() as td:
        raw_path = Path(td) / "pixels.rgb"
        raw_path.write_bytes(pixels)
        result = subprocess.run(
            [str(tool), "--save-png", str(width), str(height), str(raw_path), str(destination)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"qemu-runner --save-png failed (exit {result.returncode})")


_DEFAULT_FONT_HEX = Path(__file__).resolve().parents[2] / "source/platform/libraries/bitmap-font/font.hex"
_LAST_PPM = None


def record_ppm(ppm_path):
    """Record the latest captured display.ppm path for callers without an output dir handle."""
    global _LAST_PPM
    _LAST_PPM = Path(ppm_path)


def read_scanout(stream, output):
    """Capture a 1024x768 P6 PPM frame via QMP screendump, record it, and return (width, height, pixels)."""
    ppm = output / "display.ppm"
    command(stream, "screendump", {"filename": str(ppm)})
    record_ppm(ppm)
    with ppm.open("rb") as source:
        if source.readline() != b"P6\n":
            raise RuntimeError("Unexpected scanout encoding")
        width, height = map(int, source.readline().split())
        if source.readline() != b"255\n" or (width, height) != (1024, 768):
            raise RuntimeError("Expected 1024x768 scanout")
        pixels = source.read()
    return width, height, pixels


def check_ppm(ppm_path, ops, *, out_png=None, font_hex=None):
    """Run streaming 1024x768 P6 PPM query ops via native pure-Omega `qemu-runner --check-ppm`."""
    tool = omega_tool.ensure_native_tool("qemu-runner")
    font_arg = str((Path(font_hex) if font_hex is not None else _DEFAULT_FONT_HEX).resolve())
    png_arg = str(Path(out_png).resolve()) if out_png is not None else "-"
    result = subprocess.run(
        [str(tool), "--check-ppm", str(Path(ppm_path).resolve()), font_arg, png_arg, *ops],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def check_text(output, x, y, value, color="ffffff"):
    """Verify scaled-2x bitmap text at `(x, y)` in `output / 'display.ppm'` via pure-Omega `qemu-runner`."""
    if not value:
        return True
    ppm = (Path(output) / "display.ppm") if output is not None else _LAST_PPM
    if ppm is None:
        raise RuntimeError("check_text requires an output directory or a prior scanout capture")
    return check_ppm(ppm, [f"text:{int(x)},{int(y)},{color},{value}"])


def check_wrapped_text(output, x, y, value, cols=15, color="ffffff"):
    """Verify 15-column wrapped scaled-2x bitmap text at `(x, y)` via pure-Omega `qemu-runner`."""
    ppm = (Path(output) / "display.ppm") if output is not None else _LAST_PPM
    if ppm is None:
        raise RuntimeError("check_wrapped_text requires an output directory or a prior scanout capture")
    ops = [
        f"text:{int(x)},{int(y) + row * 16},{color},{value[row * cols:(row + 1) * cols]}"
        for row in range((len(value) + cols - 1) // cols)
    ]
    return check_ppm(ppm, ops) if ops else True


def check_failed_children(source):
    """Scan a serial log (Path or text) for unexpected child/matrix failures via pure-Omega `qemu-runner`."""
    tool = omega_tool.ensure_native_tool("qemu-runner")
    if isinstance(source, Path):
        result = subprocess.run(
            [str(tool), "--check-failed-children", str(source.resolve())],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    else:
        with tempfile.TemporaryDirectory() as td:
            log_path = Path(td) / "serial.log"
            log_path.write_text(source, encoding="utf-8", errors="replace")
            result = subprocess.run(
                [str(tool), "--check-failed-children", str(log_path)],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
            )
    if result.returncode not in (0, 1):
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"qemu-runner --check-failed-children failed (exit {result.returncode})")
    return [line for line in result.stdout.splitlines() if line]


def diff_ppm_equal(before_ppm, after_ppm):
    """Return True iff two 1024x768 P6 PPM scanouts are pixel-identical."""
    tool = omega_tool.ensure_native_tool("qemu-runner")
    result = subprocess.run(
        [str(tool), "--diff-ppm", str(Path(before_ppm).resolve()), str(Path(after_ppm).resolve()), "equal"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode not in (0, 1):
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"qemu-runner --diff-ppm equal failed (exit {result.returncode})")
    return result.returncode == 0


def diff_ppm_cursor(before_ppm, after_ppm, target_box, origin_box=None):
    """Compare two 1024x768 P6 PPM scanouts and return `(ok, near_count, far_count)`."""
    tool = omega_tool.ensure_native_tool("qemu-runner")
    b1 = ",".join(str(int(v)) for v in target_box)
    b2 = ",".join(str(int(v)) for v in origin_box) if origin_box is not None else "-"
    result = subprocess.run(
        [str(tool), "--diff-ppm", str(Path(before_ppm).resolve()), str(Path(after_ppm).resolve()), b1, b2],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    if result.returncode not in (0, 1):
        detail = (result.stderr or result.stdout).strip()
        raise RuntimeError(detail or f"qemu-runner --diff-ppm cursor failed (exit {result.returncode})")
    parts = result.stdout.strip().split()
    near, far = (int(parts[0]), int(parts[1])) if len(parts) >= 2 else (0, 0)
    return result.returncode == 0, near, far
