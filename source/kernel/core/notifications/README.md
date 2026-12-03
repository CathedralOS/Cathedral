# Kernel Core Notifications (`cathedral_core_notifications`)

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
