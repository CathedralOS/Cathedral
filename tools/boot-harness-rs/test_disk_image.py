"""Unit tests for the pure-Omega `disk-image` host tool."""

from __future__ import annotations

import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import disk_image  # noqa: E402
import omega_tool  # noqa: E402


class DiskImageToolTests(unittest.TestCase):
    def test_self_test(self) -> None:
        tool = omega_tool.ensure_native_tool("disk-image")
        res = subprocess.run(
            [str(tool), "--self-test"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("self-test ok", res.stdout)

    def test_create_reuse_and_reset_disposable_image(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            img = pathlib.Path(td) / "nested" / "test-storage.raw"
            disk_image.prepare(img)
            self.assertEqual(img.stat().st_size, disk_image.SIZE)
            self.assertEqual(img.read_bytes()[:64], b"\x00" * 64)

            # Mutate first byte; prepare(reset=False) must preserve existing valid 4 MiB image.
            with img.open("r+b") as handle:
                handle.write(b"\x5A")
            disk_image.prepare(img, reset=False)
            self.assertEqual(img.read_bytes()[:1], b"\x5A")

            # prepare(reset=True) on disposable test-storage.raw must zero the image.
            disk_image.prepare(img, reset=True)
            self.assertEqual(img.stat().st_size, disk_image.SIZE)
            self.assertEqual(img.read_bytes()[:1], b"\x00")

    def test_rejects_unsafe_reset_symlink_directory_and_wrong_size(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            tmp = pathlib.Path(td)

            # Refuses to reset non-disposable filename.
            other = tmp / "user-data.raw"
            with self.assertRaisesRegex(RuntimeError, "test-storage.raw"):
                disk_image.prepare(other, reset=True)

            # Refuses symlinks.
            real = tmp / "real.raw"
            real.write_bytes(b"\x00" * disk_image.SIZE)
            link = tmp / "test-storage.raw"
            link.symlink_to(real)
            with self.assertRaisesRegex(RuntimeError, "symlink"):
                disk_image.prepare(link)

            # Refuses non-regular files (directories).
            as_dir = tmp / "dir-image.raw"
            as_dir.mkdir()
            with self.assertRaisesRegex(RuntimeError, "regular file"):
                disk_image.prepare(as_dir)

            # Refuses wrong-sized existing file when reset=False.
            wrong = tmp / "wrong-size.raw"
            wrong.write_bytes(b"\x00" * 1024)
            with self.assertRaisesRegex(RuntimeError, "4194304"):
                disk_image.prepare(wrong)


if __name__ == "__main__":
    unittest.main()
