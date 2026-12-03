# Kernel Core Scheduler and Caller-Local Names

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
