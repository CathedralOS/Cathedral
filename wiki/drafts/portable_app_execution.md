# Can a portable app reduce CINE latency?

Try the Colors driver in an interpreter for freestanding WebAssembly before
designing new bytecode. The question is whether an independently built
app can react faster while retaining the Matrix's control of services,
memory and scheduling. This is a proposed experiment. It reserves no
encoding, ABI, compiler trust or runtime dependency.

[CXE](../spec/execution/executables.md#experimental-x86-64-encoding)
currently carries x86-64 instructions, fixed addresses and gate ABI 1.
[CINE](../../tools/hosted-x64/README.md) already interprets those bytes.
Keep the same CXE for QEMU. Build any experimental payload separately
from source. The experiment needs no loader, installer or suffix change.

| Option | Role in the comparison |
| --- | --- |
| CINE and a linked native driver | CINE measures the current independent app. The linked driver estimates the cost of app logic and provider calls alone. |
| [Omega Psi](https://github.com/CathedralOS/Omega/blob/a2c7dfc721a77409a721909b6d34be5057ead6bd/wiki/spec/build/embedding.md#standalone-interpretation) | Reuse the [hosted checks](../../tools/hosted-colors/README.md) for behavior. The standalone interpreter gives the product a writable working directory by default. Embedding would need scoped bindings, resource limits and resumable execution. |
| [`wasm32_freestanding`](https://github.com/CathedralOS/Omega/blob/a2c7dfc721a77409a721909b6d34be5057ead6bd/wiki/spec/build/configuration.md#webassembly-targets) | Omega already emits core modules with explicit imports. A bounded interpreter still needs a Cathedral adapter. Start with 32-bit linear memory and retain 64-bit protocol fields. |
| Custom bytecode | Defer the compiler backend, verifier and runtime until a measured bottleneck justifies all three. |

## First check

From the Cathedral root at `9b25b1d05138` with Omega `a2c7dfc721a`,
the following check passed on Linux x86-64 for 32 source files.

```sh
omega --check --target wasm32_freestanding --build-dir build/ops-probe-driver source/distribution/applications/colors/process/driver/build.omg
```

This checks a package without emitting or running a module. Repeating
the check on [`colors/native/build.omg`](../../source/distribution/applications/colors/native/build.omg)
failed because `Program::run` has no provider on `wasm32_freestanding`.
The native build selects x86-64 providers and an ELF export. The trial
needs a separate WebAssembly entry. Keep the [service declaration](../../source/distribution/applications/colors/native/process.json)
bound to the tested module. Requests alone supply no grants.

## Proposed trial

1. Wrap [Colors](../../source/distribution/applications/colors/process/driver/application.omg)
   in a test-only module. Keep one process per instance. Copy one bounded
   [command and completion](../../source/distribution/applications/colors/app/operations.omg)
   per turn. Validate tags, lengths and local handles before dispatch.
   Expose no host pointers, filesystem or WASI environment.
   The owner grants each service and enforces memory and work limits,
   including during initialization. Use interpreted execution only.
2. Replay open, toggle, close and reopen with identical inputs, viewport,
   storage and grants. Expect `d18b35 → 315ca8 → 315ca8`. Compare submitted
   rectangles, stored bytes, revisions and write counts. In separate runs,
   withhold storage, drop a save reply and interrupt a busy instance.
   Check denial, recovery without a second write, and reclamation on teardown.
3. Interleave 30 fresh launches and 100 warm toggles per implementation on
   one machine. Record bytes, peak memory, median and p95 time to first
   frame and from input to frame submission. Report compilation separately.
   Attribute differences to the complete execution paths. The driver skips
   x86 startup and traps.

Stop on any mismatched effect, missing bound, unsupported dependency or
need for ambient host access. A suggested threshold for trying Notes is
a warm p95 at most half of CINE's with no worse cold p95. Test the
same module bytes on a second CPU architecture before claiming portability.

Move the results to [Testing and simulation](../design/part_8_developer/02_testing_and_simulation.md)
and delete this draft when the trial ends or is abandoned.
