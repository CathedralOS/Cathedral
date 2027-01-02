# Look up a child fault in an Omega app

[Tools](../index.md) · [Source](../../../tools/hosted/apps/diagnostics/) · [Fault record](../../architecture/distribution/labs/tasks.md#child-fault-reports)

Save three files from the **same successful build** before rebuilding or
updating the app. Keep the exact installed CXE, the component's `app.bin`
and its `native/omega-symbols.tsv`. A new build can move the code even if
you only move the source directory. Keep the install receipt to identify
which release ran.

From the Cathedral checkout on Linux x86-64, set `project` to the external
[Signal workspace](../packaging/programs.md) and `ip` to the last 16 hex
digits of the fault line. The preceding address is the memory access target.

```
omega build --target linux_x86_64 --build-dir build/host/symbols tools/hosted/apps/diagnostics/build.omg
component="$project/build/omega-component/signal"
build/host/symbols/cathedral_symbols "$ip" \
    "$project/build/omega-cxe/signal/program.cxe" \
    "$component/app.bin" "$component/native/omega-symbols.tsv"
```

The result gives the original symbol row and the byte offset within the
machine. The final column includes the Omega file and declaration. A byte
offset identifies machine code. It cannot establish a source line or a
call stack.

The [reader](../../../tools/hosted/apps/diagnostics/lookup.omg) decodes the
[CTHIMG01 header](../../../source/kernel/contracts/executable.omg), checks
the entire component against the end of the executable text, then checks
the sorted machine ranges against the component size. It rejects an
address in the runtime adapter, unmapped code or data. Symbol names come
from the local build. The deployed image does not authenticate the TSV.
Use private build artifacts and treat the output as diagnostic information.
Each input must be smaller than 2 MiB. The index holds up to 4,096 machines. An invalid or unresolved address
returns status 1.

Run `omega build --compare-tests tools/hosted/apps/diagnostics/build.omg`
for [range boundaries and malformed maps](../../../tools/hosted/apps/diagnostics/checks.omg).
With the same files, try `0000008000000000` to check refusal of a runtime
address. A different component or a map missing its last newline must
also fail even if the target row is intact.

## Profile startup

Use the same artifacts with `--profile` in place of the instruction pointer.
Profile mode accepts a symbol table smaller than 512 KiB.

```
build/host/symbols/cathedral_symbols --profile \
    "$project/build/omega-cxe/signal/program.cxe" \
    "$component/app.bin" "$component/native/omega-symbols.tsv"
```

The [sampler](../../../tools/hosted/apps/diagnostics/profile.omg) starts
one ordinary [interpreted process](x64.md) in an 800 × 600 view, with
no storage, owner or input grants added by the profiler. It checks the
component against the loaded text before executing. It samples the next
instruction address before each slice of up to 257 interpreter steps.
The initial 16 million step limit still applies. There is also a hard
limit of 65,536 samples. A fault, unresolved broker request, exhausted
budget or zero samples inside the map gives a failing exit status.

The first line reports steps, total samples, samples outside named ranges,
frame count and whether the app parked or exited. For example, Signal
can park with a background color and no image frames. Subsequent lines
give the sample count followed by the original symbol row. The counts
plus outside samples must add up to the total. Code with short, repeating
loops can be overrepresented or missed by periodic sampling. Use these
numbers to find expensive startup code. For elapsed time or kernel CPU
charges, measure the actual workload under QEMU.
