# Admission and session policy

[Kernel guide](index.md) · [Specification](../../spec/README.md)

## Shared kernel mechanisms

[Source](../../../source/kernel/core/)

The [machine session loop](../../../source/kernel/boot/uefi/runtime/execution/session_loop.omg) enters
[session](#kernel-core-session-coordinator) for decisions involving several resources.
[session.omg](../../../source/kernel/core/session/session.omg) holds their shared state. Start with
[composition](../../../source/kernel/core/session/composition.omg) for a new bundle, [admission](../../../source/kernel/core/session/admission.omg)
for a child or [lifecycle](../../../source/kernel/core/session/lifecycle.omg) for withdrawal and collection.

For a single resource follow its owner directly.

- [User tasks](#kernel-core-user-task-policy) own program geometry, account funding,
  device grants and supervision. [Kernel tasks](resources.md#kernel-tasks) run
  under a separate execution model.
- [Memory](resources.md#kernel-core-memory) accounts for frames. [Regions](../../../source/kernel/core/user_tasks/regions.omg)
  track mappings and page ownership.
- [IPC](resources.md#kernel-core-capability-ipc) handles messages and endpoint lifetimes.
  [Notifications](resources.md#kernel-core-notifications) signal work without carrying a message.
- [Scheduling](resources.md#kernel-core-scheduler-and-caller-local-names) selects runnable work.
  [Timing](../../../source/kernel/core/timing) tracks elapsed work.

See the [dependency rules](../repository_layout.md#the-dependency-law).

## Kernel Core Session Coordinator

[Source](../../../source/kernel/core/session/)

The session coordinates several resources without allocating memory.

- `session.omg`: fixed zero-heap `Session` struct composing `Scheduler`, `Ipc`, `Regions`, `Funding`, `Retirement`, `Pool`, `Executables`, `Names`, `Clock`, `Devices`, `Registry`, `Pending`, `ByteQueue`, and `Timing`, plus `LaunchState`, `LinkState`, `TaskSlot`, `ExitOutcome`, `TaskReport`, `encode_exit`, and monotonic `session_next_epoch`.
- `composition.omg`: boot-graph validation (`composition_validate`) and session setup (`composition_prepare`).
- `admission.omg`: dynamic child reservation (`session_reserve`) with recursive ancestor lender chains and admission syscalls (`session_admission_op`: `TASK_IMAGE_FROM_OBJECT`, `TASK_IMAGE_RELEASE`, `TASK_IMAGE_AT`, `TASK_POOL_AVAILABLE`, `TASK_EXECUTABLE`, `TASK_IMAGE_ALLOW`, `TASK_CPU_ASSIGN`, `TASK_LAUNCH_PORT`, `TASK_POOL_ASSIGN`, `TASK_RELEASE`).
- `lifecycle.omg`: two-phase `DelegationPlan` and `GrantPlan` prepare/commit, task withdrawal (`lifecycle_withdraw_task`), subtree cancel drain (`lifecycle_withdraw_canceled`), collection and loan return (`lifecycle_collect`), peer link acceptance (`session_link_op`), and mixed readiness selection (`readiness_select`), matching `lifecycle/{delegation,grants,links,withdrawal,reclamation}.rs` and `syscalls/ipc/{links,readiness}.rs`.
- `time_resources.omg`: clock/CPU syscalls (`session_execution_us`, `session_time_op`: `CLOCK_HANDLE`, `CLOCK_READ` 8B/24B, `CPU_READ`) and resource/physical budget syscalls (`session_resource_op`: `PHYSICAL_BUDGET`, `RESOURCE_BUDGET`, `RESOURCE_GROW`, `PHYSICAL_ASSIGN`, `RESOURCE_ASSIGN`), matching `syscalls/{time.rs,resources.rs}`.
- `tasks.omg`: spawn-record parsing (`parse_spawn_bytes`), task syscalls (`session_task_op`: `YIELD`, `EXIT`, `TASK_LAUNCH`, `TASK_PORT`, `TASK_CONNECT`, `TASK_CANCEL`/`TASK_CANCEL_BEGIN`, `TASK_SUSPEND`/`TASK_RESUME`, `TASK_WAIT`/`UNTIL`/`TRY_WAIT`, `TASK_SPAWN`/`WITH`/`TREE`/`BEGIN`, `TASK_SPAWN_RESULT`, `TASK_ENVIRONMENT`, `TASK_MATRIX_CONNECTOR`), and child wait wakes (`session_wake_child`).
- `ipc_ops.omg`: capability/memory/notification send (`session_send_cap_op`), copied receive (`session_receive_op`), readiness waits (`session_readiness_op`), IPC/notification dispatch (`session_ipc_op`, `session_notify_op`), and `COMPLETION_BATCH = 8` wake waves (`session_wake_waits`), matching `syscalls/ipc/` and `execution/waits/waits.rs`.
- `memory_devices.omg`: memory syscall checks/queueing (`session_memory_op`), bounded diagnostic writes (`session_write_op`), device/keyboard/disk/display authorization and hardware plans (`session_device_op`), and keyboard/IRQ polling (`session_keyboard_poll`, `session_device_interrupts`), matching `syscalls/{memory.rs,diagnostics.rs,devices/}`.
- `traps.omg`: 97-opcode syscall classifier (`classify_syscall`) and trap scheduler policy (`session_trap_schedule`: fault exit, IRQ wake drain, boot-return arbitration, preemption accounting, wait telemetry), matching `syscalls/syscalls.rs` and `execution/traps.rs`.

## Kernel Core User-Task Policy

[Source](../../../source/kernel/core/user_tasks/)

[Program admission](../../../source/kernel/core/user_tasks/program.omg) selects the x86-64 decoder by magic.
The [native executable contract](../../spec/execution/executables.md)
defines the image requirements shared by the kernel and foreign hosts.

These policies operate on explicit task state.

- [geometry.omg](../../../source/kernel/core/user_tasks/geometry.omg) owns the common program, region and result types. Both decoders check disjoint mappings, writable versus executable access, stack bounds and a file-backed entry point here.
- [CTHIMG01](../../../source/kernel/contracts/executable.omg) supplies the fixed region layout and logical file extent to the loader and platform reader.
- [elf.omg](../../../source/kernel/core/user_tasks/elf.omg) decodes transitional ELF64 `ET_EXEC` images, including the non-executable `PT_GNU_STACK` size.
- `devices.omg`: caller-local device register rights and single-IRQ arm/wait/interrupt/readiness/close state machine.
- `funding.omg`: conserved hierarchical physical-frame funding accounts.
- `pool.omg`: process-slot pool (`Pool`) and per-task executable grants (`Executables`).
- `supervision.omg`: launch authority, async admission receipts, recursive loan delegation, and child lifecycle state machine.
- `pending.omg`: fixed deferred-work sets with ordered cleanup draining, rotating admission/memory dispatch, and boot-return policy.
- `waits.omg`: waiter subscription registry with wrap-safe deadlines and wave batching (`Readiness` before `Receive`).
- `regions.omg`: page-object ownership, private/sealed/shared-mutable lifetimes, read-grant escrow, and virtual mapping slots.
- `resources.omg`: atomic resource subdivision (`resources_assign`) and five-family live growth (`resources_grow`) over `Ipc`, `Regions`, `Funding`, and `Pool`.
- `clock.omg`: monotonic clock read authority (`Clock`) and wrap-safe half-cycle deadline checks (`deadline_valid`, `deadline_reached`, `deadline_timed_out`).
- `queue.omg`: 64-entry tagged raw device byte ring (`ByteQueue`) with sticky stream-loss flag (`KEYBOARD_LOST`).
- `telemetry.omg`: 34-phase inclusive kernel timing counters (`Timing`) and wait-to-selection latency records (`WaitObservations`).
- `retirement.omg`: coalesced executable-ref cleanup (`retirement_settle`), IPC escrow retirement (`retirement_escrow_step`), `FRAME_BATCH = 8` frame reclamation (`retirement_release_step`), and `SCAN_BATCH = 32` dead-task closing (`retirement_closing_step`).
- `region_slots.omg`: allocation-free user address-space ledger and guarded slot geometry (`RegionLedger`, `ledger_map_region`, `ledger_seal_region`, `ledger_unmap_region`, `ledger_page_writable`), matching `address_space/{regions.rs,regions_test.rs}`.
