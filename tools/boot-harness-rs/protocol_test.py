"""Observe a headless guest protocol proof and stop QEMU on its success marker."""
import subprocess

import omega_tool


def run(command, output, timeout, creationflags, marker, *, abrupt=False):
    del creationflags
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
