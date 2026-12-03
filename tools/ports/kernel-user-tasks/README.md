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
