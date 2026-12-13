# Can a portable app reduce CINE latency?

The [Colors test module](../../tools/portable-colors/README.md) ran the
real driver under WebAssembly interpretation. It matched the hosted
driver's three color observations and recovery after a lost reply.
Desktop latency remains unmeasured. This experiment reserves no encoding,
ABI, compiler trust or runtime dependency.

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
therefore uses a separate WebAssembly entry.

## Closed driver trial

Omega `a2c7dfc721a` produced a 22,573-byte core module in 5.14 seconds
on a shared Linux x86-64 builder. WABT 1.0.36 validated it and reported
18 initial linear memory pages and no imports. Its interpreter ran the
[fixture](../../tools/portable-colors/trial.omg) without JIT or WASI.
The module supplies scripted peers internally. It has no host effects.

| Input | Observation |
| --- | --- |
| Open, toggle, close and reopen at 320 × 200 | Submitted backgrounds `d18b35 → 315ca8 → 315ca8` |
| Commit then lose the reply | Uncertain amber frame, then blue after reading revision 28 without republishing |
| Withhold storage | Driver exits |
| Toggle 100 times in one process | Every frame and write checked, revision 27 → 127 |

The [runner](../../tools/portable-colors/measure/main.omg) alternated
30 pairs of interpreter launches on the same machine. It checked the
complete output of each invocation. Timing includes child startup,
module loading, execution and exit.

| Scenario | Median | p95 | Maximum child RSS |
| --- | ---: | ---: | ---: |
| Open | 59.93 ms | 109.11 ms | 3,928,064 bytes |
| Open and toggle 100 times | 88.83 ms | 107.08 ms | 3,928,064 bytes |

The overlapping tails show how noisy this process measurement is.
Subtracting these medians would give no reliable per-input latency.
The [native hosted run](../../tools/hosted-colors/README.md) also passed.
It exercises kernel transport, so the two paths have different costs.

## Remaining experiment

An interactive comparison needs a persistent interpreter with a bounded
turn for each [command and completion](../../source/distribution/applications/colors/app/operations.omg).
Bind the [service declaration](../../source/distribution/applications/colors/native/process.json)
to the tested module. The Matrix must supply grants and validate tags,
lengths and local handles. Check memory and work limits during startup,
interrupt a busy instance and verify reclamation on teardown.

Compare first-frame time and 100 individual warm inputs against CINE
using the same initial document, viewport and permissions. Keep compilation
separate. Stop on any mismatched effect, missing bound, unsupported dependency or
need for ambient host access. A suggested threshold for trying Notes is
a warm p95 at most half of CINE's with no worse cold p95. Test the
same module bytes on a second CPU architecture before claiming portability.

Move the results to [Testing and simulation](../design/part_8_developer/02_testing_and_simulation.md)
and delete this draft when the trial ends or is abandoned.
