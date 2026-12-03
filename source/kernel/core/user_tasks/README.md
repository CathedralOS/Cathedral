# Kernel Core User-Task Policy (`cathedral_core_user_tasks`)

Pure allocation-free Omega ports of Cathedral's hardware-neutral kernel
user-task policy modules from `source-rs/kernel/core/user_tasks/`:

- `elf.omg`: bounded ELF64 `ET_EXEC` preflight validator (`valid_segments`,
  `elf_parse`, `elf_parse_with`, W^X and page-disjoint segment checks,
  non-executable `PT_GNU_STACK` sizing, and file-backed executable entry
  validation), matching `admission/elf/elf.rs` and `address_space/image.rs`.
- `devices.omg`: caller-local device register authority and single-outstanding-IRQ
  arm/wait/interrupt/readiness/close state machine, matching `devices/devices.rs`.
- `funding.omg`: conserved hierarchical physical frame funding accounts,
  matching `resources/physical/physical.rs`.
- `pool.omg`: backed process-slot capacity pool (`Pool`) and per-task executable
  capability grants (`Executables`), matching `admission/pool/{pool,executables}.rs`.
- `supervision.omg`: bounded launch authority, async admission receipts,
  recursive loan delegation, and child lifecycle state machine, matching
  `lifecycle/supervision/{supervision,admission,delegation}.rs`.
- `pending.omg`: fixed deferred-work sets with increasing-order cleanup draining,
  rotating admission/memory dispatch, and boot-return policy, matching
  `execution/deferred/{pending,deferred}.rs`.
- `waits.omg`: bounded waiter subscription registry with indexed wrap-safe
  deadlines and finite wave batching (`Readiness` before `Receive`), matching
  `execution/waits/registry.rs`.
- `regions.omg`: page-object authority, private/sealed/shared-mutable lifetime,
  read-grant escrow, and virtual mapping slot policy, matching
  `memory/regions/{regions,readers}.rs`.
- `resources.omg`: atomic conserved resource subdivision (`resources_assign`)
  and five-family live growth (`resources_grow`) composing `Ipc`, `Regions`,
  `Funding`, and `Pool`, matching `resources/resources.rs`.
- `clock.omg`: boot-bound monotonic clock read authority (`Clock`) and wrap-safe
  half-cycle deadline predicates (`deadline_valid`, `deadline_reached`,
  `deadline_timed_out`), matching `time.rs`.
- `queue.omg`: bounded 64-entry tagged raw device byte ring (`ByteQueue`) with
  sticky stream-loss invalidation (`KEYBOARD_LOST`), matching
  `syscalls/devices/keyboard/queue.rs`.
- `telemetry.omg`: buffered 34-phase inclusive kernel timing counters (`Timing`)
  and per-task wait-to-selection latency observations (`WaitObservations`),
  matching `execution/timing/{phases,timing,waits}.rs`.
- `retirement.omg`: rotating coalesced executable-reference settlement
  (`retirement_settle`), finite-wave IPC escrow retirement
  (`retirement_escrow_step`), `FRAME_BATCH = 8` release reclamation
  (`retirement_release_step`), and `SCAN_BATCH = 32` dead-task closing
  (`retirement_closing_step`), matching
  `memory/{references,escrow,retirement,closing}.rs`.
- `region_slots.omg`: allocation-free user address-space backing ledger and
  guarded slot geometry (`RegionLedger`, `ledger_map_region`, `ledger_seal_region`,
  `ledger_unmap_region`, `ledger_page_writable`), matching
  `address_space/{regions.rs,regions_test.rs}`.
