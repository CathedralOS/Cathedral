# Source layout check

[Tools](../index.md) · [Source](../../../tools/checks/source-layout/)

The repository layout, package-graph, layer-boundary, and distribution-profile
checker is implemented in pure Omega (`build.omg`, `main.omg`, `rules.omg`,
`bytes.omg`, `omega_scan.omg`, `toml_scan.omg`, `json_scan.omg`, `cli.omg`,
`self_test.omg`) and runs directly via `omega run`.

From the repository root:

```bash
omega run --psi-work-budget 100000000 tools/checks/source-layout/build.omg -- --root /
omega run --psi-work-budget 100000000 tools/checks/source-layout/build.omg -- --self-test
omega run --psi-work-budget 100000000 tools/checks/source-layout/build.omg -- --check-edge platform/contracts kernel/contracts
```

It resolves Omega `build.omg` package paths, checks both distribution profiles and lab profiles, and
rejects forbidden implementation dependencies. It does not compile staged Omega
ports or claim runtime isolation.

You can also build and invoke the pure-Omega binary natively:

```bash
omega --target linux_x86_64 --build-dir build/tools/source-layout tools/checks/source-layout/build.omg
./build/tools/source-layout/omega-program --self-test
./build/tools/source-layout/omega-program --root .
```

Kernel imports of pure hardware facts have an explicit bootstrap allowance. Platform and distribution packages may import the
independent `kernel/contracts` package. They cannot import other kernel
packages or lookalike paths. Public contract packages cannot import
implementations, and kernel packages cannot import platform protocols. The
legacy Omega UEFI declarations remain supported.

Platform packages cannot import kernel implementations; kernel/platform packages
cannot import distribution implementations.

## Formatting

Use the harness to [format changed Omega files](../index.md#before-committing).
The layout check reads the package graph independently of the formatter.
