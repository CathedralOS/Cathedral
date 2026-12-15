# Machine port notes

Historical implementation record. Use the [current architecture](../../architecture/repository_layout.md) for active paths.

## Architecture prototype history

[Source](../../../source/kernel/arch/)

This records the architecture state before the directory split. File names below use their old flat locations; see [the current map](../../architecture/kernel/machines.md#machine-mechanisms) for current paths and ownership. Historical checked/booted notes do not qualify these prototypes on the current compiler; see `TASKS_RUST.md` for current test status and known boot failures.

The bootstrap page-table policy selects a 4-level, 48-bit canonical-address QEMU/UEFI-x64 profile with LA57 off and 9-bit index shifts at 39, 30, 21, and 12 (a Cathedral target choice, not a claim about all x86-64 CPUs). Its pure validators form a layered numeric check pipeline:

- **Canonical address & decomposition:** rejects the noncanonical 48-bit hole, keeps the raw address, and extracts four 9-bit indexes plus a 12-bit offset; a companion validator recomputes them to catch drift.
- **Physical frame & detached PTE:** checks 4-KiB alignment and 52-bit physical bounds, extracts the 40-bit PFN, builds a 64-bit PTE from caller-supplied flags (without interpreting bit 7 or choosing link/leaf roles), and rechecks alignment/PFN consistency.
- **4-level walk descriptor & role check:** validates four levels (`PML4`, `PDPT`, `PD`, `PT`) by replaying all indexes, entry addresses, PFNs, and three table-to-table links. The role validator then requires present non-huge upper links and a present PT leaf, keeping bit 7 as caller PAT data and all other flags uninterpreted.
- **Endpoints & page images:** the endpoint validator checks that the requested virtual base matches the canonical address (offset zero) and the physical base matches the PT target. Page-image validators scan all 512 8-byte PTEs with decreasing fuel—either verifying an all-zero table or checking one exact present entry at its walk index with all 511 other entries zero—and a 4-page aggregator ties all four table images back to the walk descriptor and endpoints.

Every step above is pure pre-authority data validation: none chooses an identity/higher-half layout or permission policy, proves backing, observes the TLB, or grants mapping, CR3, or machine-control permission.

`page_tables.omg` bridges these checks to real memory by splitting four aligned resident pages, writing links plus one RW/supervisor/NX leaf, and reading back the selected entries and zeroed slots while keeping the target and split children. It builds an inactive hierarchy only; destination authority, hardware table ownership, preserving live image/stack maps, CR3/TLB switching, and mapped-access tests remain separate.

Bootstrap interrupt helpers cover checked 8259 PIC/8254 PIT port I/O and x2APIC one-shot, stop, and EOI MSRs. They require `PortIo` or `MachineControl` reach (provider ops, not ambient driver access) and stop short of installing an IDT, unmasking IRQs, or enabling interrupts.

A masked preparation step picks the QEMU bootstrap 100 Hz periodic PIT divisor (11,932 / `0x2e9c`), remaps the PIC with all lines masked, and programs PIT channel 0 (unmasking waits until after exception-IDT install; production LAPIC timing stays calibrated, tickless, and one-shot). A pure route/rate validator checks the timer vector, maskable-IRQ IST, gate attributes, and zero reserved bits while leaving entry symbols and selectors to the resolver and segment provider.

`x86_interrupt_profile.omg` maps vectors 0–31 to the fatal-diagnostic exception floor and four initial stack roles (double fault, NMI, machine check, maskable IRQ) with exact hardware IST indexes, leaving slots 28–30 as `CpuProfileRequired`. Pure validators check the role set (without allocating bytes or minting `StackLease`), each gate entry (returning `PolicyConsistent`), and a full 32-entry table with decreasing fuel (leaving handler addresses and selectors to the resolver and code-segment provider).

The fatal-diagnostic leaf stores a normalized 0–31 vector in preallocated atomic state, release-publishes validity, and aborts with no calls or return path—sitting below the external-entry boundary (stubs, frame plans, and internal-state binding are not invented here). `legacy_timer_root.omg` tests the normalized maskable-IRQ entry under masked `InterruptReturn`, sending PIC master EOI and consuming the pending ack.

The fixed-work timer handoff writes a monotonic timestamp into preallocated atomic state and release-sets a coalescing wake bit; the task-side leaf claims and clears it with receive ordering before reading the latest timestamp. Both halves are checked as terminating and call-free, but wiring the producer into the timer root still requires the installed-root path to supply internal state without altering `InterruptEntry::enter`.

Omega checks that terminal closure and derives a 5-unit fixed-fuel certificate. Its terminal installation record seals emitter-derived per-function/per-call stack bounds and binds exact installed bytes and entry, but emitting that record from this source-root path and accounting for the interrupt entry adapter remain open before claiming complete WCSU. This package installs no IDT, allocates no stack, and unmasks no IRQ.
