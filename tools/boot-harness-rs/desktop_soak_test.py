"""Soak bookkeeping: provider heap reports and cycle numbering across boots."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from desktop_soak import cycles_before, exercise, heap_reports, last_token, reclaimed, shell_accounts


class SoakTests(unittest.TestCase):
    def test_failed_phase_preserves_progress_without_completing_a_cycle(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            (output / 'serial.log').write_text('')
            with patch('desktop_soak.Nested') as nested:
                nested.return_value.enter.side_effect = AssertionError('desktop stalled')
                with self.assertRaisesRegex(AssertionError, 'desktop stalled'):
                    exercise(output, None, None, None, 1024, 768, False, 1, nested_depth=1)
            progress = json.loads((output / 'soak-progress-boot-1.json').read_text())
            self.assertEqual((progress['cycle'], progress['phase'], progress['status']), (1, 'enter-1', 'failed'))
            self.assertIn('enter-1', progress['phases'])
            self.assertEqual(cycles_before(output), 0)
            self.assertFalse((output / 'soak-boot-1.json').exists())

    def test_heap_reports_keep_phase_live_peak_failures_and_capacity(self):
        log = ('Cathedral Rust lab: Cathedral objects heap: recovered live=66720 peak=66796 largest=9432 failures=0 capacity=229376 pages=256 frames=532\n'
               'noise\nCathedral objects heap: committed live=134408 peak=160332 largest=9432 failures=1 capacity=229376 pages=276 frames=552\n'
               'Cathedral objects heap: prepared live=1 peak=2 largest=3 failures=0 capacity=4\n')
        reports = heap_reports(log)
        self.assertEqual([r['phase'] for r in reports], ['recovered', 'committed'])
        self.assertEqual(reports[1], dict(phase='committed', live=134408, peak=160332, failures=1, capacity=229376, pages=276, frames=552))

    def test_reclamation_samples_keep_slot_pages_frames_and_free_slots(self):
        log = ('Cathedral Rust lab: STORAGE_TRACE matrix-reclaimed 3 40 96 612 20\n'
               'Cathedral Rust lab: STORAGE_TRACE matrix-budget 1024 4096 40 96\n'
               'Cathedral Rust lab: STORAGE_TRACE matrix-reclaimed 1 24 64 420 26\n')
        self.assertEqual(reclaimed(log), [
            dict(slot=3, private_pages=40, reader_pages=96, frames=612, free_slots=20),
            dict(slot=1, private_pages=24, reader_pages=64, frames=420, free_slots=26)])

    def test_shell_account_samples_keep_pages_frames_and_free_slots(self):
        log = 'Cathedral Rust lab: STORAGE_TRACE shell-account 12 40 300 26' + chr(10) + 'STORAGE_TRACE shell-account 12 41 301 25' + chr(10)
        self.assertEqual(shell_accounts(log), [
            dict(private_pages=12, reader_pages=40, frames=300, free_slots=26),
            dict(private_pages=12, reader_pages=41, frames=301, free_slots=25)])

    def test_cold_boot_continues_the_fresh_boot_numbering(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            self.assertEqual(cycles_before(output), 0)
            self.assertEqual(last_token(output), '')
            (output / 'soak-boot-1.json').write_text(json.dumps(dict(nested_depth=2, reboot=False, cycles=[dict(cycle=1, token='c1'), dict(cycle=2, token='c2'), dict(cycle=3, token='c3')])))
            self.assertEqual(cycles_before(output), 3)
            self.assertEqual(last_token(output), 'c3')

    def test_self_test_summary_invariants_and_space_path(self):
        import desktop_soak
        out = desktop_soak._run_soak_tool(['--self-test'])
        self.assertIn('PASS: desktop-soak self-test', out)
        with tempfile.TemporaryDirectory(prefix='soak with spaces ') as directory:
            log_path = Path(directory) / 'my serial.log'
            log_path.write_text(
                'Cathedral objects heap: recovered live=40000 peak=100000 largest=9000 failures=0 capacity=200000 pages=250 frames=500\n'
                'Cathedral objects heap: committed live=45000 peak=190000 largest=9000 failures=1 capacity=200000 pages=240 frames=490\n'
                'STORAGE_TRACE shell-account 12 40 300 26\n'
                'STORAGE_TRACE shell-account 10 42 295 28\n'
                'STORAGE_TRACE matrix-reclaimed 2 20 50 400 25\n',
                encoding='utf-8',
            )
            parsed = desktop_soak._analyze_file(log_path, 0)
            self.assertEqual(parsed['heap_live_end'], 45000)
            self.assertEqual(parsed['heap_peak'], 190000)
            self.assertEqual(parsed['heap_capacity'], 200000)
            self.assertEqual(parsed['provider_pages_low'], 240)
            self.assertEqual(parsed['provider_frames_low'], 490)
            self.assertFalse(parsed['heap_alloc_ok'])
            self.assertFalse(parsed['heap_headroom_ok'])
            self.assertEqual(parsed['shell_low'], [10, 40, 295, 28])
            self.assertEqual(parsed['account'], dict(slot=2, private_pages=20, reader_pages=50, frames=400, free_slots=25))


if __name__ == '__main__':
    unittest.main()
