"""Tests for the pure-Omega CATHBND1 v2 bundle packer."""

from __future__ import annotations

import pathlib
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import bundle_v2  # noqa: E402
import omega_tool  # noqa: E402


class BundleV2Test(unittest.TestCase):
    def test_native_self_test(self) -> None:
        tool = omega_tool.ensure_native_tool("bundle-v2")
        res = subprocess.run(
            [str(tool), "--self-test"],
            cwd=omega_tool.REPO,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("self-test ok", res.stdout)

    def test_round_trip_dedup_and_alignment(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            init_elf = d / "init.elf"
            init_elf.write_bytes(b"\x7fELFinit-bytes-12345")  # 19 bytes (odd, pads to 24)
            disp_elf = d / "disp.elf"
            disp_elf.write_bytes(b"\x7fELFdisp" + bytes(range(256)) * 80)  # 20488 bytes
            disp_dup = d / "disp_copy.elf"
            disp_dup.write_bytes(disp_elf.read_bytes())  # identical content, different path
            app_elf = d / "app.elf"
            app_elf.write_bytes(b"\x7fELFapp-7")  # 9 bytes

            env = {
                "UNRELATED_ENV": "ignored",
                "CATHEDRAL_INIT_ELF": str(init_elf),
                "CATHEDRAL_INIT_CLOCK": "1",
                "CATHEDRAL_INIT_PRIVATE_PAGES": "16",
                "CATHEDRAL_INIT_SHARED_PAGES": "8",
                "CATHEDRAL_LAUNCH_COUNT": "3",
                "CATHEDRAL_LAUNCH_0_ELF": str(disp_elf),
                "CATHEDRAL_LAUNCH_0_ARGUMENT": "42",
                "CATHEDRAL_LAUNCH_0_FRAMEBUFFER": "1",
                "CATHEDRAL_LAUNCH_0_KEYBOARD": "1",
                "CATHEDRAL_LAUNCH_0_DISK": "1",
                "CATHEDRAL_LAUNCH_1_ELF": str(disp_dup),
                "CATHEDRAL_LAUNCH_1_ARGUMENT": "99",
                "CATHEDRAL_LAUNCH_2_ELF": str(init_elf),
                "CATHEDRAL_IMAGE_COUNT": "1",
                "CATHEDRAL_IMAGE_0_ELF": str(app_elf),
                "CATHEDRAL_IMAGE_0_ARGUMENT": "7",
                "CATHEDRAL_DYNAMIC_TASKS": "1",
                "CATHEDRAL_CHANNEL_LIMITS": "6,5,4,3,2",
                "CATHEDRAL_CPU_LIMITS": "100,200,300,400,500",
                "CATHEDRAL_LINKS": "0:1,1:2",
            }
            blob = bundle_v2.pack_from_env(env)
            magic, version, payload_size, entry_count = struct.unpack_from("<8s3Q", blob, 0)
            self.assertEqual(magic, b"CATHBND1")
            self.assertEqual(version, 2)
            self.assertEqual(payload_size, len(blob) - 64)
            # 1 comp_record + 3 unique ELFs (init, disp, app) -> 4 entries
            self.assertEqual(entry_count, 4)

            payload = blob[64:]
            entries = [struct.unpack_from("<4Q", payload, i * 32) for i in range(entry_count)]
            for _, off, length, _ in entries:
                self.assertEqual(off % 8, 0)
                self.assertLessEqual(off + length, len(payload))

            comp = payload[entries[0][1] : entries[0][1] + entries[0][2]]
            lc, ec, lnk, dyn = struct.unpack_from("<4Q", comp, 0)
            self.assertEqual((lc, ec, lnk, dyn), (3, 1, 2, 1))

            # Verify deduplicated entry indices: init=1, launch0=2, launch1=2 (dedup!), launch2=1 (dedup!)
            init_rec = struct.unpack_from("<10Q", comp, 64)
            l0_rec = struct.unpack_from("<10Q", comp, 64 + 80)
            l1_rec = struct.unpack_from("<10Q", comp, 64 + 160)
            l2_rec = struct.unpack_from("<10Q", comp, 64 + 240)
            self.assertEqual(init_rec[0], 1)
            self.assertEqual(init_rec[2], 1)  # clock
            self.assertEqual((init_rec[3], init_rec[4], init_rec[5], init_rec[6]), (16, 8, 6, 100))
            self.assertEqual(l0_rec[0], 2)
            self.assertEqual(l0_rec[1], 42)
            self.assertEqual(l0_rec[2], 2 | 4 | 8)  # fb | kbd | disk
            self.assertEqual(l1_rec[0], 2)  # deduplicated against disp_elf!
            self.assertEqual(l2_rec[0], 1)  # deduplicated against init_elf!

            # Verify stored ELF payloads match original bytes exactly
            self.assertEqual(payload[entries[1][1] : entries[1][1] + entries[1][2]], init_elf.read_bytes())
            self.assertEqual(payload[entries[2][1] : entries[2][1] + entries[2][2]], disp_elf.read_bytes())
            self.assertEqual(payload[entries[3][1] : entries[3][1] + entries[3][2]], app_elf.read_bytes())

    def test_negative_twins_refused(self) -> None:
        with self.assertRaises(ValueError):
            bundle_v2.pack_from_env({"CATHEDRAL_LAUNCH_COUNT": "0"})
        with tempfile.TemporaryDirectory() as td:
            e = pathlib.Path(td) / "init.elf"
            e.write_bytes(b"\x7fELF")
            with self.assertRaises(ValueError):
                bundle_v2.pack_from_env({"CATHEDRAL_INIT_ELF": str(e), "CATHEDRAL_INIT_CLOCK": "yes"})
            with self.assertRaises(ValueError):
                bundle_v2.pack_from_env({"CATHEDRAL_INIT_ELF": str(e), "CATHEDRAL_CHANNEL_LIMITS": "4,4"})
            with self.assertRaises(ValueError):
                bundle_v2.pack_from_env({"CATHEDRAL_INIT_ELF": str(pathlib.Path(td) / "missing.elf")})


if __name__ == "__main__":
    unittest.main()
