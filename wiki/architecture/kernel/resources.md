# Kernel resources

[Kernel guide](index.md) · [Specification](../../spec/README.md)

## Kernel Core Memory

[Source](../../../source/kernel/core/memory/)

Firmware-neutral physical memory authority, boot inventory validation, and
bootstrap/reclaiming frame accounting:

- `extent.omg`: root `ExtentRootProvider` checked adapter (`CathedralExtentRootProvider`).
- `inventory.omg`: core-owned physical memory inventory (`BootMemory`, up to
  `MAX_MEMORY_REGIONS = 256` validated disjoint, page-aligned, non-overflowing
  `Usable`/`Reserved` regions), matching `source-rs/kernel/core/memory/inventory.rs`.
- `allocator.omg`: allocation-free bootstrap bump allocator transitioning once
  into a fixed-bitmap reclaiming `FrameAllocator` (pinning boot frames permanently,
  skipping reserved regions and physical page zero, and rejecting invalid, permanent,
  and double-free releases), matching `source-rs/kernel/core/memory/memory.rs`.
- `image.omg`: physical kernel image section permission validator (`ImageRange`,
  `Permissions`, `ImageSection`, `KernelImage`), enforcing page alignment, W^X,
  disjoint non-overflowing sections, and per-page permission lookup, matching
  `source-rs/kernel/arch/memory/image.rs`.
- `pe_image.omg`: relocated PE32+ image parser (`pe_image_parse`) checking MZ/PE
  signatures, section alignment, header bounds, page-rounded section ranges, and
  executable section presence, matching `source-rs/kernel/boot/uefi/firmware/image.rs`.
- `page_tables.omg`: allocation-free x86-64 4-level page-table arena (`PageTableArena`)
  implementing inherited table cloning with huge-page W^X splitting and PAT bit
  preservation (`inherited.rs`), identity-mapped GLOBAL image sharing (`shared.rs`),
  and atomic two-phase reserved user-region install/seal/unmap (`user/memory/regions.rs`).

## Kernel Core Scheduler and Caller-Local Names

[Source](../../../source/kernel/core/scheduler/)

Allocation-free, firmware- and ISA-neutral pure-Omega port of
`source-rs/kernel/core/{names.rs,scheduler/}`:

- `wide.omg`: exact 128-bit unsigned (`U128`) and signed (`I128`) arithmetic for
  wrap-free extended tick clocks and fractional CPU credit scaled by `CPU_REFILL_PERIOD_US`.
- `names.omg`: monotonic caller-local capability name counters surviving task-slot
  reuse with atomic two-sided `names_pair` rollback on exhaustion.
- `deadlines.omg`: bounded 32-slot indexed binary min-heap keyed by `(time, slot)`
  with O(log N) `set`, `remove`, and `pop_due`.
- `shares.omg`: hierarchical active-branch turn tree maintaining intrusive
  active-child lists per owner with cyclic slot-order cursor rotation.
- `budget.omg`: persistent hierarchical CPU accounts with ancestor-chain charging,
  lazy idle refill capped at burst ceiling, and indexed repayment reopening.
- `scheduler.omg`: top-level task lifecycle and scheduling state machine (`admit`,
  `reap`, `advance`, `park`, `unblock`, `cancel`, `set_parent`, `configure_cpu`,
  `assign_cpu`, `account_cpu`, `charge_cpu`, `cpu_report`).

## Kernel tasks

[Source](../../../source/kernel/core/kernel_tasks/)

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

## Kernel Core Capability IPC

[Source](../../../source/kernel/core/ipc/)

Pure allocation-free Omega port of `source-rs/kernel/core/ipc/`:

- `link.omg`: boot-approved peer link acceptance (`Link`, `LinkSpec`).
- `table.omg`: fixed preallocated endpoint arena (`MAX_ENDPOINTS = 64` boot +
  `MAX_DYNAMIC_CHANNELS = 256` dynamic), separate boot (`192` slots) and
  per-task dynamic (`31 × 48` slots) grant tables with independent even/odd
  monotonic local name counters, queued messages, retired-memory bitmask,
  and core custody / iterative escrow-chain teardown helpers.
- `budget.omg`: backed channel reservations, persistent account charging across
  task restarts, and caller-local handle/channel budget queries.
- `bootstrap.omg`: boot graph admission (`ipc_init`, `ipc_init_with_reservations`),
  boot handle enumeration (`ipc_handle`), and child/pair rebinding
  (`ipc_prepare_child`, `ipc_prepare_pair`, `ipc_accept_child`).
- `channels.omg`: dynamic channel creation (`ipc_create`), capability-move
  sends (`ipc_send`, `ipc_send_cap`), typed receives (`ipc_receive`,
  `ipc_receive_cap`, `ipc_receive_memory`, `ipc_receive_shared`,
  `ipc_receive_notification`), revocation (`ipc_revoke`), readiness (`ipc_ready`,
  `ipc_ready_any`), and coalesced receiver hints (`ipc_take_changed_receivers`).
- `memory.omg`: frozen/mutable shared-memory escrow queue custody and retired
  escrow bitmask draining.
- `notification.omg`: integrated notification creation, escrow handoff, and
  notification budget reporting backed by `cathedral_core_notifications`.
- `initial.omg`: atomic startup bundle validation and installation
  (`ipc_initial`, `ipc_validate_initial`, `ipc_prepare_child_with`).
- `lifecycle.omg`: handle close (`ipc_close`) and full task teardown
  (`ipc_close_task`).

## Kernel Core Notifications

[Source](../../../source/kernel/core/notifications/)

Pure allocation-free Omega port of `source-rs/kernel/core/notifications/`:

- `table.omg`: fixed preallocated notification object table (`MAX_OBJECTS = 256`),
  per-task grant tables (`MAX_TASKS = 31` × `NOTIFY_HANDLES = 96`), single active
  wait registration per task, monotonic caller-local names (`cathedral_core_scheduler/names.omg`),
  and core reference-counting / completion helpers.
- `grants.omg`: caller-local handle lookup, checked recipient escrow (`reserve`/`publish`),
  and explicit handle dropping.
- `lifetime.omg`: control actions (`CLOSE`, `WITHDRAW_WAITS`, `CANCEL_WAITS`),
  grant revocation, charge release on final unref, and full task teardown (`close_task`).
- `readiness.omg`: non-consuming pending-state observation for mixed waits (`ready`,
  `observe`, `unobserve`).
- `notifications.omg`: creation (`create`), signaling (`signal`), waiting (`wait`,
  atomic `signal_and_wait`), completion (`complete`), and change-mask draining
  (`take_changed`).
