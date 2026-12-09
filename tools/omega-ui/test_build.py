import tempfile
import subprocess
from pathlib import Path
import unittest
from unittest.mock import patch
from build import LIBRARY, ROOT, fingerprint, prepare, select_compiler


class CompilerTests(unittest.TestCase):
    def test_explicit_environment_and_sibling_repo_precedence_without_path_fallback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            omega_repo = root / 'Omega'
            exe = 'omega.exe' if Path.home().drive else 'omega'
            sibling = omega_repo / 'target/release' / exe
            sibling.parent.mkdir(parents=True)
            sibling.write_bytes(b'sibling')
            configured = root / 'configured'
            configured.write_bytes(b'configured')
            with patch.dict('os.environ', {'OMEGA_REPO': str(omega_repo)}, clear=True), \
                    patch('shutil.which', return_value=str(root / 'installed')):
                self.assertEqual(select_compiler(), sibling)
                with patch.dict('os.environ', {'OMEGA_BIN': str(configured), 'OMEGA_REPO': str(omega_repo)}, clear=True):
                    self.assertEqual(select_compiler(), configured)
                    self.assertEqual(select_compiler(root / 'explicit'), root / 'explicit')

    def test_missing_compiler_refuses_path_and_points_to_setup_instructions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            with patch.dict('os.environ', {'OMEGA_REPO': str(root / 'missing-omega')}, clear=True), \
                    patch('shutil.which', return_value=str(root / 'installed')):
                with self.assertRaisesRegex(ValueError, 'tools/omega-ui/README.md#build'):
                    select_compiler()

    def test_incompatible_selected_compiler_reports_setup_without_fallback(self):
        with patch('build.select_compiler', return_value=Path('selected-omega')), \
                patch('build.subprocess.check_output', side_effect=subprocess.CalledProcessError(
                    2, ['selected-omega', '--build-profile'])) as invoke:
            with self.assertRaisesRegex(ValueError, 'selected-omega.*supported compiler'):
                prepare()
            invoke.assert_called_once()


class ComponentDescriptionTests(unittest.TestCase):
    def test_current_manifest_binds_the_single_library_and_export(self):
        from build import component_description
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'libprovider.so'
            manifest = source.parent / 'omega-components.tsv'
            header = 'omega-native-components-v1\n'
            export = 'requirement\tlibprovider.so\tstep\n'
            manifest.write_text(header + export)
            self.assertEqual(component_description(source, 'step', True), manifest)
            self.assertEqual(component_description(source, 'step', False), source.with_suffix('.so.component'))
            for body in (header, header + export * 2, header + export.replace('libprovider', 'other'),
                         header + export.replace('step', 'other')):
                manifest.write_text(body)
                with self.assertRaises(ValueError):
                    component_description(source, 'step', True)


class FingerprintTests(unittest.TestCase):
    def test_missing_source_is_reported_before_invoking_an_unrelated_installed_compiler(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch('build.LIBRARY', Path(directory)), patch('build.subprocess.check_output') as invoke:
                with self.assertRaisesRegex(ValueError, 'Cathedral checkout is missing Omega UI source'):
                    prepare(Path(directory) / 'missing-compiler')
                invoke.assert_not_called()

    def test_default_library_and_local_package_dependencies_are_inside_cathedral(self):
        import re
        self.assertEqual(LIBRARY, ROOT / 'source/distribution/libraries/omega-ui')
        for source in ('src/main.omg', 'platform/native/main.omg', 'platform/native/font_atlas.omg',
                       'tests/native_component/layout/main.omg', 'tests/native_component/frame/main.omg'):
            self.assertTrue((LIBRARY / source).is_file(), source)
        for manifest in LIBRARY.rglob('build.omg'):
            if 'build' in manifest.relative_to(LIBRARY).parts[:-1]:
                continue
            for relative in re.findall(r'\blocation:\s*"([^"]+)"', manifest.read_text(encoding='utf-8')):
                dependency = (manifest.parent / relative).resolve()
                self.assertTrue(dependency.is_relative_to(LIBRARY) and dependency.is_dir(), str(manifest))

    def test_compiler_and_source_changes_invalidate_but_nested_build_output_does_not(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compiler = root / 'omega'
            compiler.write_bytes(b'compiler one')
            (root / 'src/build').mkdir(parents=True)
            source = root / 'src/main.omg'
            source.write_text('source one')
            first = fingerprint(root, compiler)
            (root / 'src/build/generated.omg').write_text('ignored build output')
            self.assertEqual(fingerprint(root, compiler), first)
            source.write_text('source two')
            self.assertNotEqual(fingerprint(root, compiler), first)
            second = fingerprint(root, compiler)
            compiler.write_bytes(b'compiler two')
            self.assertNotEqual(fingerprint(root, compiler), second)


if __name__ == '__main__':
    unittest.main()
