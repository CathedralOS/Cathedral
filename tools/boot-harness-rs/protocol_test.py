"""Observe a headless guest protocol proof and stop QEMU on its success marker."""
import platform
import subprocess
import time

import omega_tool


def run(command, output, timeout, creationflags, marker, *, abrupt=False):
    if platform.system() in ("Linux", "Darwin"):
        tool = omega_tool.ensure_native_tool("qemu-runner")
        timeout_ms = max(1, int(round(timeout * 1000)))
        result = subprocess.run(
            [
                str(tool),
                "--protocol",
                str(output),
                str(timeout_ms),
                "1" if abrupt else "0",
                marker,
                "--",
                *command,
            ],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
        if result.stdout:
            print(result.stdout, end="", flush=True)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise RuntimeError(detail or f"qemu-runner --protocol failed (exit {result.returncode})")
        return

    serial = output / "serial.log"
    serial.write_text("", encoding="utf-8")
    with (output / "qemu.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(command + ["-serial", "file:serial.log"], cwd=output,
                                   stdout=log, stderr=log, creationflags=creationflags)
        try:
            deadline = time.monotonic() + timeout
            while time.monotonic() < deadline:
                text = serial.read_text(encoding="utf-8", errors="replace")
                if any(failure in text for failure in ("PANIC", "CATHEDRAL_RS_FAULT", "user panic:", "initial program stopped", "initial program admission failed")):
                    raise RuntimeError(f"Protocol guest failed: {text}")
                if marker in text:
                    print(f"PASS: {marker}; logs: {output}")
                    return
                if process.poll() is not None:
                    raise RuntimeError(f"Protocol guest exited early: {text}")
                time.sleep(0.05)
            raise RuntimeError(f"Protocol guest timed out: {serial.read_text(encoding='utf-8', errors='replace')}")
        finally:
            if process.poll() is None:
                if abrupt:
                    process.kill()
                else:
                    process.terminate()
            process.wait(timeout=5)
