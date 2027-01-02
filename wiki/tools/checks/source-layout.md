# Source layout check

[Tools](../index.md) · [Source](../../../tools/checks/source-layout/)

The Omega checker validates the package graph, layer boundaries and
distribution profiles. It shares [literal dependency discovery](../../../tools/packaging/manifest-paths/scan.omg)
with the component packager, including support for whitespace and comments
around `location` fields and `path` calls. Both tools reject unsupported
path expressions and manifests with more than 128 local path entries.

Run from the repository root.

```bash
omega run --psi-work-budget 100000000 tools/checks/source-layout/build.omg -- --root /
omega run --psi-work-budget 100000000 tools/checks/source-layout/build.omg -- --self-test
omega run --psi-work-budget 100000000 tools/checks/source-layout/build.omg -- --check-edge platform/contracts kernel/contracts
```

The checker reads the Omega package graph under `source/`, the distribution
profile and the profiles under `tools/boot/profiles/`. It checks executable
entries even without a package label. Each must point to a `main.omg` with
a sibling `build.omg` in the distribution, a platform service or a platform
driver. Folder, copy and configuration records may omit executable fields.
The checker verifies the source layout. Guest tests cover runtime isolation.

You can also build and invoke the pure-Omega binary natively:

```bash
omega build --target linux_x86_64 --build-dir build/host/source-layout tools/checks/source-layout/build.omg
./build/host/source-layout/cathedral_source_layout --self-test
./build/host/source-layout/cathedral_source_layout --root .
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
