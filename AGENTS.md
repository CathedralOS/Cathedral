# Working in Cathedral

Start with [the work index](TASKS.md). For the runnable Rust OS, read
[the current tasks and handoff](TASKS_RUST.md) before choosing follow-up work;
keep its baseline, outstanding issues and verification scope current.

Preserve the discoverability architecture described in
[the architecture guide](wiki/architecture/discoverability.md). Entry points
show real sequencing or dispatch at one level of detail. Descending into a
subsystem reveals its next decisions. Split by responsibility, keep small
leaves together, and avoid generic dumping grounds or forwarding-only layers.

Rust `mod.rs` files are plumbing only. Put substantive code in a named sibling
entrance such as `memory/memory.rs`; that reading path should survive the Omega
port after the Rust plumbing disappears.

The [repository layout](wiki/architecture/repository_layout.md) defines ownership
and dependency direction. Keep the kernel, common platform and single replaceable
distribution distinct. Shared protocols describe boundaries; they do not import
their implementations. Maintain explicit navigation across executable/IPC seams.

Use existing tests appropriate to changed behavior. Rust host policy tests run
with `cargo test --locked` inside `source-rs/`; target-specific checks and QEMU
commands are documented in [the Rust lab guide](source-rs/README.md). Run
`omega run --psi-work-budget 100000000 tools/source-layout/build.omg -- --root /` when moving packages or changing composition.

Record unresolved owner-level semantic or trust choices in
[OWNER_QUESTIONS.md](OWNER_QUESTIONS.md). Ordinary refactoring and documentation
corrections do not require new owner decisions.

Commit and push coherent, appropriately verified progress to `main` at sensible
session checkpoints. Keep any pending or failed verification explicit in the
handoff; do not leave completed work local merely because a broader sweep is
still running.
