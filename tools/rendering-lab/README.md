# Rendering lab runner

Run `python3 tools/rendering-lab/run.py` from the repository root. It builds and
runs the pure-Omega native host benchmark, verifies all 36 outputs, and saves
`measurements.csv` and `context.json` under `build/rendering-lab/`. Use
`--output PATH` for another destination, or `--test` (`--verify`) to run the
rendering core and benchmark-accounting unit tests. Requires Python and an Omega
compiler (`OMEGA_BIN` or `build/omega-user/compiler/omega`); no QEMU is needed
for this host comparison.

Follow the [investigation](../../source/distribution/lab/rendering/README.md)
for strategy definitions, measured results, limitations and QEMU commands that
exercise actual mappings. Start at [run.py](run.py) for orchestration or
[host entrance](../../source/distribution/lab/rendering/host/main.omg) for the
workload.
