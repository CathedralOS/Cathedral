"""Unit and differential tests for the pure-Omega `omega-kernel` host tool."""

from __future__ import annotations

import pathlib
import platform
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import omega_kernel  # noqa: E402
import omega_tool  # noqa: E402


def _synthetic_psi(vocab: int, fp: bytes, op_id: int) -> bytes:
    """Build a >140 KiB synthetic terminal.psi where both matches cross 64 KiB boundaries."""
    prefix = b"trait-application(declaration(nominal\\("
    suffix = b"BootstrapInterruptRegistrar\\)\\)),arguments(),lifetimes())"
    buf = bytearray(b"\x33" * 140_000)

    # Registration straddling 65536 bytes.
    app_start = 65510
    struct.pack_into("<QQ", buf, app_start - 52, 0xCAFEBABE00000001, op_id)
    buf[app_start : app_start + len(prefix)] = prefix
    s_off = app_start + len(prefix) + 25
    buf[s_off : s_off + len(suffix)] = suffix

    # Earlier decoy PSIOPT\0\0 plus the true last PSIOPT\0\0 straddling 131072 bytes.
    buf[1000:1008] = b"PSIOPT\x00\x00"
    struct.pack_into("<H", buf, 1016, 0x9999)
    opt_idx = 131068
    buf[opt_idx : opt_idx + 8] = b"PSIOPT\x00\x00"
    struct.pack_into("<H", buf, opt_idx + 16, vocab)
    buf[opt_idx + 18 : opt_idx + 50] = fp
    return bytes(buf)


class OmegaKernelToolTests(unittest.TestCase):
    @unittest.skipUnless(platform.system() in ("Linux", "Darwin"), "native omega-kernel binds Linux and macOS targets")
    def test_self_test(self) -> None:
        tool = omega_tool.ensure_native_tool("omega-kernel")
        res = subprocess.run(
            [str(tool), "--self-test"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("self-test ok", res.stdout)

    def test_synthesize_matches_reference_across_window_boundaries(self) -> None:
        vocab = 0x0042
        fp = bytes((i * 7 + 3) & 0xFF for i in range(32))
        op_id = 0x1122334455667788
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            psi_path = tmp / "terminal.psi"
            psi_path.write_bytes(_synthetic_psi(vocab, fp, op_id))
            boot_rec = tmp / "bootstrap.rec"
            deliv_rec = tmp / "delivery.rec"

            omega_kernel.synthesize_records(psi_path, boot_rec, deliv_rec)

            expected_boot = omega_kernel.encode_omginst1(0, vocab, fp, 1, op_id)
            expected_deliv = omega_kernel.encode_omginst1(1, vocab, fp, 1, op_id)
            self.assertEqual(boot_rec.read_bytes(), expected_boot)
            self.assertEqual(deliv_rec.read_bytes(), expected_deliv)

    def test_synthesize_rejects_missing_headers(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            bad = tmp / "bad.psi"
            bad.write_bytes(b"not a terminal psi file")
            with self.assertRaises(RuntimeError):
                omega_kernel.synthesize_records(bad, tmp / "b.rec", tmp / "d.rec")

    @unittest.skipUnless(platform.system() in ("Linux", "Darwin"), "native omega-kernel binds Linux and macOS targets")
    def test_build_mode_drives_compiler_steps_and_reports_failure(self) -> None:
        tool = omega_tool.ensure_native_tool("omega-kernel")
        vocab = 7
        fp = bytes((i * 11 + 5) & 0xFF for i in range(32))
        op_id = 0x0102030405060708
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            psi_src = tmp / "fixture.psi"
            psi_src.write_bytes(_synthetic_psi(vocab, fp, op_id))

            work = tmp / "work"
            (work / "out").mkdir(parents=True)
            log_file = tmp / "mock.log"
            mock = tmp / "mock_omega.sh"
            mock.write_text(
                f"#!/bin/sh\n"
                f"echo \"LIB=$OMEGA_LIBRARY_ROOT ARGS=$*\" >> \"{log_file}\"\n"
                f"if [ \"$1\" = \"--emit-psi\" ]; then cp \"{psi_src}\" \"$2\"; exit 0; fi\n"
                f"if [ \"$1\" = \"build\" ]; then mkdir -p \"$7\"; printf 'OK' > \"$7/omega-program.exe\"; exit 0; fi\n"
                f"exit 9\n",
                encoding="utf-8",
            )
            mock.chmod(0o755)

            res = subprocess.run(
                [str(tool), "--build", str(mock), str(tmp), str(work), "/mock/omega/lib"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(
                (work / "bootstrap.rec").read_bytes(),
                omega_kernel.encode_omginst1(0, vocab, fp, 1, op_id),
            )
            self.assertEqual(
                (work / "delivery.rec").read_bytes(),
                omega_kernel.encode_omginst1(1, vocab, fp, 1, op_id),
            )
            self.assertEqual((work / "out/omega-program.exe").read_bytes(), b"OK")
            log_txt = log_file.read_text(encoding="utf-8")
            self.assertIn("LIB=/mock/omega/lib", log_txt)
            self.assertIn("--bootstrap-assumptions", log_txt)

            # Negative twin: failing compiler step must propagate non-zero exit.
            fail_mock = tmp / "fail_omega.sh"
            fail_mock.write_text("#!/bin/sh\nexit 42\n", encoding="utf-8")
            fail_mock.chmod(0o755)
            bad_res = subprocess.run(
                [str(tool), "--build", str(fail_mock), str(tmp), str(work), "/mock/omega/lib"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(bad_res.returncode, 0)


if __name__ == "__main__":
    unittest.main()
