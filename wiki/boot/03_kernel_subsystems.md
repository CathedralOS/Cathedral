# Phase 3: The Kernel Becomes Itself

> With virtual memory up, the kernel starts its core subsystems in dependency order until it can run tasks, pass messages, and enforce capabilities. Part of the [boot sequence](boot_sequence.md). Planned, not yet implemented.

[Phase 2](02_kernel_entry.md) left the kernel with its own page tables, a heap, and a disk driver, but nothing yet that looks like an OS. This phase brings up the privileged core, smallest piece first, each layer building on the last.

## The subsystems, in order

- **Memory manager.** The final firmware map mints physical extents. Page-table operations consume frame authority to build installable tables. Mappings mint narrower virtual or device extents, and allocators take only properly qualified backing extents. Installing immutable executable code, TLB shootdowns, and IOMMU invalidations happen only through provider transitions, so plain data bytes never become executable ([hardware foundation](../design/part_0_foundations/03_hardware_foundation_profile.md), [memory & persistence](../design/part_2_components/02_memory_and_persistence.md)).
- **Interrupt roots and timer.** Boot installs the materialized IDT under authority and records each handler in the external-root ledger with its entry/state plan, stack class, effects, and acknowledgement rules. The timer gives the scheduler hardware preemption for fairness, while cancellation and migration points stay explicit in task code ([hardware foundation](../design/part_0_foundations/03_hardware_foundation_profile.md)).
- **Scheduler.** Execution switches to **tasks**. The extent-backed runtime supplies bounded, stable activation storage, while `Task<T>` handles act as linear lifecycle handles rather than stacks. Capability-gated notifications provide signal, wait, and signal-and-wait; libraries own queues and shared-word predicates, and the scheduler handles signals, deadlines, closure, and cancellation ([notifications](../spec/execution/notifications.md)).
- **Inter-process communication (IPC).** Messaging combines shared mapped extents, atomic protocol state, leases, and park/wake. Hostile peers need copy-on-validate or hardware write revocation; a software lease alone does not give exclusivity ([IPC](../design/part_3_communication/00_ipc_and_service_invocation.md)).
- **Capability enforcement.** Held capabilities live where untrusted code cannot inspect or forge them, so a component can only use authority it was granted ([capability model](../design/part_1_authority/00_capability_model.md)). Everything above trusts this gate.
- **Provider admission and selection.** The build gathers provider candidates from declared conformances, checks them, records receipts for unprovable commitments, and lets each slot owner pick an admitted implementation. Direct checked assembly carries the same reach and authority as an abstract provider, so it cannot bypass the ledger ([Omega substrate](../design/part_0_foundations/01_omega_substrate.md)).

## What is missing here

There are still no realms or components — both live in the object store, mounted in [phase 4](04_mounting_the_store.md). This phase stands up only the privileged machinery: memory, scheduling, messaging, and capability enforcement. Most of it is Omega code in one address space, keeping the privileged core small.

## Next

[Phase 4: Mounting the object store](04_mounting_the_store.md).
