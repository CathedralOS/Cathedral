# Kernel Core Capability IPC (`cathedral_core_ipc`)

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
