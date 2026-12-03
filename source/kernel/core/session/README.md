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
