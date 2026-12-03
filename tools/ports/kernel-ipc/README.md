# Kernel Capability IPC Omega Port Verification

Standalone verification harness for the pure-Omega port of Cathedral's kernel
core capability IPC subsystem (`source/kernel/core/ipc/`), mirroring the Rust
unit tests across `link.rs`, `grants.rs`, `budget/tests.rs`, `initial/tests.rs`,
`notifications/tests.rs`, and `tests/withdrawal.rs`:

1. Boot-approved peer link acceptance across incarnations (`link.omg`).
2. Dynamic name exhaustion without wrap/authority loss and graph-independent local names (`grants` / `table.omg`).
3. Channel reservation validation, 256-channel full-arena isolation, persistent charges across restarts, and escrow refund on revoke/death (`budget.omg`).
4. Atomic initial endpoint bundles, parent handoff without stale authority, queued-receiver `BUSY` recheck, and full 5-handle snapshots (`initial.omg`).
5. Integrated notification handoff, typed receive kind enforcement (`plain`/`cap`/`memory`/`shared`/`notification`), and `ready_any` validation (`channels.omg`, `memory.omg`, `notification.omg`).
6. 48-deep cascading hidden receive escrow chain teardown with tail memory-slot 511 retirement (`lifecycle.omg` / `table.omg`).
