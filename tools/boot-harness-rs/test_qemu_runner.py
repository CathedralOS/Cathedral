"""Unit and live-socket tests for the pure-Omega `qemu-runner` host tool."""

from __future__ import annotations

import json
import pathlib
import platform
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import capture  # noqa: E402
import omega_tool  # noqa: E402
import protocol_test  # noqa: E402


FAKE_QMP_GUEST = """
import json, pathlib, socket, sys

qmp = sys.argv[sys.argv.index("-qmp") + 1]
port = int(qmp.split(":")[2].split(",")[0])
mode = sys.argv[1]
s = socket.create_connection(("127.0.0.1", port), timeout=5)
f = s.makefile("rwb", buffering=0)
f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
cap = json.loads(f.readline())
assert cap["execute"] == "qmp_capabilities"
f.write(b'{"return": {}}\\n')

if mode == "fault":
    pathlib.Path("serial.log").write_text("CATHEDRAL_RS_FAULT: vector=14\\n")
    s.close()
    sys.exit(0)

pathlib.Path("serial.log").write_text(
    "Cathedral kernel: starting supplied initial program\\n"
    "Cathedral Rust lab: Cathedral matrix Cathedral Rust lab: desktop: ready\\n"
)
while True:
    raw = f.readline()
    if not raw:
        break
    req = json.loads(raw)
    name = req["execute"]
    if name == "screendump":
        # Emit an async QMP event before the matching return line.
        f.write(b'{"event": "VSERPORT_CHANGE", "data": {}}\\n')
        f.write(b'{"return": {"captured": true}}\\n')
    elif name == "bad-cmd":
        f.write(b'{"error": {"class": "CommandNotFound", "desc": "nope"}}\\n')
    elif name == "quit":
        if mode != "lost-quit":
            f.write(b'{"return": {}}\\n')
        break
s.close()
sys.exit(2 if mode == "bad-exit" else 0)
"""


class QemuRunnerTests(unittest.TestCase):
    @unittest.skipUnless(platform.system() in ("Linux", "Darwin"), "native qemu-runner binds Linux and macOS targets")
    def test_self_test(self) -> None:
        tool = omega_tool.ensure_native_tool("qemu-runner")
        res = subprocess.run(
            [str(tool), "--self-test"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("self-test ok", res.stdout)

    def test_protocol_pass_and_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            cmd = [
                sys.executable,
                "-c",
                "from pathlib import Path; import time; "
                "Path('serial.log').write_text('boot\\nDONE MARKER\\n'); time.sleep(10)",
            ]
            protocol_test.run(cmd, out, 5, 0, "DONE MARKER")
            self.assertIn("DONE MARKER", (out / "serial.log").read_text(encoding="utf-8"))

            slow = [sys.executable, "-c", "import time; time.sleep(10)"]
            with self.assertRaisesRegex(RuntimeError, "Protocol guest timed out"):
                protocol_test.run(slow, out, 0.25, 0, "NEVER")

    def test_capture_qmp_round_trip_and_lost_quit_exit(self) -> None:
        for mode in ("ok", "lost-quit"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as td:
                out = pathlib.Path(td)
                script = out / "fake_qemu.py"
                script.write_text(FAKE_QMP_GUEST, encoding="utf-8")
                seen = {}

                def verify(stream, directory, serial_text):
                    seen["serial"] = serial_text
                    seen["reply"] = capture.command(stream, "screendump", {"filename": "x.ppm"})
                    with self.assertRaisesRegex(RuntimeError, "QMP bad-cmd"):
                        capture.command(stream, "bad-cmd")

                capture.run(
                    [sys.executable, str(script), mode],
                    out,
                    10,
                    0,
                    "Cathedral matrix desktop: ready",
                    verify,
                )
                self.assertEqual(seen["reply"], {"captured": True})
                self.assertIn("Cathedral matrix desktop: ready", seen["serial"])
                timing = json.loads((out / "boot-timing.json").read_text(encoding="utf-8"))
                self.assertEqual(timing["ready_marker"], "Cathedral matrix desktop: ready")

    def test_capture_detects_fault_and_nonzero_exit(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            script = out / "fake_qemu.py"
            script.write_text(FAKE_QMP_GUEST, encoding="utf-8")

            with self.assertRaisesRegex(RuntimeError, "Capture boot failed"):
                capture.run(
                    [sys.executable, str(script), "fault"],
                    out,
                    5,
                    0,
                    "Cathedral matrix desktop: ready",
                    lambda s, d, t: None,
                )

            with self.assertRaisesRegex(RuntimeError, "QEMU exited"):
                capture.run(
                    [sys.executable, str(script), "bad-exit"],
                    out,
                    5,
                    0,
                    "Cathedral matrix desktop: ready",
                    lambda s, d, t: None,
                )


if __name__ == "__main__":
    unittest.main()
