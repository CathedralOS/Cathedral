"""Build-cache integrity across dependency edits, corruption and concurrent builds."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import build
from locking import exclusive


class BuildTests(unittest.TestCase):
    def test_current_compiler_uses_package_commands_after_the_profile_option_was_retired(self):
        missing = subprocess.CalledProcessError(2, ['omega', '--build-profile'],
                                               stderr='unrecognized option `--build-profile`')
        with patch.object(build.subprocess, 'check_output', side_effect=[
                missing, 'omega packages update [package-or-alias...]\nomega build [--target <name>] <root.omg>', 'omega 0.1.0-dev\n']):
            cli = build.compiler_cli.identify(Path('omega'))
        self.assertEqual(cli.update, ('packages', 'update'))
        self.assertEqual(cli.compile(Path('app'), Path('out'), target='linux_x86_64'),
                         ['build', '--target', 'linux_x86_64', '--build-dir', 'out', str(Path('app/build.omg'))])
        self.assertEqual(
            cli.compile(Path('app'), Path('out'), target='linux_x86_64',
                        disable_optimizations=('SelectedPackedVectorPromotion',)),
            ['build', '--target', 'linux_x86_64', '--disable-optimization',
             'SelectedPackedVectorPromotion', '--build-dir', 'out', str(Path('app/build.omg'))])
        self.assertEqual(cli.profile, {'version': 'omega 0.1.0-dev'})

    def test_legacy_compiler_must_report_an_optimized_profile(self):
        with patch.object(build.subprocess, 'check_output', return_value='{"opt_level":"0"}'):
            with self.assertRaisesRegex(ValueError, 'optimized'):
                build.compiler_cli.identify(Path('omega'))

    def test_dependency_and_output_changes_rebuild_but_an_intact_cache_does_not(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            app = root / 'source/distribution/app'
            library = root / 'source/platform/lib'
            app.mkdir(parents=True)
            library.mkdir(parents=True)
            (app / 'build.omg').write_text('location: "../../platform/lib"')
            (library / 'build.omg').write_text('library')
            code = library / 'main.omg'
            code.write_text('first')
            compiler = root / 'omega'
            compiler.write_bytes(b'compiler')
            output = root / 'build/omega-component/distribution/app'

            def compile(args, **_kwargs):
                if '--build-dir' in args:
                    native = output / 'native'
                    native.mkdir(exist_ok=True)
                    (native / 'omega-program').write_bytes(b'program')
                    (native / 'libapp.so').write_bytes(b'library')
                return subprocess.CompletedProcess(args, 0)

            with patch.object(build, 'ROOT', root), \
                    patch.object(build.subprocess, 'check_output', return_value='{"opt_level":"3"}'), \
                    patch.object(build.process, 'run', side_effect=compile) as invoke, \
                    patch.object(build, 'elf_needed', return_value=[b'$ORIGIN/libapp.so']), \
                    patch.object(build, 'component', return_value=(b'checked code', ('entry', 0))):
                actual, paths = build.prepare(app, compiler)
                self.assertEqual(actual, output)
                self.assertIn(code, paths)
                self.assertEqual(invoke.call_args_list[0].args[0][1], 'update')
                self.assertEqual(invoke.call_count, 2)
                build.prepare(app, compiler)
                self.assertEqual(invoke.call_count, 2)
                code.write_text('second')
                build.prepare(app, compiler)
                self.assertEqual(invoke.call_count, 4)
                (output / 'app.bin').write_bytes(b'corrupt')
                build.prepare(app, compiler)
                self.assertEqual(invoke.call_count, 6)
                self.assertEqual((output / 'app.bin').read_bytes(), b'checked code')
                receipt = json.loads((output / 'receipt.json').read_text())
                self.assertEqual(receipt['inputs'][str(code)], build.digest(code))

    def test_lock_serializes_a_second_process_and_releases_on_exception(self):
        with tempfile.TemporaryDirectory() as directory:
            lock = Path(directory) / 'prepare.lock'
            entered = Path(directory) / 'entered'
            script = ('import sys; from pathlib import Path; from locking import exclusive; '
                      'print("ready", flush=True)\n'
                      'with exclusive(Path(sys.argv[1])): Path(sys.argv[2]).write_text("entered")\n')
            process = None
            try:
                with self.assertRaisesRegex(RuntimeError, 'release'):
                    with exclusive(lock):
                        process = subprocess.Popen([sys.executable, '-c', script, str(lock), str(entered)],
                            cwd=Path(__file__).parent, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                        self.assertEqual(process.stdout.readline().strip(), 'ready')
                        with self.assertRaises(subprocess.TimeoutExpired):
                            process.wait(timeout=0.2)
                        self.assertFalse(entered.exists())
                        raise RuntimeError('release')
                stdout, stderr = process.communicate(timeout=5)
                self.assertEqual(process.returncode, 0, stdout + stderr)
                self.assertEqual(entered.read_text(), 'entered')
            finally:
                if process and process.poll() is None:
                    process.kill()
                    process.communicate()

    def test_build_manifest_packages_a_single_shared_library_without_omega_program(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            app = root / 'source/distribution/app'
            app.mkdir(parents=True)
            (app / 'build.omg').write_text('shared')
            (app / 'main.omg').write_text('export')
            compiler = root / 'omega'
            compiler.write_bytes(b'compiler')
            output = root / 'build/omega-component/distribution/app'
            missing = subprocess.CalledProcessError(
                2, ['omega', '--build-profile'], stderr='unrecognized option `--build-profile`')

            def emit(files):
                def run(args, **_kwargs):
                    native = output / 'native'
                    native.mkdir(exist_ok=True)
                    for name, data in files.items():
                        (native / name).write_bytes(data)
                    return subprocess.CompletedProcess(args, 0)
                return run

            with patch.object(build, 'ROOT', root), \
                    patch.object(build.subprocess, 'check_output', side_effect=[
                        missing, 'omega packages update [args]\nomega build <root.omg>', 'omega 0.1.0-dev\n']), \
                    patch.object(build.process, 'run', side_effect=emit({'libapp.so': b'shared'})) as invoke, \
                    patch.object(build, 'component', return_value=(b'checked code', ('omega_app_step', 0))):
                actual, _ = build.prepare(app, compiler)
                self.assertEqual(actual, output)
                self.assertEqual(invoke.call_count, 1)
                self.assertEqual(invoke.call_args.args[0][1], 'build')
                self.assertEqual((output / 'app.bin').read_bytes(), b'checked code')

            with patch.object(build, 'ROOT', root), \
                    patch.object(build.subprocess, 'check_output', side_effect=[
                        missing, 'omega packages update [args]\nomega build <root.omg>', 'omega 0.1.0-dev\n']), \
                    patch.object(build.process, 'run', side_effect=emit({'a.so': b'1', 'b.so': b'2'})):
                (output / 'receipt.json').unlink()
                with self.assertRaisesRegex(ValueError, 'exactly one local .so'):
                    build.prepare(app, compiler)

    def test_packager_self_test_and_escape_refusal(self):
        res = subprocess.run(
            [str(build._packager_binary()), '--self-test'],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, check=True,
        )
        self.assertIn('PASS: omega-component/packager self-test', res.stdout)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td).resolve()
            app = root / 'source/app'
            app.mkdir(parents=True)
            (root / 'outside').mkdir()
            (root / 'outside/build.omg').write_text('escape', encoding='utf-8')
            (app / 'build.omg').write_text('location: "../../outside"', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'outside checked-in source'):
                build._collect_inputs(root / 'source', app, [])


if __name__ == '__main__':
    unittest.main()
