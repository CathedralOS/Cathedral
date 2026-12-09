"""Unit tests for shared ../Omega compiler discovery (no PATH fallback)."""

import os
from pathlib import Path
import platform
import tempfile
import unittest
from unittest.mock import patch

import omega_tool


class OmegaToolCompilerDiscoveryTests(unittest.TestCase):
    def _exe(self) -> str:
        return "omega.exe" if platform.system() == "Windows" else "omega"

    def test_prefers_sibling_omega_release_binary_and_library_root(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            cathedral = root / "Cathedral"
            cathedral.mkdir()
            omega_repo = root / "Omega"
            rel_bin = omega_repo / "target/release" / self._exe()
            rel_bin.parent.mkdir(parents=True)
            rel_bin.write_bytes(b"omega")
            lib_dir = omega_repo / "source/library"
            lib_dir.mkdir(parents=True)

            with patch.object(omega_tool, "REPO", cathedral), \
                    patch.dict(os.environ, {}, clear=True), \
                    patch("shutil.which", return_value=str(root / "installed/omega")):
                found = omega_tool.find_compiler()
                self.assertEqual(Path(found), rel_bin)
                self.assertEqual(Path(omega_tool.library_root(found)), lib_dir)

    def test_worktree_resolves_main_checkout_sibling_omega(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            main_cathedral = root / "Cathedral"
            wt = main_cathedral / ".agents/worktree/demo"
            wt.mkdir(parents=True)
            wt_gitdir = main_cathedral / ".git/worktrees/demo"
            wt_gitdir.mkdir(parents=True)
            (wt / ".git").write_text(f"gitdir: {wt_gitdir}\n", encoding="utf-8")

            omega_repo = root / "Omega"
            rel_bin = omega_repo / "target/release" / self._exe()
            rel_bin.parent.mkdir(parents=True)
            rel_bin.write_bytes(b"omega")

            with patch.object(omega_tool, "REPO", wt), \
                    patch.dict(os.environ, {}, clear=True):
                self.assertEqual(omega_tool.default_omega_repo(wt), omega_repo)
                self.assertEqual(Path(omega_tool.find_compiler()), rel_bin)

    def test_refuses_installed_path_and_stale_local_cache_when_sibling_missing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            cathedral = root / "Cathedral"
            stale = cathedral / "build/omega-user/compiler" / self._exe()
            stale.parent.mkdir(parents=True)
            stale.write_bytes(b"stale")
            installed = root / "installed" / self._exe()
            installed.parent.mkdir(parents=True)
            installed.write_bytes(b"installed")

            with patch.object(omega_tool, "REPO", cathedral), \
                    patch.dict(os.environ, {}, clear=True), \
                    patch("shutil.which", return_value=str(installed)):
                with self.assertRaisesRegex(RuntimeError, "No Omega release compiler found"):
                    omega_tool.find_compiler()

    def test_explicit_env_override_wins_and_missing_env_path_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            custom = root / self._exe()
            custom.write_bytes(b"custom")
            with patch.dict(os.environ, {"OMEGA_BIN": str(custom)}, clear=True):
                self.assertEqual(Path(omega_tool.find_compiler()), custom)
            with patch.dict(os.environ, {"OMEGA_BIN": str(root / "missing")}, clear=True):
                with self.assertRaisesRegex(RuntimeError, "OMEGA_BIN does not point to a compiler binary"):
                    omega_tool.find_compiler()


if __name__ == "__main__":
    unittest.main()
