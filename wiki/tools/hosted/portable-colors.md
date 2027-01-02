# Portable Colors experiment

[Tools](../index.md) · [Source](../../../tools/hosted/apps/portable-colors/)

This freestanding Wasm library runs the [Colors process driver](../../../source/distribution/applications/colors/process/driver/application.omg)
with scripted endpoints. [The fixture](../../../tools/hosted/apps/portable-colors/trial.omg) submits one typed
completion per command. It checks the requested surfaces, rectangle
geometry, status indicator, handle, revision and document bytes. An
unexpected request fails the trial.

The module contains both sides of the test and exposes six scalar results.
It has no imports. Run only a locally built module with a bounded interpreter.
The desktop and installed CXE loader have no dependency on Wasm.

## Reproduce on Linux x86-64

Use Omega `a2c7dfc721a` and WebAssembly Binary Toolkit (WABT) 1.0.36.
Run from the Cathedral root.

```sh
omega build --target wasm32_freestanding --build-dir build/portable-colors tools/hosted/apps/portable-colors/build.omg
wasm-validate build/portable-colors/portable_colors.wasm
wasm-objdump -x build/portable-colors/portable_colors.wasm
timeout 5 prlimit --as=134217728 --cpu=2 wasm-interp -V 16384 -C 512 build/portable-colors/portable_colors.wasm --run-all-exports
```

Expect this output. Check each value because an interpreter may print a trap
and still return a successful process status.

```text
open() => i64:13732661
toggle() => i64:3234984
reopen() => i64:3234984
recover() => i64:3234984
denied() => i64:1
batch() => i64:127
```

The first four results are submitted colors, amber `d18b35` followed by
blue `315ca8` three times. `reopen` hands only the six saved bytes and
revision to a fresh process. In `recover`, storage accepts one write and
loses the reply. The driver must show uncertainty and read back the saved
bytes on Enter. A second publish fails that sequence. `denied` checks that
a storage refusal ends the process. `batch` checks one launch and 100
successive changes in the same process, from revision 27 to 127.

Compare the first three colors and lost reply behavior with the
[native hosted suite](colors.md).

```sh
omega build --target linux_x86_64 --build-dir build/portable-reference tools/hosted/apps/colors/build.omg
build/portable-reference/cathedral_hosted_colors
```

## Measure interpreter process costs

The [Omega runner](../../../tools/hosted/apps/portable-colors/measure/main.omg) grants a named WABT executable read
access to the module. It first checks all six results, then alternates
30 pairs of separate `open` and `batch` invocations. Each child has a
five-second deadline, 16,384 value-stack entries, 512 call-stack entries
and 256 bytes per captured stream. The run fails on stderr, truncation, an
unexpected result or a failed launch.

```sh
omega run --target linux_x86_64 --psi-work-budget 100000000 \
  --run-directories-readonly build/portable-colors::/trial \
  --run-allow ProgramLaunch --run-program /tools/interpreter "$(command -v wasm-interp)" \
  --run-program-read trial/portable_colors.wasm --run-program-timeout 5000 \
  tools/hosted/apps/portable-colors/measure/build.omg
```

Each sample includes process startup, module loading, execution and exit.
The runner reports median and nearest-rank p95 wall time and the highest
child peak RSS in each group. It cannot measure individual input latency
inside a running app. See [results and limits](../../drafts/portable_app_execution.md).
