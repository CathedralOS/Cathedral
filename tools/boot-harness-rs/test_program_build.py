"""A mixed desktop must select the right compiler and reject ignored options."""
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import program_build
import probe_programs


class ProgramBuildTests(unittest.TestCase):
    def setUp(self):
        self.program = dict(package='cathedral-background', target='x86_64-unknown-none',
                            entry='distribution/applications/background/native/main.omg')

    def test_omega_uses_the_standalone_producer_and_image(self):
        compiler = program_build.ROOT / 'build/test-standalone-compiler/omega.exe'
        with patch.dict(os.environ, {'OMEGA_USER_BIN': str(compiler)}), \
                patch.object(program_build.shutil, 'which', side_effect=lambda name: f'/usr/bin/{name}'), \
                patch.object(program_build.omega_tool, 'ensure_native_package', side_effect=lambda _d, name, compiler=None: program_build.ROOT / 'build/tools' / name / 'omega-program'), \
                patch.object(program_build.omega_tool, 'library_root', return_value='/lib'), \
                patch.object(program_build.subprocess, 'run') as run:
            image = program_build.build(self.program, True, [])
        command = run.call_args.args[0]
        self.assertEqual(command[1], 'build-user')
        self.assertEqual(Path(command[3]), compiler.resolve())
        self.assertEqual(Path(command[0]), program_build.ROOT / 'build/tools/omega-user-builder/omega-program')
        self.assertEqual(image, program_build.ROOT /
                         'build/omega-user/distribution/applications/background/native/program.elf')

    def test_omega_refuses_rust_features_and_unsupported_architecture(self):
        with patch.object(program_build.subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'Cargo features'):
                program_build.build(self.program, True, ['startup-fault'])
            with self.assertRaisesRegex(ValueError, 'x86-64'):
                program_build.build(dict(self.program, target='aarch64-unknown-none'), True, [])
            with self.assertRaisesRegex(ValueError, 'must belong'):
                program_build.image(dict(self.program, entry='../outside/main.omg'), True)
            run.assert_not_called()

    def test_non_omega_entry_is_refused(self):
        program = dict(self.program, entry='distribution/applications/background/main.rs')
        with patch.object(program_build.subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'Omega .omg package'):
                program_build.image(program, False)
            with self.assertRaisesRegex(ValueError, 'Omega .omg package'):
                program_build.build(program, False, ['startup-fault'])
            run.assert_not_called()

    def test_notes_probe_selects_omega_native_package(self):
        program = dict(self.program, package='cathedral-notes',
                       entry='distribution/applications/notes/native/main.omg')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.notes(program, 'trace-storage')
        self.assertTrue(program['entry'].endswith('.omg'))
        probe_programs.notes(program, 'control-delay-probe')
        self.assertEqual(program['entry'], 'distribution/applications/notes/probes/control-delay/main.omg')
        self.assertNotIn('features', program)
        compiler = program_build.ROOT / 'build/test-standalone-compiler/omega.exe'
        with patch.dict(os.environ, {'OMEGA_USER_BIN': str(compiler)}), \
                patch.object(program_build.shutil, 'which', side_effect=lambda name: f'/usr/bin/{name}'), \
                patch.object(program_build.omega_tool, 'ensure_native_package', side_effect=lambda _d, name, compiler=None: program_build.ROOT / 'build/tools' / name / 'omega-program'), \
                patch.object(program_build.omega_tool, 'library_root', return_value='/lib'), \
                patch.object(program_build.subprocess, 'run') as run:
            image = program_build.build(program, True, program.get('features', []))
        self.assertEqual(run.call_args.args[0][1], 'build-user')
        self.assertEqual(image, program_build.ROOT /
                         'build/omega-user/distribution/applications/notes/probes/control-delay/program.elf')
        with self.assertRaisesRegex(ValueError, 'Notes program'):
            probe_programs.notes(self.program, 'control-delay-probe')

    def test_omega_demo_probes_select_native_packages(self):
        producer = dict(self.program, package='cathedral-input-demo',
                        entry='distribution/applications/input-demo/native/main.omg')
        probe_programs.input_demo(producer, 'pressure')
        self.assertEqual(producer['entry'], 'distribution/applications/input-demo/probes/pressure/main.omg')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.input_demo(producer, 'unknown')

        viewer = dict(self.program, package='cathedral-capture-demo',
                      entry='distribution/applications/capture-demo/native/main.omg')
        probe_programs.capture_demo(viewer, 'verify')
        self.assertEqual(viewer['entry'], 'distribution/applications/capture-demo/probes/verify/main.omg')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.capture_demo(viewer, 'unknown')

        split = dict(self.program, package='cathedral-split',
                     entry='distribution/applications/split/native/main.omg')
        probe_programs.split(split, 'render-demand')
        self.assertEqual(split['entry'], 'distribution/applications/split/probes/render-demand/main.omg')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.split(split, 'unknown')

        display = dict(self.program, package='cathedral-display-service',
                       entry='platform/services/display/native/main.omg',
                       features=['stale'])
        probe_programs.display_service(display, 'bootstrap-probes')
        self.assertEqual(display['entry'], 'platform/services/display/probes/bootstrap/main.omg')
        self.assertNotIn('features', display)
        probe_programs.display_service(display, 'presentation-delay')
        self.assertEqual(display['entry'], 'platform/services/display/probes/presentation-delay/main.omg')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.display_service(display, 'unknown')

        input_svc = dict(self.program, package='cathedral-input-service',
                         entry='platform/services/input/native/main.omg',
                         features=['stale'])
        probe_programs.input_service(input_svc, 'bootstrap-probes')
        self.assertEqual(input_svc['entry'], 'platform/services/input/probes/bootstrap/main.omg')
        self.assertNotIn('features', input_svc)
        probe_programs.input_service(input_svc, 'display-wait-probe')
        self.assertEqual(input_svc['entry'], 'platform/services/input/probes/display-wait/main.omg')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.input_service(input_svc, 'unknown')

        chooser = dict(self.program, package='cathedral-chooser',
                       entry='distribution/applications/chooser/native/main.omg',
                       features=['stale'])
        probe_programs.chooser(chooser, 'recovery-probes')
        self.assertEqual(chooser['entry'], 'distribution/applications/chooser/probes/recovery/main.omg')
        self.assertNotIn('features', chooser)
        probe_programs.chooser(chooser, 'launcher-startup-fault')
        self.assertEqual(chooser['entry'], 'distribution/applications/chooser/probes/launcher-startup-fault/main.omg')
        probe_programs.chooser(chooser, 'picker-startup-fault')
        self.assertEqual(chooser['entry'], 'distribution/applications/chooser/probes/picker-startup-fault/main.omg')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.chooser(chooser, 'rust-probes')

        matrix = dict(self.program, package='cathedral-stock-matrix',
                      entry='distribution/matrix/native/main.omg',
                      features=['stale'])
        probe_programs.stock_matrix(matrix, 'bootstrap-probes')
        self.assertEqual(matrix['entry'], 'distribution/matrix/probes/bootstrap/main.omg')
        self.assertNotIn('features', matrix)
        probe_programs.stock_matrix(matrix, 'interaction-delay', 'loss-query-probe')
        self.assertEqual(matrix['entry'], 'distribution/matrix/probes/loss-query/main.omg')
        probe_programs.stock_matrix(matrix, 'trace-storage')
        self.assertEqual(matrix['entry'], 'distribution/matrix/probes/trace-storage/main.omg')
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.stock_matrix(matrix, 'unknown')
        with self.assertRaisesRegex(ValueError, 'stock matrix'):
            probe_programs.stock_matrix(self.program, 'bootstrap-probes')

    def test_desktop_probe_switches_to_omega_shell_probe(self):
        initial = dict(self.program, package='cathedral-desktop',
                       entry='distribution/desktop/shell/native/main.omg',
                       features=['stale'])
        with self.assertRaisesRegex(ValueError, 'Unknown'):
            probe_programs.desktop(initial, 'trace-storage')
        self.assertTrue(initial['entry'].endswith('.omg'))
        probe_programs.desktop(initial, 'login-recovery-probe')
        self.assertEqual(initial['entry'], 'distribution/desktop/shell/probes/login-recovery/main.omg')
        self.assertNotIn('features', initial)
        for features, variant in probe_programs._DESKTOP_VARIANTS.items():
            entry = dict(self.program, package='cathedral-desktop',
                         entry='distribution/desktop/shell/native/main.omg')
            probe_programs.desktop(entry, *sorted(features))
            self.assertEqual(entry['entry'], f'distribution/desktop/shell/probes/{variant}/main.omg')
            self.assertNotIn('features', entry)
            self.assertIsNotNone(program_build.omega_source(entry))

    def test_guest_memory_mib_detects_omega_kernel(self):
        import tempfile
        import run as harness
        with tempfile.TemporaryDirectory() as tmp:
            esp = Path(tmp) / 'esp'
            esp.mkdir()
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop('CATHEDRAL_OMEGA_KERNEL', None)
                self.assertEqual(harness.guest_memory_mib(esp), '128')
                bundle = esp / 'EFI/CATHEDRAL/BUNDLE.BIN'
                bundle.parent.mkdir(parents=True)
                bundle.write_bytes(b'CATHBND1')
                self.assertEqual(harness.guest_memory_mib(esp), '256')
                bundle.unlink()
                self.assertEqual(harness.guest_memory_mib(esp), '128')
            with patch.dict(os.environ, {'CATHEDRAL_OMEGA_KERNEL': '1'}):
                self.assertEqual(harness.guest_memory_mib(esp), '256')


if __name__ == '__main__':
    unittest.main()
