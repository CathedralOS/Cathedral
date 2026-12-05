"""Dependency-law regressions: public API exceptions must not admit implementations."""
import subprocess
import unittest
from check import check_edge, ensure_binary


class OwnershipTests(unittest.TestCase):
    def test_userspace_can_import_public_kernel_contracts(self):
        for source in ('platform/libraries/user-runtime', 'platform/contracts',
                       'distribution/applications/example'):
            check_edge(source, 'kernel/contracts')

    def test_userspace_cannot_import_kernel_implementation_or_lookalike(self):
        for source in ('platform/services/display', 'distribution/desktop'):
            for target in ('kernel/core', 'kernel/arch', 'kernel/boot/uefi',
                           'kernel/contracts-extra', 'kernel/contracts/internal-provider'):
                with self.subTest(source=source, target=target), self.assertRaises(ValueError):
                    check_edge(source, target)

    def test_contracts_cannot_hide_provider_dependencies(self):
        for source in ('kernel/contracts', 'kernel/contracts/nested',
                       'platform/contracts', 'platform/contracts/display',
                       'platform/libraries/block-device', 'distribution/matrix/contracts'):
            for target in ('kernel/core', 'platform/services/display',
                           'platform/libraries/user-runtime', 'distribution/libraries/boot-scene'):
                with self.subTest(source=source, target=target), self.assertRaises(ValueError):
                    check_edge(source, target)

    def test_kernel_cannot_import_platform_protocols(self):
        for source in ('kernel/core', 'kernel/arch', 'kernel/boot/uefi', 'kernel/contracts'):
            with self.subTest(source=source), self.assertRaises(ValueError):
                check_edge(source, 'platform/contracts')

    def test_existing_bootstrap_and_distribution_boundaries(self):
        check_edge('kernel/boot/uefi', 'platform/drivers/uart_16550')
        check_edge('kernel/arch', 'platform/drivers/facts')
        check_edge('contracts/uefi/raw', 'contracts/uefi/scalars')
        check_edge('distribution/desktop', 'distribution/libraries/boot-scene')
        for source in ('platform/libraries/matrix', 'kernel/core'):
            with self.assertRaises(ValueError):
                check_edge(source, 'distribution/libraries/boot-scene')
        with self.assertRaises(ValueError):
            check_edge('kernel/contracts', 'platform/drivers/facts')
        with self.assertRaises(ValueError):
            check_edge('contracts/uefi/raw', 'platform/libraries/uefi')

    def test_stock_matrix_extensions_cannot_become_platform_dependencies(self):
        check_edge('distribution/matrix', 'platform/libraries/matrix')
        check_edge('distribution/matrix/contracts', 'platform/contracts')
        for source in ('platform/libraries/matrix', 'platform/contracts', 'kernel/core'):
            with self.assertRaises(ValueError):
                check_edge(source, 'distribution/matrix/contracts')
        with self.assertRaises(ValueError):
            check_edge('distribution/matrix/contracts', 'distribution/matrix')

    def test_independent_omega_matrix_can_compose_only_its_own_distribution_pieces(self):
        check_edge('distribution/lab/matrix-composition/native', 'distribution/lab/matrix-composition/process')
        check_edge('distribution/applications/split/native', 'distribution/applications/split/process')
        for target in ('distribution/matrix/configuration', 'distribution/lab/matrix-composition-extra',
                       'distribution/applications/chooser/app'):
            with self.assertRaises(ValueError):
                check_edge('distribution/lab/matrix-composition/native', target)
            with self.assertRaises(ValueError):
                check_edge('distribution/applications/split/native', target)
        with self.assertRaises(ValueError):
            check_edge('distribution/applications/split', 'distribution/lab/matrix-composition/process')

    def test_alternative_matrix_is_independent_of_stock_distribution(self):
        for source in ('distribution/lab/matrix-composition/process', 'distribution/applications/split'):
            check_edge(source, 'platform/libraries/matrix')
            check_edge(source, 'platform/libraries/user-runtime')
            for target in ('distribution/matrix', 'distribution/matrix/contracts', 'distribution/desktop'):
                with self.assertRaises(ValueError):
                    check_edge(source, target)

    def test_pure_omega_self_tests_pass(self):
        binary = ensure_binary()
        result = subprocess.run([str(binary), '--self-test'], stdin=subprocess.DEVNULL,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('PASS: source-layout self-tests', result.stdout)


if __name__ == '__main__':
    unittest.main()
