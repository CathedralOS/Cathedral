"""Keep the native adapter matched to the kernel and reject invalid process images."""
import re
import struct
import unittest

from build import ABI, ROOT, validate


def image(*, entry=0x8000000000, flags=5, address=0x8000000000, kind=1):
    data = bytearray(8192)
    data[:8] = b'\x7fELF\x02\x01\x01\0'
    struct.pack_into('<HHIQQQIHHHHHH', data, 16, 2, 62, 1, entry, 64, 0, 0,
                     64, 56, 1, 0, 0, 0)
    struct.pack_into('<IIQQQQQQ', data, 64, kind, flags, 4096, address, address, 4096, 4096, 4096)
    return data


class BoundaryTests(unittest.TestCase):
    def test_admitted_entry_and_permissions(self):
        validate(image())
        for data in (image(entry=0), image(flags=7), image(flags=6),
                     image(address=0x8000001000), image(kind=2), image()[:100]):
            with self.subTest(header=data[:128]):
                with self.assertRaises(ValueError):
                    validate(data)

    def test_native_calls_match_the_kernel_abi(self):
        contract = (ROOT / 'source-rs/kernel/contracts/user.rs').read_text(encoding='utf-8')
        numbers = dict(re.findall(r'pub const (\w+): u64 = (\d+);', contract))
        assembly = (ABI / 'entry.S').read_text(encoding='utf-8')
        calls = re.findall(r'(?:mov eax, (\d+)|xor eax, eax)\s*// (\w+)[^\n]*\n', assembly)
        self.assertEqual(len(calls), 180)  # source sites, including the shared-access macro
        for number, name in calls:
            self.assertEqual(int(number or '0'), int(numbers[name]), name)
        arm64_assembly = (ABI.parent / 'aarch64/entry.S').read_text(encoding='utf-8')
        arm64_calls = re.findall(r'mov x8, #(\d+)\s*// (\w+)[^\n]*\n', arm64_assembly)
        self.assertGreaterEqual(len(arm64_calls), 50)
        for number, name in arm64_calls:
            self.assertEqual(int(number), int(numbers[name]), name)

    def test_table_order_matches_the_omega_layout(self):
        declaration = (ABI.parents[1] / 'kernel.omg').read_text(encoding='utf-8')
        fields = re.findall(r'^    (\w+): address;', declaration, re.MULTILINE)
        expected = ['yield' if field == 'yield_now' else field for field in fields]
        for arch in ('x86_64', 'aarch64'):
            assembly = (ABI.parent / arch / 'entry.S').read_text(encoding='utf-8')
            table = re.findall(r'^    \.quad cathedral_(\w+)$', assembly, re.MULTILINE)
            self.assertEqual(expected, table, arch)
            self.assertEqual(len(table), 116, arch)
            self.assertEqual(table[-21:], [
                'memory_allocate_raw',
                'memory_address',
                'memory_raw_fill',
                'memory_raw_check',
                'memory_fault_probe',
                'memory_copyout_probe',
                'cpu_read',
                'task_spawn_with',
                'supervision_probe',
                'spin_forever',
                'memory_unmap_object',
                'memory_receive_bad_copyout',
                'endpoint_try_receive',
                'object_try_receive',
                'notify_try_receive',
                'simd_spin_probe',
                'notify_signal_all',
                'notify_signal_wait',
                'memory_map_shared',
                'channels_probe',
                'legacy_spawn_tree',
            ], arch)


if __name__ == '__main__':
    unittest.main()
