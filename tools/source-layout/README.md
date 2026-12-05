# Source layout check

The repository layout, package-graph, layer-boundary, and distribution-profile
checker is implemented in pure Omega (`build.omg`, `main.omg`, `rules.omg`,
`bytes.omg`, `omega_scan.omg`, `toml_scan.omg`, `json_scan.omg`, `cli.omg`,
`self_test.omg`).

Run `python tools/source-layout/check.py` from any directory. The launcher
builds `tools/source-layout/build.omg` into `build/tools/source-layout/` when
sources change and invokes the native pure-Omega binary directly. It resolves
Omega `build.omg` package paths, parses `source-rs/Cargo.toml` and member
manifests, checks both distribution profiles and lab profiles, and rejects
forbidden implementation dependencies. It does not compile staged Omega ports
or claim runtime isolation.

You can also build and invoke the pure-Omega binary directly:

```bash
omega --target windows_x86_64 --build-dir build/tools/source-layout tools/source-layout/build.omg
./build/tools/source-layout/omega-program.exe --self-test
./build/tools/source-layout/omega-program.exe --root .
```

The Rust boot-to-UART edge and kernel-to-pure-hardware-facts edges are explicit
bootstrap allowances. Platform and distribution packages may import the independent `kernel/contracts`
package. They cannot import other kernel packages or lookalike paths. Public
contract packages cannot import implementations, and kernel packages cannot import
platform protocols. The legacy Omega UEFI declarations remain supported.

Run `python tools/source-layout/check_test.py` for the dependency-law regression
tests and pure-Omega self-test suite.

Platform packages cannot import kernel implementations;
kernel/platform packages cannot import distribution implementations.

Run `python tools/source-layout/format-rust.py --check` from the repository root
to check all Rust formatting; omit `--check` to format. The command runs Cargo's
formatter and explicitly formats the named bodies included by `mod.rs`, which
`cargo fmt` alone does not follow. Both use the workspace's pinned toolchain.
