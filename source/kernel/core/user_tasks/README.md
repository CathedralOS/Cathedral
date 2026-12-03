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
