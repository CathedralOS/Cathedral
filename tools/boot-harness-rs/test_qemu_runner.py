"""Unit and live-socket tests for the pure-Omega `qemu-runner` host tool."""

from __future__ import annotations

import binascii
import json
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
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


def _decode_png_rgb(data: bytes) -> tuple[int, int, bytes]:
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "missing PNG signature"
    pos = 8
    width = height = 0
    idat_parts: list[bytes] = []
    saw_iend = False
    while pos < len(data):
        length = struct.unpack_from(">I", data, pos)[0]
        kind = data[pos + 4 : pos + 8]
        payload = data[pos + 8 : pos + 8 + length]
        crc = struct.unpack_from(">I", data, pos + 8 + length)[0]
        expected_crc = binascii.crc32(kind + payload) & 0xFFFFFFFF
        assert crc == expected_crc, f"CRC mismatch for {kind!r}: {crc:#x} != {expected_crc:#x}"
        pos += 12 + length
        if kind == b"IHDR":
            width, height, bit_depth, color_type, comp, filt, interlace = struct.unpack(">2I5B", payload)
            assert (bit_depth, color_type, comp, filt, interlace) == (8, 2, 0, 0, 0)
        elif kind == b"IDAT":
            idat_parts.append(payload)
        elif kind == b"IEND":
            assert length == 0
            saw_iend = True
            break
    assert saw_iend and pos == len(data), "trailing bytes or missing IEND"
    raw = zlib.decompress(b"".join(idat_parts))
    stride = 1 + width * 3
    assert len(raw) == height * stride
    pixels = bytearray()
    for row in range(height):
        start = row * stride
        assert raw[start] == 0
        pixels.extend(raw[start + 1 : start + stride])
    return width, height, bytes(pixels)


class QemuRunnerTests(unittest.TestCase):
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

    def test_encode_png_round_trip_multi_block_and_negative_twins(self) -> None:
        tool = omega_tool.ensure_native_tool("qemu-runner")
        with tempfile.TemporaryDirectory() as td:
            out = pathlib.Path(td)
            # 180x140x3 = 75,600 bytes (> 65,535 stored DEFLATE block ceiling -> multi-block IDAT).
            width, height = 180, 140
            pixels = bytes(((i * 37 + (i // 3) * 13) & 0xFF) for i in range(width * height * 3))
            raw_multi = out / "multi.rgb"
            raw_multi.write_bytes(pixels)
            subprocess.run([str(tool), "--save-png", str(width), str(height), str(raw_multi), str(out / "multi.png")],
                           stdin=subprocess.DEVNULL, check=True, capture_output=True, text=True)
            dec_w, dec_h, dec_pixels = _decode_png_rgb((out / "multi.png").read_bytes())
            self.assertEqual((dec_w, dec_h), (width, height))
            self.assertEqual(dec_pixels, pixels)

            # Small 3x2 image.
            small = bytes(range(18))
            raw_small = out / "small.rgb"
            raw_small.write_bytes(small)
            subprocess.run([str(tool), "--save-png", "3", "2", str(raw_small), str(out / "small.png")],
                           stdin=subprocess.DEVNULL, check=True, capture_output=True, text=True)
            sw, sh, sp = _decode_png_rgb((out / "small.png").read_bytes())
            self.assertEqual((sw, sh), (3, 2))
            self.assertEqual(sp, small)

            # Negative twins: truncated input and zero dimensions must fail closed.
            bad_len = out / "bad.rgb"
            bad_len.write_bytes(small[:-1])
            self.assertNotEqual(
                subprocess.run([str(tool), "--save-png", "3", "2", str(bad_len), str(out / "bad_len.png")],
                               stdin=subprocess.DEVNULL, capture_output=True, text=True).returncode, 0)
            self.assertNotEqual(
                subprocess.run([str(tool), "--save-png", "0", "2", str(raw_small), str(out / "bad_dim.png")],
                               stdin=subprocess.DEVNULL, capture_output=True, text=True).returncode, 0)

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

    def test_stage_ovmf_esp_and_program_size_checks(self) -> None:
        tool = omega_tool.ensure_native_tool("qemu-runner")
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            code = root / "CODE.fd"
            vrs = root / "VARS.fd"
            code.write_bytes(b"C" * 30000)
            vrs.write_bytes(b"V" * 20000)

            out_pflash = root / "pflash"
            res = subprocess.run(
                [str(tool), "--stage-ovmf", str(out_pflash), str(code), str(vrs)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertEqual(
                res.stdout.splitlines(),
                [
                    "-drive", "if=pflash,format=raw,readonly=on,file=ovmf-code.fd",
                    "-drive", "if=pflash,format=raw,file=ovmf-vars.fd",
                ],
            )
            self.assertEqual((out_pflash / "ovmf-code.fd").read_bytes(), b"C" * 30000)
            self.assertEqual((out_pflash / "ovmf-vars.fd").read_bytes(), b"V" * 20000)

            out_bios = root / "bios"
            res_bios = subprocess.run(
                [str(tool), "--stage-ovmf", str(out_bios), str(code), "-"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertEqual(res_bios.stdout.splitlines(), ["-bios", "ovmf.fd"])
            self.assertEqual((out_bios / "ovmf.fd").read_bytes(), b"C" * 30000)

            efi = root / "kernel.efi"
            efi.write_bytes(b"MZ" + b"\x00" * 4094)
            stale_bnd = out_pflash / "esp/EFI/CATHEDRAL/BUNDLE.BIN"
            stale_bnd.parent.mkdir(parents=True, exist_ok=True)
            stale_bnd.write_bytes(b"stale")
            subprocess.run(
                [str(tool), "--stage-esp", str(out_pflash), str(efi), "1"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertEqual((out_pflash / "esp/EFI/BOOT/BOOTX64.EFI").read_bytes(), efi.read_bytes())
            self.assertFalse(stale_bnd.exists())

            ok_elf = root / "ok.elf"
            ok_elf.write_bytes(b"\x00" * (2 * 1024 * 1024))
            res_ok = subprocess.run(
                [str(tool), "--check-program-size", str(ok_elf)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertIn("program ok.elf: 2097152 bytes, 100% of the object limit", res_ok.stdout)

            big_elf = root / "big.elf"
            big_elf.write_bytes(b"\x00" * (2 * 1024 * 1024 + 1))
            res_big = subprocess.run(
                [str(tool), "--check-program-size", str(big_elf)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_big.returncode, 0)
            self.assertIn("must fit one object of 2097152 bytes", res_big.stderr)

    def test_verify_smoke_matrix_and_interactive_runner(self) -> None:
        tool = omega_tool.ensure_native_tool("qemu-runner")
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            smoke_log = root / "smoke.log"
            smoke_log.write_text(
                "\n".join([
                    "Hello from Omega", "Owned 124 MiB", "Boot map ready", "Kernel entered",
                    "GOP ready", "Frames ready", "Image ready", "Policy ready",
                    "Memory split", "Memory checked", "Memory paired", "Page ready",
                    "Tables ready", "CPU checked", "Root located", "Root read",
                    "Tables retained", "Mapping retired", "Mapping checked", "W^X active",
                    "GDT checked", "TSS checked", "Segments ready", "FX ready",
                    "........Timer wakes 8", "Ring-3 syscall ok", "Ring-3 fault ok",
                ]) + "\n",
                encoding="utf-8",
            )
            res = subprocess.run(
                [str(tool), "--verify-smoke", str(smoke_log)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertIn("PASS: standalone pure-Omega UEFI kernel boot", res.stdout)

            bad_smoke = root / "bad-smoke.log"
            bad_smoke.write_text("Hello from Omega\nRing-3 fault ok\n", encoding="utf-8")
            res_bad = subprocess.run(
                [str(tool), "--verify-smoke", str(bad_smoke)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_bad.returncode, 0)
            self.assertIn("Missing or out-of-order boot marker: Owned ", res_bad.stderr)

            mat_log = root / "matrix.log"
            mat_log.write_text(
                "matrix fixture: shared owner control ready\n"
                "matrix leaf: shared control, interaction and storage ready\n"
                "matrix leaf: shared control, interaction and storage ready\n"
                "shared parent interaction ready\n"
                "shared parent storage ready\n"
                "matrix leaf: held one LOSS without queued replay\n",
                encoding="utf-8",
            )
            subprocess.run(
                [str(tool), "--verify-matrix", "matrix", str(mat_log)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            res_ms = subprocess.run(
                [str(tool), "--verify-matrix", "matrix-storage", str(mat_log)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_ms.returncode, 0)

            echo_script = root / "fake_interactive.py"
            echo_script.write_text(
                "import sys; assert '-chardev' in sys.argv and '-serial' in sys.argv; sys.exit(7)\n",
                encoding="utf-8",
            )
            res_int = subprocess.run(
                [str(tool), "--interactive", str(root), "--", sys.executable, str(echo_script)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(res_int.returncode, 7)

    def test_resolve_ovmf_discovery_and_refusals(self) -> None:
        import os
        from unittest.mock import patch
        import run as harness

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td).resolve()
            out1 = root / "out combined"
            combined = root / "my ovmf.fd"
            combined.write_bytes(b"COMBINED-OVMF")
            fake_qemu = root / "qdir" / "qemu-system-x86_64"
            fake_qemu.parent.mkdir()
            fake_qemu.write_bytes(b"")

            # 1. Combined OVMF env var
            with patch.dict(os.environ, {"OVMF": str(combined)}, clear=False):
                args = harness.firmware_args(fake_qemu, out1)
            self.assertEqual(args, ["-bios", "ovmf.fd"])
            self.assertEqual((out1 / "ovmf.fd").read_bytes(), b"COMBINED-OVMF")

            # 2. Mismatched OVMF_CODE without OVMF_VARS is refused
            env_clean = {k: v for k, v in os.environ.items() if k not in ("OVMF", "OVMF_CODE", "OVMF_VARS")}
            with patch.dict(os.environ, {**env_clean, "OVMF_CODE": str(combined)}, clear=True):
                with self.assertRaisesRegex(RuntimeError, "Set both OVMF_CODE and OVMF_VARS"):
                    harness.firmware_args(fake_qemu, root / "out-bad")

            # 3. Auto-discovery under <qemu_dir>/share/edk2-x86_64-code.fd
            share = fake_qemu.parent / "share"
            share.mkdir()
            (share / "edk2-x86_64-code.fd").write_bytes(b"EDK2-CODE")
            (share / "edk2-i386-vars.fd").write_bytes(b"EDK2-VARS")
            out2 = root / "out-pair"
            with patch.dict(os.environ, env_clean, clear=True):
                args2 = harness.firmware_args(fake_qemu, out2)
            self.assertEqual(
                args2,
                [
                    "-drive", "if=pflash,format=raw,readonly=on,file=ovmf-code.fd",
                    "-drive", "if=pflash,format=raw,file=ovmf-vars.fd",
                ],
            )
            self.assertEqual((out2 / "ovmf-code.fd").read_bytes(), b"EDK2-CODE")
            self.assertEqual((out2 / "ovmf-vars.fd").read_bytes(), b"EDK2-VARS")

    def test_verify_compositor_and_pointer_ppm_and_matrix_desktop_serial(self) -> None:
        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"
        font = font_hex.read_text(encoding="utf-8").splitlines()

        def render_scene(placements, pointer_extras=False):
            w, h = 1024, 768
            buf = bytearray(bytes.fromhex("101827") * (w * h))
            def rect(x, y, rw, rh, rgb):
                c = bytes.fromhex(rgb)
                for row in range(y, y + rh):
                    s = (row * w + x) * 3
                    buf[s:s + rw * 3] = c * rw
            for x, color, title in placements:
                rect(x, 160, 256, 200, color)
                rect(x + 48, 216, 64, 56, "779bea")
                rect(x + 56, 224, 16, 16, "59d9cc")
                for idx, ch in enumerate(title):
                    for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                rect(x + 16 + idx * 6 + c, 172 + r, 1, 1, "ffffff")
            if pointer_extras:
                rect(281, 200, 12, 12, "101827")
                for cx, cy, color, tag in ((281, 200, "ffffff", "1"), (321, 240, "ffd166", "2")):
                    for r in range(8):
                        for c in range(r // 2 + 1):
                            rect(cx + c, cy + r, 1, 1, color)
                    for r, bits in enumerate(bytes.fromhex(font[ord(tag) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                rect(cx + c, cy + 10 + r, 1, 1, color)
            return b"P6\n1024 768\n255\n" + bytes(buf)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            # 1. Compositor scene PASS + PNG emission + 1-pixel flip refusal
            comp_ppm = root / "comp.ppm"
            comp_png = root / "comp.png"
            comp_raw = render_scene(((80, "e96f6f", "APP ONE"), (400, "79c99e", "APP TWO")), False)
            comp_ppm.write_bytes(comp_raw)
            subprocess.run(
                [str(tool), "--verify-compositor-ppm", str(comp_ppm), str(font_hex), str(comp_png)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertEqual(comp_png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            bad_comp = bytearray(comp_raw)
            bad_off = 16 + (172 * 1024 + 97) * 3
            bad_comp[bad_off] ^= 1
            comp_ppm.write_bytes(bytes(bad_comp))
            res_bad = subprocess.run(
                [str(tool), "--verify-compositor-ppm", str(comp_ppm), str(font_hex), "-"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_bad.returncode, 0)
            self.assertIn("(97,172)", res_bad.stderr)

            # 2. Pointer scene PASS + PNG emission + 1-pixel flip refusal
            ptr_ppm = root / "ptr.ppm"
            ptr_png = root / "ptr.png"
            ptr_raw = render_scene(((80, "e96f6f", "APP ONE"), (240, "79c99e", "APP TWO")), True)
            ptr_ppm.write_bytes(ptr_raw)
            subprocess.run(
                [str(tool), "--verify-pointer-ppm", str(ptr_ppm), str(font_hex), str(ptr_png)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertEqual(ptr_png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            bad_ptr = bytearray(ptr_raw)
            bad_ptr[16 + (250 * 1024 + 322) * 3] ^= 1
            ptr_ppm.write_bytes(bytes(bad_ptr))
            res_ptr = subprocess.run(
                [str(tool), "--verify-pointer-ppm", str(ptr_ppm), str(font_hex), "-"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_ptr.returncode, 0)
            self.assertIn("(322,250)", res_ptr.stderr)

            # 3. Matrix-desktop serial boot1, boot1-end (with INPUT_TRACE), and boot2
            b1 = root / "boot1.log"
            b1.write_text(
                "\n".join([
                    *["shared storage control established"] * 6,
                    *["shared child control ready"] * 20,
                    *["Colors probe: shared interaction and storage ready"] * 2,
                    *["Colors probe: notification input wake ready"] * 2,
                    "brokered startup and input wake ready",
                    "focus click consumed before source loss",
                    "source probe: shared ingress; owner operations denied",
                    "source probe: consumed handoff denied",
                    "stalled storage preserved sibling rendering",
                    "source probe: tree retired; fresh driver source ready",
                    *["shared root control ready"] * 4,
                    *["shared bootstrap display ready"] * 4,
                    "nested peer survived catalog revocation, provider replacement and sibling death",
                    "nested sibling consumed pointer and keyboard and repainted during blocked persistence",
                    "timeout, late reply and lost commit acknowledgement reconciled",
                    "explicit tree recovery restored persisted apps",
                    "atomic presentation, rejection and commit retry passed",
                    "scoped cursor clipping, transparency, retained move and atomic publication passed",
                    "subtree replacement cleared pixels and preserved sibling",
                    "retained move without app repaint",
                    "dynamic catalogue admission, rollback and pool reuse passed",
                    "owned surface quotas, stale names, removal and subtree stacking passed",
                    "physical admission exhaustion preserved sibling IPC and rendering",
                    "sealed bitmap forwarding, clipping, replay and subtree reclamation passed",
                    "private persisted colors, revoked writes, staged-work death and sibling recovery passed",
                    "matrix app: nested key",
                    "matrix app: sibling key",
                    "INPUT_TRACE app-key 100 5000",
                    "INPUT_TRACE app-painted 103 5420",
                ]) + "\n",
                encoding="utf-8",
            )
            subprocess.run(
                [str(tool), "--verify-matrix-desktop-serial", "boot1", "0", str(b1)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            res_p = subprocess.run(
                [str(tool), "--verify-matrix-desktop-serial", "boot1", "1", str(b1)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_p.returncode, 0)  # missing capped spinner active

            res_end = subprocess.run(
                [str(tool), "--verify-matrix-desktop-serial", "boot1-end", "0", str(b1), "0", "0"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertIn("Guest key handling through presentation: 30 ms elapsed, 420 us app CPU", res_end.stdout)

            b2 = root / "boot2.log"
            b2.write_text(
                "\n".join([
                    "shared storage control established",
                    *["shared child control ready"] * 3,
                    *["Colors probe: shared interaction and storage ready"] * 2,
                    *["Colors probe: notification input wake ready"] * 2,
                    "brokered startup and input wake ready",
                    "shared root control ready",
                    "shared bootstrap display ready",
                    "persisted colors restored after reboot",
                ]) + "\n",
                encoding="utf-8",
            )
            subprocess.run(
                [str(tool), "--verify-matrix-desktop-serial", "boot2", "0", str(b2)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )

    def test_verify_session_ppm_full_scene_pressure_and_refusals(self) -> None:
        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"
        font = font_hex.read_text(encoding="utf-8").splitlines()

        def render_session(values, selections, markers, physical, synthetic, status, focus, pressure):
            width, height = 1024, 768
            expected = bytearray(bytes.fromhex("101827") * width * height)
            def put(x, y, color):
                if 0 <= x < width and 0 <= y < height:
                    offset = (y * width + x) * 3
                    expected[offset:offset + 3] = bytes.fromhex(color)
            def root_label(x, y, text):
                for i, char in enumerate(text):
                    for row, bits in enumerate(bytes.fromhex(font[ord(char) - 32])):
                        for col in range(5):
                            if bits & (1 << (4 - col)):
                                for dy in range(2):
                                    for dx in range(2):
                                        put(x + i * 12 + col * 2 + dx, y + row * 2 + dy, "c5d3e8")
            if pressure:
                root_label(80, 620, "PRESSURE ACTIVE")
            for x, y, text in (
                (80, 40, "CATHEDRAL LAB"), (80, 76, "CLICK A BUTTON"), (400, 76, "ARROWS / ENTER"),
                (700, 160, "APP ONE"), (700, 190, "INDEPENDENT APP"), (700, 240, "HOST AND CHILD"),
                (700, 270, "SEPARATE APPS"), (700, 300, "CHILD: ENTER"),
                (80, 480, "F4 RESET DISPLAY"), (80, 510, "F5 RESET INPUT"), (80, 540, "F6 RESET HOST"),
                (80, 570, "F7 SYNTH CLICK"), (400, 480, "ESC CANCEL INPUT"), (400, 510, "DRAG IN THE BOX"),
                (400, 540, "WHITE: MOUSE"), (400, 570, "GOLD: SYNTHETIC"),
                (80, 420, status), (400, 420, "KEYS: " + focus),
            ):
                root_label(x, y, text)
            for index, (ox, oy, w, h, color, title) in enumerate((
                (80, 160, 256, 200, "713b48", "APP ONE"),
                (400, 160, 256, 200, "214b49", "HOST"),
                (500, 240, 156, 120, "2a4066", "CHILD"),
            )):
                def rect(x, y, rw, rh, col):
                    for py in range(y, min(y + rh, h)):
                        for px in range(x, min(x + rw, w)):
                            put(ox + px, oy + py, col)
                def label(x, y, text, scale=2):
                    for i, char in enumerate(text):
                        for row, bits in enumerate(bytes.fromhex(font[ord(char) - 32])):
                            for col in range(5):
                                if bits & (1 << (4 - col)):
                                    rect(x + (i * 6 + col) * scale, y + row * scale, scale, scale, "ffffff")
                rect(0, 0, 256, 200, color)
                label(16, 12, title)
                rect(16, 32, 64, 24, "37618c" if selections[index] == 0 else "101827")
                label(24, 40, "ADD")
                rect(96, 32, 64, 24, "37618c" if selections[index] == 1 else "101827")
                label(98, 40, "CLEAR")
                label(16, 68, f"N {values[index]:03}")
                rect(16, 96, 224, 92, "17293b")
                label(24, 104, "DRAG", 1)
                if markers[index]:
                    rect(*markers[index], 12, 12, "101827")
            for tag, position, color in (("1", physical, "ffffff"), ("2", synthetic, "ffd166")):
                def cursor_pixel(dx, dy):
                    x, y = position[0] + dx, position[1] + dy
                    if tag == "2" and (not (400 <= x < 656 and 160 <= y < 360) or (500 <= x < 656 and 240 <= y < 360)):
                        return
                    put(x, y, color)
                for row in range(8):
                    for col in range(row // 2 + 1):
                        cursor_pixel(col, row)
                for row, bits in enumerate(bytes.fromhex(font[ord(tag) - 32])):
                    for col in range(5):
                        if bits & (1 << (4 - col)):
                            cursor_pixel(col, row + 10)
            return b"P6\n1024 768\n255\n" + bytes(expected)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            ppm = root / "session.ppm"
            png = root / "session.png"

            # 1. Full session scene with pressure=True, marker, selection=1, multi-word status/focus,
            #    and synthetic cursor straddling the HOST/CHILD boundary at (498, 238).
            raw = render_session(
                [2, 1, 7], [0, 1, 0], [(160, 120), None, (20, 100)],
                (240, 280), (498, 238), "SYNTHETIC CLICK", "APP ONE", True,
            )
            ppm.write_bytes(raw)
            subprocess.run(
                [
                    str(tool), "--verify-session-ppm", str(ppm), str(font_hex), str(png),
                    "2,1,7", "0,1,0", "160,120", "-", "20,100",
                    "240,280", "498,238", "1", "SYNTHETIC CLICK", "APP ONE",
                ],
                stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
            )
            self.assertEqual(png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # 2. Pressure flag mismatch must fail on "PRESSURE ACTIVE" at y=620.
            res_p = subprocess.run(
                [
                    str(tool), "--verify-session-ppm", str(ppm), str(font_hex), "-",
                    "2,1,7", "0,1,0", "160,120", "-", "20,100",
                    "240,280", "498,238", "0", "SYNTHETIC CLICK", "APP ONE",
                ],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_p.returncode, 0)
            self.assertIn(",620)", res_p.stderr)

            # 3. Single-pixel flip must report exact (x,y).
            bad = bytearray(raw)
            bad[16 + (240 * 1024 + 505) * 3] ^= 1
            ppm.write_bytes(bytes(bad))
            res_flip = subprocess.run(
                [
                    str(tool), "--verify-session-ppm", str(ppm), str(font_hex), "-",
                    "2,1,7", "0,1,0", "160,120", "-", "20,100",
                    "240,280", "498,238", "1", "SYNTHETIC CLICK", "APP ONE",
                ],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_flip.returncode, 0)
            self.assertIn("(505,240)", res_flip.stderr)

    def test_check_ppm_queries_and_failed_children_scanner(self) -> None:
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"
        font = font_hex.read_text(encoding="utf-8").splitlines()
        w, h = 1024, 768
        buf = bytearray(bytes.fromhex("101827") * (w * h))

        def put(x, y, hex_c):
            c = bytes.fromhex(hex_c)
            off = (y * w + x) * 3
            buf[off:off + 3] = c

        # Solid rect at (10, 20, 8, 6) in #abcdef
        for ry in range(20, 26):
            for rx in range(10, 18):
                put(rx, ry, "abcdef")

        # Scaled 2x text "USER 1" at (300, 50) in #ffffff
        for i, ch in enumerate("USER 1"):
            for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                for c in range(5):
                    if bits & (1 << (4 - c)):
                        for dy in range(2):
                            for dx in range(2):
                                put(300 + i * 12 + c * 2 + dx, 50 + r * 2 + dy, "ffffff")

        # Exact 180x64 Notes box at (18, 28) with text "deep" and cursor=1
        for ny in range(64):
            for nx in range(180):
                put(18 + nx, 28 + ny, "182132")
        for i, ch in enumerate("deep"):
            for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                for c in range(5):
                    if bits & (1 << (4 - c)):
                        for dy in range(2):
                            for dx in range(2):
                                put(18 + i * 12 + c * 2 + dx, 28 + r * 2 + dy, "ffffff")
        for dx in range(10):
            put(18 + 4 * 12 + dx, 28 + 14, "66ccff")

        # Exact 160x16 dialog row at (400, 100) with text "SAVE"
        for ry in range(16):
            for rx in range(160):
                put(400 + rx, 100 + ry, "182132")
        for i, ch in enumerate("SAVE"):
            for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                for c in range(5):
                    if bits & (1 << (4 - c)):
                        for dy in range(2):
                            for dx in range(2):
                                put(400 + i * 12 + c * 2 + dx, 100 + r * 2 + dy, "ffffff")

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            ppm = root / "q.ppm"
            png = root / "q.png"
            ppm.write_bytes(b"P6\n1024 768\n255\n" + bytes(buf))
            tool = omega_tool.ensure_native_tool("qemu-runner")
            font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

            def check_ppm(ops: list[str], out_png: pathlib.Path | None = None) -> bool:
                r = subprocess.run(
                    [str(tool), "--check-ppm", str(ppm), str(font_hex), str(out_png) if out_png else "-", *ops],
                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                )
                return r.returncode == 0

            # Positive multi-op check + PNG streaming
            ok = check_ppm(
                [
                    "px:0,0,101827",
                    "nepx:10,20,101827",
                    "rect:10,20,8,6,abcdef",
                    "text:300,50,ffffff,USER 1",
                    "note:18,28,1,deep",
                    "row:400,100,SAVE",
                ],
                out_png=png,
            )
            self.assertTrue(ok)
            self.assertEqual(png.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # Negative twins: wrong text, wrong cursor flag, wrong rect color, wrong row text
            self.assertFalse(check_ppm(["text:300,50,ffffff,USER 2"]))
            self.assertFalse(check_ppm(["note:18,28,0,deep"]))
            self.assertFalse(check_ppm(["rect:10,20,8,6,abcdee"]))
            self.assertFalse(check_ppm(["row:400,100,DROP"]))

            # Streaming --diff-ppm equal & cursor motion checks
            ppm2 = root / "q2.ppm"
            ppm2.write_bytes(ppm.read_bytes())
            self.assertEqual(
                subprocess.run([str(tool), "--diff-ppm", str(ppm), str(ppm2), "equal"],
                               stdin=subprocess.DEVNULL, capture_output=True, text=True).returncode, 0)

            moved = bytearray(buf)
            for cx, cy in ((602, 403), (603, 404), (90, 710)):
                off = (cy * w + cx) * 3
                moved[off:off + 3] = bytes.fromhex("ffffff")
            ppm2.write_bytes(b"P6\n1024 768\n255\n" + bytes(moved))
            self.assertNotEqual(
                subprocess.run([str(tool), "--diff-ppm", str(ppm), str(ppm2), "equal"],
                               stdin=subprocess.DEVNULL, capture_output=True, text=True).returncode, 0)
            r_c = subprocess.run(
                [str(tool), "--diff-ppm", str(ppm), str(ppm2), "600,400,12,16", "88,704,12,16"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_c.returncode, 0)
            self.assertEqual(r_c.stdout.strip(), "2 0")

            # Stray far pixel must fail closed
            off_far = (10 * w + 900) * 3
            moved[off_far:off_far + 3] = bytes.fromhex("ff0000")
            ppm2.write_bytes(b"P6\n1024 768\n255\n" + bytes(moved))
            r_bad = subprocess.run(
                [str(tool), "--diff-ppm", str(ppm), str(ppm2), "600,400,12,16", "88,704,12,16"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r_bad.returncode, 0)
            self.assertEqual(r_bad.stdout.strip(), "2 1")

            # Streaming failed-children scanner with ABI-split prefix
            log_path = root / "serial.log"
            log_path.write_text(
                "Cathedral Rust lab: Cathedral matrix: child 0 0000000000000003 0000000000000000\n"
                "Cathedral matrix: child 4 0000000000000001 0000000000000000\n"
                "Cathedral matrix: chCathedral Rust lab: ild 4 0000000000000001 ffffffffffffff92\n"
                "Matrix control: 000000000000000a 7 2 0000000000000000\n"
                "Matrix control: 000000000000000a 7 2 0000000000000005\n"
                "Cathedral Rust lab: Cathedral chooser: broker handshake failed\n",
                encoding="utf-8",
            )
            r_fc = subprocess.run(
                [str(tool), "--check-failed-children", str(log_path)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(
                [line for line in r_fc.stdout.splitlines() if line],
                [
                    "Cathedral matrix: child 4 0000000000000001 ffffffffffffff92",
                    "Matrix control: 000000000000000a 7 2 0000000000000005",
                    "Cathedral chooser: broker handshake failed",
                ],
            )

    def test_run_compositor_and_matrix_desktop_suites_end_to_end(self) -> None:
        """Pure-Omega --run-compositor-test and --run-matrix-desktop-test drive QMP, input, scanout, and serial end-to-end."""
        import textwrap
        import omega_tool
        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        # 1. --run-compositor-test positive + negative twin via mock QEMU
        mock_comp = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            qmp_spec = args[args.index("-qmp") + 1]
            port = int(qmp_spec.split(":")[2].split(",")[0])
            ppm_src = pathlib.Path(args[args.index("--ppm-src") + 1])
            bad_serial = "--bad-serial" in args
            serial = [
                "Cathedral kernel: starting supplied initial program",
                "Cathedral compositor: scopes nested clips atomic snapshots stale and foreign offers passed",
                "Cathedral compositor: movement overlap and exposure redrawn from retained content",
                "Cathedral compositor: client fault spin flood and replacement preserved peer progress",
            ]
            if not bad_serial:
                serial.append("Cathedral compositor: provider replacement reconnected both surviving clients")
            serial.append("Cathedral compositor: ready")
            pathlib.Path("serial.log").write_text("\\n".join(serial) + "\\n", encoding="utf-8")
            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                f = sock.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    msg = json.loads(raw.decode("utf-8"))
                    cmd = msg.get("execute")
                    if cmd == "screendump":
                        pathlib.Path(msg["arguments"]["filename"]).write_bytes(ppm_src.read_bytes())
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "quit":
                        f.write(b'{"return": {}}\\n')
                        break
                    else:
                        f.write(b'{"return": {}}\\n')
        """)

        # Build exact compositor scene PPM once
        font = font_hex.read_text(encoding="utf-8").splitlines()
        w, h = 1024, 768
        comp_buf = bytearray(bytes.fromhex("101827") * (w * h))

        def fill(buf: bytearray, x0: int, y0: int, rw: int, rh: int, hex_rgb: str) -> None:
            rgb = bytes.fromhex(hex_rgb)
            row_bytes = rgb * rw
            for y in range(y0, y0 + rh):
                off = (y * w + x0) * 3
                buf[off:off + rw * 3] = row_bytes

        for x, color, title in ((80, "e96f6f", "APP ONE"), (400, "79c99e", "APP TWO")):
            fill(comp_buf, x, 160, 256, 200, color)
            fill(comp_buf, x + 48, 216, 64, 56, "779bea")
            fill(comp_buf, x + 56, 224, 16, 16, "59d9cc")
            for idx, ch in enumerate(title):
                for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                    for c in range(5):
                        if bits & (1 << (4 - c)):
                            fill(comp_buf, x + 16 + idx * 6 + c, 172 + r, 1, 1, "ffffff")

        # 2. --run-matrix-desktop-test (boot1 + boot2) mock QEMU handling QMP abs/btn/key + screendump
        mock_md = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            qmp_spec = args[args.index("-qmp") + 1]
            port = int(qmp_spec.split(":")[2].split(",")[0])
            phase = args[args.index("--phase") + 1]
            bad_saved = "--bad-saved" in args
            serial_path = pathlib.Path("serial.log")
            if phase == "boot1":
                serial_lines = [
                    "Cathedral kernel: starting supplied initial program",
                    "absolute pointer ready",
                    *["shared storage control established"] * 6,
                    *["shared child control ready"] * 20,
                    *["Colors probe: shared interaction and storage ready"] * 2,
                    *["Colors probe: notification input wake ready"] * 2,
                    "brokered startup and input wake ready",
                    "focus click consumed before source loss",
                    "source probe: shared ingress; owner operations denied",
                    "source probe: consumed handoff denied",
                    "stalled storage preserved sibling rendering",
                    "source probe: tree retired; fresh driver source ready",
                    *["shared root control ready"] * 4,
                    *["shared bootstrap display ready"] * 4,
                    "nested peer survived catalog revocation, provider replacement and sibling death",
                    "nested sibling consumed pointer and keyboard and repainted during blocked persistence",
                    "timeout, late reply and lost commit acknowledgement reconciled",
                    "explicit tree recovery restored persisted apps",
                    "atomic presentation, rejection and commit retry passed",
                    "scoped cursor clipping, transparency, retained move and atomic publication passed",
                    "subtree replacement cleared pixels and preserved sibling",
                    "retained move without app repaint",
                    "dynamic catalogue admission, rollback and pool reuse passed",
                    "owned surface quotas, stale names, removal and subtree stacking passed",
                    "physical admission exhaustion preserved sibling IPC and rendering",
                    "sealed bitmap forwarding, clipping, replay and subtree reclamation passed",
                    "private persisted colors, revoked writes, staged-work death and sibling recovery passed",
                    "Cathedral matrix desktop: ready",
                ]
                left_c, right_c = "315ca8", "2c8762"
            else:
                serial_lines = [
                    "Cathedral kernel: starting supplied initial program",
                    "shared storage control established",
                    *["shared child control ready"] * 3,
                    *["Colors probe: shared interaction and storage ready"] * 2,
                    *["Colors probe: notification input wake ready"] * 2,
                    "brokered startup and input wake ready",
                    "shared root control ready",
                    "shared bootstrap display ready",
                    "persisted colors restored after reboot",
                    "Cathedral matrix desktop: ready",
                ]
                left_c = "315ca8" if bad_saved else "d18b35"
                right_c = "d18b35"
            serial_path.write_text("\\n".join(serial_lines) + "\\n", encoding="utf-8")

            focused = None
            cur_x, cur_y = 40, 40

            def write_ppm(path_str: str) -> None:
                w, h = 1024, 768
                buf = bytearray(bytes.fromhex("101827") * (w * h))
                for x, y, c in [
                    (140, 190, left_c), (510, 190, right_c),
                    (316, 292, "ffcc44"), (316, 299, "7755dd"),
                    (682, 292, "ffcc44"), (334, 292, "101827"),
                    (334, 310, "101827"), (720, 360, "101827"),
                ]:
                    off = (y * w + x) * 3
                    buf[off:off + 3] = bytes.fromhex(c)
                pathlib.Path(path_str).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                f = sock.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    msg = json.loads(raw.decode("utf-8"))
                    cmd = msg.get("execute")
                    if cmd == "screendump":
                        write_ppm(msg["arguments"]["filename"])
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "input-send-event":
                        for ev in msg["arguments"]["events"]:
                            t, d = ev["type"], ev["data"]
                            if t == "abs":
                                if d["axis"] == "x":
                                    cur_x = round(d["value"] * 1023 / 32767)
                                else:
                                    cur_y = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if 100 <= cur_x <= 320 and 150 <= cur_y <= 300:
                                    focused = "nested"
                                elif 480 <= cur_x <= 680 and 150 <= cur_y <= 300:
                                    focused = "sibling"
                                else:
                                    focused = None
                            elif t == "key" and d["down"] and d["key"]["data"] == "ret":
                                if focused == "nested":
                                    left_c = "d18b35"
                                    with serial_path.open("a", encoding="utf-8") as sf:
                                        sf.write("matrix app: nested key\\n")
                                elif focused == "sibling":
                                    right_c = "d18b35"
                                    with serial_path.open("a", encoding="utf-8") as sf:
                                        sf.write("matrix app: sibling key\\n")
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "quit":
                        f.write(b'{"return": {}}\\n')
                        break
                    else:
                        f.write(b'{"return": {}}\\n')
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            comp_ppm = root / "comp_ref.ppm"
            comp_ppm.write_bytes(b"P6\n1024 768\n255\n" + bytes(comp_buf))
            comp_script = root / "mock_comp.py"
            comp_script.write_text(mock_comp, encoding="utf-8")
            md_script = root / "mock_md.py"
            md_script.write_text(mock_md, encoding="utf-8")

            # Compositor positive
            out_c = root / "out_comp"
            out_c.mkdir()
            res_c = subprocess.run(
                [str(tool), "--run-compositor-test", str(out_c), "10000", str(font_hex), "--",
                 sys.executable, str(comp_script), "--ppm-src", str(comp_ppm)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(res_c.returncode, 0, res_c.stdout + res_c.stderr)
            self.assertIn("PASS: compositor isolation/recovery markers and all 786432 scanout pixels", res_c.stdout)
            self.assertEqual((out_c / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # Compositor negative (missing marker)
            out_cb = root / "out_comp_bad"
            out_cb.mkdir()
            res_cb = subprocess.run(
                [str(tool), "--run-compositor-test", str(out_cb), "10000", str(font_hex), "--",
                 sys.executable, str(comp_script), "--ppm-src", str(comp_ppm), "--bad-serial"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_cb.returncode, 0)

            # Matrix desktop boot1 positive
            out_m1 = root / "out_md1"
            out_m1.mkdir()
            res_m1 = subprocess.run(
                [str(tool), "--run-matrix-desktop-test", "boot1", "0", str(out_m1), "10000", "--",
                 sys.executable, str(md_script), "--phase", "boot1"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(res_m1.returncode, 0, res_m1.stdout + res_m1.stderr)
            self.assertIn("Nested key to verified scanout (pressure=False):", res_m1.stdout)
            self.assertIn("PASS: matrix-owned desktop", res_m1.stdout)
            self.assertEqual((out_m1 / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # Matrix desktop boot2 positive
            out_m2 = root / "out_md2"
            out_m2.mkdir()
            res_m2 = subprocess.run(
                [str(tool), "--run-matrix-desktop-test", "boot2", "0", str(out_m2), "10000", "--",
                 sys.executable, str(md_script), "--phase", "boot2"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(res_m2.returncode, 0, res_m2.stdout + res_m2.stderr)
            self.assertIn("PASS: both private app colors survived", res_m2.stdout)
            self.assertEqual((out_m2 / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # Matrix desktop boot2 negative (saved color lost)
            out_m2b = root / "out_md2_bad"
            out_m2b.mkdir()
            res_m2b = subprocess.run(
                [str(tool), "--run-matrix-desktop-test", "boot2", "0", str(out_m2b), "10000", "--",
                 sys.executable, str(md_script), "--phase", "boot2", "--bad-saved"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_m2b.returncode, 0)

    def test_run_pointer_and_session_suites_end_to_end(self) -> None:
        """Pure-Omega --run-pointer-test and --run-session-test drive QMP, PS/2 input, scanout, latency.json, and serial end-to-end."""
        import json
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        # 1. Mock QEMU for --run-pointer-test
        mock_ptr = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            qmp_spec = args[args.index("-qmp") + 1]
            port = int(qmp_spec.split(":")[2].split(",")[0])
            ppm_src = pathlib.Path(args[args.index("--ppm-src") + 1])
            bad_probe = "--bad-probe" in args
            serial_path = pathlib.Path("serial.log")

            def append(line: str) -> None:
                with serial_path.open("a", encoding="utf-8") as sf:
                    sf.write(line + "\\n")

            init_lines = ["Cathedral kernel: starting supplied initial program"]
            if not bad_probe:
                init_lines.append("hardware spoof wrong owner unearned capture bounds and stale lease passed")
            init_lines.append("Cathedral pointer: ready")
            serial_path.write_text("\\n".join(init_lines) + "\\n", encoding="utf-8")

            x, y = 40, 40
            buttons = 0
            capture_app = 0
            flooding = False

            def write_flood_ppm(path_str: str) -> None:
                raw = bytearray(ppm_src.read_bytes())
                off = 16 + (y * 1024 + x) * 3
                raw[off:off + 3] = b"\\xff\\xff\\xff"
                pathlib.Path(path_str).write_bytes(bytes(raw))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                f = sock.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    msg = json.loads(raw.decode("utf-8"))
                    cmd = msg.get("execute")
                    if cmd == "screendump":
                        if flooding:
                            write_flood_ppm(msg["arguments"]["filename"])
                        else:
                            pathlib.Path(msg["arguments"]["filename"]).write_bytes(ppm_src.read_bytes())
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "input-send-event":
                        for ev in msg["arguments"]["events"]:
                            t, d = ev["type"], ev["data"]
                            if t == "rel":
                                if d["axis"] == "x":
                                    x += d["value"]
                                else:
                                    y += d["value"]
                            elif t == "btn":
                                name, down = d["button"], d["down"]
                                if name == "left":
                                    buttons = (buttons | 1) if down else (buttons & ~1)
                                    if down and x == 120 and y == 200:
                                        capture_app = 1
                                        append("app=1 id=0 kind=2 x=40 y=40 buttons=1")
                                    elif down and x == 280 and y == 200:
                                        capture_app = 2
                                        append("app=2 id=0 kind=2 x=40 y=40 buttons=1")
                                    elif not down and x == 280 and y == 200 and capture_app == 2:
                                        capture_app = 0
                                        append("app=2 id=0 kind=2 x=40 y=40 buttons=0")
                                    elif down and x == 281 and y == 200:
                                        append("app=2 id=0 kind=2 x=41 y=40 buttons=1")
                                    elif not down and x == 281 and y == 200:
                                        append("app=2 id=0 kind=2 x=41 y=40 buttons=0")
                                        append("app=2 id=1 kind=1 x=81 y=80 buttons=0")
                                    elif not down:
                                        capture_app = 0
                                elif name == "right":
                                    if down and capture_app == 1:
                                        capture_app = 0
                                        append("Cathedral pointer: app 1 recovered")
                                    elif down and x == 280 and y == 200:
                                        append("app=2 id=1 kind=2 x=80 y=80 buttons=1")
                                    elif not down and x == 280 and y == 200:
                                        append("app=2 id=1 kind=2 x=80 y=80 buttons=0")
                                elif name == "middle":
                                    if down:
                                        flooding = True
                                        append("Cathedral pointer: app 1 flooding")
                                    else:
                                        flooding = False
                                        append("Cathedral pointer: app 1 recovered")
                            elif t == "key" and d["down"]:
                                k = d["key"]["data"]
                                if k == "esc":
                                    capture_app = 0
                                    append("app=1 id=0 kind=3 x=0 y=0 buttons=0")
                                elif k == "f5":
                                    capture_app = 0
                                    append("app=1 id=0 kind=3 x=0 y=0 buttons=0")
                                    append("Cathedral pointer: source recovered")
                        if x == 120 and y == 200 and buttons == 0:
                            append("app=1 id=0 kind=1 x=40 y=40 buttons=0")
                        if x == 400 and y == 220 and capture_app == 1:
                            append("app=1 id=0 kind=1 x=255 y=60 buttons=1")
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "quit":
                        f.write(b'{"return": {}}\\n')
                        break
                    else:
                        f.write(b'{"return": {}}\\n')
        """)

        # 2. Mock QEMU for --run-session-test
        mock_sess = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            qmp_spec = args[args.index("-qmp") + 1]
            port = int(qmp_spec.split(":")[2].split(",")[0])
            font_hex = pathlib.Path(args[args.index("--font-hex") + 1])
            font = font_hex.read_text(encoding="utf-8").splitlines()
            serial_path = pathlib.Path("serial.log")

            def append(line: str) -> None:
                with serial_path.open("a", encoding="utf-8") as sf:
                    sf.write(line + "\\n")

            serial_path.write_text(
                "\\n".join([
                    "Cathedral kernel: starting supplied initial program",
                    "interactive startup; destructive probes disabled",
                    "Cathedral session: ready",
                ]) + "\\n",
                encoding="utf-8",
            )

            x, y = 40, 40
            values = [0, 0, 0]
            sels = [0, 0, 0]
            marker = None
            synth = (424, 184)
            status = "READY"
            focus = "NONE"
            dragging = False
            left_suppressed = False
            left_held = False
            f7_count = 0

            def render_ppm(path_str: str) -> None:
                w, h = 1024, 768
                expected = bytearray(bytes.fromhex("101827") * (w * h))
                def put(px, py, color):
                    if 0 <= px < w and 0 <= py < h:
                        o = (py * w + px) * 3
                        expected[o:o + 3] = bytes.fromhex(color)
                def root_label(lx, ly, text):
                    for i, ch in enumerate(text):
                        for row, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                            for col in range(5):
                                if bits & (1 << (4 - col)):
                                    for dy in range(2):
                                        for dx in range(2):
                                            put(lx + i * 12 + col * 2 + dx, ly + row * 2 + dy, "c5d3e8")
                for lx, ly, txt in (
                    (80, 40, "CATHEDRAL LAB"), (80, 76, "CLICK A BUTTON"), (400, 76, "ARROWS / ENTER"),
                    (700, 160, "APP ONE"), (700, 190, "INDEPENDENT APP"), (700, 240, "HOST AND CHILD"),
                    (700, 270, "SEPARATE APPS"), (700, 300, "CHILD: ENTER"),
                    (80, 480, "F4 RESET DISPLAY"), (80, 510, "F5 RESET INPUT"), (80, 540, "F6 RESET HOST"),
                    (80, 570, "F7 SYNTH CLICK"), (400, 480, "ESC CANCEL INPUT"), (400, 510, "DRAG IN THE BOX"),
                    (400, 540, "WHITE: MOUSE"), (400, 570, "GOLD: SYNTHETIC"),
                    (80, 420, status), (400, 420, "KEYS: " + focus),
                ):
                    root_label(lx, ly, txt)
                for idx, (ox, oy, rw, rh, col, title) in enumerate((
                    (80, 160, 256, 200, "713b48", "APP ONE"),
                    (400, 160, 256, 200, "214b49", "HOST"),
                    (500, 240, 156, 120, "2a4066", "CHILD"),
                )):
                    def rect(rx, ry, rrw, rrh, c):
                        for py in range(ry, min(ry + rrh, rh)):
                            for px in range(rx, min(rx + rrw, rw)):
                                put(ox + px, oy + py, c)
                    def label(lx, ly, text, scale=2):
                        for i, ch in enumerate(text):
                            for row, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                                for col_i in range(5):
                                    if bits & (1 << (4 - col_i)):
                                        rect(lx + (i * 6 + col_i) * scale, ly + row * scale, scale, scale, "ffffff")
                    rect(0, 0, 256, 200, col)
                    label(16, 12, title)
                    rect(16, 32, 64, 24, "37618c" if sels[idx] == 0 else "101827")
                    label(24, 40, "ADD")
                    rect(96, 32, 64, 24, "37618c" if sels[idx] == 1 else "101827")
                    label(98, 40, "CLEAR")
                    label(16, 68, f"N {values[idx]:03}")
                    rect(16, 96, 224, 92, "17293b")
                    label(24, 104, "DRAG", 1)
                    if idx == 0 and marker is not None:
                        rect(marker[0], marker[1], 12, 12, "101827")
                for tag, pos, color in (("1", (x, y), "ffffff"), ("2", synth, "ffd166")):
                    def cpx(dx, dy):
                        cx, cy = pos[0] + dx, pos[1] + dy
                        if tag == "2" and (not (400 <= cx < 656 and 160 <= cy < 360) or (500 <= cx < 656 and 240 <= cy < 360)):
                            return
                        put(cx, cy, color)
                    for row in range(8):
                        for col_i in range(row // 2 + 1):
                            cpx(col_i, row)
                    for row, bits in enumerate(bytes.fromhex(font[ord(tag) - 32])):
                        for col_i in range(5):
                            if bits & (1 << (4 - col_i)):
                                cpx(col_i, row + 10)
                pathlib.Path(path_str).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(expected))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                f = sock.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    msg = json.loads(raw.decode("utf-8"))
                    cmd = msg.get("execute")
                    if cmd == "screendump":
                        render_ppm(msg["arguments"]["filename"])
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "input-send-event":
                        for ev in msg["arguments"]["events"]:
                            t, d = ev["type"], ev["data"]
                            if t == "rel":
                                if d["axis"] == "x":
                                    x += d["value"]
                                else:
                                    y += d["value"]
                                if dragging:
                                    mx = max(16, min(244, x - 80))
                                    my = max(96, min(176, y - 160))
                                    marker = (mx, my)
                            elif t == "btn" and d["button"] == "left":
                                down = d["down"]
                                if down:
                                    if (x, y) == (120, 200):
                                        focus = "APP ONE"
                                        values[0] += 1
                                        append(f"app=1 pointer a=0 b=1 value={values[0]}")
                                    elif (x, y) == (540, 280):
                                        focus = "CHILD"
                                        values[2] += 1
                                        append(f"app=3 pointer a=0 b=1 value={values[2]}")
                                    elif (x, y) == (120, 280):
                                        focus = "APP ONE"
                                        dragging = True
                                        marker = (40, 120)
                                        append(f"app=1 pointer a=0 b=1 value={values[0]}")
                                else:
                                    if dragging:
                                        dragging = False
                                        append(f"app=1 pointer a=0 b=0 value={values[0]}")
                                    elif (x, y) == (120, 200):
                                        append(f"app=1 pointer a=0 b=0 value={values[0]}")
                                    elif (x, y) == (540, 280):
                                        append(f"app=3 pointer a=0 b=0 value={values[2]}")
                            elif t == "key":
                                k, down = d["key"]["data"], d["down"]
                                if k == "f4" and down:
                                    x, y = 40, 40
                                    dragging = False
                                    focus = "NONE"
                                    status = "DISPLAY RESTORED"
                                    if left_held:
                                        left_suppressed = True
                                    append("compositor restored; three app identities and values preserved; capture and focus cleared")
                                elif k == "f6" and down:
                                    values[1] = 0
                                    status = "HOST RESTORED"
                                    append("host loss hid child and revoked descendant input")
                                    append("host replaced; child process and value preserved")
                                elif k == "f5" and down:
                                    append("input source restored")
                                elif k == "f7" and down:
                                    f7_count += 1
                                    values[1] += 1
                                    if f7_count >= 2:
                                        synth = (440, 200)
                                    status = "SYNTHETIC CLICK"
                                    append("synthetic click preserved keyboard focus")
                                    append(f"app=2 pointer a=1 b=1 value={values[1]}")
                                elif k == "left":
                                    if down:
                                        left_held = True
                                        if not left_suppressed and focus == "APP ONE":
                                            sels[0] = 0
                                            append(f"app=1 key a=3 b=1 value={values[0]} selected={sels[0]}")
                                    else:
                                        left_held = False
                                        if left_suppressed:
                                            left_suppressed = False
                                        elif focus == "APP ONE":
                                            append("app=1 key a=3 b=0")
                                elif k == "right":
                                    if focus == "APP ONE":
                                        if down:
                                            sels[0] = 1
                                            append(f"app=1 key a=4 b=1 value={values[0]} selected={sels[0]}")
                                        else:
                                            append("app=1 key a=4 b=0")
                                elif k == "ret":
                                    if focus == "APP ONE":
                                        if down:
                                            values[0] = 0 if sels[0] == 1 else values[0] + 1
                                            append(f"app=1 key a=5 b=1 value={values[0]} selected={sels[0]}")
                                        else:
                                            append("app=1 key a=5 b=0")
                                    elif focus == "CHILD":
                                        if down:
                                            values[2] += 1
                                            append(f"app=3 key a=5 b=1 value={values[2]} selected=0")
                                        else:
                                            append("app=3 key a=5 b=0")
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "quit":
                        f.write(b'{"return": {}}\\n')
                        break
                    else:
                        f.write(b'{"return": {}}\\n')
        """)

        # Build exact pointer scene PPM once
        font = font_hex.read_text(encoding="utf-8").splitlines()
        w, h = 1024, 768
        ptr_buf = bytearray(bytes.fromhex("101827") * (w * h))

        def pfill(x0: int, y0: int, rw: int, rh: int, hex_rgb: str) -> None:
            rgb = bytes.fromhex(hex_rgb)
            row_b = rgb * rw
            for py in range(y0, y0 + rh):
                o = (py * w + x0) * 3
                ptr_buf[o:o + rw * 3] = row_b

        for ox, col, title in ((80, "e96f6f", "APP ONE"), (240, "79c99e", "APP TWO")):
            pfill(ox, 160, 256, 200, col)
            pfill(ox + 48, 216, 64, 56, "779bea")
            pfill(ox + 56, 224, 16, 16, "59d9cc")
            for idx, ch in enumerate(title):
                for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                    for c in range(5):
                        if bits & (1 << (4 - c)):
                            pfill(ox + 16 + idx * 6 + c, 172 + r, 1, 1, "ffffff")
        pfill(281, 200, 12, 12, "101827")
        for tag, (cx, cy), col in (("1", (281, 200), "ffffff"), ("2", (321, 240), "ffd166")):
            for r in range(8):
                for c in range(r // 2 + 1):
                    pfill(cx + c, cy + r, 1, 1, col)
            for r, bits in enumerate(bytes.fromhex(font[ord(tag) - 32])):
                for c in range(5):
                    if bits & (1 << (4 - c)):
                        pfill(cx + c, cy + 10 + r, 1, 1, col)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            ptr_ppm = root / "ptr_ref.ppm"
            ptr_ppm.write_bytes(b"P6\n1024 768\n255\n" + bytes(ptr_buf))
            ptr_script = root / "mock_ptr.py"
            ptr_script.write_text(mock_ptr, encoding="utf-8")
            sess_script = root / "mock_sess.py"
            sess_script.write_text(mock_sess, encoding="utf-8")

            # Pointer positive
            out_p = root / "out_ptr"
            out_p.mkdir()
            res_p = subprocess.run(
                [str(tool), "--run-pointer-test", str(out_p), "10000", str(font_hex), "--",
                 sys.executable, str(ptr_script), "--ppm-src", str(ptr_ppm)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(res_p.returncode, 0, res_p.stdout + res_p.stderr)
            self.assertIn("PASS: PS/2 motion/buttons, overlap, capture, Escape", res_p.stdout)
            self.assertEqual((out_p / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # Pointer negative (missing authority probe marker)
            out_pb = root / "out_ptr_bad"
            out_pb.mkdir()
            res_pb = subprocess.run(
                [str(tool), "--run-pointer-test", str(out_pb), "10000", str(font_hex), "--",
                 sys.executable, str(ptr_script), "--ppm-src", str(ptr_ppm), "--bad-probe"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_pb.returncode, 0)

            # Session positive (including 120-step drag + latency.json + PNG)
            out_s = root / "out_sess"
            out_s.mkdir()
            res_s = subprocess.run(
                [str(tool), "--run-session-test", "0", str(out_s), "15000", str(font_hex), "--",
                 sys.executable, str(sess_script), "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(res_s.returncode, 0, res_s.stdout + res_s.stderr)
            self.assertIn("Sustained drag: 120 reports, no lost motion", res_s.stdout)
            self.assertIn("PASS: explicit hit regions, focus attenuation, sustained dragging", res_s.stdout)
            self.assertEqual((out_s / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
            lat = json.loads((out_s / "latency.json").read_text(encoding="utf-8"))
            self.assertEqual(lat["reports"], 120)
            self.assertGreaterEqual(lat["send_seconds"], 0.0)
            self.assertGreaterEqual(lat["final_cursor_visible_after_seconds"], 0.0)

            # Session negative (pressure=1 requested without pressure active marker)
            out_sb = root / "out_sess_bad"
            out_sb.mkdir()
            res_sb = subprocess.run(
                [str(tool), "--run-session-test", "1", str(out_sb), "10000", str(font_hex), "--",
                 sys.executable, str(sess_script), "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_sb.returncode, 0)

    def test_run_omega_desktop_suite_end_to_end(self) -> None:
        """Pure-Omega --run-omega-desktop-test drives picker, user matrix, Colors launch, settle, cursor track, and Enter save end-to-end."""
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        mock_od = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            qmp_spec = args[args.index("-qmp") + 1]
            port = int(qmp_spec.split(":")[2].split(",")[0])
            font_hex = pathlib.Path(args[args.index("--font-hex") + 1])
            bad_abs = "--bad-abs" in args
            font = font_hex.read_text(encoding="utf-8").splitlines()
            serial_path = pathlib.Path("serial.log")

            def append(line: str) -> None:
                with serial_path.open("a", encoding="utf-8") as sf:
                    sf.write(line + "\\n")

            init_lines = [
                "Cathedral kernel: starting supplied initial program",
                "Cathedral desktop: shared root control ready",
                "Cathedral matrix: shared display connection ready",
                "Cathedral input: shared source authority checked",
                "Cathedral input: shared source connection ready",
                "Cathedral desktop: shared input control ready",
                "Cathedral desktop: bootstrap accepted",
                "Cathedral desktop: interactive startup ready",
                "Cathedral: object storage ready",
                "Cathedral matrix: shared storage connection ready",
                "Cathedral desktop: storage startup accepted",
                "Cathedral desktop: ready; choose a user",
            ]
            if not bad_abs:
                init_lines.append("Cathedral input: absolute pointer ready")
            serial_path.write_text("\\n".join(init_lines) + "\\n", encoding="utf-8")

            stage = "picker_new"  # picker_new -> picker_u1 -> launcher -> colors_init -> colors_saved
            cur_x, cur_y = 8, 8
            focused = False

            def render(path_str: str) -> None:
                w, h = 1024, 768
                buf = bytearray(bytes.fromhex("101827") * (w * h))

                def put(px, py, hex_rgb):
                    if 0 <= px < w and 0 <= py < h:
                        o = (py * w + px) * 3
                        buf[o:o + 3] = bytes.fromhex(hex_rgb)

                def draw_text(lx, ly, txt):
                    for i, ch in enumerate(txt):
                        for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                            for c in range(5):
                                if bits & (1 << (4 - c)):
                                    for dy in range(2):
                                        for dx in range(2):
                                            put(lx + i * 12 + c * 2 + dx, ly + r * 2 + dy, "ffffff")

                if stage == "picker_new":
                    draw_text(464, 412, "NEW USER")
                elif stage == "picker_u1":
                    draw_text(400, 412, "USER 1")
                elif stage == "launcher":
                    put(74, 698, "202d43")
                elif stage in ("colors_init", "colors_saved"):
                    col = "315ca8" if stage == "colors_init" else "d18b35"
                    put(13, 18, col)
                    put(1011, 667, col)
                    put(43, 53, "e5e7eb")
                    put(192, 122, "ffcc44")
                    put(200, 122, "7755dd")
                    # Draw 2x2 white cursor at (cur_x, cur_y)
                    for dy in range(2):
                        for dx in range(2):
                            put(cur_x + dx, cur_y + dy, "ffffff")
                pathlib.Path(path_str).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                f = sock.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    msg = json.loads(raw.decode("utf-8"))
                    cmd = msg.get("execute")
                    if cmd == "screendump":
                        render(msg["arguments"]["filename"])
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "input-send-event":
                        for ev in msg["arguments"]["events"]:
                            t, d = ev["type"], ev["data"]
                            if t == "abs":
                                if d["axis"] == "x":
                                    cur_x = round(d["value"] * 1023 / 32767)
                                else:
                                    cur_y = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if stage == "picker_new" and 448 <= cur_x <= 576:
                                    stage = "picker_u1"
                                elif stage == "picker_u1" and 372 <= cur_x <= 500:
                                    stage = "launcher"
                                    for m in (
                                        "Cathedral desktop: picker stopped; loading user launcher",
                                        "Cathedral matrix: shared parent interaction ready",
                                        "Cathedral matrix: shared parent storage ready",
                                        "Cathedral matrix: configured from realm paths",
                                        "Cathedral desktop: user matrix furnished",
                                    ):
                                        append(m)
                                elif stage == "launcher" and 72 <= cur_x <= 128 and 696 <= cur_y <= 744:
                                    stage = "colors_init"
                                elif stage == "colors_init" and 100 <= cur_x <= 250 and 150 <= cur_y <= 250:
                                    focused = True
                            elif t == "key" and d["down"] and d["key"]["data"] == "ret":
                                if stage == "colors_init" and focused:
                                    stage = "colors_saved"
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "quit":
                        f.write(b'{"return": {}}\\n')
                        break
                    else:
                        f.write(b'{"return": {}}\\n')
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            script = root / "mock_od.py"
            script.write_text(mock_od, encoding="utf-8")

            # Positive: full flow picker -> user -> launcher -> Colors -> settle -> cursor -> save + display.png
            out_ok = root / "out_ok"
            out_ok.mkdir()
            res_ok = subprocess.run(
                [str(tool), "--run-omega-desktop-test", str(out_ok), "15000", str(font_hex), "--",
                 sys.executable, str(script), "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)
            self.assertIn("PASS: Omega stock matrix as the F5 root and user template", res_ok.stdout)
            self.assertEqual((out_ok / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # Negative: missing absolute pointer ready marker must fail closed
            out_bad = root / "out_bad"
            out_bad.mkdir()
            res_bad = subprocess.run(
                [str(tool), "--run-omega-desktop-test", str(out_bad), "10000", str(font_hex), "--",
                 sys.executable, str(script), "--font-hex", str(font_hex), "--bad-abs"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(res_bad.returncode, 0)

    def test_run_witness_end_to_end(self) -> None:
        """Pure-Omega --run-witness verifies omega-user serial witnesses with allow_initial_exit=true."""
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("qemu-runner")
        mock_wit = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            qmp_spec = args[args.index("-qmp") + 1]
            port = int(qmp_spec.split(":")[2].split(",")[0])
            payload = args[args.index("--payload") + 1].replace("\\\\n", "\\n")
            pathlib.Path("serial.log").write_text(
                "Cathedral kernel: starting supplied initial program\\n" + payload,
                encoding="utf-8",
            )
            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                f = sock.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    msg = json.loads(raw.decode("utf-8"))
                    f.write(b'{"return": {}}\\n')
                    if msg.get("execute") == "quit":
                        break
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            script = root / "mock_wit.py"
            script.write_text(mock_wit, encoding="utf-8")

            cases = [
                ("ok_entry_clock", "initial program stopped: Returned(0)", "entry-clock",
                 "Omega IPC ready\\nOmega wait ready\\ninitial program stopped: Returned(0)\\n", True),
                ("bad_entry_no_clock", "initial program stopped: Returned(0)", "entry-no-clock",
                 "Omega IPC ready\\nOmega wait ready\\ninitial program stopped: Returned(0)\\n", False),
                ("ok_matrix_refusal", "initial program stopped: Returned(18446744073709551594)", "matrix-refusal",
                 "Matrix control: 0123456789abcdef 7 5 ffffffffffffffea\\ninitial program stopped: Returned(18446744073709551594)\\n", True),
                ("bad_matrix_dup", "initial program stopped: Returned(18446744073709551594)", "matrix-refusal",
                 "Matrix control: 0123456789abcdef 7 5 ffffffffffffffea\\nMatrix control: 0123456789abcdef 7 5 ffffffffffffffea\\ninitial program stopped: Returned(18446744073709551594)\\n", False),
                ("ok_peer", "initial program stopped: Returned(0)", "peer",
                 "Omega shared connection PASS\\nOmega owner connection PASS\\nOmega service acquisition PASS\\ninitial program stopped: Returned(0)\\n", True),
                ("bad_peer_missing", "initial program stopped: Returned(0)", "peer",
                 "Omega shared connection PASS\\nOmega owner connection PASS\\ninitial program stopped: Returned(0)\\n", False),
                ("ok_chooser", "initial program stopped: Returned(0)", "chooser",
                 "Omega chooser catalogue/control/images PASS\\ninitial program stopped: Returned(0)\\n", True),
                ("bad_unknown_kind", "initial program stopped: Returned(0)", "does-not-exist",
                 "initial program stopped: Returned(0)\\n", False),
            ]
            for name, ready, kind, payload, expect_ok in cases:
                out_dir = root / name
                out_dir.mkdir()
                res = subprocess.run(
                    [str(tool), "--run-witness", str(out_dir), "10000", ready, kind, "--",
                     sys.executable, str(script), "--payload", payload],
                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                )
                if expect_ok:
                    self.assertEqual(res.returncode, 0, f"{name}: {res.stdout}\n{res.stderr}")
                else:
                    self.assertNotEqual(res.returncode, 0, f"{name} unexpectedly succeeded")

    def test_run_colors_hierarchy_startup_bootstrap_end_to_end(self) -> None:
        """Pure-Omega --run-{colors,hierarchy,startup,bootstrap}-test drive QMP, scanout, and serial checks end-to-end."""
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        # 1. Mock QEMU for colors + hierarchy-renamed + hierarchy-missing
        mock_colors = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            qmp_spec = args[args.index("-qmp") + 1]
            port = int(qmp_spec.split(":")[2].split(",")[0])
            mode = args[args.index("--mode") + 1]
            serial_path = pathlib.Path("serial.log")
            serial_path.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral input: absolute pointer ready\\n"
                "Cathedral desktop: ready; choose a user\\n",
                encoding="utf-8",
            )
            state = "picker"
            color = "d18b35" if mode == "cold" else "315ca8"
            cur_x, cur_y = 0, 0
            bad_fake = (mode == "renamed-bad")

            def append(line: str) -> None:
                with serial_path.open("a", encoding="utf-8") as sf:
                    sf.write(line + "\\n")

            def render(path_str: str) -> None:
                w, h = 1024, 768
                buf = bytearray(bytes.fromhex("101827") * (w * h))
                def put(px, py, hex_rgb):
                    o = (py * w + px) * 3
                    buf[o:o + 3] = bytes.fromhex(hex_rgb)
                if state == "picker":
                    put(436, 364, "66ccff")
                elif state == "launcher":
                    put(32, 712, "d6e5ef")
                elif state == "colors":
                    put(32, 712, "d6e5ef")
                    put(13, 18, color)
                    put(40, 50, "e5e7eb")
                    if bad_fake:
                        put(120, 336, "ffffff")
                pathlib.Path(path_str).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                f = sock.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    msg = json.loads(raw.decode("utf-8"))
                    cmd = msg.get("execute")
                    if cmd == "screendump":
                        render(msg["arguments"]["filename"])
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "input-send-event":
                        for ev in msg["arguments"]["events"]:
                            t, d = ev["type"], ev["data"]
                            if t == "abs":
                                if d["axis"] == "x":
                                    cur_x = round(d["value"] * 1023 / 32767)
                                else:
                                    cur_y = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if state == "picker" and 400 <= cur_x <= 470 and 350 <= cur_y <= 420:
                                    if mode == "missing":
                                        append("user-start-refused")
                                    else:
                                        state = "launcher"
                                        append("picker stopped; loading user launcher")
                                elif state == "launcher" and 80 <= cur_x <= 120 and 700 <= cur_y <= 740:
                                    state = "colors"
                                elif state == "colors" and cur_x >= 990 and cur_y <= 30:
                                    state = "launcher"
                            elif t == "key" and d["down"] and d["key"]["data"] == "ret":
                                if state == "colors":
                                    color = "d18b35" if color == "315ca8" else "315ca8"
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "quit":
                        f.write(b'{"return": {}}\\n')
                        break
                    else:
                        f.write(b'{"return": {}}\\n')
        """)

        # 2. Mock QEMU for startup (missing-login) and bootstrap (root-bad-ready-repeat)
        mock_rec = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            qmp_spec = args[args.index("-qmp") + 1]
            port = int(qmp_spec.split(":")[2].split(",")[0])
            kind = args[args.index("--kind") + 1]
            font_hex = pathlib.Path(args[args.index("--font-hex") + 1])
            font = font_hex.read_text(encoding="utf-8").splitlines()
            serial_path = pathlib.Path("serial.log")

            def append(line: str) -> None:
                with serial_path.open("a", encoding="utf-8") as sf:
                    sf.write(line + "\\n")

            cur_y = 0
            if kind == "startup":
                serial_path.write_text(
                    "Cathedral kernel: starting supplied initial program\\n"
                    "Cathedral desktop: ready; choose a user\\n"
                    "login-start-refused\\n",
                    encoding="utf-8",
                )
            elif kind == "bootstrap-repeat":
                serial_path.write_text(
                    "Cathedral kernel: starting supplied initial program\\n"
                    "Cathedral desktop: bootstrap attempt\\n"
                    "bootstrap readiness request received\\n"
                    "bootstrap-failed 0 2 18446744073709551611\\n"
                    "bootstrap-reclaimed 32 4 4\\n"
                    "bootstrap-transport-reclaimed 0 0 0 0\\n"
                    "Cathedral desktop: bootstrap attempt\\n"
                    "bootstrap readiness request received\\n"
                    "bootstrap-failed 1 2 18446744073709551611\\n"
                    "bootstrap-reclaimed 32 4 4\\n"
                    "bootstrap-transport-reclaimed 0 0 0 0\\n"
                    "restart screen visible\\n",
                    encoding="utf-8",
                )

            def render(path_str: str) -> None:
                w, h = 1024, 768
                buf = bytearray(bytes.fromhex("101827") * (w * h))
                def draw_text(lx, ly, txt):
                    for i, ch in enumerate(txt):
                        for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                            for c in range(5):
                                if bits & (1 << (4 - c)):
                                    for dy in range(2):
                                        for dx in range(2):
                                            o = ((ly + r * 2 + dy) * w + (lx + i * 12 + c * 2 + dx)) * 3
                                            buf[o:o + 3] = bytes.fromhex("ffffff")
                if kind == "startup":
                    draw_text(398, 344, "SIGN-IN UNAVAILABLE")
                    draw_text(458, 405, "TRY AGAIN")
                else:
                    draw_text(422, 360, "COULD NOT START")
                    draw_text(428, 396, "PLEASE RESTART")
                pathlib.Path(path_str).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as sock:
                f = sock.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    msg = json.loads(raw.decode("utf-8"))
                    cmd = msg.get("execute")
                    if cmd == "screendump":
                        render(msg["arguments"]["filename"])
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "input-send-event":
                        for ev in msg["arguments"]["events"]:
                            t, d = ev["type"], ev["data"]
                            if t == "abs" and d["axis"] == "y":
                                cur_y = round(d["value"] * 767 / 32767)
                            elif kind == "startup" and ((t == "btn" and d["down"] and cur_y >= 400) or (t == "key" and d["down"] and d["key"]["data"] == "ret")):
                                append("sign-in retry requested")
                                append("login-start-refused")
                        f.write(b'{"return": {}}\\n')
                    elif cmd == "quit":
                        f.write(b'{"return": {}}\\n')
                        break
                    else:
                        f.write(b'{"return": {}}\\n')
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            sc_colors = root / "mock_colors.py"
            sc_colors.write_text(mock_colors, encoding="utf-8")
            sc_rec = root / "mock_rec.py"
            sc_rec.write_text(mock_rec, encoding="utf-8")

            # Colors boot 1 (fresh) + boot 2 (cold)
            out_c1 = root / "colors1"
            out_c1.mkdir()
            r1 = subprocess.run(
                [str(tool), "--run-colors-test", str(out_c1), "15000", "1,1,-,0", "--",
                 sys.executable, str(sc_colors), "--mode", "fresh"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r1.returncode, 0, r1.stdout + r1.stderr)
            self.assertIn("COLORS_RESULT d18b35 ", r1.stdout)
            self.assertEqual((out_c1 / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            out_c2 = root / "colors2"
            out_c2.mkdir()
            r2 = subprocess.run(
                [str(tool), "--run-colors-test", str(out_c2), "15000", "1,1,d18b35,0", "--",
                 sys.executable, str(sc_colors), "--mode", "cold"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 0, r2.stdout + r2.stderr)
            self.assertIn("COLORS_RESULT d18b35 ", r2.stdout)

            # Hierarchy renamed (positive + Fake.exe negative) and missing (positive)
            out_hr = root / "hier_renamed"
            out_hr.mkdir()
            r_hr = subprocess.run(
                [str(tool), "--run-hierarchy-test", str(out_hr), "15000", "renamed", "--",
                 sys.executable, str(sc_colors), "--mode", "fresh"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_hr.returncode, 0, r_hr.stdout + r_hr.stderr)

            out_hr_bad = root / "hier_renamed_bad"
            out_hr_bad.mkdir()
            r_hr_bad = subprocess.run(
                [str(tool), "--run-hierarchy-test", str(out_hr_bad), "15000", "renamed", "--",
                 sys.executable, str(sc_colors), "--mode", "renamed-bad"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r_hr_bad.returncode, 0)

            out_hm = root / "hier_missing"
            out_hm.mkdir()
            r_hm = subprocess.run(
                [str(tool), "--run-hierarchy-test", str(out_hm), "15000", "missing", "--",
                 sys.executable, str(sc_colors), "--mode", "missing"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_hm.returncode, 0, r_hm.stdout + r_hm.stderr)
            self.assertEqual((out_hm / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # Startup recovery (missing-login)
            out_st = root / "startup_ok"
            out_st.mkdir()
            r_st = subprocess.run(
                [str(tool), "--run-startup-test", str(out_st), "15000", f"missing-login|{font_hex}", "--",
                 sys.executable, str(sc_rec), "--kind", "startup", "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_st.returncode, 0, r_st.stdout + r_st.stderr)
            self.assertIn("PASS: startup missing-login", r_st.stdout)

            # Bootstrap repeat (root bad-ready repeat positive + wrong dyn_tasks negative)
            out_bs = root / "boot_ok"
            out_bs.mkdir()
            r_bs = subprocess.run(
                [str(tool), "--run-bootstrap-test", str(out_bs), "15000", "0", f"root,bad-ready,1,32|{font_hex}", "--",
                 sys.executable, str(sc_rec), "--kind", "bootstrap-repeat", "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_bs.returncode, 0, r_bs.stdout + r_bs.stderr)
            self.assertIn("PASS: root bad-ready persistent;", r_bs.stdout)
            self.assertEqual((out_bs / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            out_bs_bad = root / "boot_bad"
            out_bs_bad.mkdir()
            r_bs_bad = subprocess.run(
                [str(tool), "--run-bootstrap-test", str(out_bs_bad), "15000", "0", f"root,bad-ready,1,31|{font_hex}", "--",
                 sys.executable, str(sc_rec), "--kind", "bootstrap-repeat", "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r_bs_bad.returncode, 0)

    def test_run_matrix_db_notes_lifecycle_end_to_end(self) -> None:
        """Pure-Omega --run-{matrix-db,notes-db,lifecycle}-test drive QMP, scanout, typing, and panic checks end-to-end."""
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        mock_mdb = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            reboot = "--reboot" in args
            bad_panic = "--panic" in args
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral: object storage ready\\n"
                "Cathedral input: absolute pointer ready\\n"
                "Cathedral matrix desktop: ready\\n",
                encoding="utf-8",
            )
            left = "d18b35" if reboot else "315ca8"
            right = "d18b35" if reboot else "2c8762"
            focus = "none"
            cx, cy = 40, 40

            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                for x, y, h in ((140, 190, left), (510, 190, right)):
                    o = (y * 1024 + x) * 3
                    buf[o:o + 3] = bytes.fromhex(h)
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "screendump": render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            t, d = e["type"], e["data"]
                            if t == "abs":
                                if d["axis"] == "x": cx = round(d["value"] * 1023 / 32767)
                                else: cy = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if 140 <= cx <= 250 and 190 <= cy <= 300: focus = "left"
                                elif 510 <= cx <= 620 and 190 <= cy <= 300: focus = "right"
                                else: focus = "none"
                            elif t == "key" and d["down"] and d["key"]["data"] == "ret":
                                if focus == "left":
                                    left = "d18b35"
                                    with sp.open("a") as sf: sf.write("matrix app: nested key\\n")
                                elif focus == "right":
                                    right = "d18b35"
                                    with sp.open("a") as sf: sf.write("matrix app: sibling key\\n")
                                if bad_panic:
                                    with sp.open("a") as sf: sf.write("user panic: boom\\n")
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        mock_notes_reboot = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            font = pathlib.Path(args[args.index("--font-hex") + 1]).read_text(encoding="utf-8").splitlines()
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral input: absolute pointer ready\\n"
                "Cathedral matrix desktop: ready\\n",
                encoding="utf-8",
            )
            def draw_note(buf, x0, y0, txt):
                w = 1024
                for ny in range(64):
                    for nx in range(180):
                        o = ((y0 + ny) * w + (x0 + nx)) * 3
                        buf[o:o + 3] = bytes.fromhex("182132")
                for i, ch in enumerate(txt):
                    col, row = i % 15, i // 15
                    for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                for dy in range(2):
                                    for dx in range(2):
                                        o = ((y0 + row * 16 + r * 2 + dy) * w + (x0 + col * 12 + c * 2 + dx)) * 3
                                        buf[o:o + 3] = bytes.fromhex("ffffff")
                ci = len(txt)
                cc, cr = ci % 15, ci // 15
                for dx in range(10):
                    o = ((y0 + cr * 16 + 14) * w + (x0 + cc * 12 + dx)) * 3
                    buf[o:o + 3] = bytes.fromhex("66ccff")

            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                for x, y, h in ((140, 190, "27664a"), (505, 190, "27664a")):
                    o = (y * 1024 + x) * 3
                    buf[o:o + 3] = bytes.fromhex(h)
                draw_note(buf, 144, 200, "hello cathedral notes abcdefghijklm")
                draw_note(buf, 510, 200, "private sibling note 2")
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "screendump": render(m["arguments"]["filename"])
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        mock_life = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            font = pathlib.Path(args[args.index("--font-hex") + 1]).read_text(encoding="utf-8").splitlines()
            bad_panic = "--bad-panic" in args
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral desktop: ready; choose a user\\n",
                encoding="utf-8",
            )
            state = "picker"
            banner = ""
            color = "315ca8"
            cx, cy = 0, 0

            def draw_text(buf, lx, ly, txt):
                for i, ch in enumerate(txt):
                    for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                for dy in range(2):
                                    for dx in range(2):
                                        o = ((ly + r * 2 + dy) * 1024 + (lx + i * 12 + c * 2 + dx)) * 3
                                        buf[o:o + 3] = bytes.fromhex("ffffff")

            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                def put(x, y, h):
                    o = (y * 1024 + x) * 3
                    buf[o:o + 3] = bytes.fromhex(h)
                if state in ("launcher", "colors"):
                    put(32, 712, "d6e5ef")
                if state == "colors":
                    put(13, 18, color)
                    put(40, 50, "e5e7eb")
                if banner:
                    draw_text(buf, 832, 712, banner)
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))

            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "screendump": render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            t, d = e["type"], e["data"]
                            if t == "abs":
                                if d["axis"] == "x": cx = round(d["value"] * 1023 / 32767)
                                else: cy = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if state == "picker" and 400 <= cx <= 470:
                                    state = "launcher"
                                elif state == "launcher" and cx <= 70 and cy >= 700:
                                    banner = "APP STOPPED"
                                    msg = "wrong panic line" if bad_panic else "deliberate Notes admitted failure"
                                    with sp.open("a") as sf: sf.write(f"Cathedral user panic:\\n{msg}\\n")
                                elif state == "launcher" and 80 <= cx <= 120 and cy >= 700:
                                    banner = ""
                                    state = "colors"
                                elif state == "colors" and cx >= 990 and cy <= 30:
                                    state = "launcher"
                            elif t == "key" and d["down"] and d["key"]["data"] == "ret":
                                if state == "colors":
                                    color = "d18b35"
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            sc_mdb = root / "mock_mdb.py"; sc_mdb.write_text(mock_mdb, encoding="utf-8")
            sc_notes = root / "mock_notes.py"; sc_notes.write_text(mock_notes_reboot, encoding="utf-8")
            sc_life = root / "mock_life.py"; sc_life.write_text(mock_life, encoding="utf-8")

            # matrix-db fresh, reboot, and panic negative
            for name, reb, extra_args, ok in (
                ("mdb_fresh", "0", [], True),
                ("mdb_reboot", "1", ["--reboot"], True),
                ("mdb_panic", "0", ["--panic"], False),
            ):
                o = root / name; o.mkdir()
                r = subprocess.run(
                    [str(tool), "--run-matrix-db-test", str(o), "15000", reb, "--",
                     sys.executable, str(sc_mdb), *extra_args],
                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                )
                if ok:
                    self.assertEqual(r.returncode, 0, f"{name}: {r.stdout}\n{r.stderr}")
                else:
                    self.assertNotEqual(r.returncode, 0, f"{name} unexpectedly succeeded")

            # notes-db cold reboot verification
            o_nr = root / "notes_reboot"; o_nr.mkdir()
            r_nr = subprocess.run(
                [str(tool), "--run-notes-db-test", str(o_nr), "15000", f"1,0|{font_hex}", "--",
                 sys.executable, str(sc_notes), "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_nr.returncode, 0, r_nr.stdout + r_nr.stderr)
            self.assertEqual((o_nr / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

            # lifecycle app-fault positive + wrong panic line negative
            o_lf = root / "life_ok"; o_lf.mkdir()
            r_lf = subprocess.run(
                [str(tool), "--run-lifecycle-test", str(o_lf), "15000", f"app-fault|{font_hex}", "--",
                 sys.executable, str(sc_life), "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_lf.returncode, 0, r_lf.stdout + r_lf.stderr)

            o_lfb = root / "life_bad"; o_lfb.mkdir()
            r_lfb = subprocess.run(
                [str(tool), "--run-lifecycle-test", str(o_lfb), "15000", f"app-fault|{font_hex}", "--",
                 sys.executable, str(sc_life), "--font-hex", str(font_hex), "--bad-panic"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r_lfb.returncode, 0)

    def test_run_provider_startup_and_settings_end_to_end(self) -> None:
        """Pure-Omega --run-provider-startup-test and --run-settings-test drive QMP, rect digests, and serial checks."""
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        mock_ps = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            font = pathlib.Path(args[args.index("--font-hex") + 1]).read_text(encoding="utf-8").splitlines()
            bad_retired = "--bad-retired" in args
            sp = pathlib.Path("serial.log")
            ret_row = "1 1 6 1 3" if bad_retired else "1 1 5 1 3"
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral desktop: interactive startup ready\\n"
                "storage startup attempt\\n"
                "Cathedral user panic: storage/main.omg:10\\n"
                "deliberate storage startup failure\\n"
                f"storage-control-retired {ret_row}\\n"
                "storage-startup-failed 1\\n",
                encoding="utf-8",
            )
            def draw_text(buf, lx, ly, txt):
                for i, ch in enumerate(txt):
                    for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                for dy in range(2):
                                    for dx in range(2):
                                        o = ((ly + r * 2 + dy) * 1024 + (lx + i * 12 + c * 2 + dx)) * 3
                                        buf[o:o + 3] = bytes.fromhex("ffffff")
            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                draw_text(buf, 398, 344, "SIGN-IN UNAVAILABLE")
                draw_text(buf, 458, 405, "TRY AGAIN")
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "screendump": render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            if e["type"] == "btn" and e["data"]["down"]:
                                with sp.open("a") as sf:
                                    sf.write(
                                        "sign-in retry requested\\n"
                                        "storage startup attempt\\n"
                                        "Cathedral user panic: storage/main.omg:10\\n"
                                        "deliberate storage startup failure\\n"
                                        f"storage-control-retired {ret_row}\\n"
                                        "storage-startup-failed 1\\n"
                                    )
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        mock_set = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            font = pathlib.Path(args[args.index("--font-hex") + 1]).read_text(encoding="utf-8").splitlines()
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral desktop: ready; choose a user\\n",
                encoding="utf-8",
            )
            state = "picker"  # picker -> launcher -> colors -> settings -> apps
            cx, cy = 0, 0
            def draw_text(buf, lx, ly, txt):
                for i, ch in enumerate(txt):
                    for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                for dy in range(2):
                                    for dx in range(2):
                                        o = ((ly + r * 2 + dy) * 1024 + (lx + i * 12 + c * 2 + dx)) * 3
                                        buf[o:o + 3] = bytes.fromhex("ffffff")
            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                def put(x, y, h):
                    o = (y * 1024 + x) * 3; buf[o:o + 3] = bytes.fromhex(h)
                if state in ("launcher", "colors", "apps"):
                    put(48, 688, "d6e5ef")
                if state in ("colors", "settings", "apps"):
                    put(29, 34, "315ca8")
                if state == "settings":
                    draw_text(buf, 260, 658, "BAR HEIGHT")
                    draw_text(buf, 324, 678, "96")
                    draw_text(buf, 500, 678, "24")
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "screendump": render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            t, d = e["type"], e["data"]
                            if t == "abs":
                                if d["axis"] == "x": cx = round(d["value"] * 1023 / 32767)
                                else: cy = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if state == "picker": state = "launcher"
                                elif state == "launcher": state = "colors"
                                elif state == "colors": state = "settings"
                                elif state == "settings": state = "apps"
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            sc_ps = root / "mock_ps.py"; sc_ps.write_text(mock_ps, encoding="utf-8")
            sc_set = root / "mock_set.py"; sc_set.write_text(mock_set, encoding="utf-8")

            # provider-startup repeat-crash positive + bad storage-control-retired negative
            o_ps = root / "ps_ok"; o_ps.mkdir()
            r_ps = subprocess.run(
                [str(tool), "--run-provider-startup-test", str(o_ps), "15000", f"repeat-crash|{font_hex}", "--",
                 sys.executable, str(sc_ps), "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_ps.returncode, 0, r_ps.stdout + r_ps.stderr)
            self.assertIn("PASS: repeat-crash,", r_ps.stdout)

            o_psb = root / "ps_bad"; o_psb.mkdir()
            r_psb = subprocess.run(
                [str(tool), "--run-provider-startup-test", str(o_psb), "15000", f"repeat-crash|{font_hex}", "--",
                 sys.executable, str(sc_ps), "--font-hex", str(font_hex), "--bad-retired"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r_psb.returncode, 0)

            # settings boot 2 (persisted 24/96 layout verification)
            o_s2 = root / "set_b2"; o_s2.mkdir()
            r_s2 = subprocess.run(
                [str(tool), "--run-settings-test", str(o_s2), "15000", f"2,0,0|{font_hex}", "--",
                 sys.executable, str(sc_set), "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_s2.returncode, 0, r_s2.stdout + r_s2.stderr)
            self.assertEqual((o_s2 / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_run_provider_live_launcher_recovery_and_management_end_to_end(self) -> None:
        """Pure-Omega --run-{provider-live,launcher-recovery,management}-test drive QMP, digests, and serial checks."""
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("qemu-runner")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        mock_pl = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            boot = int(args[args.index("--boot") + 1])
            bad_cold = "--bad-cold" in args
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral desktop: ready; choose a user\\n",
                encoding="utf-8",
            )
            stage = "picker"
            body_px = 0  # 0=initial, 1=z, 2=zx
            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                def put(x, y, h):
                    o = (y * 1024 + x) * 3; buf[o:o + 3] = bytes.fromhex(h)
                if stage != "picker":
                    put(32, 712, "d6e5ef")
                hdr = {"notes_clean": "27664a", "notes_z": "9b7028", "notes_err": "993f46",
                       "notes_rec": "9b7028", "notes_zx": "9b7028", "notes_saved": "27664a"}.get(stage)
                if hdr:
                    put(13, 18, hdr)
                    put(20, 30, "ffffff")
                    if body_px >= 1:
                        put(30, 30, "aabbcc")
                    if body_px >= 2 and not bad_cold:
                        put(40, 30, "ddeeff")
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "screendump": render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            t, d = e["type"], e["data"]
                            if t == "btn" and d["down"]:
                                if stage == "picker":
                                    stage = "launcher"
                                elif stage == "launcher":
                                    stage = "notes_clean"
                                    body_px = 2 if boot == 2 else 0
                                    with sp.open("a") as sf:
                                        sf.write("shared storage control established\\nnote-loaded\\n")
                                elif stage == "notes_saved":
                                    stage = "closed"
                            elif t == "key" and d["down"]:
                                k = d["key"]["data"]
                                if k == "z" and stage == "notes_clean":
                                    stage = "notes_z"; body_px = 1
                                    with sp.open("a") as sf:
                                        sf.write("live storage probe armed\\n")
                                elif k == "f1" and stage == "notes_z":
                                    stage = "notes_err"
                                    with sp.open("a") as sf:
                                        sf.write(
                                            "storage-control-retired 1 1 5 1 3\\n"
                                            "shared storage control established\\n"
                                            "storage replaced; explicit grants restored\\n"
                                        )
                                elif k == "f1" and stage == "notes_err":
                                    stage = "notes_rec"
                                elif k == "x" and stage == "notes_rec":
                                    stage = "notes_zx"; body_px = 2
                                elif k == "f1" and stage == "notes_zx":
                                    stage = "notes_saved"
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        mock_lr = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            font = pathlib.Path(args[args.index("--font-hex") + 1]).read_text(encoding="utf-8").splitlines()
            no_probe = "--no-probe" in args
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral desktop: ready; choose a user\\n",
                encoding="utf-8",
            )
            stage = "picker"
            bar_up = False
            body = 0
            def draw_text(buf, lx, ly, txt):
                for i, ch in enumerate(txt):
                    for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                for dy in range(2):
                                    for dx in range(2):
                                        o = ((ly + r * 2 + dy) * 1024 + (lx + i * 12 + c * 2 + dx)) * 3
                                        buf[o:o + 3] = bytes.fromhex("ffffff")
            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                def put(x, y, h):
                    o = (y * 1024 + x) * 3; buf[o:o + 3] = bytes.fromhex(h)
                if bar_up:
                    put(32, 712, "d6e5ef")
                if stage in ("notes_clean", "notes_z", "notes_y", "notes_saved"):
                    put(13, 18, "27664a" if stage in ("notes_clean", "notes_saved") else "9b7028")
                    put(197, 91, "182132")
                    if body >= 1: put(22, 32, "aabbcc")
                    if body >= 2: put(32, 32, "ddeeff")
                elif stage == "close_dlg":
                    draw_text(buf, 18, 28, "UNSAVED NOTE")
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))
            cx, cy = 0, 0
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "screendump": render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            t, d = e["type"], e["data"]
                            if t == "abs":
                                if d["axis"] == "x": cx = round(d["value"] * 1023 / 32767)
                                else: cy = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if stage == "picker":
                                    stage = "launcher"; bar_up = True
                                    if not no_probe:
                                        with sp.open("a") as sf:
                                            sf.write("Cathedral chooser probe: shared interaction and storage ready\\n")
                                elif stage == "launcher":
                                    stage = "notes_clean"
                                    with sp.open("a") as sf: sf.write("note-loaded\\n")
                                elif stage == "notes_y" and cx > 900:
                                    stage = "close_dlg"
                                elif stage == "close_dlg" and cx < 100:
                                    stage = "notes_y"
                                elif stage == "notes_saved" and cx > 900:
                                    stage = "closed"
                            elif t == "key" and d["down"]:
                                k = d["key"]["data"]
                                if k == "z" and stage == "notes_clean":
                                    stage = "notes_z"; body = 1
                                elif k == "f7" and stage == "notes_z":
                                    bar_up = False
                                elif k == "y" and stage == "notes_z":
                                    stage = "notes_y"; body = 2
                                elif k == "f1" and stage == "notes_y":
                                    stage = "notes_saved"
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        mock_mg = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            bad_panic = "--bad-panic" in args
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral desktop: ready; choose a user\\n",
                encoding="utf-8",
            )
            stage = "picker"
            bar_up = False
            body = 0
            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                def put(x, y, h):
                    o = (y * 1024 + x) * 3; buf[o:o + 3] = bytes.fromhex(h)
                if bar_up: put(32, 712, "d6e5ef")
                if stage in ("notes_clean", "notes_z", "notes_saved"):
                    put(13, 18, "27664a" if stage in ("notes_clean", "notes_saved") else "9b7028")
                    put(197, 91, "182132")
                    put(20, 30, "ffffff")
                    if body >= 1: put(30, 30, "aabbcc")
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))
            cx, cy = 0, 0
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "screendump": render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            t, d = e["type"], e["data"]
                            if t == "abs":
                                if d["axis"] == "x": cx = round(d["value"] * 1023 / 32767)
                                else: cy = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if stage == "picker":
                                    stage = "launcher"; bar_up = True
                                    with sp.open("a") as sf:
                                        sf.write("Cathedral chooser probe: shared interaction and storage ready\\n")
                                elif stage == "launcher":
                                    stage = "notes_clean"
                                    with sp.open("a") as sf:
                                        sf.write("note-loaded\\nungranted management denied\\n")
                                elif stage == "notes_saved" and cx > 900:
                                    stage = "closed"
                            elif t == "key" and d["down"]:
                                k = d["key"]["data"]
                                if k == "f6":
                                    with sp.open("a") as sf: sf.write("management ticket retained\\n")
                                elif k == "z" and stage == "notes_clean":
                                    stage = "notes_z"; body = 1
                                    with sp.open("a") as sf: sf.write("launcher owner probe applied\\n")
                                elif k == "f5":
                                    with sp.open("a") as sf: sf.write("stale management ticket denied\\n")
                                elif k == "f8":
                                    bar_up = False
                                    msg = "unexpected crash" if bad_panic else "deliberate launcher failure"
                                    with sp.open("a") as sf:
                                        sf.write(f"Cathedral user panic: chooser/main.omg:1\\n{msg}\\n")
                                elif k == "f1" and stage == "notes_z":
                                    stage = "notes_saved"
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            sc_pl = root / "mock_pl.py"; sc_pl.write_text(mock_pl, encoding="utf-8")
            sc_lr = root / "mock_lr.py"; sc_lr.write_text(mock_lr, encoding="utf-8")
            sc_mg = root / "mock_mg.py"; sc_mg.write_text(mock_mg, encoding="utf-8")

            # 1. provider-live precommit boot 1 -> saved_digest.txt -> boot 2 positive + negative mismatch
            o_pl = root / "pl"; o_pl.mkdir()
            r_pl1 = subprocess.run(
                [str(tool), "--run-provider-live-test", str(o_pl), "15000", f"precommit,1|{font_hex}", "--",
                 sys.executable, str(sc_pl), "--boot", "1"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_pl1.returncode, 0, r_pl1.stdout + r_pl1.stderr)
            self.assertEqual(len((o_pl / "saved_digest.txt").read_bytes()), 33)

            r_pl2 = subprocess.run(
                [str(tool), "--run-provider-live-test", str(o_pl), "15000", f"precommit,2|{font_hex}", "--",
                 sys.executable, str(sc_pl), "--boot", "2"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_pl2.returncode, 0, r_pl2.stdout + r_pl2.stderr)

            r_pl_bad = subprocess.run(
                [str(tool), "--run-provider-live-test", str(o_pl), "15000", f"precommit,2|{font_hex}", "--",
                 sys.executable, str(sc_pl), "--boot", "2", "--bad-cold"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r_pl_bad.returncode, 0)

            # 2. launcher-recovery clean positive + missing chooser probe negative
            o_lr = root / "lr_ok"; o_lr.mkdir()
            r_lr = subprocess.run(
                [str(tool), "--run-launcher-recovery-test", str(o_lr), "15000", f"clean,1|{font_hex}", "--",
                 sys.executable, str(sc_lr), "--font-hex", str(font_hex)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_lr.returncode, 0, r_lr.stdout + r_lr.stderr)
            self.assertEqual(len((o_lr / "saved_digest.txt").read_bytes()), 33)

            o_lrb = root / "lr_bad"; o_lrb.mkdir()
            r_lrb = subprocess.run(
                [str(tool), "--run-launcher-recovery-test", str(o_lrb), "15000", f"clean,1|{font_hex}", "--",
                 sys.executable, str(sc_lr), "--font-hex", str(font_hex), "--no-probe"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r_lrb.returncode, 0)

            # 3. management revoked positive + unexpected panic negative
            o_mg = root / "mg_ok"; o_mg.mkdir()
            r_mg = subprocess.run(
                [str(tool), "--run-management-test", str(o_mg), "15000", f"revoked,1|{font_hex}", "--",
                 sys.executable, str(sc_mg)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r_mg.returncode, 0, r_mg.stdout + r_mg.stderr)
            self.assertEqual(len((o_mg / "saved_digest.txt").read_bytes()), 33)

            o_mgb = root / "mg_bad"; o_mgb.mkdir()
            r_mgb = subprocess.run(
                [str(tool), "--run-management-test", str(o_mgb), "15000", f"revoked,1|{font_hex}", "--",
                 sys.executable, str(sc_mg), "--bad-panic"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r_mgb.returncode, 0)

    def test_desktop_runner_core_workloads_end_to_end(self) -> None:
        """Pure-Omega desktop-runner drives QMP, font/pixel verification, and positive/negative twins for core workloads."""
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("desktop-runner")
        self_r = subprocess.run([str(tool), "--self-test"], stdin=subprocess.DEVNULL, capture_output=True, text=True)
        self.assertEqual(self_r.returncode, 0, self_r.stdout + self_r.stderr)
        self.assertIn("self-test ok", self_r.stdout)

        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        mock_desktop = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            font = pathlib.Path(args[args.index("--font-hex") + 1]).read_text(encoding="utf-8").splitlines()
            mode = args[args.index("--mode") + 1]
            bad = "--bad" in args
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral: object storage ready\\n"
                "Cathedral input: shared source connection ready\\n"
                "Cathedral matrix: shared display connection ready\\n"
                "Cathedral matrix: shared storage connection ready\\n"
                "Cathedral input: absolute pointer ready\\n"
                "Cathedral desktop: ready; choose a user\\n",
                encoding="utf-8",
            )
            if mode == "storage-capacity" and bad:
                with sp.open("a") as sf:
                    sf.write("Cathedral: object storage ready\\n")
            stage = "picker"
            cx, cy = 0, 0
            ui_theme = 0
            ui_switch = 0
            ui_text = ""
            ui_reopen = 0
            cap_state = "clean"
            cap_dlg = "none"
            def draw_text(buf, lx, ly, txt, color="ffffff"):
                rgb = bytes.fromhex(color)
                for i, ch in enumerate(txt):
                    for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                for dy in range(2):
                                    for dx in range(2):
                                        o = ((ly + r * 2 + dy) * 1024 + (lx + i * 12 + c * 2 + dx)) * 3
                                        buf[o:o + 3] = rgb
            def draw_note(buf, txt):
                bg = bytes.fromhex("182132")
                fg = bytes.fromhex("ffffff")
                cur = bytes.fromhex("66ccff")
                cx = (len(txt) % 15) * 12
                cy = (len(txt) // 15) * 16 + 14
                for ly in range(64):
                    line = ly // 16
                    in_y = ly % 16
                    row_off = (28 + ly) * 1024 + 18
                    for lx in range(180):
                        cell = lx // 12
                        in_x = lx % 12
                        ci = line * 15 + cell
                        is_cur = (ly == cy and cx <= lx < cx + 10)
                        is_g = False
                        if in_y < 14 and in_x < 10 and ci < len(txt):
                            bits = bytes.fromhex(font[ord(txt[ci]) - 32])[in_y // 2]
                            is_g = bool(bits & (1 << (4 - (in_x // 2))))
                        o = (row_off + lx) * 3
                        buf[o:o + 3] = cur if is_cur else (fg if is_g else bg)
            def draw_dlg(buf, row_idx, txt):
                bg = bytes.fromhex("182132")
                fg = bytes.fromhex("ffffff")
                for ly in range(16):
                    row_off = (28 + row_idx * 16 + ly) * 1024 + 18
                    for lx in range(160):
                        ci = lx // 12
                        in_x = lx % 12
                        is_g = False
                        if ly < 14 and in_x < 10 and ci < len(txt):
                            bits = bytes.fromhex(font[ord(txt[ci]) - 32])[ly // 2]
                            is_g = bool(bits & (1 << (4 - (in_x // 2))))
                        o = (row_off + lx) * 3
                        buf[o:o + 3] = fg if is_g else bg
            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                def put(x, y, h):
                    o = (y * 1024 + x) * 3; buf[o:o + 3] = bytes.fromhex(h)
                if stage == "picker":
                    draw_text(buf, 372 + (128 - 6 * 12) // 2, 336 + 76, "USER 1")
                    draw_text(buf, 524 + (128 - 8 * 12) // 2, 336 + 76, "NEW USER")
                else:
                    put(32, 712, "d6e5ef")
                    if mode == "default":
                        if stage in ("notes1", "notes2", "notes3"):
                            put(13, 18, "27664a")
                            txt = "hello cathedral two" if stage == "notes2" else "hello cathedral"
                            draw_note(buf, txt)
                            cur = 1 if stage == "notes2" else 0
                            for i in range(3):
                                col = "182132" if i == 2 else ("66ccff" if i == cur else "3a4a63")
                                put(24 + 16 * i, 100, col)
                    elif mode == "service-imports":
                        if stage == "si_empty1" or stage == "si_empty2":
                            put(13, 18, "55447a")
                            draw_note(buf, "")
                        elif stage == "si_a":
                            put(13, 18, "9b7028")
                            draw_note(buf, "a")
                        elif stage == "si_dlg":
                            draw_dlg(buf, 0, "UNSAVED NOTE")
                        elif stage == "si_colors":
                            put(13, 18, "d18b35")
                    elif mode == "storage-capacity":
                        if cap_dlg == "err":
                            draw_text(buf, 18, 28, "SAVE ERROR")
                        elif cap_dlg == "unsaved":
                            draw_text(buf, 18, 28, "UNSAVED NOTE")
                        elif stage == "cap_notes":
                            col = {"clean": "27664a", "err": "993f46", "rec": "9b7028", "sib": "27664a"}[cap_state]
                            put(13, 18, col)
                            draw_text(buf, 18, 28, "hello cathedral")
                            if cap_state in ("err", "rec"):
                                draw_text(buf, 18, 44, "z")
                    elif mode == "omega-ui":
                        if stage == "ui_open":
                            bg = "334455" if ui_theme == 0 else "ddeeff"
                            put(25, 25, bg)
                            left = (1024 - 16 - 360) // 2 + 8
                            top = (768 - 104 - 336) // 2 + 8
                            put(left + 200, top + 185, bg if ui_switch == 1 else "1199ff")
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "query-mice":
                        abs_val = not (mode == "default" and bad)
                        f.write(json.dumps({"return": [{"current": True, "absolute": abs_val}]}).encode() + b"\\n")
                        continue
                    elif c == "screendump":
                        render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            t, d = e["type"], e["data"]
                            if t == "abs":
                                if d["axis"] == "x": cx = round(d["value"] * 1023 / 32767)
                                else: cy = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if stage == "picker":
                                    stage = "workspace"
                                    with sp.open("a") as sf:
                                        sf.write(
                                            "Cathedral desktop: picker stopped; loading user launcher\\n"
                                            "Cathedral desktop: user matrix furnished\\n"
                                            "Cathedral matrix: shared parent interaction ready\\n"
                                            "Cathedral matrix: shared parent storage ready\\n"
                                            "Cathedral matrix: brokered startup and input wake ready\\n"
                                            "Cathedral desktop: shared storage control established\\n"
                                            "Cathedral desktop: shared root control ready\\n"
                                            "Cathedral desktop: shared bootstrap display ready\\n"
                                            "Cathedral desktop: shared input control ready\\n"
                                            "Cathedral input: shared source authority checked\\n"
                                            "Cathedral input: startup control retired\\n"
                                            "Cathedral background: shared interaction ready; storage denied\\n"
                                            + "Cathedral matrix: shared child control ready\\n" * 4
                                        )
                                elif mode == "default":
                                    if cy > 680 and cx < 70:
                                        stage = "notes1" if stage == "workspace" else "notes3"
                                    elif cx > 980 and cy < 40:
                                        stage = "closed1" if stage in ("notes1", "notes2") else "closed2"
                                elif mode == "service-imports":
                                    if cy > 680 and cx < 70:
                                        stage = "si_empty1" if stage == "workspace" else "si_empty2"
                                        if not bad:
                                            with sp.open("a") as sf:
                                                sf.write("Cathedral Notes: temporary; no storage endpoint\\n")
                                    elif cy > 680 and 70 <= cx < 130:
                                        stage = "si_colors"
                                    elif cx > 980 and cy < 40:
                                        stage = "si_dlg" if stage == "si_a" else "si_closed"
                                    elif stage == "si_dlg" and cy > 60:
                                        stage = "si_closed"
                                elif mode == "storage-capacity":
                                    if cy > 680 and cx < 70:
                                        if stage == "workspace":
                                            stage = "cap_notes"; cap_state = "clean"
                                        elif stage == "cap_notes":
                                            cap_state = "sib"
                                    elif cx > 980 and cy < 40:
                                        if cap_state == "sib":
                                            cap_state = "err"
                                        else:
                                            cap_dlg = "err"
                                    elif cap_dlg == "err" and cy < 70:
                                        cap_dlg = "unsaved"
                                    elif cap_dlg == "unsaved" and cy < 70:
                                        cap_dlg = "err"
                                    elif cap_dlg == "err" and cy >= 70:
                                        cap_dlg = "none"
                                elif mode == "omega-ui":
                                    left = (1024 - 16 - 360) // 2 + 8
                                    top = (768 - 104 - 336) // 2 + 8
                                    if cy > 680 and 230 <= cx <= 290:
                                        stage = "ui_open"
                                        if bad and ui_reopen >= 1:
                                            with sp.open("a") as sf:
                                                sf.write("Cathedral user panic: omega-ui/main.omg:1\\nunexpected crash\\n")
                                        else:
                                            ui_reopen += 1
                                            with sp.open("a") as sf:
                                                sf.write("Cathedral Omega UI: shared interaction ready\\nOmega UI surface ready\\n")
                                    elif abs(cx - (left + 52)) < 20 and abs(cy - (top + 100)) < 20:
                                        ui_theme = 1
                                        with sp.open("a") as sf: sf.write("Omega UI button applied\\n")
                                    elif abs(cx - (left + 305)) < 20 and abs(cy - (top + 148)) < 20:
                                        ui_switch = 1 - ui_switch
                                        with sp.open("a") as sf: sf.write("Omega UI switch applied\\n")
                                    elif abs(cx - (left + 280)) < 20 and abs(cy - (top + 100)) < 20:
                                        with sp.open("a") as sf: sf.write("Omega UI field cleared\\n")
                                    elif abs(cx - (left + 179)) < 20 and abs(cy - (top + 100)) < 20:
                                        with sp.open("a") as sf: sf.write("Omega UI controls reset\\n")
                                    elif abs(cx - (left + 312)) < 20 and abs(cy - (top + 48)) < 20:
                                        stage = "workspace"
                            elif t == "btn" and not d["down"] and mode == "omega-ui" and stage == "ui_open":
                                left = (1024 - 16 - 360) // 2 + 8
                                if cx >= left + 250:
                                    with sp.open("a") as sf: sf.write("Omega UI slider above 65\\n")
                            elif t == "key" and d["down"]:
                                k = d["key"]["data"]
                                if mode == "default" and k == "f4" and stage == "notes1":
                                    stage = "notes2"
                                elif mode == "service-imports" and k == "a" and stage == "si_empty1":
                                    stage = "si_a"
                                elif mode == "storage-capacity":
                                    if k == "f1":
                                        cap_state = "rec" if cap_state == "err" else "err"
                                    elif k == "f2":
                                        cap_state = "clean"
                                elif mode == "omega-ui":
                                    if k in ("o", "m", "e", "g", "a", "x"):
                                        ui_text += k
                                        if ui_text == "omega":
                                            with sp.open("a") as sf: sf.write("Omega UI text: omega\\n")
                                        elif ui_text == "omex":
                                            with sp.open("a") as sf: sf.write("Omega UI text: omexa\\n")
                                    elif k == "backspace":
                                        ui_text = ui_text[:-2]
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            sc = root / "mock_desktop.py"
            sc.write_text(mock_desktop, encoding="utf-8")

            def run_case(name: str, workload: str, flags: str, arg1: str, extra: list[str], expect_ok: bool) -> pathlib.Path:
                out = root / name
                out.mkdir()
                res = subprocess.run(
                    [str(tool), "--run", str(out), "15000", str(font_hex), "-", workload, f"{flags}|{arg1}|", "--",
                     sys.executable, str(sc), "--font-hex", str(font_hex), "--mode", workload, *extra],
                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                )
                if expect_ok:
                    self.assertEqual(res.returncode, 0, f"{name} failed:\n{res.stdout}\n{res.stderr}")
                    self.assertEqual((out / "display.png").read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
                else:
                    self.assertNotEqual(res.returncode, 0, f"{name} unexpectedly passed")
                return out

            # 1. default (reboot=1): positive + query-mice mismatch negative
            o_def = run_case("def_ok", "default", "1,1,0,8,80,0,0,0", "", [], True)
            self.assertTrue((o_def / "boot-timing.json").is_file())
            self.assertTrue((o_def / "user-picker.png").is_file())
            run_case("def_bad_mice", "default", "1,1,0,8,80,0,0,0", "", ["--bad"], False)

            # 2. service-imports (reboot=1): positive + missing temporary log negative
            run_case("si_ok", "service-imports", "1,1,0,8,80,0,0,0", "undeclared", [], True)
            run_case("si_bad", "service-imports", "1,1,0,8,80,0,0,0", "undeclared", ["--bad"], False)

            # 3. storage-capacity: positive + restarted provider negative
            run_case("cap_ok", "storage-capacity", "1,1,0,8,80,0,0,0", "", [], True)
            run_case("cap_bad", "storage-capacity", "1,1,0,8,80,0,0,0", "", ["--bad"], False)

            # 4. omega-ui: positive + failed reopen negative
            o_ui = run_case("ui_ok", "omega-ui", "1,1,0,8,80,0,0,0", "", [], True)
            self.assertTrue((o_ui / "cold-dark.png").is_file())
            self.assertTrue((o_ui / "cold-ui.png").is_file())
            run_case("ui_bad", "omega-ui", "1,1,0,8,80,0,0,0", "", ["--bad"], False)

    def test_desktop_runner_nested_workloads_end_to_end(self) -> None:
        """Pure-Omega desktop-runner drives split, nested-desktop, and soak (with desktop-soak) with positive/negative twins."""
        import textwrap
        import omega_tool

        tool = omega_tool.ensure_native_tool("desktop-runner")
        soak_tool = omega_tool.ensure_native_tool("desktop-soak")
        repo = pathlib.Path(__file__).resolve().parents[2]
        font_hex = repo / "source/platform/libraries/bitmap-font/font.hex"

        mock_nested = textwrap.dedent("""\
            import json, pathlib, socket, sys
            args = sys.argv[1:]
            port = int(args[args.index("-qmp") + 1].split(":")[2].split(",")[0])
            font = pathlib.Path(args[args.index("--font-hex") + 1]).read_text(encoding="utf-8").splitlines()
            mode = args[args.index("--mode") + 1]
            bad = "--bad" in args
            fresh = "--fresh" in args
            sp = pathlib.Path("serial.log")
            sp.write_text(
                "Cathedral kernel: starting supplied initial program\\n"
                "Cathedral: object storage ready\\n"
                "Cathedral input: shared source connection ready\\n"
                "Cathedral matrix: shared display connection ready\\n"
                "Cathedral matrix: shared storage connection ready\\n"
                "Cathedral input: absolute pointer ready\\n"
                "Cathedral desktop: ready; choose a user\\n",
                encoding="utf-8",
            )
            stage = "picker_new" if fresh else "picker"
            cx, cy = 0, 0
            split_open = False
            nested_state = "none"  # none | picker_new | picker_u1 | desktop | notes | colors
            note_txt = ""
            note_dirty = False
            outer_app = "none"
            soak_cycle = 0
            def draw_text(buf, lx, ly, txt):
                rgb = bytes.fromhex("ffffff")
                for i, ch in enumerate(txt):
                    for r, bits in enumerate(bytes.fromhex(font[ord(ch) - 32])):
                        for c in range(5):
                            if bits & (1 << (4 - c)):
                                for dy in range(2):
                                    for dx in range(2):
                                        o = ((ly + r * 2 + dy) * 1024 + (lx + i * 12 + c * 2 + dx)) * 3
                                        buf[o:o + 3] = rgb
            def render(p):
                buf = bytearray(bytes.fromhex("101827") * (1024 * 768))
                def put(x, y, h):
                    o = (y * 1024 + x) * 3; buf[o:o + 3] = bytes.fromhex(h)
                if stage == "picker_new":
                    draw_text(buf, 448 + (128 - 8 * 12) // 2, 336 + 76, "NEW USER")
                elif stage == "picker":
                    draw_text(buf, 372 + (128 - 6 * 12) // 2, 336 + 76, "USER 1")
                    draw_text(buf, 524 + (128 - 8 * 12) // 2, 336 + 76, "NEW USER")
                else:
                    put(32, 712, "d6e5ef")
                    if mode == "split":
                        if split_open:
                            put(8 + 5, 40 + 10, "27664a"); draw_text(buf, 8 + 10, 40 + 20, "ax")
                            put(518 + 5, 40 + 10, "27664a"); draw_text(buf, 518 + 10, 40 + 20, "by")
                    elif mode in ("nested-desktop", "soak"):
                        # depth 1 viewport: x=8, w=1008, h=664, top=8+(664-96)//2=292
                        if outer_app == "notes":
                            put(13, 18, "27664a")
                        elif outer_app == "colors":
                            put(13, 18, "315ca8"); put(40, 50, "e5e7eb")
                        elif nested_state == "picker_new":
                            left_new = 8 + (1008 - 128) // 2
                            draw_text(buf, left_new + 16, 292 + 76, "NEW USER")
                        elif nested_state == "picker_u1":
                            left_u1 = 8 + (1008 - 280) // 2
                            draw_text(buf, left_u1 + 28, 292 + 76, "USER 1")
                        elif nested_state in ("desktop", "notes", "colors"):
                            put(8 + 148, 8 + 664 - 48, "c7a2ed")
                            draw_text(buf, 8 + 1008 - 150, 8 + 664 - 32, "SETTINGS")
                            if nested_state == "notes":
                                put(8 + 13, 8 + 18, "9b7028" if note_dirty else "27664a")
                                draw_text(buf, 8 + 18, 8 + 28, note_txt)
                            elif nested_state == "colors":
                                put(8 + 13, 8 + 18, "d18b35"); put(8 + 40, 8 + 50, "e5e7eb")
                pathlib.Path(p).write_bytes(b"P6\\n1024 768\\n255\\n" + bytes(buf))
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                f = s.makefile("rwb", buffering=0)
                f.write(b'{"QMP": {"version": {"qemu": {"major": 8}}}}\\n')
                for raw in f:
                    m = json.loads(raw.decode()); c = m.get("execute")
                    if c == "query-mice":
                        f.write(b'{"return": [{"current": true, "absolute": true}]}\\n')
                        continue
                    elif c == "screendump":
                        render(m["arguments"]["filename"])
                    elif c == "input-send-event":
                        for e in m["arguments"]["events"]:
                            t, d = e["type"], e["data"]
                            if t == "abs":
                                if d["axis"] == "x": cx = round(d["value"] * 1023 / 32767)
                                else: cy = round(d["value"] * 767 / 32767)
                            elif t == "btn" and d["down"]:
                                if stage == "picker_new":
                                    stage = "picker"
                                elif stage == "picker":
                                    stage = "workspace"
                                    with sp.open("a") as sf:
                                        sf.write(
                                            "Cathedral desktop: picker stopped; loading user launcher\\n"
                                            "Cathedral desktop: user matrix furnished\\n"
                                            "Cathedral matrix: shared parent interaction ready\\n"
                                            "Cathedral matrix: shared parent storage ready\\n"
                                            "Cathedral matrix: brokered startup and input wake ready\\n"
                                            "Cathedral desktop: shared storage control established\\n"
                                            "Cathedral desktop: shared root control ready\\n"
                                            "Cathedral desktop: shared bootstrap display ready\\n"
                                            "Cathedral desktop: shared input control ready\\n"
                                            "Cathedral input: shared source authority checked\\n"
                                            "Cathedral input: startup control retired\\n"
                                            "Cathedral background: shared interaction ready; storage denied\\n"
                                            + "Cathedral matrix: shared child control ready\\n" * 4
                                            + "Cathedral matrix: shared owner control ready\\n" * 3
                                            + "Cathedral matrix: brokered startup and input wake ready\\n" * 2
                                        )
                                elif mode == "split":
                                    if cy > 680 and 130 <= cx <= 180:
                                        split_open = True
                                        with sp.open("a") as sf:
                                            sf.write(
                                                "Cathedral Split: two Notes admitted with separate persistent realms\\n"
                                                "Cathedral Split: shared parent storage ready\\n"
                                                "Cathedral Split: shared interaction broker ready\\n"
                                                + ("Cathedral Split: shared child control ready\\n" * (1 if bad else 2))
                                            )
                                    elif cx > 980 and cy < 40:
                                        split_open = False
                                elif mode == "nested-desktop":
                                    if cy > 680 and 190 <= cx <= 230:
                                        nested_state = "picker_u1"
                                    elif nested_state == "picker_u1" and 300 <= cy <= 400:
                                        nested_state = "desktop"
                                    elif nested_state == "desktop" and 600 <= cy <= 640 and cx < 70:
                                        nested_state = "notes"; note_txt = "deep"; note_dirty = False
                                    elif nested_state == "desktop" and 600 <= cy <= 640 and 70 <= cx <= 130:
                                        nested_state = "colors"
                                    elif nested_state in ("notes", "colors") and cx > 970 and cy < 40:
                                        nested_state = "desktop"
                                    elif cy > 680 and 410 <= cx <= 460:
                                        nested_state = "none"; outer_app = "none"
                                    elif cy > 680 and cx < 70:
                                        outer_app = "notes"
                                    elif cy > 680 and 70 <= cx <= 120:
                                        outer_app = "colors"
                                    elif outer_app in ("notes", "colors") and cx > 980 and cy < 40:
                                        outer_app = "none"
                                elif mode == "soak":
                                    if cy > 680 and 190 <= cx <= 230:
                                        soak_cycle += 1
                                        nested_state = "picker_new" if soak_cycle == 1 else "picker_u1"
                                    elif nested_state == "picker_new" and 300 <= cy <= 400:
                                        nested_state = "picker_u1"
                                    elif nested_state == "picker_u1" and 300 <= cy <= 400:
                                        nested_state = "desktop"
                                    elif nested_state == "desktop" and 600 <= cy <= 640 and cx < 70:
                                        nested_state = "notes"; note_dirty = False
                                    elif nested_state == "notes" and cx > 970 and cy < 40:
                                        nested_state = "desktop"
                                    elif cy > 680 and 410 <= cx <= 460:
                                        nested_state = "none"
                                        drift = 99 if (bad and soak_cycle >= 2) else 40
                                        with sp.open("a") as sf:
                                            sf.write(
                                                "Cathedral objects heap: committed live=50000 peak=60000 largest=4096 failures=0 capacity=200000 pages=200 frames=400\\n"
                                                f"STORAGE_TRACE matrix-reclaimed 1 {drift} 64 420 26\\n"
                                                "STORAGE_TRACE shell-account 12 40 300 26\\n"
                                            )
                                    elif cy > 680 and cx < 70 and nested_state == "none":
                                        outer_app = "notes"
                                    elif outer_app == "notes" and cx > 980 and cy < 40:
                                        outer_app = "none"
                            elif t == "key" and d["down"] and mode == "soak" and nested_state == "notes":
                                k = d["key"]["data"]
                                if k == "backspace":
                                    note_txt = note_txt[:-1]; note_dirty = True
                                elif k == "f1":
                                    note_dirty = False
                                elif len(k) == 1:
                                    note_txt += k; note_dirty = True
                    f.write(b'{"return": {}}\\n')
                    if c == "quit": break
        """)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            sc = root / "mock_nested.py"
            sc.write_text(mock_nested, encoding="utf-8")

            def run_case(name: str, workload: str, helper: str, flags: str, arg1: str, extra: list[str], expect_ok: bool) -> pathlib.Path:
                out = root / name
                out.mkdir()
                res = subprocess.run(
                    [str(tool), "--run", str(out), "15000", str(font_hex), helper, workload, f"{flags}|{arg1}|", "--",
                     sys.executable, str(sc), "--font-hex", str(font_hex), "--mode", workload, *extra],
                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                )
                if expect_ok:
                    self.assertEqual(res.returncode, 0, f"{name} failed:\n{res.stdout}\n{res.stderr}")
                else:
                    self.assertNotEqual(res.returncode, 0, f"{name} unexpectedly passed")
                return out

            # 1. split (resumed=1): positive + missing child-control count negative
            run_case("split_ok", "split", "-", "1,1,0,8,80,0,0,0", "", [], True)
            run_case("split_bad", "split", "-", "1,1,0,8,80,0,0,0", "", ["--bad"], False)

            # 2. nested-desktop (reboot=1, depth=1): positive + invalid depth negative
            o_nd = run_case("nd_ok", "nested-desktop", "-", "1,1,0,8,80,0,0,1", "1", [], True)
            self.assertTrue((o_nd / "1-nested-desktops.png").is_file())
            run_case("nd_bad_depth", "nested-desktop", "-", "1,1,0,8,80,0,0,1", "5", [], False)

            # 3. soak (2 cycles, depth=1): positive with real desktop-soak + resume + accounting drift negative
            o_sk1 = run_case("soak_b1", "soak", str(soak_tool), "0,1,0,8,80,0,0,1", "2,1,0", ["--fresh"], True)
            res_r = subprocess.run([str(soak_tool), "resume", str(o_sk1 / "soak-boot-1.json")],
                                   stdin=subprocess.DEVNULL, check=True, capture_output=True, text=True)
            info = json.loads(res_r.stdout)
            self.assertEqual((info["cycles_before"], info["last_token"]), (2, "c2"))
            run_case("soak_drift", "soak", str(soak_tool), "0,1,0,8,80,0,0,1", "2,1,0", ["--fresh", "--bad"], False)


if __name__ == "__main__":
    unittest.main()
