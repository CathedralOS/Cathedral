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
- [Memory](resources.md#kernel-core-memory) accounts for frames. [Regions](../../../source/kernel/core/user_tasks/memory/regions.omg)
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

[Program admission](../../../source/kernel/core/user_tasks/admission/program.omg) selects the x86-64 decoder by magic.
The [native executable contract](../../spec/execution/executables.md)
defines the image requirements shared by the kernel and foreign hosts.

### Follow a task

| Decision | Entry | Related policy |
| --- | --- | --- |
| Can this image run? | [Program decoder](../../../source/kernel/core/user_tasks/admission/program.omg) | [ELF64](../../../source/kernel/core/user_tasks/admission/elf.omg) and [shared geometry](../../../source/kernel/core/user_tasks/admission/geometry.omg) check mapping bounds, stack layout and writable versus executable access. [CTHIMG01](../../../source/kernel/contracts/executable.omg) defines the native layout. |
| Who may launch it? | [Supervision](../../../source/kernel/core/user_tasks/supervision.omg) | [Process slots and executable grants](../../../source/kernel/core/user_tasks/capacity/pool.omg) back admission and child loans. |
| Who pays for it? | [Resource subdivision](../../../source/kernel/core/user_tasks/capacity/resources.omg) | [Funding](../../../source/kernel/core/user_tasks/capacity/funding.omg) conserves physical frame accounts across the hierarchy. |
| When can it run again? | [Wait subscriptions](../../../source/kernel/core/user_tasks/scheduling/waits.omg) | [Clock](../../../source/kernel/core/user_tasks/scheduling/clock.omg) checks deadlines. [Pending work](../../../source/kernel/core/user_tasks/scheduling/pending.omg) orders cleanup and rotates admission and memory work. [Telemetry](../../../source/kernel/core/user_tasks/scheduling/telemetry.omg) records wait latency. |
| Can it drive a device? | [Register and interrupt rights](../../../source/kernel/core/user_tasks/io/devices.omg) | The [byte queue](../../../source/kernel/core/user_tasks/io/queue.omg) records input loss until the receiver observes it. |
| What remains after exit? | [Retirement](../../../source/kernel/core/user_tasks/retirement.omg) | Settle executable references and IPC escrow, then reclaim frames and close dead tasks in bounded batches. |

### Page objects

Start with [region state and charges](../../../source/kernel/core/user_tasks/memory/regions.omg).
[Object lifetime](../../../source/kernel/core/user_tasks/memory/page_objects.omg) covers allocation, access,
transfer and close. [Reader grants](../../../source/kernel/core/user_tasks/memory/readers.omg) cover freezing,
sharing, reservation, publication and release. [Connector installation](../../../source/kernel/core/user_tasks/memory/connectors.omg)
validates both directions before changing either side.

[Mapping policy](../../../source/kernel/core/user_tasks/memory/mappings.omg) decides which virtual slot a task can use.
The [address-space ledger](../../../source/kernel/core/user_tasks/memory/region_slots.omg) tracks the backing pages
and guards each mapping, seal and unmap.

The last owner, peer or reader must leave before retirement refunds any
backing. Each step refunds up to eight pages. Only the final nonzero-to-zero
transition adds a candidate to the physical cleanup interval.
[UEFI memory cleanup](../../../source/kernel/boot/uefi/runtime/execution/session_memory.omg)
drains that interval before reuse, rechecks each charge and frame list,
and frees the whole list once. Allocation rollback frees its partial list
directly. An empty turn visits no region entries.

Run `omega build --compare-tests source/kernel/core/user_tasks/build.omg`
for [final-reader, refund and interval tests](../../../source/kernel/core/user_tasks/retirement_test.omg).
The [scheduler pressure tests](../../../source/kernel/core/scheduler/pressure_test.omg)
in `source/kernel/core/scheduler/build.omg` check equal root turns and sibling
rotation across 124 rounds of slot replacement at full capacity.
