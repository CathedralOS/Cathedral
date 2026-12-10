"""Soak bookkeeping: provider heap reports and cycle numbering across boots via pure-Omega desktop-soak."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import omega_tool

_REPO = Path(__file__).resolve().parents[2]


def _run_soak(*args):
    tool = omega_tool.ensure_native_tool('desktop-soak')
    result = subprocess.run([str(tool), *(str(a) for a in args)], cwd=_REPO,
                            stdin=subprocess.DEVNULL, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError((result.stderr or result.stdout).strip() or f'desktop-soak {args[0]} failed')
    return result.stdout


def _analyze_text(log):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / 'delta.log'
        p.write_text(log, encoding='utf-8')
        return json.loads(_run_soak('analyze', p, '0'))


class SoakTests(unittest.TestCase):
    def test_heap_reports_keep_phase_live_peak_failures_and_capacity(self):
        log = ('Cathedral Rust lab: Cathedral objects heap: recovered live=66720 peak=66796 largest=9432 failures=0 capacity=229376 pages=256 frames=532\n'
               'noise\nCathedral objects heap: committed live=134408 peak=160332 largest=9432 failures=1 capacity=229376 pages=276 frames=552\n'
               'Cathedral objects heap: prepared live=1 peak=2 largest=3 failures=0 capacity=4\n')
        reports = _analyze_text(log)['heaps']
        self.assertEqual([r['phase'] for r in reports], ['recovered', 'committed'])
        self.assertEqual(reports[1], dict(phase='committed', live=134408, peak=160332, failures=1, capacity=229376, pages=276, frames=552))

    def test_reclamation_samples_keep_slot_pages_frames_and_free_slots(self):
        log = ('Cathedral Rust lab: STORAGE_TRACE matrix-reclaimed 3 40 96 612 20\n'
               'Cathedral Rust lab: STORAGE_TRACE matrix-budget 1024 4096 40 96\n'
               'Cathedral Rust lab: STORAGE_TRACE matrix-reclaimed 1 24 64 420 26\n')
        self.assertEqual(_analyze_text(log)['accounts'], [
            dict(slot=3, private_pages=40, reader_pages=96, frames=612, free_slots=20),
            dict(slot=1, private_pages=24, reader_pages=64, frames=420, free_slots=26)])

    def test_shell_account_samples_keep_pages_frames_and_free_slots(self):
        log = 'Cathedral Rust lab: STORAGE_TRACE shell-account 12 40 300 26\nSTORAGE_TRACE shell-account 12 41 301 25\n'
        self.assertEqual(_analyze_text(log)['shell'], [
            dict(private_pages=12, reader_pages=40, frames=300, free_slots=26),
            dict(private_pages=12, reader_pages=41, frames=301, free_slots=25)])

    def test_cold_boot_continues_the_fresh_boot_numbering(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            info0 = json.loads(_run_soak('resume', output / 'soak-boot-1.json'))
            self.assertEqual((info0['cycles_before'], info0['last_token']), (0, ''))
            (output / 'soak-boot-1.json').write_text(json.dumps(dict(nested_depth=2, reboot=False, cycles=[dict(cycle=1, token='c1'), dict(cycle=2, token='c2'), dict(cycle=3, token='c3')])))
            info1 = json.loads(_run_soak('resume', output / 'soak-boot-1.json'))
            self.assertEqual((info1['cycles_before'], info1['last_token']), (3, 'c3'))

    def test_self_test_summary_invariants_and_space_path(self):
        out = _run_soak('--self-test')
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
            parsed = json.loads(_run_soak('analyze', log_path, '0'))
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
