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
Each input must be smaller than 2 MiB. An invalid or unresolved address
returns status 1.

Run `omega build --compare-tests tools/hosted/apps/diagnostics/build.omg`
for [range boundaries and malformed maps](../../../tools/hosted/apps/diagnostics/checks.omg).
With the same files, try `0000008000000000` to check refusal of a runtime
address. A different component or a map missing its last newline must
also fail even if the target row is intact.
