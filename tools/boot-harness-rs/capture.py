"""Boot QEMU with QMP attached, wait for the guest's ready marker, then hand the
stream to a fixture's verification; save_png writes a scanout losslessly."""
import binascii
import json
import platform
import socket
import struct
import subprocess
import time
import zlib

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


def _run_native_capture(qemu_command, output, timeout, ready_marker, verify, allow_initial_exit):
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


def run(qemu_command, output, timeout, creationflags, ready_marker, verify, *, allow_initial_exit=False):
    if platform.system() in ("Linux", "Darwin"):
        _run_native_capture(qemu_command, output, timeout, ready_marker, verify, allow_initial_exit)
        return

    serial = output / "serial.log"
    serial.write_text("", encoding="utf-8")
    with socket.socket() as listener, (output / "qemu.log").open("w") as log:
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        listener.settimeout(timeout)
        port = listener.getsockname()[1]
        qemu_command = qemu_command + ["-qmp", f"tcp:127.0.0.1:{port},server=off", "-serial", "file:serial.log"]
        launched = time.monotonic()
        process = subprocess.Popen(qemu_command, cwd=output, stdout=log, stderr=log,
                                   creationflags=creationflags)
        try:
            with listener.accept()[0] as connection:
                connection.settimeout(timeout)
                with connection.makefile("rwb") as stream:
                    if "QMP" not in json.loads(stream.readline()):
                        raise RuntimeError("Missing QMP greeting")
                    command(stream, "qmp_capabilities")
                    connected = time.monotonic()
                    deadline = connected + timeout
                    while True:
                        # User writes split at page boundaries; each chunk has a
                        # boot diagnostic prefix, even in the middle of a marker.
                        text = serial.read_text(encoding="utf-8", errors="replace").replace("Cathedral Rust lab: ", "")
                        if "CATHEDRAL_RS_PANIC" in text or "CATHEDRAL_RS_FAULT:" in text:
                            raise RuntimeError(f"Capture boot failed; logs: {output}")
                        failures = ["Cathedral: startup failed", "admission failed", "requires unavailable framebuffer"]
                        if not allow_initial_exit:
                            failures.append("initial program stopped")
                        if any(marker in text for marker in failures):
                            raise RuntimeError(f"Userspace startup failed; logs: {output}")
                        if ready_marker in text:
                            break
                        if process.poll() is not None or time.monotonic() >= deadline:
                            raise RuntimeError(f"Capture boot did not complete; logs: {output}")
                        time.sleep(0.05)
                    if "Cathedral kernel: starting supplied initial program" not in text:
                        raise RuntimeError("Initial program handoff missing")
                    if any(marker in text for marker in ("ring3 private memory", "fault contained mode=", "display service faulted and restarted")):
                        raise RuntimeError("Ordinary boot unexpectedly ran lab exercises")
                    print(f"Userspace scene ready after {time.monotonic() - (deadline - timeout):.2f}s from QMP connection", flush=True)
                    (output / 'boot-timing.json').write_text(json.dumps(dict(
                        qemu_launch_to_qmp_ms=round((connected-launched)*1000, 1),
                        qmp_to_ready_marker_ms=round((time.monotonic()-connected)*1000, 1),
                        ready_marker=ready_marker), indent=2))
                    verify(stream, output, text)
                    finish_capture(stream, process, output)
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=5)


def save_png(output, width, height, pixels, name="display.png"):
    # Lossless screenshot conversion with only the Python standard library.
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", binascii.crc32(kind + data))
    rows = b"".join(b"\0" + pixels[row * width * 3:(row + 1) * width * 3] for row in range(height))
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")
    destination = output / name
    destination.write_bytes(png)
