"""Verify the pure-Omega ELF64 trimmer CLI and Python facade."""
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import elf_trim


def make_elf64(payload, *, debug=b'', class_byte=2, phoff=64, filesz=None):
    data = bytearray(256)
    data[:6] = bytes([0x7f, ord('E'), ord('L'), ord('F'), class_byte, 1])
    struct.pack_into('<Q', data, 0x20, phoff)
    struct.pack_into('<Q', data, 0x28, 256 + len(payload))
    struct.pack_into('<HH', data, 0x36, 56, 1)
    struct.pack_into('<HHH', data, 0x3a, 64, 2, 1)
    if phoff + 56 <= len(data):
        seg_filesz = len(payload) if filesz is None else filesz
        struct.pack_into('<IIQQQQQQ', data, phoff, 1, 5, 256, 0x400000, 0,
                         seg_filesz, seg_filesz + 4096, 4096)
    return bytes(data) + payload + debug


class ElfTrimTests(unittest.TestCase):
    def test_pure_omega_self_tests_pass(self):
        binary = elf_trim._ensure_binary()
        result = subprocess.run([str(binary), '--self-test'], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('PASS: elf-trim self-tests', result.stdout)

    def test_trim_drops_debug_zeros_sections_and_appends_title(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / 'input.elf'
            dest = root / 'nested' / 'trimmed.elf'
            payload = b'kernel-loadable-code' * 16
            source.write_bytes(make_elf64(payload, debug=b'Z' * 8192))

            written = elf_trim.trim(source, dest, 'USER TEMPLATE')
            trimmed = dest.read_bytes()
            self.assertEqual(written, len(trimmed))
            self.assertEqual(len(trimmed), 256 + len(payload) + 32)
            self.assertEqual(trimmed[256:256 + len(payload)], payload)
            self.assertEqual(struct.unpack_from('<Q', trimmed, 0x28), (0,))
            self.assertEqual(struct.unpack_from('<HHH', trimmed, 0x3a), (0, 0, 0))
            self.assertEqual(trimmed[-32:], b'CTHTIT01USER TEMPLATE' + b'\0' * 11)
            self.assertEqual(elf_trim.loadable_bytes(source), trimmed[:-32])

    def test_title_record_validation(self):
        self.assertEqual(elf_trim.title_record(None), b'')
        self.assertEqual(elf_trim.title_record('OMEGA UI'), b'CTHTIT01OMEGA UI' + b'\0' * 16)
        for bad in ('', ' LEAD', 'TRAIL ', '12345678901234', 'BAD\tTAB', 123):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, 'display_title must be'):
                elf_trim.title_record(bad)

    def test_rejects_malformed_elf_inputs(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad_magic = root / 'bad.elf'
            bad_magic.write_bytes(make_elf64(b'abc', class_byte=1))
            with self.assertRaisesRegex(ValueError, 'is not an ELF64 file'):
                elf_trim.loadable_bytes(bad_magic)

            bad_phoff = root / 'phoff.elf'
            bad_phoff.write_bytes(make_elf64(b'abc', phoff=4090))
            with self.assertRaisesRegex(ValueError, 'program headers must sit in the first page'):
                elf_trim.loadable_bytes(bad_phoff)

            past_eof = root / 'past_eof.elf'
            past_eof.write_bytes(make_elf64(b'abc', filesz=99999))
            with self.assertRaisesRegex(ValueError, 'loadable segment reaches past the file'):
                elf_trim.loadable_bytes(past_eof)


if __name__ == '__main__':
    unittest.main()
