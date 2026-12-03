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
