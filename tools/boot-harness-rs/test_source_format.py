"""Unit tests for changed-file Omega source formatting in Cathedral."""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

import source_format


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", *args],
        cwd=repo,
        check=True,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )


class SourceFormatChangedFilesTests(unittest.TestCase):
    def _init_repo(self, root: Path) -> None:
        (root / "source/kernel").mkdir(parents=True)
        (root / "source/kernel/untouched.omg").write_text("machine a() {}\n", encoding="utf-8")
        (root / "source/kernel/edited.omg").write_text("machine b() {}\n", encoding="utf-8")
        (root / "tools").mkdir(parents=True)
        (root / "tools/other.omg").write_text("machine c() {}\n", encoding="utf-8")
        _git(root, "init", "-q")
        _git(root, "add", ".")
        _git(
            root,
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "baseline",
            "--no-gpg-sign",
        )

    def test_selects_only_edited_and_added_source_omg_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            self._init_repo(root)

            self.assertEqual(source_format.changed_omega_files(root, base="HEAD"), [])

            # Modify one source file, add one new source file, modify a non-source file,
            # and add a fixture file; only the two production `source/` files should match.
            (root / "source/kernel/edited.omg").write_text("machine b() -> bool { true }\n", encoding="utf-8")
            (root / "source/kernel/added.omg").write_text("machine d() {}\n", encoding="utf-8")
            (root / "tools/other.omg").write_text("machine c() -> bool { false }\n", encoding="utf-8")
            fixture = root / "source/kernel/tests/fixtures/bad.omg"
            fixture.parent.mkdir(parents=True)
            fixture.write_text("machine broken( {\n", encoding="utf-8")

            found = source_format.changed_omega_files(root, base="HEAD")
            self.assertEqual(
                found,
                [
                    root / "source/kernel/added.omg",
                    root / "source/kernel/edited.omg",
                ],
            )

    def test_run_format_invokes_omega_source_format_on_changed_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            self._init_repo(root)
            edited = root / "source/kernel/edited.omg"
            edited.write_text("machine b() -> bool { true }\n", encoding="utf-8")

            real_run = subprocess.run
            omega_calls = []

            def selective_run(cmd, *args, **kwargs):
                if cmd and cmd[0] == "/fake/omega":
                    omega_calls.append((cmd, kwargs))
                    return MagicMock(returncode=0)
                return real_run(cmd, *args, **kwargs)

            with patch.object(source_format.omega_tool, "find_compiler", return_value="/fake/omega"), \
                    patch.object(source_format.subprocess, "run", side_effect=selective_run):
                rc = source_format.run_format(root, check=True, base="HEAD")
                self.assertEqual(rc, 0)
                self.assertEqual(
                    omega_calls,
                    [
                        (
                            ["/fake/omega", "source", "format", "--check", "--", str(edited)],
                            {"cwd": root, "stdin": subprocess.DEVNULL},
                        )
                    ],
                )

    def test_run_format_is_noop_when_no_source_omg_files_edited(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            self._init_repo(root)

            with patch.object(source_format.omega_tool, "find_compiler") as find_mock:
                rc = source_format.run_format(root, check=True, base="HEAD")
                self.assertEqual(rc, 0)
                find_mock.assert_not_called()


if __name__ == "__main__":
    unittest.main()
