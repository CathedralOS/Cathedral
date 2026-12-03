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
