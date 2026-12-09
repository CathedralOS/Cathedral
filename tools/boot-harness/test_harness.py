"""Host-only controls: a stale image must never count as a successful build."""

import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('boot', Path(__file__).with_name('run.py'))
boot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(boot)


class BootHarnessTests(unittest.TestCase):
    def test_physical_arrival_requires_the_started_boot_option_and_its_exact_status(self):
        device = b'"UEFI QEMU HARDDISK" from PciRoot(0x0)/Sata(0x0)'
        start = b'BdsDxe: starting Boot0001 ' + device + b'\r\n'
        returned = b'BdsDxe: failed to start Boot0001 ' + device + b': Not Ready\r\n'
        boot.check_firmware_arrival(start + returned)
        for output in (returned, returned + start, start + returned.replace(b'0001', b'0002'),
                       start + returned.replace(b'Not Ready', b'Invalid Parameter'),
                       start + returned.replace(b'HARDDISK', b'OTHER')):
            with self.subTest(output=output), self.assertRaises(ValueError):
                boot.check_firmware_arrival(output)

    def test_overlapping_runs_cannot_replace_each_others_image_or_log(self):
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary)
            first = boot.create_run_directory(parent)
            second = boot.create_run_directory(parent)
            self.assertNotEqual(first, second)
            def compile_image(command, *, cwd):
                self.assertEqual(cwd, boot.ROOT)
                output = Path(command[command.index('--build-dir') + 1])
                (output / 'omega-program.exe').write_bytes(output.parent.name.encode())
            with patch.object(boot, 'run_checked', side_effect=compile_image):
                first_image = boot.build_image(['omega'], Path('main.omg'), 'uefi_x86_64', first)
                second_image = boot.build_image(['omega'], Path('main.omg'), 'uefi_x86_64', second)
            (first / 'serial.log').write_bytes(b'first')
            (second / 'serial.log').write_bytes(b'second')
            self.assertEqual(first_image.read_bytes(), first.name.encode())
            self.assertEqual(second_image.read_bytes(), second.name.encode())
            self.assertEqual((first / 'serial.log').read_bytes(), b'first')

    def test_smoke_requires_ordered_complete_reports_through_resident_readback(self):
        boot.check_boot_milestones(b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\nCPU checked\r\nRoot located\r\nRoot read\r\nTables retained\r\nMapping retired\r\nMapping checked\r\nW^X active\r\nGDT checked\r\nTSS checked\r\nSegments ready\r\nFX ready\r\n')
        boot.check_boot_milestones(b'Hello from Omega\nOwned 99999+ MiB\nBoot map ready\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\nMemory paired\nPage ready\nTables ready\nCPU checked\nRoot located\nRoot read\nTables retained\nMapping retired\nMapping checked\nW^X active\nGDT checked\nTSS checked\nSegments ready\nFX ready\n')
        for output in (b'', b'Hello from Omega\r\n',
                       b'Owned 128 MiB\nHello from Omega\n',
                       b'Hello from Omega\nOwned rubbish MiB\n',
                       b'Hello from Omega\nOwned 128 MiB',
                       b'Hello from Omega\nOwned 128 MiB\n',
                       b'Hello from Omega\nKernel entered\r\nOwned 128 MiB\n',
                       b'Hello from Omega\nOwned 128 MiB\nKernel entered',
                       b'Hello from Omega\nOwned rubbish MiB\nKernel entered\r\n',
                       b'Hello from Omega\nOwned 128 MiB\nKernel entered\r\n',
                       b'Hello from Omega\nOwned 128 MiB\nMemory split\r\nKernel entered\r\n',
                       b'Hello from Omega\nOwned 128 MiB\nKernel entered\r\nMemory split'):
            with self.subTest(output=output):
                with self.assertRaises(ValueError):
                    boot.check_boot_milestones(output)

    def test_split_only_or_invalid_resident_report_cannot_satisfy_smoke(self):
        through_split = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\n'
        for output in (through_split,
                       through_split + b'Memory checked',
                       through_split + b'Memory checked\r',
                       through_split + b'Memory failed\r\n',
                       through_split + b'Not Memory checked\r\n',
                       b'Memory checked\r\n' + through_split,
                       through_split.replace(b'Memory split\r\n', b'Memory checked\r\nMemory split\r\n')):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'resident initialization'):
                    boot.check_boot_milestones(output)

    def test_missing_partial_or_misordered_handoff_does_not_count(self):
        before = b'Hello from Omega\r\nOwned 128 MiB\r\n'
        after = b'Kernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\nCPU checked\r\n'
        for output in (before + after,
                       before + b'Boot map ready' + after,
                       before + b'Not Boot map ready\r\n' + after,
                       b'Boot map ready\r\n' + before + after,
                       before + after + b'Boot map ready\r\n'):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'boot-map handoff'):
                    boot.check_boot_milestones(output)

    def test_missing_partial_or_misordered_gop_and_frames_do_not_count(self):
        before = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\n'
        after = b'Image ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\nCPU checked\r\nRoot located\r\nRoot read\r\nTables retained\r\nMapping retired\r\nMapping checked\r\nGDT checked\r\nTSS checked\r\nSegments ready\r\n'
        for output in (before + b'Frames ready\r\n' + after,
                       before + b'GOP ready' + b'Frames ready\r\n' + after,
                       before + b'Not GOP ready\r\nFrames ready\r\n' + after,
                       b'GOP ready\r\n' + before + b'Frames ready\r\n' + after):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'GOP framebuffer'):
                    boot.check_boot_milestones(output)
        for output in (before + b'GOP ready\r\n' + after,
                       before + b'GOP ready\r\nFrames ready' + after,
                       before + b'GOP ready\r\nNot Frames ready\r\n' + after,
                       before + b'Frames ready\r\nGOP ready\r\n' + after):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'frame allocator'):
                    boot.check_boot_milestones(output)

    def test_missing_partial_or_misordered_image_and_policy_do_not_count(self):
        before = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\n'
        after = b'Memory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\nCPU checked\r\nRoot located\r\nRoot read\r\nTables retained\r\nMapping retired\r\nMapping checked\r\nGDT checked\r\nTSS checked\r\nSegments ready\r\n'
        for output in (before + b'Policy ready\r\n' + after,
                       before + b'Image ready' + b'Policy ready\r\n' + after,
                       before + b'Not Image ready\r\nPolicy ready\r\n' + after,
                       b'Image ready\r\n' + before + b'Policy ready\r\n' + after):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'PE32\\+ W\\^X'):
                    boot.check_boot_milestones(output)
        for output in (before + b'Image ready\r\n' + after,
                       before + b'Image ready\r\nPolicy ready' + after,
                       before + b'Image ready\r\nNot Policy ready\r\n' + after,
                       before + b'Policy ready\r\nImage ready\r\n' + after):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'page-table and boot-layout'):
                    boot.check_boot_milestones(output)

    def test_source_checkout_uses_release_binary_or_current_cli_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            repository = Path(temporary)
            (repository / 'Cargo.toml').touch()
            command, directory = boot.compiler_command(None, repository)
            self.assertEqual(command[:4], ['mbx', 'run', '--locked', '--release'])
            self.assertEqual(command[-3:], ['-p', 'omega', '--'])
            self.assertEqual(directory, repository)
            exe = 'omega.exe' if boot.os.name == 'nt' else 'omega'
            release_bin = repository / 'target/release' / exe
            release_bin.parent.mkdir(parents=True)
            release_bin.write_bytes(b'omega')
            command, directory = boot.compiler_command(None, repository)
            self.assertEqual(command, [str(release_bin.resolve())])
            self.assertEqual(directory, boot.ROOT)

    def test_prepare_and_build_use_producer_checkout_for_toolchain_selection(self):
        with tempfile.TemporaryDirectory() as temporary:
            repository = Path(temporary).resolve() / 'Omega checkout'
            repository.mkdir()
            (repository / 'Cargo.toml').touch()
            calls = []

            def run_compiler(command, *, cwd=boot.ROOT):
                self.assertEqual(cwd, repository)
                self.assertEqual(command[0], 'mbx')
                calls.append(command)
                if '--build-dir' in command:
                    output = Path(command[command.index('--build-dir') + 1])
                    (output / 'omega-program.exe').write_bytes(b'fresh')

            with patch.dict(boot.os.environ, {}, clear=True), \
                    patch.object(boot, 'run_checked', side_effect=run_compiler):
                result = boot.main(['--omega-repo', str(repository), '--prepare',
                                    '--build-only', '--build-dir', str(Path(temporary) / 'output')])
            self.assertEqual(result, 0)
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0][-6:-4], ['packages', 'update'])
            self.assertIn('--build-dir', calls[1])

    def test_absent_repo_refuses_installed_path_fallback(self):
        with patch.object(boot.shutil, 'which', return_value='/installed/omega'):
            with self.assertRaisesRegex(ValueError, 'No Omega compiler found'):
                boot.compiler_command(None, Path('absent'))

    def test_condition_records_reach_compile_without_changing_package_review(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            calls = []

            def run_compiler(command, *, cwd=boot.ROOT):
                calls.append(command)
                if '--build-dir' in command:
                    output = Path(command[command.index('--build-dir') + 1])
                    (output / 'omega-program.exe').write_bytes(b'fresh')

            bootstrap = root / 'bootstrap condition.bin'
            delivery = root / 'delivery condition.bin'
            with patch.dict(boot.os.environ, {}, clear=True), \
                    patch.object(boot, 'run_checked', side_effect=run_compiler):
                result = boot.main([
                    '--compiler', str(root / 'omega'), '--prepare', '--build-only',
                    '--build-dir', str(root / 'output'),
                    '--bootstrap-assumptions', str(bootstrap),
                    '--interrupt-delivery-assumptions', str(delivery),
                ])
            self.assertEqual(result, 0)
            self.assertEqual(calls[0][1:3], ['packages', 'update'])
            self.assertEqual(calls[1][1], 'build')
            self.assertEqual(Path(calls[1][-1]), Path(calls[0][calls[0].index('--project') + 1]) / 'build.omg')
            self.assertNotIn('--bootstrap-assumptions', calls[0])
            self.assertNotIn('--interrupt-delivery-assumptions', calls[0])
            for flag, record in [('--bootstrap-assumptions', bootstrap),
                                 ('--interrupt-delivery-assumptions', delivery)]:
                self.assertEqual(calls[1][calls[1].index(flag) + 1], str(record))

    def test_single_resident_or_invalid_pair_report_cannot_satisfy_smoke(self):
        prefix = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\n'
        for output in (prefix, prefix + b'Memory paired', prefix + b'Memory paired\r',
                       prefix + b'Not Memory paired\r\n', b'Memory paired\r\n' + prefix,
                       prefix.replace(b'Memory checked\r\n', b'Memory paired\r\nMemory checked\r\n')):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'coexisting resident'):
                    boot.check_boot_milestones(output)

    def test_explicit_binary_wins(self):
        command, directory = boot.compiler_command('selected-omega', Path('absent'))
        self.assertEqual(command, [str(Path('selected-omega').resolve())])
        self.assertEqual(directory, boot.ROOT)

    def test_pair_only_or_invalid_page_report_cannot_satisfy_smoke(self):
        prefix = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\n'
        for output in (prefix, prefix + b'Page ready', prefix + b'Page ready\r',
                       prefix + b'Not Page ready\r\n', b'Page ready\r\n' + prefix,
                       prefix.replace(b'Memory paired\r\n', b'Page ready\r\nMemory paired\r\n')):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'aligned page'):
                    boot.check_boot_milestones(output)

    def test_failed_build_does_not_replace_or_return_stale_image(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            stale = directory / 'esp/EFI/BOOT/BOOTX64.EFI'
            stale.parent.mkdir(parents=True)
            stale.write_bytes(b'old')
            with patch.object(boot, 'run_checked', side_effect=subprocess.CalledProcessError(1, 'omega')):
                with self.assertRaises(subprocess.CalledProcessError):
                    boot.build_image(['omega'], Path('main.omg'), 'uefi_x86_64', directory)
            self.assertEqual(stale.read_bytes(), b'old')

    def test_page_only_or_invalid_table_report_cannot_satisfy_smoke(self):
        prefix = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\n'
        for output in (prefix, prefix + b'Tables ready', prefix + b'Tables ready\r',
                       prefix + b'Not Tables ready\r\n', b'Tables ready\r\n' + prefix,
                       prefix.replace(b'Page ready\r\n', b'Tables ready\r\nPage ready\r\n')):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'page-table links'):
                    boot.check_boot_milestones(output)

    def test_success_without_product_rejects_stale_image(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            (directory / 'omega-program.exe').write_bytes(b'old')
            with patch.object(boot, 'run_checked'):
                with self.assertRaisesRegex(ValueError, 'without publishing'):
                    boot.build_image(['omega'], Path('main.omg'), 'uefi_x86_64', directory)

    def test_tables_without_supported_cpu_report_cannot_satisfy_smoke(self):
        prefix = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\n'
        for output in (prefix, prefix + b'CPU checked', prefix + b'CPU checked\r',
                       prefix + b'Not CPU checked\r\n', b'CPU checked\r\n' + prefix,
                       prefix.replace(b'Tables ready\r\n', b'CPU checked\r\nTables ready\r\n')):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'CPU paging profile'):
                    boot.check_boot_milestones(output)

    def test_cpu_without_complete_ordered_root_location_does_not_count(self):
        prefix = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\nCPU checked\r\n'
        for output in (prefix, prefix + b'Root located', prefix + b'Root located\r',
                       prefix + b'Not Root located\r\n', b'Root located\r\n' + prefix,
                       prefix.replace(b'CPU checked\r\n', b'Root located\r\nCPU checked\r\n')):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'firmware root location'):
                    boot.check_boot_milestones(output)

    def test_root_location_without_complete_ordered_snapshot_does_not_count(self):
        prefix = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\nCPU checked\r\nRoot located\r\n'
        for output in (prefix, prefix + b'Root read', prefix + b'Root read\r',
                       prefix + b'Not Root read\r\n', b'Root read\r\n' + prefix,
                       prefix.replace(b'Root located\r\n', b'Root read\r\nRoot located\r\n')):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'firmware root snapshot'):
                    boot.check_boot_milestones(output)

    def test_publishes_only_fresh_product(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            def compile_image(command, *, cwd):
                self.assertEqual(cwd, boot.ROOT)
                output = Path(command[command.index('--build-dir') + 1])
                (output / 'omega-program.exe').write_bytes(b'new')
            with patch.object(boot, 'run_checked', side_effect=compile_image):
                image = boot.build_image(['omega'], Path('main.omg'), 'uefi_x86_64', directory)
            self.assertEqual(image.read_bytes(), b'new')
            self.assertEqual(list(directory.glob('compile-*')), [])

    def test_root_snapshot_without_complete_table_closure_does_not_count(self):
        prefix = b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\nKernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\nCPU checked\r\nRoot located\r\nRoot read\r\n'
        for output in (prefix, prefix + b'Tables retained',
                       prefix + b'Tables retained\r',
                       prefix + b'Not Tables retained\n',
                       b'Tables retained\n' + prefix):
            with self.subTest(output=output):
                with self.assertRaisesRegex(ValueError, 'reachable firmware-table retention'):
                    boot.check_boot_milestones(output)

    def test_retirement_and_mapping_oracles_are_ordered_and_complete(self):
        prefix = b'Hello from Omega\nOwned 128 MiB\nBoot map ready\nKernel entered\nGOP ready\nFrames ready\nImage ready\nPolicy ready\nMemory split\nMemory checked\nMemory paired\nPage ready\nTables ready\nCPU checked\nRoot located\nRoot read\nTables retained\n'.replace(b'\n', b'\r\n')
        for suffix in (b'', b'Mapping retired', b'Mapping retired\r',
                       b'Mapping checked\nMapping retired\n',
                       b'Not Mapping retired\nMapping checked\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'mapping retirement'):
                    boot.check_boot_milestones(prefix + suffix)
        for suffix in (b'', b'Mapping checked', b'Mapping checked\r', b'Not Mapping checked\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'mapped writes and physical readback'):
                    boot.check_boot_milestones(prefix + b'Mapping retired\n' + suffix)


    def test_wx_report_requires_complete_ordered_activation(self):
        prefix = (b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\n'
                  b'Kernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\n'
                  b'Memory paired\r\nPage ready\r\nTables ready\r\n'
                  b'CPU checked\r\nRoot located\r\nRoot read\r\n'
                  b'Tables retained\r\nMapping retired\r\nMapping checked\r\n')
        for suffix in (b'', b'W^X active', b'W^X active\r', b'Not W^X active\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'persistent W\\^X'):
                    boot.check_boot_milestones(prefix + suffix)
        with self.assertRaisesRegex(ValueError, 'persistent W\\^X'):
            boot.check_boot_milestones(b'W^X active\r\n' + prefix)
        boot.check_boot_milestones(prefix + b'W^X active\r\nGDT checked\r\nTSS checked\r\nSegments ready\r\nFX ready\r\n')


    def test_descriptor_report_requires_completed_readback_and_restoration(self):
        prefix = (b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\n'
                  b'Kernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\n'
                  b'Memory paired\r\nPage ready\r\nTables ready\r\n'
                  b'CPU checked\r\nRoot located\r\nRoot read\r\n'
                  b'Tables retained\r\nMapping retired\r\nMapping checked\r\n'
                  b'W^X active\r\n')
        for suffix in (b'', b'GDT checked', b'GDT checked\r', b'Not GDT checked\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'descriptor-table load'):
                    boot.check_boot_milestones(prefix + suffix)
        with self.assertRaisesRegex(ValueError, 'descriptor-table load'):
            boot.check_boot_milestones(b'GDT checked\r\n' + prefix)
        boot.check_boot_milestones(prefix + b'GDT checked\r\nTSS checked\r\nSegments ready\r\nFX ready\r\n')


    def test_task_state_report_requires_complete_ordered_cpu_readback(self):
        prefix = (b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\n'
                  b'Kernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\n'
                  b'Memory paired\r\nPage ready\r\nTables ready\r\n'
                  b'CPU checked\r\nRoot located\r\nRoot read\r\n'
                  b'Tables retained\r\nMapping retired\r\nMapping checked\r\n'
                  b'W^X active\r\nGDT checked\r\n')
        for suffix in (b'', b'TSS checked', b'TSS checked\r', b'Not TSS checked\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'task-register selection'):
                    boot.check_boot_milestones(prefix + suffix)
        with self.assertRaisesRegex(ValueError, 'task-register selection'):
            boot.check_boot_milestones(b'TSS checked\r\n' + prefix)
        boot.check_boot_milestones(prefix + b'TSS checked\r\nSegments ready\r\nFX ready\r\n')


    def test_selector_report_requires_complete_ordered_readback(self):
        prefix = (b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\n'
                  b'Kernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\n'
                  b'Memory paired\r\nPage ready\r\nTables ready\r\n'
                  b'CPU checked\r\nRoot located\r\nRoot read\r\n'
                  b'Tables retained\r\nMapping retired\r\nMapping checked\r\n'
                  b'W^X active\r\nGDT checked\r\nTSS checked\r\n')
        for suffix in (b'', b'Segments ready', b'Segments ready\r', b'Not Segments ready\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'kernel code/data selector'):
                    boot.check_boot_milestones(prefix + suffix)
        with self.assertRaisesRegex(ValueError, 'kernel code/data selector'):
            boot.check_boot_milestones(b'Segments ready\r\n' + prefix)
        boot.check_boot_milestones(prefix + b'Segments ready\r\nFX ready\r\n')


    def test_fx_report_requires_complete_ordered_round_trip(self):
        prefix = (b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\n'
                  b'Kernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\n'
                  b'Memory paired\r\nPage ready\r\nTables ready\r\n'
                  b'CPU checked\r\nRoot located\r\nRoot read\r\n'
                  b'Tables retained\r\nMapping retired\r\nMapping checked\r\n'
                  b'W^X active\r\nGDT checked\r\nTSS checked\r\nSegments ready\r\n')
        for suffix in (b'', b'FX ready', b'FX ready\r', b'Not FX ready\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'fxsave64/fxrstor64'):
                    boot.check_boot_milestones(prefix + suffix)
        with self.assertRaisesRegex(ValueError, 'fxsave64/fxrstor64'):
            boot.check_boot_milestones(b'FX ready\r\n' + prefix)
        boot.check_boot_milestones(prefix + b'FX ready\r\n')


    def test_final_smoke_requires_exact_ordered_eight_wake_line(self):
        prefix = (b'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\n'
                  b'Kernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\nMemory split\r\nMemory checked\r\n'
                  b'Memory paired\r\nPage ready\r\nTables ready\r\n'
                  b'CPU checked\r\nRoot located\r\nRoot read\r\n'
                  b'Tables retained\r\nMapping retired\r\nMapping checked\r\n'
                  b'W^X active\r\nGDT checked\r\nTSS checked\r\nSegments ready\r\nFX ready\r\n')
        wake = b'........Timer wakes 8\r\n'
        boot.check_boot_output(prefix + wake)
        boot.check_boot_output(prefix + wake.replace(b'\r\n', b'\n'))
        for suffix in (b'', b'........Timer wakes 8', b'........Timer wakes 8\r',
                       b'.......Timer wakes 8\r\n', b'.........Timer wakes 8\r\n',
                       b'........Timer wakes 7\r\n', b'........Timer wakes 9\r\n',
                       b'Timer wakes 8\r\n', b'Not ........Timer wakes 8\r\n',
                       b'........Timer wakes 80\r\n'):
            with self.subTest(suffix=suffix):
                with self.assertRaisesRegex(ValueError, 'exactly eight timer'):
                    boot.check_boot_output(prefix + suffix)
        with self.assertRaisesRegex(ValueError, 'exactly eight timer'):
            boot.check_boot_output(wake + prefix)
        with self.assertRaisesRegex(ValueError, 'persistent W\\^X'):
            boot.check_boot_output(prefix.replace(b'W^X active\r\n', b'') + wake)
        with self.assertRaisesRegex(ValueError, 'kernel code/data selector'):
            boot.check_boot_output(prefix.replace(b'Segments ready\r\n', b'') + wake)
        with self.assertRaisesRegex(ValueError, 'fxsave64/fxrstor64'):
            boot.check_boot_output(prefix.replace(b'FX ready\r\n', b'') + wake)
        with self.assertRaisesRegex(ValueError, 'timer failure'):
            boot.check_boot_output(prefix + b'Timer failed\r\n' + wake)

    def test_harness_cli_self_test_and_run_policies(self):
        tool = boot._harness_cli()
        res = subprocess.run([str(tool), '--self-test'], stdin=subprocess.DEVNULL,
                             capture_output=True, text=True, check=True)
        self.assertIn('self-test ok', res.stdout)

        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            log_file = tmp / 'calls.log'
            mock = tmp / 'mock_omega.sh'
            mock.write_text(
                f'#!/bin/sh\n'
                f'echo "LIB=$OMEGA_LIBRARY_ROOT ARGS=$*" >> "{log_file}"\n'
                f'if [ "$1" = "build" ]; then\n'
                f'  mkdir -p "$5"\n'
                f'  printf "#!/bin/sh\\nexit 0\\n" > "$5/omega-program"\n'
                f'  chmod +x "$5/omega-program"\n'
                f'fi\n'
                f'exit 0\n',
                encoding='utf-8',
            )
            mock.chmod(0o755)
            out_dir = tmp / 'out'
            out_dir.mkdir()
            ok = subprocess.run(
                [str(tool), '--run-policies', str(mock), str(boot.ROOT), 'linux_x86_64', str(out_dir), '/mock/lib'],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(ok.returncode, 0, ok.stderr)
            for fixture in ('root-geometry', 'paging-profile', 'firmware-root', 'table-walk',
                            'table-clone', 'handoff-storage', 'inactive-tables', 'storage-layout'):
                self.assertIn(f'PASS {fixture} on linux_x86_64 (Psi and native)', ok.stdout)
            calls = log_file.read_text(encoding='utf-8')
            self.assertIn('LIB=/mock/lib', calls)
            self.assertEqual(calls.count('packages update'), 8)
            self.assertEqual(calls.count('ARGS=run --target linux_x86_64'), 8)
            self.assertEqual(calls.count('ARGS=build --target linux_x86_64'), 8)

            # Negative twin: failing compiler step must abort with non-zero exit.
            fail_mock = tmp / 'fail_omega.sh'
            fail_mock.write_text('#!/bin/sh\nexit 7\n', encoding='utf-8')
            fail_mock.chmod(0o755)
            bad = subprocess.run(
                [str(tool), '--run-policies', str(fail_mock), str(boot.ROOT), 'linux_x86_64', str(out_dir)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn('Boot policy fixture failed: root-geometry', bad.stderr)

    def test_harness_cli_boot_smoke_arrival_and_timeout(self):
        import json
        tool = boot._harness_cli()
        smoke_log = (
            'Hello from Omega\r\nOwned 128 MiB\r\nBoot map ready\r\n'
            'Kernel entered\r\nGOP ready\r\nFrames ready\r\nImage ready\r\nPolicy ready\r\n'
            'Memory split\r\nMemory checked\r\nMemory paired\r\nPage ready\r\nTables ready\r\n'
            'CPU checked\r\nRoot located\r\nRoot read\r\nTables retained\r\nMapping retired\r\n'
            'Mapping checked\r\nW^X active\r\nGDT checked\r\nTSS checked\r\nSegments ready\r\n'
            'FX ready\r\n........Timer wakes 8\r\n'
        )
        arrival_log = (
            'BdsDxe: starting Boot0001 "UEFI QEMU HARDDISK" from PciRoot(0x0)/Sata(0x0)\r\n'
            'BdsDxe: failed to start Boot0001 "UEFI QEMU HARDDISK" from PciRoot(0x0)/Sata(0x0): Not Ready\r\n'
        )
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            fw_code = tmp / 'OVMF_CODE.fd'
            fw_vars = tmp / 'OVMF_VARS.fd'
            fw_code.write_bytes(b'CODE' * 256)
            fw_vars.write_bytes(b'VARS' * 256)

            # 1. Smoke + pflash copy + qemu-command.json verification.
            run1 = tmp / 'run-smoke'
            run1.mkdir()
            mock_smoke = tmp / 'mock_qemu_smoke.sh'
            mock_smoke.write_text(
                f'#!/bin/sh\nprintf %s "{smoke_log}" > "{run1 / "serial.log"}"\nexit 0\n',
                encoding='utf-8',
            )
            mock_smoke.chmod(0o755)
            r1 = subprocess.run(
                [str(tool), '--boot', 'smoke', '5000', str(run1), str(mock_smoke), str(fw_code), str(fw_vars)],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r1.returncode, 0, r1.stderr)
            self.assertIn('Boot milestones and eight timer wakes observed:', r1.stdout)
            self.assertEqual((run1 / 'ovmf_code.fd').read_bytes(), fw_code.read_bytes())
            self.assertEqual((run1 / 'ovmf_vars.fd').read_bytes(), fw_vars.read_bytes())
            cmd1 = json.loads((run1 / 'qemu-command.json').read_text(encoding='utf-8'))
            self.assertEqual(cmd1[0], str(mock_smoke))
            self.assertIn('-cpu', cmd1)
            self.assertIn('Haswell', cmd1)
            self.assertIn('-display', cmd1)

            # 2. Arrival + -bios mode + timeout termination (mock sleeps 10s after writing serial).
            run2 = tmp / 'run-arrival'
            run2.mkdir()
            mock_arr = tmp / 'mock_qemu_arrival.sh'
            mock_arr.write_text(
                f'#!/bin/sh\ncat > "{run2 / "serial.log"}" <<\'EOF\'\n{arrival_log}EOF\nsleep 10\n',
                encoding='utf-8',
            )
            mock_arr.chmod(0o755)
            r2 = subprocess.run(
                [str(tool), '--boot', 'arrival', '300', str(run2), str(mock_arr), str(fw_code), '-'],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertEqual(r2.returncode, 0, r2.stderr)
            self.assertIn('OVMF observed the validated physical entry return EFI_NOT_READY:', r2.stdout)
            cmd2 = json.loads((run2 / 'qemu-command.json').read_text(encoding='utf-8'))
            self.assertIn('-bios', cmd2)

            # 3. Negative twin: incomplete serial log fails with Inspect <serial>.
            run3 = tmp / 'run-bad'
            run3.mkdir()
            mock_bad = tmp / 'mock_qemu_bad.sh'
            mock_bad.write_text(
                f'#!/bin/sh\nprintf "Hello from Omega\\r\\n" > "{run3 / "serial.log"}"\nexit 0\n',
                encoding='utf-8',
            )
            mock_bad.chmod(0o755)
            r3 = subprocess.run(
                [str(tool), '--boot', 'smoke', '5000', str(run3), str(mock_bad), str(fw_code), '-'],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
            )
            self.assertNotEqual(r3.returncode, 0)
            self.assertIn('Inspect ', r3.stderr)

    def test_resolve_firmware_via_pure_omega_harness_cli(self):
        import os
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory).resolve()
            fake_qemu = tmp / 'qemu bin' / 'qemu-system-x86_64'
            fake_qemu.parent.mkdir()
            fake_qemu.write_bytes(b'')
            combined = tmp / 'combined.fd'
            combined.write_bytes(b'FW')
            with patch.dict(os.environ, {'OVMF': str(combined)}, clear=False):
                code, vars_p = boot.resolve_firmware(fake_qemu)
                self.assertEqual(code, combined)
                self.assertIsNone(vars_p)
            with patch.dict(os.environ, {'OVMF': str(tmp / 'missing.fd')}, clear=False):
                with self.assertRaisesRegex(ValueError, 'OVMF does not name a firmware file'):
                    boot.resolve_firmware(fake_qemu)
            share = fake_qemu.parent / 'share'
            share.mkdir()
            (share / 'edk2-x86_64-code.fd').write_bytes(b'C')
            (share / 'edk2-i386-vars.fd').write_bytes(b'V')
            env_no_ovmf = {k: v for k, v in os.environ.items() if k != 'OVMF'}
            with patch.dict(os.environ, env_no_ovmf, clear=True):
                code2, vars2 = boot.resolve_firmware(fake_qemu)
                self.assertEqual(code2, share / 'edk2-x86_64-code.fd')
                self.assertEqual(vars2, share / 'edk2-i386-vars.fd')


if __name__ == '__main__':
    unittest.main()
