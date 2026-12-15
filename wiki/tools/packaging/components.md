# Packaging native Omega applications

[Tools](../index.md) · [Source](../../../tools/packaging/component/)

An intermediate object used to link a component and a standalone program
can both use ELF. Only the standalone program targets the
[Cathedral executable contract](../../spec/execution/executables.md).
Changing the installed encoding leaves the choice of intermediate format
to the toolchain.

The pure-Omega host tools in this directory package and validate native Omega
components without Python:

- [packager](../../../tools/packaging/component/packager/build.omg): resolves the checked-in package closure,
  computes compiler/source/output hashes, and verifies/writes `receipt.json`.
- [elf](../../../tools/packaging/component/elf/build.omg): validates restricted component and standalone user ELFs
  and preserves relative code/data spacing.
- [../omega-user/builder](../../../tools/packaging/user/builder/build.omg): orchestrates
  component compilation (`build-component`) and standalone user ELF linking
  (`build-user`).

```sh
omega build tools/packaging/component/elf/build.omg
omega build tools/packaging/component/packager/build.omg
omega build tools/packaging/user/builder/build.omg
```

Standalone component wrappers contain `build.omg`, usually `main.omg`, and
may carry `link.json`, `process.json`, or a local `.gitignore`. For this
layout the builder passes the complete root inventory to Omega, so a nested
wrapper and its enclosing package agree on the captured files. The component
receipt records this capture mode and hashes the files that exist. Packages
with additional sources keep Omega’s default import-based discovery.

## Historical Cargo wrapper

These notes describe the retired Rust component pipeline. For current builds use the [Omega process guide](programs.md).

Cargo invoked this through build scripts that still wrap an Omega component
(`cathedral-stock-matrix`'s `bridge/native` policy consumer); F5 needs no extra preparation
after the compiler has been built. Output is under `build/omega-component/`,
with compiler/source fingerprints, ELF hash, entry offset and packaged byte
hashes in `receipt.json`. Cache hits verify every packaged artifact. Concurrent
Cargo/editor/direct builds serialize on the output lock. Source changes during
compilation refuse publication. Generated binaries and Omega package-manager
workspaces are not checked in.

When the selected compiler reports its build profile, the builder checks its
optimization level before running `omega update`. Current Omega enforces
optimization when building the compiler. The builder records its version and
runs `omega packages update`. Source packages still need to compile and pass
ordinary review with the selected compiler.

Compiler review and compilation run through [process.py](https://github.com/CathedralOS/Cathedral/blob/1028171272814e724dac2e5127e9b5538f731731/tools/omega-component/process.py), with a
12 GiB memory allowance and a twenty-minute deadline, since a change to the
process runtime recompiles the whole stock matrix closure. On Windows a kernel job
limits the whole compiler process tree and closes it if the wrapper exits.
The wrapper joins the job before starting the compiler; other sessions remain
outside it. On Unix the inherited address-space limit applies per process.
All component and UI build invocations also acquire one shared compiler slot,
so parallel Cargo app builds cannot multiply the compiler memory allowance.
Waiting for that slot happens before the compilation deadline starts.
These limits make runaway compilation fail locally instead of exhausting the
host. They do not turn an incomplete compile into a successful package.
The default is one checking worker, which kept the current full client review
around 650 MiB. An explicit `RAYON_NUM_THREADS` setting is retained, while the
memory allowance still applies. Concurrent checking previously exhausted the
host during this work; higher worker counts need measured qualification.

This packaging route permits exactly one local component, with no dynamic
imports, remaining relocations, TLS or mutable globals. It is not a generic ELF
loader or a proof that native code is trustworthy. The compiled code runs in an
ordinary sandboxed process. A tiny Rust entry and the common platform host remain
until Omega can replace the executable startup and syscall bindings directly.

On macOS the kernel address-space ceiling preserves the launcher’s measured
existing VM reservation, then allows the declared allocation budget above it.
Large shared-image/allocator reservations are not resident compiler memory.
The ceiling remains kernel-enforced and inherited by child processes; this is
an address-space allowance, not an aggregate resident-set guarantee. An inherited
stricter hard ceiling is retained.
