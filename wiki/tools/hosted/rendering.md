# Rendering lab runner

[Tools](../index.md) · [Source](../../../source/distribution/lab/rendering/host/)

Build and run the pure-Omega native host benchmark directly from the repository root (no Python or QEMU required):

```sh
"$OMEGA_BIN" build --target linux_x86_64 --build-dir build/rendering-lab-cli source/distribution/lab/rendering/host/build.omg
./build/rendering-lab-cli/cathedral_rendering_bench --test
./build/rendering-lab-cli/cathedral_rendering_bench --output build/rendering-lab --compiler "$OMEGA_BIN" --target linux_x86_64
```

It runs the pure-Omega native host benchmark, verifies all 36 outputs, and saves
`measurements.csv` and `context.json` under `build/rendering-lab/`. Pass `--test`
to run the rendering core and benchmark-accounting unit tests.

Follow the [investigation](../../architecture/distribution/labs/rendering.md#rendering-lease-investigation)
for strategy definitions, measured results, limitations and QEMU commands that
exercise actual mappings. Start at the
[host entrance](../../../source/distribution/lab/rendering/host/main.omg) for the
workload.
