# Kernel Session Coordinator Omega Port Verification

Standalone verification harness exercising the full composed pure-Omega kernel
core stack (`cathedral_core_session` over `cathedral_core_scheduler`,
`cathedral_core_notifications`, `cathedral_core_ipc`, and
`cathedral_core_user_tasks`):

1. Boot-time composition and graph validation (`composition.omg`): counts,
   exclusive framebuffer/keyboard/disk/device checks, initial clocks, static
   and dynamic launches, dormant child closing, and links.
2. Dynamic child reservation & runtime admission (`admission.omg`): template
   export, sealed-object executable creation and kernel reference hold,
   recursive ancestry lender chains (`0 -> 1 -> 2`), clock inheritance,
   `TASK_POOL_ASSIGN`/`TASK_CPU_ASSIGN`/`TASK_IMAGE_ALLOW`, and atomic
   5-family `TASK_RELEASE` refund + unref.
3. Two-phase delegation and grant planning (`lifecycle.omg`): duplicate/busy
   delegation refusal, `delegation_commit` reattaching `Pool` and `Scheduler`
   parent, and `grants_prepare`/`grants_commit` installing clock, device,
   ordered template executables, and monotonic-epoch peer `Link` pairs.
4. Peer link syscalls and whole-set mixed readiness (`lifecycle.omg`):
   `LINK_HANDLE`/`LINK_CONNECT` scoping, and `readiness_select` across live
   `WAIT_IPC` + `WAIT_DEVICE` + `WAIT_NOTIFICATION` verifying whole-set
   validation and ready-beats-timeout ordering.
5. Subtree withdrawal, cascading cancellation, and loan collection
   (`lifecycle.omg`): single-pass withdrawal of a lent subtree preserving an
   unrelated survivor's IPC delivery, 40-byte `encode_exit` publication,
   nearest-live-ancestor pool/loan reclamation, and `cancel_waiters` wakeup.
6. Time and resource syscalls (`time_resources.omg`): `CLOCK_HANDLE`,
   `CLOCK_READ` (8B & 24B trace), `CPU_READ`, `PHYSICAL_BUDGET`,
   `RESOURCE_BUDGET`, `RESOURCE_ASSIGN`, `PHYSICAL_ASSIGN`, and atomic
   5-family `RESOURCE_GROW` with rollback on insufficient owner funds.
7. Task control syscalls (`tasks.omg`): `parse_spawn_bytes` validation, `YIELD`,
   `EXIT`, `TASK_LAUNCH`/`TASK_PORT` enumeration, `TASK_SPAWN_BEGIN`/
   `TASK_SPAWN_RESULT` async receipts, `TASK_CONNECT`, `TASK_CANCEL_BEGIN`,
   `TASK_TRY_WAIT`/`TASK_WAIT_UNTIL` + `session_wake_waits` child wake, and
   `TASK_ENVIRONMENT`.
8. IPC and notification syscalls (`ipc_ops.omg`): `IPC_CREATE`/`BUDGET`/`SEND`/
   `RECEIVE`/`SEND_CAP`/`TRY_RECEIVE_CAP`/`SEND_MEMORY`/`TRY_RECEIVE_MEMORY`/
   `SEND_SHARED`/`RECEIVE_SHARED`/`CLOSE`, `NOTIFY_CREATE`/`BUDGET`/`SEND`/
   `TRY_RECEIVE`/`WAIT`/`SIGNAL`/`CONTROL`/`DROP`.
9. Full 25-task wait-completion burst mirroring `execution/waits/burst.rs`
   (16 `Receive` + 8 `Readiness` waiters draining in 3 `COMPLETION_BATCH = 8`
   waves with Readiness-first ordering, data/terminal-before-expiry ties,
   too-small-buffer preservation, and non-consuming readiness observation).
