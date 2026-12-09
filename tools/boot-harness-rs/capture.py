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
