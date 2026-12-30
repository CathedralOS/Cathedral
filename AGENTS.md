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

For the [desktop composition tool](tools/boot/desktop/composition/main.omg), follow the CLI dispatch to the selected transform. Keep JSON traversal shared, name spans and byte positions by role, and cover both profile rewrites in the tool's self-tests.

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
standalone Omega user tools, and QEMU/OVMF boot suites run through pure-Omega
`tools/hosted/boot/harness-cli/build.omg` and
`tools/boot/harness/build.omg` (`--self-test-all`, `--source-layout`,
`--check-boundary`, and `--boot` for `smoke`, `interactive`, and `desktop*`
workloads). Run
`cathedral-harness --source-layout <repo> <compiler> <target>` (or
`omega run --psi-work-budget 100000000 tools/checks/source-layout/build.omg -- --root /`)
when moving packages or changing composition. Format any `source/**/*.omg` or `tools/**/*.omg`
files you edit or add before committing with
`cathedral-harness --format <repo> <compiler>` (and verify with
`cathedral-harness --format-check <repo> <compiler>`); do not bulk-reformat
untouched `.omg` files.

Record unresolved owner-level semantic or trust choices in
[OWNER_QUESTIONS.md](OWNER_QUESTIONS.md). Ordinary refactoring and documentation
corrections do not require new owner decisions.

Commit and push coherent, appropriately verified progress to `main` at sensible
session checkpoints. Keep any pending or failed verification explicit in the
handoff; do not leave completed work local merely because a broader sweep is
still running.
