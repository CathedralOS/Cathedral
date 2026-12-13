# Kernel Core User-Task Policy (`cathedral_core_user_tasks`)

[Program admission](program.omg) selects the x86-64 decoder by magic.
The [native executable contract](../../../../wiki/spec/execution/executables.md)
defines the image requirements shared by the kernel and foreign hosts.

Allocation-free Omega ports of Cathedral's hardware-neutral kernel user-task policy modules from `source-rs/kernel/core/user_tasks/`:

- [geometry.omg](geometry.omg) owns the common program, region and result types. Both decoders check disjoint mappings, writable versus executable access, stack bounds and a file-backed entry point here.
- [CTHIMG01](../../contracts/executable.omg) supplies the fixed region layout and logical file extent to the loader and platform reader.
- [elf.omg](elf.omg) decodes transitional ELF64 `ET_EXEC` images, including the non-executable `PT_GNU_STACK` size.
- `devices.omg`: caller-local device register rights and single-IRQ arm/wait/interrupt/readiness/close state machine, matching `devices/devices.rs`.
- `funding.omg`: conserved hierarchical physical-frame funding accounts, matching `resources/physical/physical.rs`.
- `pool.omg`: process-slot pool (`Pool`) and per-task executable grants (`Executables`), matching `admission/pool/{pool,executables}.rs`.
- `supervision.omg`: launch authority, async admission receipts, recursive loan delegation, and child lifecycle state machine, matching `lifecycle/supervision/{supervision,admission,delegation}.rs`.
- `pending.omg`: fixed deferred-work sets with ordered cleanup draining, rotating admission/memory dispatch, and boot-return policy, matching `execution/deferred/{pending,deferred}.rs`.
- `waits.omg`: waiter subscription registry with wrap-safe deadlines and wave batching (`Readiness` before `Receive`), matching `execution/waits/registry.rs`.
- `regions.omg`: page-object ownership, private/sealed/shared-mutable lifetimes, read-grant escrow, and virtual mapping slots, matching `memory/regions/{regions,readers}.rs`.
- `resources.omg`: atomic resource subdivision (`resources_assign`) and five-family live growth (`resources_grow`) over `Ipc`, `Regions`, `Funding`, and `Pool`, matching `resources/resources.rs`.
- `clock.omg`: monotonic clock read authority (`Clock`) and wrap-safe half-cycle deadline checks (`deadline_valid`, `deadline_reached`, `deadline_timed_out`), matching `time.rs`.
- `queue.omg`: 64-entry tagged raw device byte ring (`ByteQueue`) with sticky stream-loss flag (`KEYBOARD_LOST`), matching `syscalls/devices/keyboard/queue.rs`.
- `telemetry.omg`: 34-phase inclusive kernel timing counters (`Timing`) and wait-to-selection latency records (`WaitObservations`), matching `execution/timing/{phases,timing,waits}.rs`.
- `retirement.omg`: coalesced executable-ref cleanup (`retirement_settle`), IPC escrow retirement (`retirement_escrow_step`), `FRAME_BATCH = 8` frame reclamation (`retirement_release_step`), and `SCAN_BATCH = 32` dead-task closing (`retirement_closing_step`), matching `memory/{references,escrow,retirement,closing}.rs`.
- `region_slots.omg`: allocation-free user address-space ledger and guarded slot geometry (`RegionLedger`, `ledger_map_region`, `ledger_seal_region`, `ledger_unmap_region`, `ledger_page_writable`), matching `address_space/{regions.rs,regions_test.rs}`.
