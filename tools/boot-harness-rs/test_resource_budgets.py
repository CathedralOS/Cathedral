"""Verify the pure-Omega resource-budgets and profile planner CLI and run.py wrappers."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import omega_tool
import run as harness

REPO = Path(__file__).resolve().parents[2]
PROFILES = [REPO / "source/distribution/profile.json"] + sorted((Path(__file__).resolve().parent / "profiles").glob("*.json"))


class ResourceBudgetsProfileTests(unittest.TestCase):
    def test_self_test_passes(self):
        tool = omega_tool.ensure_native_tool("resource-budgets")
        result = subprocess.run(
            [str(tool), "--self-test"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("self-test ok", result.stdout)

    def test_all_checked_in_profiles_plan_cleanly(self):
        self.assertGreaterEqual(len(PROFILES), 20)
        for profile in PROFILES:
            with self.subTest(profile=profile.name):
                composition = json.loads(profile.read_text(encoding="utf-8"))
                startup = composition["startup"]
                env = harness.plan_startup_env(startup)
                self.assertIn("CATHEDRAL_CHANNEL_LIMITS", env)
                self.assertIn("CATHEDRAL_CPU_LIMITS", env)
                self.assertIn("CATHEDRAL_LAUNCH_COUNT", env)
                self.assertIn("CATHEDRAL_IMAGE_COUNT", env)
                ch, cpu = harness.validate_resource_budgets(startup)
                self.assertEqual(env["CATHEDRAL_CHANNEL_LIMITS"], ",".join(map(str, ch)))
                self.assertEqual(env["CATHEDRAL_CPU_LIMITS"], ",".join(map(str, cpu)))
                images = harness.program_images(profile, composition, release=True)
                self.assertEqual(len(images), len(startup.get("programs", [])))
                realm = harness.realm_programs(profile, release=True)
                self.assertEqual(len(realm), len(startup.get("realm_programs", [])))

    def test_space_in_profile_path_supported(self):
        with tempfile.TemporaryDirectory(prefix="profile with spaces ") as td:
            p = Path(td) / "my profile.json"
            p.write_text(json.dumps({
                "startup": {
                    "initial": {},
                    "realm_programs": [
                        {"path": "Dir", "folder": True},
                        {"path": "Dir/App", "package": "demo-app", "display_title": "DEMO APP"},
                    ],
                }
            }), encoding="utf-8")
            realm = harness.realm_programs(p, release=True)
            self.assertEqual(realm[0], ("Dir", "@folder"))
            self.assertEqual(realm[1][0], "Dir/App")
            self.assertTrue(str(realm[1][1]).endswith("realm-1-demo-app.elf"))

    def test_program_images_refusals(self):
        cases = [
            ({"startup": {"programs": [{"package": "a", "inside": 0}]}}, "only sit inside an earlier program"),
            ({"startup": {"programs": [{"package": "a", "inside": -1}]}}, "only sit inside an earlier program"),
            ({"startup": {"programs": [{"package": "a", "inside": True}]}}, "only sit inside an earlier program"),
            ({"startup": {"programs": [{"package": "a", "clock": True}]}}, "store programs carry code only"),
            ({"startup": {"programs": [{"package": "a", "private_pages": 1}]}}, "store programs carry code only"),
            ({"startup": {"programs": [{"package": "a", "display_title": " LEAD"}]}}, "display_title must be"),
            ({"startup": {"programs": [{"package": "a", "display_title": "BAD\tTAB"}]}}, "display_title must be"),
            ({"startup": {"programs": [{"package": "a", "display_title": "12345678901234"}]}}, "display_title must be"),
            ({"startup": {"programs": [{"package": "a", "display_title": 123}]}}, "display_title must be"),
        ]
        for comp, pattern in cases:
            with self.subTest(pattern=pattern, comp=comp), self.assertRaisesRegex(ValueError, pattern):
                harness.program_images(Path("synthetic.json"), comp, release=True)

    def test_realm_programs_refusals_and_nested_copy(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "realm.json"
            bad_cases = [
                ([{"path": "A/B", "folder": True}], "must follow its installed parent"),
                ([{"path": "A", "folder": True}, {"path": "A", "folder": True}], "unique relative names"),
                ([{"path": "../A", "folder": True}], "unique relative names"),
                ([{"path": "A//B", "folder": True}], "unique relative names"),
                ([{"path": "x" * 33, "folder": True}], "unique relative names"),
                ([{"path": "A", "package": "p", "folder": True}], "either a program or one directive"),
                ([{"path": "A"}], "needs exactly one directive"),
                ([{"path": "A", "folder": True, "matrix_config": True}], "needs exactly one directive"),
                ([{"path": "A", "copy": "Missing"}], "earlier, different entry"),
                ([{"path": "A", "package": "p", "disk": True}], "realm programs carry code only"),
                ([{"path": "A", "package": "p", "display_title": "TRAIL "}], "display_title must be"),
            ]
            for entries, pattern in bad_cases:
                p.write_text(json.dumps({"startup": {"realm_programs": entries}}), encoding="utf-8")
                with self.subTest(pattern=pattern, entries=entries), self.assertRaisesRegex(ValueError, pattern):
                    harness.realm_programs(p, release=True)

            # Nested self-copying subtree exposes copied descendants as valid parents.
            p.write_text(json.dumps({"startup": {"realm_programs": [
                {"path": "Root", "folder": True},
                {"path": "Root/Sub", "folder": True},
                {"path": "Root/Sub/Copy", "copy": "Root"},
                {"path": "Root/Sub/Copy/Sub/Leaf", "matrix_config": True},
            ]}}), encoding="utf-8")
            planned = harness.realm_programs(p, release=True)
            self.assertEqual(planned, [
                ("Root", "@folder"),
                ("Root/Sub", "@folder"),
                ("Root/Sub/Copy", "@copy=Root"),
                ("Root/Sub/Copy/Sub/Leaf", "@matrix-config"),
            ])

    def test_startup_env_and_refusals(self):
        env = harness.plan_startup_env({
            "initial": {"private_pages": 4, "shared_pages": 16, "clock": True, "ipc_channels": 8},
            "launch": {"framebuffer": True, "disk": True, "private_pages": 2, "shared_pages": 8, "argument": 18446744073709551615},
            "executables": [{"package": "a", "argument": 99}],
            "links": [[1, 2], [3, 4]],
            "dynamic_tasks": 3,
        })
        self.assertEqual(env["CATHEDRAL_INIT_PRIVATE_PAGES"], "4")
        self.assertEqual(env["CATHEDRAL_INIT_SHARED_PAGES"], "16")
        self.assertEqual(env["CATHEDRAL_INIT_CLOCK"], "1")
        self.assertEqual(env["CATHEDRAL_LINKS"], "1:2,3:4")
        self.assertEqual(env["CATHEDRAL_DYNAMIC_TASKS"], "3")
        self.assertEqual(env["CATHEDRAL_IMAGE_COUNT"], "1")
        self.assertEqual(env["CATHEDRAL_IMAGE_0_ARGUMENT"], "99")
        self.assertEqual(env["CATHEDRAL_LAUNCH_COUNT"], "1")
        self.assertEqual(env["CATHEDRAL_LAUNCH_0_FRAMEBUFFER"], "1")
        self.assertEqual(env["CATHEDRAL_LAUNCH_0_KEYBOARD"], "0")
        self.assertEqual(env["CATHEDRAL_LAUNCH_0_DISK"], "1")
        self.assertEqual(env["CATHEDRAL_LAUNCH_0_CLOCK"], "0")
        self.assertEqual(env["CATHEDRAL_LAUNCH_0_ARGUMENT"], "18446744073709551615")

        bad_cases = [
            ({"initial": {"private_pages": 1025}}, "initial private_pages must be"),
            ({"initial": {"shared_pages": 16385}}, "initial shared_pages must be"),
            ({"initial": {}, "executables": [{}] * 8}, "must fit seven grants"),
            ({"initial": {}, "executables": [{}] * 4, "launches": [{}] * 4}, "must fit seven grants"),
            ({"initial": {}, "executables": [{"clock": True}]}, "catalogue executables carry code only"),
            ({"initial": {}, "executables": [{"argument": -1}]}, "executable argument must be a u64"),
            ({"initial": {}, "launches": [{"private_pages": 1025}]}, "private_pages must be"),
            ({"initial": {}, "launches": [{"shared_pages": 16385}]}, "shared_pages must be"),
            ({"initial": {}, "launches": [{"argument": 2**64}]}, "launch argument must be a u64"),
            ({"initial": {"ipc_channels": 252}, "launch": {"ipc_channels": 5}}, "256-channel backing pool"),
        ]
        for startup, pattern in bad_cases:
            with self.subTest(pattern=pattern, startup=startup), self.assertRaisesRegex(ValueError, pattern):
                harness.plan_startup_env(startup)


if __name__ == "__main__":
    unittest.main()
