# Kernel tasks

Pure-Omega trusted kernel task arena matching `source-rs/kernel/core/kernel_tasks/`:

- `session.omg`: `Config`, `SpawnError`, `RunStats`, `Request`, `SpawnReply`,
  `ServiceRequest`, `TaskSlot`, and `KernelTaskSession` with capacity validation.
- `stacks.omg`: per-slot guarded 64-KiB stack backing and intermediate table
  frame allocation/release over `cathedral_kernel_memory/allocator.omg` and
  `cathedral_arch/isa/x86_64/stacks.omg`, with complete rollback on `OutOfFrames`.
- `lifecycle.omg`: `session_spawn` (frame-budget accounting, heap admission and
  rollback), `session_initial` (all-or-nothing startup rollback), and
  `session_service` (boot-stack reaping of `Exited` slots and deferred spawn
  reply handoff).
- `execution.omg`: allocation-free trap context selection (`session_schedule`),
  task-side request helpers (`yield`, `sleep`, `spawn`, `exit`), idle detection,
  and completion invariants (`finished && exits == spawned && allocated == baseline`).

Hosted Psi and native verification lives in `tools/ports/kernel-tasks/`.
