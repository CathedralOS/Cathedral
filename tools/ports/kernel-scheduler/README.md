# Kernel Scheduler Omega Port Verification

Standalone verification harness for the pure-Omega port of Cathedral's kernel
core scheduler and capability name allocator (`source/kernel/core/scheduler/`).

Exercises:
1. Exact 128-bit unsigned/signed arithmetic and wrapping clock helpers (`wide.omg`).
2. Per-task monotonic capability name allocation and atomic pair rollback (`names.omg`).
3. Indexed binary min-heap deadline queue against an independent linear-scan reference (`deadlines.omg`).
4. Hierarchical active-branch turn tree against an independent slot-scan reference (`shares.omg`).
5. Lazy hierarchical CPU budgets, fractional refill, debt persistence, reparenting, and eager-reference equivalence (`budget.omg`).
6. Full task lifecycle, cooperative vs preemptive rotation, clock-wrap deadlines, cancellation, and stale `TaskId` rejection (`scheduler.omg`).
