# Independent Omega matrix

Start at [process/main.omg](process/main.omg): a standalone Omega matrix that spawns three peers from lent launches, gives each a third of its area, offers services, and routes attenuated input. Each turn serves owner control, one slot, and the relay probe, then parks on all live handles. It needs no desktop, launcher, config object, taskbar, or filesystem—only [process runtime](../../../platform/libraries/user-runtime/README.md), [World](../../../platform/libraries/matrix/world/README.md), and reference protocol contracts. [native consumer](native/main.omg) links it like any installed app.

Modules by responsibility:

- [startup.omg](process/startup.omg): accepts owner control first, reads its area (fixed 300x600 or a real parent's poll), spawns three peers on launches 0..2, and places them (only slot 2 gets storage; mode 0 starts ordinary peers, modes 1–2 start interrupted-handoff peers).
- [commands.omg](process/commands.omg): handles owner commands—nonzero high words relay over the peer's control link, STOP/SPAWN manage slots (replacements start unplaced so they never inherit old views), source words inject input, and all other commands go to World.
- [slots.omg](process/slots.omg): serves one child per turn—acquisition goes to runtime offers, 64-byte requests go to World under the listener's incarnation, shorter packets fail, and departed listeners reclaim their slot and drop their view.
- [probe.omg](process/probe.omg): test-only relay (one active at a time; timeout or empty slot ends the program; not a real API).
- [rollback.omg](process/rollback.omg): runs 16 admissions that must fail cleanly with unchanged channel, page, and notification counts (launch 0 is busy; after three listeners take their bells, only two channels remain and the next bell fails).
- [upstream.omg](process/upstream.omg): polls a parent synchronously before local decisions and adopts the view via World (top-level run has no parent).
- [presentation.omg](process/presentation.omg): validates surface creation locally, allocates upstream (or virtual names at top level), clips/translates updates, commits only after upstream accepts, and flushes owed erasures between turns.
- [delegation.omg](process/delegation.omg): handles MANAGEMENT_GRANT, MANAGED_TASK, TERMINATE_TASK, LAUNCH_STATUS, plus test words >906 for layout control, placement snapshots, arrangement staging, and synthetic launch receipts.
- [inspection.omg](process/inspection.omg): test-only owner commands >900 to inspect last presented packets, erasure counts, frame demand/visibility, and active cursors.

Run the live IPC tests against both the Omega matrix and the Rust comparison matrix:

```powershell
python tools/boot-harness-rs/matrix_composition_test.py --omega
python tools/boot-harness-rs/matrix_composition_test.py --upstream
python tools/boot-harness-rs/matrix_composition_test.py
```

Omega profiles build Rust peers with `omega-matrix` (shared v4 transport; the Rust comparison matrix keeps copied IPC). [native/link.json](native/link.json) requests a 24-page stack for the 5-slot World, funded with 17 channels at top level or 18 nested (child channels/bells, listener bells, owner bell, parent bell, plus two spare for exhaustion tests). [Rust fixtures](../../../../source-rs/distribution/lab/matrix-composition/README.md) detail every check: service transfers, forged/bad requests, sibling isolation, stale views, restarts, interrupted handoffs, rollback, subtree reclaim, surface quotas/clipping/erasures, frame demand, input groups/descriptions/retirement/producers/capacity/cursors, layout control/reissue, sibling management, launch receipts, and nested coordinate translation, key attenuation, resize/revoke/regrant, and upstream channel lifecycle.

This proves an Omega matrix on the common runtime, but its storage grant tests endpoint ownership only (no filesystem or realms), its top-level display is 12 virtual surfaces with no framebuffer, and its synchronous parent poll would block local work behind a slow parent (unlike the stock desktop's async parent handling). Normal F5 still runs the Rust matrix host.
