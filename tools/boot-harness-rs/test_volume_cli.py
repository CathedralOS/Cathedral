"""Verify the pure-Omega host CoW volume CLI and Python facade."""
import subprocess
import tempfile
import unittest
from pathlib import Path

import volume_cli


class VolumeCliTests(unittest.TestCase):
    def test_pure_omega_self_tests_pass(self):
        binary = volume_cli.ensure_binary()
        result = subprocess.run(
            [str(binary), '--self-test'],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('PASS: volume-cli self-tests', result.stdout)

    def test_format_inspect_open_and_single_copy_recovery(self):
        volume_bytes = 4 * 1024 * 1024
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = root / 'volume.raw'
            out = volume_cli.format_cow(raw, volume_bytes, '0123456789abcdef0123456789abcdef')
            self.assertIn(f'FORMATTED CoW volume; bytes={volume_bytes}', out)
            self.assertEqual(raw.stat().st_size, volume_bytes)

            # Refuses to overwrite an existing volume file.
            with self.assertRaises(RuntimeError):
                volume_cli.format_cow(raw, volume_bytes, '1')

            inspected = volume_cli.inspect(raw, 0, volume_bytes)
            self.assertIn(
                f'VOLUME ready=true generation=1 capacity={volume_bytes - 8192} '
                f'logical_length={volume_bytes - 8192} id=0123456789abcdef0123456789abcdef',
                inspected,
            )
            opened = volume_cli.open_volume(raw, 0, volume_bytes)
            self.assertEqual(opened, inspected)

            # Place inside a guarded disk image (4 KiB head + volume + 4 KiB tail).
            disk = root / 'disk.raw'
            data = bytearray(b'\x5a' * 4096 + raw.read_bytes() + b'\xa5' * 4096)
            disk.write_bytes(data)
            self.assertEqual(volume_cli.open_volume(disk, 4096, volume_bytes), inspected)

            # Single damaged header copy still opens cleanly; both damaged refuses.
            one_hdr = bytearray(data)
            one_hdr[4096 + 17] ^= 0x01
            one_hdr_path = root / 'one-hdr.raw'
            one_hdr_path.write_bytes(one_hdr)
            self.assertEqual(volume_cli.open_volume(one_hdr_path, 4096, volume_bytes), inspected)

            both_hdr = bytearray(one_hdr)
            both_hdr[4096 + 4096 + 17] ^= 0x01
            both_hdr_path = root / 'both-hdr.raw'
            both_hdr_path.write_bytes(both_hdr)
            with self.assertRaises(RuntimeError):
                volume_cli.open_volume(both_hdr_path, 4096, volume_bytes)

            # Single damaged CoW superblock still opens cleanly; both damaged refuses.
            one_sb = bytearray(data)
            one_sb[4096 + 8192 + 33] ^= 0x01
            one_sb_path = root / 'one-sb.raw'
            one_sb_path.write_bytes(one_sb)
            self.assertEqual(volume_cli.open_volume(one_sb_path, 4096, volume_bytes), inspected)

            both_sb = bytearray(one_sb)
            both_sb[4096 + 8192 + 4096 + 33] ^= 0x01
            both_sb_path = root / 'both-sb.raw'
            both_sb_path.write_bytes(both_sb)
            with self.assertRaises(RuntimeError):
                volume_cli.open_volume(both_sb_path, 4096, volume_bytes)

    def test_verify_unchanged_checks_guards_and_records(self):
        volume_bytes = 4 * 1024 * 1024
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = root / 'volume.raw'
            volume_cli.format_cow(raw, volume_bytes, '1')
            guarded = b'\x5a' * 4096 + raw.read_bytes() + b'\xa5' * 4096
            before = root / 'before.raw'
            after = root / 'after.raw'
            before.write_bytes(guarded)
            after.write_bytes(guarded)

            out = volume_cli.verify_unchanged(before, after, 4096, volume_bytes)
            self.assertIn('0 physical bytes differ', out)

            # Flipping a trailing guard byte must be rejected.
            bad_guard = bytearray(guarded)
            bad_guard[-1] ^= 0x01
            bad_guard_path = root / 'bad-guard.raw'
            bad_guard_path.write_bytes(bad_guard)
            with self.assertRaises(RuntimeError):
                volume_cli.verify_unchanged(before, bad_guard_path, 4096, volume_bytes)

            # Different volume ID must be rejected.
            other_raw = root / 'other.raw'
            volume_cli.format_cow(other_raw, volume_bytes, '2')
            other_disk = root / 'other-disk.raw'
            other_disk.write_bytes(b'\x5a' * 4096 + other_raw.read_bytes() + b'\xa5' * 4096)
            with self.assertRaises(RuntimeError):
                volume_cli.verify_unchanged(before, other_disk, 4096, volume_bytes)

    def test_rejects_invalid_format_arguments(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with self.assertRaises(RuntimeError):
                volume_cli.format_cow(root / 'zero-id.raw', 4 * 1024 * 1024, '0')
            with self.assertRaises(RuntimeError):
                volume_cli.format_cow(root / 'unaligned.raw', 4 * 1024 * 1024 + 1, '1')
            with self.assertRaises(RuntimeError):
                volume_cli.format_cow(root / 'too-small.raw', 4096, '1')

    def test_compact_and_grow_preserve_guards_and_backup_safety(self):
        size4 = 4 * 1024 * 1024
        size8 = 8 * 1024 * 1024
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = root / 'vol.raw'
            volume_cli.format_cow(raw, size4, '1')
            disk = root / 'disk.raw'
            original = b'\x5a' * 4096 + raw.read_bytes() + b'\xa5' * 4096
            disk.write_bytes(original)

            out_c = volume_cli.compact(disk, 4096, size4)
            self.assertIn('COMPACT: backup ', out_c)
            self.assertIn('VERIFIED: 0 prepared records', out_c)
            backups = list(root.glob('disk.raw.before-compact-*.raw'))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), original)
            self.assertEqual(list(root.glob('*.compact-*')), [])
            self.assertIn('generation=2', volume_cli.open_volume(disk, 4096, size4))

            # Tampered backup with matching name must refuse without altering disk.
            disk.write_bytes(original)
            tampered = bytearray(backups[0].read_bytes())
            tampered[0] ^= 1
            backups[0].write_bytes(tampered)
            with self.assertRaises(RuntimeError):
                volume_cli.compact(disk, 4096, size4)
            self.assertEqual(disk.read_bytes(), original)
            backups[0].unlink()

            # Grow 4 MiB -> 8 MiB preserves guards and increments generation.
            out_g = volume_cli.grow(disk, 4096, size4, size8)
            self.assertIn(f'engine bytes {size4 - 8192} -> {size8 - 8192}', out_g)
            grown = disk.read_bytes()
            self.assertEqual(len(grown), 4096 + size8 + 4096)
            self.assertEqual(grown[:4096], b'\x5a' * 4096)
            self.assertEqual(grown[-4096:], b'\xa5' * 4096)
            self.assertIn(f'capacity={size8 - 8192}', volume_cli.open_volume(disk, 4096, size8))

            # Shrinking must be refused.
            with self.assertRaises(RuntimeError):
                volume_cli.grow(disk, 4096, size8, size4)

    def test_verify_oracles_reject_empty_volume(self):
        size = 4 * 1024 * 1024
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = root / 'empty.raw'
            volume_cli.format_cow(raw, size, '1')
            disk = root / 'disk.raw'
            disk.write_bytes(b'\x5a' * 4096 + raw.read_bytes() + b'\xa5' * 4096)
            for fn in (
                lambda: volume_cli.verify_guest(disk, 4096, size, 1),
                lambda: volume_cli.verify_objects(disk, 4096, size, 1),
                lambda: volume_cli.verify_retention(disk, 4096, size, 9),
                lambda: volume_cli.verify_colors(disk, 4096, size, 2, 2),
                lambda: volume_cli.verify_notes(disk, 4096, size, 4, 2),
            ):
                with self.assertRaises(RuntimeError):
                    fn()

    def test_seed_fresh_idempotent_update_and_negative_twins(self):
        size = 16 * 1024 * 1024
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = root / 'vol.raw'
            volume_cli.format_cow(raw, size, '1')
            disk = root / 'disk.raw'
            disk.write_bytes(b'\x5a' * 4096 + raw.read_bytes() + b'\xa5' * 4096)

            login_v1 = root / 'login_v1.elf'
            login_v1.write_bytes(b'\x7fELF' + b'L1' * 3000)
            login_v2 = root / 'login_v2.elf'
            login_v2.write_bytes(b'\x7fELF' + b'L2' * 3500)
            users = root / 'users.empty'
            users.write_bytes(b'')
            matrix = root / 'matrix.elf'
            matrix.write_bytes(b'\x7fELF' + b'MX' * 2500)
            bad = root / 'bad.bin'
            bad.write_bytes(b'Not an ELF.')
            oversized = root / 'too_big.elf'
            oversized.write_bytes(b'\x7fELF' + b'\x00' * (2 * 1024 * 1024 + 1))

            out1 = volume_cli.seed(disk, 4096, size, [(0, login_v1), (0, users), (2, matrix)])
            self.assertIn('SEEDED 3 new and 0 updated program objects in root 0', out1)

            before_idem = root / 'before_idem.raw'
            before_idem.write_bytes(disk.read_bytes())
            out2 = volume_cli.seed(disk, 4096, size, [(0, login_v1), (0, users), (2, matrix)])
            self.assertIn('SEEDED 0 new and 0 updated program objects in root 0', out2)
            volume_cli.verify_unchanged(before_idem, disk, 4096, size)

            out3 = volume_cli.seed(disk, 4096, size, [(0, login_v2), (0, users), (2, matrix)])
            self.assertIn('SEEDED 0 new and 1 updated program objects in root 0', out3)

            # Negative twins: oversized program and overwriting non-ELF Users folder must refuse.
            with self.assertRaises(RuntimeError):
                volume_cli.seed(disk, 4096, size, [(0, oversized)])
            with self.assertRaises(RuntimeError):
                volume_cli.seed(disk, 4096, size, [(0, login_v2), (0, bad)])

    def test_capacity_fixture_fills_root_quota_cleanly(self):
        size = 16 * 1024 * 1024
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = root / 'vol.raw'
            volume_cli.format_cow(raw, size, '1')
            disk = root / 'disk.raw'
            disk.write_bytes(b'\x5a' * 4096 + raw.read_bytes() + b'\xa5' * 4096)
            prog = root / 'prog.elf'
            prog.write_bytes(b'\x7fELF' + b'P' * 5000)
            volume_cli.seed(disk, 4096, size, [(0, prog)])

            out = volume_cli.capacity_fixture(disk, 4096, size)
            self.assertIn('CAPACITY FIXTURE:', out)
            self.assertIn('empty creation refused; collection cannot reclaim live data', out)
            self.assertIn('VOLUME ready=true', volume_cli.open_volume(disk, 4096, size))

    def test_install_upgrade_hierarchy_and_args_file_with_spaces(self):
        size = 32 * 1024 * 1024
        mig = volume_cli.ROOT / 'source-rs/distribution/migrations/readable-labels.txt'

        def make_elf(tag: bytes, title: str | None = None) -> bytes:
            body = bytearray(b'\x7fELF\x02\x01\x01\x00' + tag + b'\x00' * 5000)[:5000]
            if title is not None:
                footer = bytearray(32)
                footer[:8] = b'CTHTIT01'
                tb = title.encode('ascii')
                footer[8:8 + len(tb)] = tb
                body += footer
            return bytes(body)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = root / 'vol.raw'
            volume_cli.format_cow(raw, size, '1')
            disk = root / 'disk.raw'
            disk.write_bytes(b'\x5a' * 4096 + raw.read_bytes() + b'\xa5' * 4096)

            p_login = root / 'login.elf'; p_login.write_bytes(make_elf(b'login', 'LOGIN'))
            p_users = root / 'users.bin'; p_users.write_bytes(b'')
            p_tpl   = root / 'tpl.elf';   p_tpl.write_bytes(make_elf(b'tpl'))
            p_desk  = root / 'desk.elf';  p_desk.write_bytes(make_elf(b'desk', 'LAUNCHER'))
            p_notes = root / 'notes.elf'; p_notes.write_bytes(make_elf(b'notes', 'NOTES'))
            p_col   = root / 'col.elf';   p_col.write_bytes(make_elf(b'col', 'COLORS'))
            p_nest  = root / 'nest.elf';  p_nest.write_bytes(make_elf(b'nest', 'NESTED'))
            p_ui1   = root / 'ui1.elf';   p_ui1.write_bytes(make_elf(b'ui1', 'OMEGA UI'))
            p_ui2   = root / 'ui2.elf';   p_ui2.write_bytes(make_elf(b'ui2', 'OMEGA UI'))

            programs = [(0, p_login), (0, p_users), (0, p_tpl), (3, p_desk), (3, p_notes), (3, p_col)]
            additions = [
                'Nested', str(p_nest), '-',
                'Nested/Login', str(p_desk), '-',
                'Nested/Users', '@folder', '-',
                'Nested/Users/Template', str(p_tpl), '-',
                'Nested/Users/Template/Matrix', '@matrix-config', '-',
                'Nested/Users/Template/Nested', '@copy=Nested', '-',
                'Omega UI', str(p_ui1), '-',
            ]
            out1 = volume_cli.install(disk, 4096, size, str(mig), True, programs, additions)
            self.assertIn('SEEDED 6 new and 0 updated program objects in root 0', out1)
            self.assertIn('COMPACT: backup ', out1)
            receipts = dict(
                line.removeprefix('REALM_PROGRAM ').rsplit(' ', 1)
                for line in out1.splitlines()
                if line.startswith('REALM_PROGRAM ')
            )
            self.assertIn('Omega UI', receipts)
            self.assertEqual(len(receipts['Omega UI']), 64)

            # Update "Omega UI" passing previous digest from receipt.
            additions2 = list(additions)
            additions2[-2] = str(p_ui2)
            additions2[-1] = receipts['Omega UI']
            out2 = volume_cli.install(disk, 4096, size, str(mig), True, programs, additions2)
            receipts2 = dict(
                line.removeprefix('REALM_PROGRAM ').rsplit(' ', 1)
                for line in out2.splitlines()
                if line.startswith('REALM_PROGRAM ')
            )
            self.assertNotEqual(receipts2['Omega UI'], receipts['Omega UI'])

            # Idempotent upgrade-hierarchy on already-upgraded image reports already installed.
            uh = volume_cli.upgrade_hierarchy(disk, 4096, size, additions2)
            self.assertIn('HIERARCHY: already installed', uh)

            # Negative twin: verify-desktop must refuse an image with no User 1 / notes / colors.
            realm_pairs = [
                ('Nested', str(p_nest)),
                ('Nested/Login', str(p_desk)),
                ('Nested/Users', '@folder'),
                ('Nested/Users/Template', str(p_tpl)),
                ('Nested/Users/Template/Matrix', '@matrix-config'),
                ('Nested/Users/Template/Nested', '@copy=Nested'),
                ('Omega UI', str(p_ui2)),
            ]
            with self.assertRaises(RuntimeError):
                volume_cli.verify_desktop(disk, 4096, size, programs, realm_pairs)


if __name__ == '__main__':
    unittest.main()



