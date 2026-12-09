"""Select the package and build commands supported by the chosen Omega binary."""
from dataclasses import dataclass
import json
import subprocess


@dataclass(frozen=True)
class CompilerCLI:
    profile: dict
    update: tuple
    build_manifest: bool

    def compile(self, project, output, *, target=None, timings=False, disable_optimizations=()):
        args = ['build'] if self.build_manifest else []
        if timings:
            args.append('--timings')
        if target:
            args += ['--target', target]
        for optimization in disable_optimizations:
            args += ['--disable-optimization', optimization]
        return args + ['--build-dir', str(output),
                       str(project / ('build.omg' if self.build_manifest else 'main.omg'))]


def identify(compiler):
    try:
        raw = subprocess.check_output([str(compiler), '--build-profile'], text=True,
                                      stderr=subprocess.PIPE)
    except subprocess.CalledProcessError as error:
        if 'unrecognized option `--build-profile`' not in (error.stderr or ''):
            raise
        usage = subprocess.check_output([str(compiler), '--help'], text=True)
        if 'omega packages update ' not in usage:
            raise ValueError(f'Cannot identify package update command for {compiler}') from error
        version = subprocess.check_output([str(compiler), '--version'], text=True).strip()
        return CompilerCLI({'version': version}, ('packages', 'update'), 'omega build ' in usage)
    profile = json.loads(raw)
    if profile.get('opt_level') not in ('1', '2', '3', 's', 'z'):
        raise ValueError('an optimized Omega compiler is required')
    return CompilerCLI(profile, ('update',), False)
