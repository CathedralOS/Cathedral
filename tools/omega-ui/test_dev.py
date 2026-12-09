"""Reject incorrect pixels and unavailable reference execution."""
import os
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import dev
from dev import verify_bitmap_pair, verify_overlay_background, verify_reference_execution


def bitmap(pixels, bits=32, width=2, height=1):
    header = bytearray(54)
    header[:2] = b"BM"
    struct.pack_into("<I", header, 2, 54 + len(pixels))
    struct.pack_into("<I", header, 10, 54)
    struct.pack_into("<IiiHH", header, 14, 40, width, height, 1, bits)
    return bytes(header) + pixels


class DevelopmentOracleTests(unittest.TestCase):
    def test_review_uses_the_shared_compiler_and_checked_in_project(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compiler = root / 'omega'
            compiler.write_bytes(b'compiler')
            profile = {'schema': 'omega-compiler-build-profile-v1', 'opt_level': '3'}
            with patch('dev.ROOT', root), patch('dev.select_compiler', return_value=compiler) as select, \
                    patch('dev.compiler_cli.identify', return_value=dev.compiler_cli.CompilerCLI(profile, ('update',), False)), \
                    patch('dev.run') as run, \
                    patch('sys.argv', ['dev.py', 'review', '--project', 'headless_test']):
                dev.main()
            select.assert_called_once_with(None)
            self.assertEqual(dev.PROJECTS['headless_test'], dev.LIBRARY / 'tests/headless')
            run.assert_any_call([compiler, 'update'], cwd=dev.PROJECTS['headless_test'])
            self.assertTrue((root / 'build/omega-ui/compiler.json').is_file())

    def test_current_compiler_runs_both_the_interpreter_and_the_built_program(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compiler = root / 'omega'
            compiler.write_bytes(b'compiler')
            cli = dev.compiler_cli.CompilerCLI({'version': 'current'}, ('packages', 'update'), True)
            with patch('dev.ROOT', root), patch('dev.select_compiler', return_value=compiler), \
                    patch('dev.compiler_cli.identify', return_value=cli), \
                    patch('dev.run', return_value=subprocess.CompletedProcess([], 0, 'Psi exit 0\n')) as run, \
                    patch('sys.argv', ['dev.py', 'test']):
                dev.main()
                calls = [call.args[0] for call in run.call_args_list]
                self.assertEqual(calls[0], [compiler, 'run', '--psi-work-budget', '200000000', 'build.omg'])
                project = dev.PROJECTS['headless_test']
                native = Path(calls[1][3])
                self.assertEqual(calls[1], [compiler, 'build', '--build-dir', str(native), str(project / 'build.omg')])
                self.assertEqual(calls[2], [native / ('omega-program.exe' if os.name == 'nt' else 'omega-program')])
                run.reset_mock()
                run.return_value = subprocess.CompletedProcess([], 0, 'Psi declined\n')
                with self.assertRaisesRegex(ValueError, 'requires successful Psi'):
                    dev.main()
                self.assertEqual(run.call_count, 1)

    def test_reference_decline_cannot_pass_as_dual_execution(self):
        verify_reference_execution("PASS: library\nnative exit 0\ninterp exit: 0\n")
        for output in ("native exit 0\ninterp: DECLINED (fuel allowance)\n", "native exit 0\n"):
            with self.subTest(output=output), self.assertRaisesRegex(ValueError, "Terminal reference"):
                verify_reference_execution(output)

    def test_visible_pixel_change_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            direct, reference = Path(temporary) / "direct.bmp", Path(temporary) / "full.bmp"
            direct.write_bytes(bitmap(bytes([1, 2, 3, 0, 4, 5, 6, 0])))
            reference.write_bytes(bitmap(bytes([1, 2, 3, 255, 4, 5, 6, 255])))
            verify_bitmap_pair(direct, reference, (2, 1))
            reference.write_bytes(bitmap(bytes([1, 2, 3, 0, 4, 9, 6, 0])))
            with self.assertRaisesRegex(ValueError, "repaint mismatch"):
                verify_bitmap_pair(direct, reference, (2, 1))
            spaced = Path(temporary) / "dir with spaces"
            spaced.mkdir()
            other = spaced / "same pixels.bmp"
            other.write_bytes(direct.read_bytes())
            verify_bitmap_pair(direct, other, (2, 1))

    def test_overlay_preserves_pixels_outside_its_bounds(self):
        with tempfile.TemporaryDirectory() as temporary:
            background, overlay = Path(temporary) / "page.bmp", Path(temporary) / "menu.bmp"
            pixels = bytes(36)
            changed = bytearray(pixels)
            changed[16] = 200
            background.write_bytes(bitmap(pixels, width=3, height=3))
            overlay.write_bytes(bitmap(changed, width=3, height=3))
            verify_overlay_background(background, overlay, (1, 1, 2, 2))
            changed[0] = 100
            overlay.write_bytes(bitmap(changed, width=3, height=3))
            with self.assertRaisesRegex(ValueError, "background outside"):
                verify_overlay_background(background, overlay, (1, 1, 2, 2))

    def test_wrong_pixel_format_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            image = Path(temporary) / "wrong.bmp"
            image.write_bytes(bitmap(bytes(8), bits=24))
            with self.assertRaisesRegex(ValueError, "32-bit BI_RGB"):
                verify_bitmap_pair(image, image, (2, 1))

    def test_snapshot_pairs_from_pure_omega_verify_bmp(self):
        pairs = dev.snapshot_pairs()
        self.assertEqual(len(pairs), 48)
        self.assertEqual(pairs[0], ("damage_direct_00.bmp", "damage_upload_00.bmp", (1440, 945)))
        self.assertEqual(pairs[17], ("snapshot_4k_direct.bmp", "snapshot_4k_upload.bmp", (3840, 2160)))
        self.assertIn(("search_4_fast_2.bmp", "search_4_slow_2.bmp", (3840, 2160)), pairs)
        self.assertEqual(pairs[-1], ("fallback_4_good.bmp", "fallback_4_test.bmp", (3840, 2160)))


if __name__ == "__main__":
    unittest.main()
