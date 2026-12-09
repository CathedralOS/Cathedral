"""Unit and differential tests for the pure-Omega `omega-kernel` host tool."""

from __future__ import annotations

import hashlib
import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import omega_kernel  # noqa: E402
import omega_tool  # noqa: E402

_PROFILE_UEFI_X64 = 5
_ENV_DESC = b"QEMU 8.2.2 q35 -cpu Haswell -m 256M -smp 1 TCG with OVMF.fd\n"


def _reference_encode_omginst1(
    condition: int, vocab: int, fp: bytes, entry_id: int, install_op: int
) -> bytes:
    """Reference test oracle for OMGINST1 binary record layout."""
    env_sha = hashlib.sha256(_ENV_DESC).digest()
    out = bytearray(b"OMGINST1") + struct.pack("<QBH", 1, condition, vocab) + fp
    out += struct.pack("<HQQB", _PROFILE_UEFI_X64, entry_id, install_op, 0)
    if condition == 1:
        out += struct.pack("<B", 0)
    out += env_sha
    for text in (b"source/kernel/boot/uefi/build.omg", b"Cathedral pure-Omega UEFI kernel build"):
        out += struct.pack("<Q", len(text)) + text
    return bytes(out)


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

            expected_boot = _reference_encode_omginst1(0, vocab, fp, 1, op_id)
            expected_deliv = _reference_encode_omginst1(1, vocab, fp, 1, op_id)
            self.assertEqual(boot_rec.read_bytes(), expected_boot)
            self.assertEqual(deliv_rec.read_bytes(), expected_deliv)

    def test_synthesize_rejects_missing_headers(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)
            bad = tmp / "bad.psi"
            bad.write_bytes(b"not a terminal psi file")
            with self.assertRaises(RuntimeError):
                omega_kernel.synthesize_records(bad, tmp / "b.rec", tmp / "d.rec")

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
                _reference_encode_omginst1(0, vocab, fp, 1, op_id),
            )
            self.assertEqual(
                (work / "delivery.rec").read_bytes(),
                _reference_encode_omginst1(1, vocab, fp, 1, op_id),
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

    def test_digest_tree_and_sha256_match_hashlib(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            repo = pathlib.Path(td)
            (repo / "src/sub").mkdir(parents=True)
            (repo / "src/b.omg").write_bytes(b"machine b() {}\n")
            (repo / "src/sub/a.omg").write_bytes(b"machine a() {}\n" * 2000)
            (repo / "src/ignore.txt").write_bytes(b"not an omg file")
            spaced = repo / "file with spaces.bin"
            spaced.write_bytes(b"hello pure omega sha256" * 1000)

            self.assertEqual(
                omega_kernel.sha256_file(spaced),
                hashlib.sha256(spaced.read_bytes()).hexdigest(),
            )
            self.assertEqual(
                omega_kernel.sha256_str("@copy=Notes"),
                hashlib.sha256(b"@copy=Notes").hexdigest(),
            )
            expected_tree = hashlib.sha256()
            for p in sorted((repo / "src").rglob("*.omg")):
                expected_tree.update(p.relative_to(repo).as_posix().encode("utf-8"))
                expected_tree.update(b"\0")
                expected_tree.update(p.read_bytes())
                expected_tree.update(b"\0")
            actual_tree = omega_kernel._run_kernel_tool(
                "--digest-tree", repo.resolve(), (repo / "src").resolve()
            )
            self.assertEqual(actual_tree, expected_tree.hexdigest())

            # Verify live source/kernel tree digest matches hashlib bit-for-bit.
            expected_kernel = hashlib.sha256()
            for p in sorted(omega_kernel.KERNEL_SOURCES.rglob("*.omg")):
                expected_kernel.update(p.relative_to(omega_kernel.REPO).as_posix().encode("utf-8"))
                expected_kernel.update(b"\0")
                expected_kernel.update(p.read_bytes())
                expected_kernel.update(b"\0")
            self.assertEqual(omega_kernel.kernel_source_digest(), expected_kernel.hexdigest())


if __name__ == "__main__":
    unittest.main()
