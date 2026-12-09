"""Unit tests for the pure-Omega `desktop-composition` host tool and pressure transforms."""

from __future__ import annotations

import copy
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import omega_tool  # noqa: E402
import run as harness  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[2]
PROFILES = pathlib.Path(__file__).resolve().parent / "profiles"


class DesktopCompositionTests(unittest.TestCase):
    def test_self_test_and_check_stock(self) -> None:
        tool = omega_tool.ensure_native_tool("desktop-composition")
        res = subprocess.run(
            [str(tool), "--self-test"],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
        )
        self.assertIn("self-test passed (7/7)", res.stdout)

        stock = REPO / "source/distribution/profile.json"
        res_stock = subprocess.run(
            [str(tool), "--check-stock", str(stock.resolve())],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
        )
        self.assertIn("defaults to Omega matrix", res_stock.stdout)

    def test_apply_pressure_matrix_desktop_matches_contract(self) -> None:
        src = PROFILES / "matrix-desktop.json"
        expected = copy.deepcopy(json.loads(src.read_text(encoding="utf-8")))
        expected["startup"]["dynamic_tasks"] = 4
        expected["startup"]["executables"].append({
            "package": "cathedral-desktop",
            "entry": "distribution/desktop/lab/spinner/native/main.omg",
            "target": "x86_64-unknown-none",
            "argument": 3,
        })
        with tempfile.TemporaryDirectory() as td:
            actual = harness.apply_pressure_profile(pathlib.Path(td), "matrix-desktop", src)
        self.assertEqual(actual, expected)

    def test_apply_pressure_session_matches_contract(self) -> None:
        src = PROFILES / "session.json"
        expected = copy.deepcopy(json.loads(src.read_text(encoding="utf-8")))
        for prog in (expected["startup"]["initial"], expected["startup"]["launches"][0]):
            for field in ("private_pages", "shared_pages", "ipc_channels"):
                prog[field] += 1
        expected["startup"]["launches"].append({
            "package": "cathedral-compositor-lab",
            "entry": "distribution/lab/compositor/native/main.omg",
            "target": "x86_64-unknown-none",
            "clock": True,
            "argument": 4,
            "private_pages": 514,
            "shared_pages": 2,
            "ipc_channels": 2,
        })
        expected["startup"]["links"].append([6, 1])
        with tempfile.TemporaryDirectory() as td:
            actual = harness.apply_pressure_profile(pathlib.Path(td), "session", src)
        self.assertEqual(actual, expected)

    def test_apply_pressure_refuses_invalid_mode_or_missing_fields(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            with self.assertRaisesRegex(ValueError, "requires a session or matrix-desktop profile"):
                harness.apply_pressure_profile(root, "compositor", PROFILES / "session.json")
            bad_profile = root / "bad.json"
            bad_profile.write_text('{"name": "bad", "startup": {"initial": {}}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid pressure profile JSON"):
                harness.apply_pressure_profile(root, "session", bad_profile)


if __name__ == "__main__":
    unittest.main()
