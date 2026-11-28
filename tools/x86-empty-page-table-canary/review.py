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



def exercise(compiler, package, target, output):
    with tempfile.TemporaryDirectory(prefix='x86-page-exercise-', dir=output) as temporary:
        project = Path(temporary)
        shutil.copyfile(Path(__file__).with_name('hosted-check.omg'), project / 'main.omg')
        (project / 'build.omg').write_text(f'''use {{omega}}/build/dependency.omg;
use main.omg;

machine build(builder: @mutable BuildPlan) {{
    builder.product = BuildProduct::Application {{ name: "cathedral_checked_empty_pages" }};
    let mutable pages: DependencyDescription = |dependency|::from_source(Source::Path {{ location: "../{package.name}" }});
    |dependency|::with_alias(@mutable pages, "paging_images");
    _ = Build::dependency(builder, pages);
    let mutable facts: DependencyDescription = |dependency|::from_source(Source::Path {{ location: "../../source/platform/drivers/facts" }});
    |dependency|::with_alias(@mutable facts, "facts");
    _ = Build::dependency(builder, facts);
    Build::bind(builder, {target}::ProgramEntry, |main|::main);
}}
''')
        native = project / 'build/native'
        entry = str(project / 'build.omg')
        for command in (
            [compiler, 'packages', 'update', '--project', str(project), '--target', target],
            [compiler, 'build', '--target', target, '--build-dir', str(native), entry],
            [native / ('omega-program.exe' if target == 'windows_x86_64' else 'omega-program')],
            [compiler, 'run', '--target', target, entry],
        ):
            subprocess.run(command, cwd=ROOT, check=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', default=os.environ.get('OMEGA_BIN', 'omega'))
    parser.add_argument('--target', default='uefi_x86_64')
    parser.add_argument('--exercise-host', choices=('linux_x86_64', 'linux_arm64', 'macos_arm64', 'windows_x86_64'),
                        help='Run the zero-page and dirty-last-slot checks in both Psi and native code on this host.')
    args = parser.parse_args()
    output = ROOT / 'build'
    output.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='x86-page-validation-', dir=output) as temporary:
        project = Path(temporary)
        shutil.copytree(ROOT / 'source/kernel/arch' / VALIDATION, project / VALIDATION)
        (project / 'build.omg').write_text(PACKAGE)
        subprocess.run([args.compiler, 'packages', 'update', '--project', str(project),
                        '--target', args.target], cwd=ROOT, check=True)
        if args.exercise_host:
            exercise(args.compiler, project, args.exercise_host, output)


if __name__ == '__main__':
    main()
