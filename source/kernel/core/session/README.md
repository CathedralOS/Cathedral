# Kernel Core Session Coordinator (`cathedral_core_session`)

Pure allocation-free Omega port of Cathedral's hardware-neutral user-task
session composition, dynamic reservation/admission, grant/delegation planning,
subtree withdrawal, reclamation, link acceptance, and mixed readiness validation
from `source-rs/kernel/core/user_tasks/`:

- `session.omg`: fixed zero-heap `Session` carrier composing `Scheduler`, `Ipc`,
  `Regions`, `Funding`, `Retirement`, `Pool`, `Executables`, `Names`, `Clock`,
  `Devices`, `Registry`, `Pending`, `ByteQueue`, and `Timing`, plus `LaunchState`,
  `LinkState`, `TaskSlot`, `ExitOutcome`, `TaskReport`, `encode_exit`, and
  monotonic `session_next_epoch`.
- `composition.omg`: boot-time graph validation (`composition_validate`) and full
  session initialization (`composition_prepare`), matching `startup/composition.rs`.
- `admission.omg`: dynamic child reservation (`session_reserve`) with recursive
  ancestor lender-chain construction and runtime admission syscalls
  (`session_admission_op`: `TASK_IMAGE_FROM_OBJECT`, `TASK_IMAGE_RELEASE`,
  `TASK_IMAGE_AT`, `TASK_POOL_AVAILABLE`, `TASK_EXECUTABLE`, `TASK_IMAGE_ALLOW`,
  `TASK_CPU_ASSIGN`, `TASK_LAUNCH_PORT`, `TASK_POOL_ASSIGN`, `TASK_RELEASE`),
  matching `syscalls/admission/{admission,reserve}.rs`.
- `lifecycle.omg`: two-phase `DelegationPlan` and `GrantPlan` preparation/commit,
  task withdrawal (`lifecycle_withdraw_task`), subtree cancellation drain
  (`lifecycle_withdraw_canceled`), collection and loan return (`lifecycle_collect`),
  peer link acceptance (`session_link_op`), and whole-set mixed readiness
  selection (`readiness_select`), matching
  `lifecycle/{delegation,grants,links,withdrawal,reclamation}.rs` and
  `syscalls/ipc/{links,readiness}.rs`.
- `time_resources.omg`: clock/CPU read syscalls (`session_execution_us`,
  `session_time_op`: `CLOCK_HANDLE`, `CLOCK_READ` 8B/24B, `CPU_READ`) and
  resource/physical budget syscalls (`session_resource_op`: `PHYSICAL_BUDGET`,
  `RESOURCE_BUDGET`, `RESOURCE_GROW`, `PHYSICAL_ASSIGN`, `RESOURCE_ASSIGN`),
  matching `syscalls/{time.rs,resources.rs}`.
- `tasks.omg`: spawn-record validation (`parse_spawn_bytes`), task control
  syscalls (`session_task_op`: `YIELD`, `EXIT`, `TASK_LAUNCH`, `TASK_PORT`,
  `TASK_CONNECT`, `TASK_CANCEL`/`TASK_CANCEL_BEGIN`, `TASK_WAIT`/`UNTIL`/`TRY_WAIT`,
  `TASK_SPAWN`/`WITH`/`TREE`/`BEGIN`, `TASK_SPAWN_RESULT`, `TASK_ENVIRONMENT`),
  and child wait completion (`session_wake_child`), matching
  `syscalls/tasks/{tasks,launch}.rs`.
- `ipc_ops.omg`: capability/memory/notification send (`session_send_cap_op`),
  copied receive modes (`session_receive_op`), blocking readiness registration
  (`session_readiness_op`), unified IPC and notification dispatchers
  (`session_ipc_op`, `session_notify_op`), and bounded `COMPLETION_BATCH = 8`
  wait-completion waves (`session_wake_waits`), matching `syscalls/ipc/` and
  `execution/waits/waits.rs`.
- `memory_devices.omg`: trap-side memory syscall validation & queueing
  (`session_memory_op`), bounded diagnostic writes (`session_write_op`),
  device/keyboard/disk/display syscall authorization & hardware effect plans
  (`session_device_op`), and keyboard/IRQ polling (`session_keyboard_poll`,
  `session_device_interrupts`), matching `syscalls/{memory.rs,diagnostics.rs,devices/}`.
- `traps.omg`: canonical 93-opcode syscall family router (`classify_syscall`)
  and trap-entry scheduler policy (`session_trap_schedule`: fault exit,
  interrupt wake drain, deferred boot-return arbitration, preemption accounting,
  and wait-selection telemetry), matching `syscalls/syscalls.rs` and
  `execution/traps.rs`.
