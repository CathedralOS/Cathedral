#!/usr/bin/env python3
"""Check the detached x86 page-image validators with their production dependencies."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
VALIDATION = Path('isa/x86_64/memory/validation')
PACKAGE = '''use {omega}/build/dependency.omg;

machine build(builder: @mutable BuildPlan) {
    builder.product = BuildProduct::Package { name: "cathedral_arch_page_validation" };
    let mutable facts: DependencyDescription = |dependency|::from_source(Source::Path { location: "../../source/platform/drivers/facts" });
    |dependency|::with_alias(@mutable facts, "facts");
    _ = Build::dependency(builder, facts);
    let mutable paging: DependencyDescription = |dependency|::from_source(Source::Path { location: "../../source/kernel/boot/policy/x86_64-paging" });
    |dependency|::with_alias(@mutable paging, "paging");
    _ = Build::dependency(builder, paging);
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', default=os.environ.get('OMEGA_BIN', 'omega'))
    parser.add_argument('--target', default='uefi_x86_64')
    args = parser.parse_args()
    output = ROOT / 'build'
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='x86-page-validation-', dir=output) as temporary:
        project = Path(temporary)
        shutil.copytree(ROOT / 'source/kernel/arch' / VALIDATION, project / VALIDATION)
        (project / 'build.omg').write_text(PACKAGE)
        subprocess.run([args.compiler, 'packages', 'update', '--project', str(project),
                        '--target', args.target], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
