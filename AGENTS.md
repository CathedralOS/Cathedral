# Working in Cathedral

Start with [the work index](TASKS.md). For active OS tasks, verification
baselines and handoff context, read [the current tasks and handoff](TASKS_RUST.md)
before choosing follow-up work; keep its baseline, outstanding issues and
verification scope current.

Preserve the discoverability architecture described in
[the architecture guide](wiki/architecture/discoverability.md). Entry points
show real sequencing or dispatch at one level of detail. Descending into a
subsystem reveals its next decisions. Split by responsibility, keep small
leaves together, and avoid generic dumping grounds or forwarding-only layers.

The [repository layout](wiki/architecture/repository_layout.md) defines ownership
and dependency direction. Keep the kernel, common platform and single replaceable
distribution distinct. Shared protocols describe boundaries; they do not import
their implementations. Maintain explicit navigation across executable/IPC seams.

Write all scripts and host tooling in Omega (`.omg`, run via `omega run` or
built as native Omega executables). Do not add new Python, Rust, shell, or
PowerShell scripts; retire or replace existing non-Omega scripts with Omega when
touching them (reducing or deleting throwaway scripts rather than doing
mechanical 1:1 ports). If an Omega compiler or standard-library gap blocks
writing a script in Omega, fix that gap in Omega rather than falling back to
another scripting language.

Use existing tests appropriate to changed behavior. Hosted policy checks,
standalone Omega user tools, and QEMU/OVMF boot suites run through
`tools/boot-harness/` and `tools/boot-harness-rs/run.py` (`--smoke`,
`--ipc-test`, `--matrix-test`, `--matrix-desktop-test --release`, and unit
tests under both directories). Run
`omega run --psi-work-budget 100000000 tools/source-layout/build.omg -- --root /`
when moving packages or changing composition. Format any `source/**/*.omg`
files you edit or add before committing with
`python tools/boot-harness-rs/run.py --format` (and verify with
`python tools/boot-harness-rs/run.py --format-check`); do not bulk-reformat
untouched `.omg` files.

Record unresolved owner-level semantic or trust choices in
[OWNER_QUESTIONS.md](OWNER_QUESTIONS.md). Ordinary refactoring and documentation
corrections do not require new owner decisions.

Commit and push coherent, appropriately verified progress to `main` at sensible
session checkpoints. Keep any pending or failed verification explicit in the
handoff; do not leave completed work local merely because a broader sweep is
still running.
