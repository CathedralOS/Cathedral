# Kernel User-Task Policy Omega Port Verification

Standalone verification harness for the pure-Omega port of Cathedral's kernel
core user-task policy modules (`source/kernel/core/user_tasks/`):

1. ELF64 `ET_EXEC` preflight validator (`elf.omg`): static image + BSS separation,
   truncation/overflow/header-table bounds, W^X and page-rounding overlap refusal,
   `PT_GNU_STACK` sizing up to `MAX_STACK_PAGES`, executable-entry validation, and
   `MAX_IMAGE_PAGES` accounting.
2. Device register authority & single-outstanding-IRQ state machine (`devices.omg`):
   handle scoping, bounds checks, lossless IRQ-before-wait and wait-before-IRQ,
   and replacement cleanup.
3. Conserved physical frame funding (`funding.omg`): nested reservations, retained
   sponsor charges across restart, and atomic invalid/overflow refusal.
4. Backed process capacity pool and executable capabilities (`pool.omg`): high-account
   bitmask delegation/reclaim, sibling isolation, template dedup, single-use object
   grants, and region-reference reporting on close.
5. Supervision, async admission receipts, and recursive loans (`supervision.omg`):
   owner-scoped receipts, pending vs late cancel, owner/peer death withdrawal,
   recursive loan skipping dead lenders, busy/cycle/split-peer refusal, and distinct
   launch/port grants.
6. Deferred-work pending sets and boot-stack return policy (`pending.omg`):
   rotating `next`, increasing-order `first` with mid-drain insertions, `reclaiming`
   gating, and `return_to_boot`.
7. Bounded wait registry and integrated IPC wakeups (`waits.omg`): 8-slot waves,
   `Readiness` before `Receive`, finite-wave non-starvation, slot-reuse clearing
   both queues, clock wrap around `u64::MAX - 3`, and integrated `Ipc` + `Registry`
   receiver hints and timeout ties.
8. Page-object authority, read/mutable escrow, and mapping slots (`regions.omg`):
   retiring backing charge, local handle isolation, producer-scoped offers, owner
   failure preserving accepted readers, `freeze`/`share_mutable` irreversibility,
   IPC memory/shared escrow transfer & revoke discard, and duplicate mapping slots.
9. Conserved resource subdivision and five-family live growth (`resources.omg`):
   atomic five-family `resources_grow` across `Ipc` + `Regions` + `Funding` + `Pool`,
   nested 3-pool `resources_assign`, accepted pages pinning original sponsor through
   death, and retained IPC endpoint preventing withdrawal after creator death.
10. Boot-bound monotonic clock authority & wrap-safe deadlines (`clock.omg`):
    caller-bound clock handles, half-cycle ambiguity rejection, wrap-around
    expiration, and ready-wins-over-timeout ordering.
11. Bounded tagged device byte queue (`queue.omg`): interleaved controller source
    tags, overflow stream-loss invalidation (`KEYBOARD_LOST = 256`), wrap-around
    streaming, and generation reset.
12. Kernel timing & wait-to-selection latency telemetry (`telemetry.omg`):
    integrated `Scheduler` CPU-ceiling delay measurement, ready-delay vs
    deadline-lateness separation, zero-timestamp cancellation/reuse, wrapping
    deadline ties, and inclusive 34-phase counters.
13. Rotating reference settlement, finite-wave IPC escrow retirement, and
    dead-task closing (`retirement.omg`): 70-object cross-word executable
    reference burst preserving live owner, finite escrow snapshots surviving
    receiver teardown, and mid-release task death inheriting `FRAME_BATCH = 8`
    reclamation.
