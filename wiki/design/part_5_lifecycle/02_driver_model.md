# Chapter 02: Driver Model

> Drivers are ordinary components: isolated, capability-limited, and restartable, with hard reach ceilings on the hardware they touch. They are never privileged kernel blobs.

## The Legacy Model

A traditional driver is a binary blob loaded into the kernel's address space with total authority. It can touch any memory, program any DMA engine, and take any interrupt, and a single bug crashes or silently corrupts the whole system. There is no capability boundary between "this NIC driver" and "all of physical memory." Driver crashes are fatal, updates mean reboots, and certification is a signature on an opaque blob. Because every PC has thousands of devices, the driver surface area is the single largest reason OS projects die before shipping.

## The Cathedral Model

Drivers are ordinary components ([[component_model]]). They run isolated, hold capabilities only for their own device, restart after a crash without taking down the system, and upgrade in place through hot-swap ([[updates_and_hot_swap]]). A driver's hardware access is capped by a **reach ceiling** of boundary-trait services plus narrow capabilities for its register extents, DMA loans, IOMMU domain, and interrupt line. There are no ambient `device_io`/`memory_map` keywords and no arbitrary kernel driver blobs.

### Coverage is an effort problem, not a safety one

Coverage is the deciding constraint, and confinement turns it from a safety problem into an effort problem. Driver surface area kills OS projects. Because every bad or foreign driver is contained, arbitrary hardware can no longer threaten system isolation; what remains is writing and maintaining each driver.

The strategy follows: tolerate freely, reward Omega, lead with class drivers. Most hardware speaks a standard class protocol (USB HID and mass-storage, NVMe, AHCI, XHCI, HD Audio), so one proved-Omega driver per class covers the bulk with no per-device work. The proprietary long tail—say, a GPU blob—runs confined and second-class, which still beats an in-kernel blob. Proved-Omega drivers earn the premium: proof, zero-copy, live-upgrade, more trust. Confined C or blob drivers work and stay safe without that premium, though their faults still cost their own device's availability, data, and performance. Contained is not harmless. LLM-assisted authoring and porting lower the native cost further; the real bottleneck for the tail is undocumented hardware specs, not code volume.

### The decided mechanism

The model is **confinement over trust**: instead of trying to make every driver trustworthy, make its trustworthiness not matter. A driver runs as an ordinary user-mode component, walled by hardware and confined by capabilities, so a buggy, hostile, miscompiled, or plain-C driver can corrupt only the one device it already owns. Proved-Omega drivers earn more trust and lower overhead, but system safety never depends on them. That is the only defensible stance while the toolchain is young, and it lets Cathedral accept vendor or third-party drivers without turning each one into a system-wide risk.

- **IOMMU is the hardware floor.** Device DMA bypasses the CPU and its MMU entirely, so the MMU cannot contain a device; only the IOMMU can ([[kernel_architecture]]). Cathedral requires an IOMMU and treats machines without one as weaker-guarantee targets rather than contorting the architecture around legacy hardware. This retires the "safe DMA without an IOMMU" question.
- **The capability manifest.** Every driver starts with exactly four grants: a plan-derived register view over its mapped `Extent`, DMA submission authority in its IOMMU domain, its IRQ endpoint, and service channels. Nothing is ambient, and its blast radius stops at those grants.
- **The core owns the confinement machinery.** The privileged core programs the IOMMU and maps MMIO; the driver only requests them. Programming the IOMMU is the confinement itself, so a driver that shaped its own DMA domain could unconfine itself. The driver sits outside the TCB; the core's hardware broker sits inside it.
- **Interrupt = message.** Only a tiny, device-agnostic, fixed-work IRQ stub runs in kernel mode. It acknowledges or masks the line and wakes the parked driver through the scheduler's park/unpark path ([[scheduler_and_resources]]). Level-triggered lines like the timer coalesce into a preallocated wake; edge events write into a bounded ring with a declared overflow policy. No device-specific code runs privileged. High-throughput devices can skip interrupts and poll a shared-region DMA ring directly with no kernel hop ([[ipc_and_service_invocation]]).
- **Restart is the easy cousin of hot-swap.** A crash discards state instead of preserving it, so there is no quiescence snapshot and no migration. The core tears down the dead instance's IOMMU domain and capabilities first, cutting the device off from RAM before reusing that memory, then resets the device to a known state and spawns a fresh instance. Recovery is visible and typed, never a silent auto-replay: the client's channel reports the restart, and the layer holding the semantics (a filesystem journal, a protocol's retry) decides what to redo. A standard reconnect helper keeps visible recovery ergonomic ([[error_model_and_recovery]]).
- **Device reset is core-driven.** "Reset to a known state" is a hardware property, not a driver promise, so the core drives it over the dead driver's head. Cathedral checks at admission that the device supports a core-drivable reset; it never relies on the driver resetting cleanly. When reset is only available at the bus level, it cascades to siblings, so reset domains form a tree the core coordinates. Irreversible physical effects, like a printed page, cannot be reset at all: reset restores control, not the physical world, and any unknown in-flight work surfaces through the typed recovery above.
- **Containment before cleanliness.** Reset splits two properties. **Containment**—the device cannot hurt anything else—holds instantly once the core tears down its IOMMU domain. **Cleanliness**—returning the device to known-good state—climbs a best-effort ladder: soft-quiesce (asks the driver; optional), FLR (function-level reset via PCIe config space, driver-independent), bus/port reset, power-cycle, then mark-dead.
- **DMA copy strategy: zero-copy primary, bounce fallback, one call.** A driver submits an authorized extent to the broker, which chooses a direct IOMMU mapping or a bounce buffer and returns a linear transfer token. While in flight, device reads exclude CPU writes and device writes exclude all CPU access; consuming the completion token runs required cache and fence work before returning the loan. Tokens can survive task suspension. Reset or revocation waits for IOMMU invalidation and acknowledgement before reusing memory. The broker sets the direct-vs-bounce cutoff from measurements.

## Concerns & Design Space

- **Capability-limited hardware access.** A driver holds capabilities for its MMIO range, DMA windows, and IRQs, never ambient hardware power ([[capability_model]]).
- **DMA isolation.** This is the dangerous core. A device that can DMA anywhere defeats every software boundary, so every DMA window is IOMMU-backed and capability-scoped.
- **Interrupts become messages above a real entry root.** Hardware still enters a tiny target-specific entry root with a pinned `CallPlan + StatePlan`, recorded in the external-root ledger at install time. That root acknowledges or masks the line and signals the driver endpoint; all device logic runs in the ordinary driver task. DMA extents are external loans, registers are plan-derived placed views, and both active interrupts and outstanding loans pin live replacement.
- **DMA reach is per transfer, not ambient.** Omega rejects any external loan that lacks an admitted borrower contract or hardware-isolation receipt bound to that exact transfer: borrower, direction, address-space era, and lent base/length. A whole-buffer receipt cannot authorize a subrange transfer, keeping activation stacks and all memory outside that Extent unreachable to the device.
- **Crash recovery & restartability.** A driver crash is contained and recovered, never fatal ([[error_model_and_recovery]]). Restart re-establishes device state.
- **Hot plugging & device discovery/matching.** Discovery enumerates devices, and matching binds each device to a driver under declared, auditable policy.
- **New-device trust.** A freshly hot-plugged device is untrusted by default. A new input device cannot drive the trusted path or inject events until authorized (BadUSB defense). A new storage device appears as an untrusted realm the user browses and shares from by gesture, rather than something apps receive automatically ([[human_permission_ux]], [[windowing_and_compositor]]).
- **Peripheral classes are ordinary devices.** Printers, scanners, cameras, and USB peripherals are ordinary device-plus-driver-plus-capability instances, not special OS subsystems. Printing is a userspace print service rendering a page description, a printer driver, a "may print here" capability, and a queue component for spooling.
- **Foreign filesystems and removable media.** Drives formatted for another OS (FAT, exFAT, NTFS) mount as realms through a translating filesystem driver over the foreign layout ([[filesystem_as_database]]). Files read and write normally, but native features (content-addressing, integrity, type metadata, snapshots, sealing) are absent because the foreign format cannot store them. Removable media is therefore an interop-versus-features choice: keep it foreign to travel across OSes, or format it native for full features. Because the parser runs as a confined driver, a malicious filesystem becomes a contained driver fault instead of a kernel compromise.
- **Evolving driver APIs.** Kernel-to-driver and driver-to-client interfaces use numbered schemas, explicit layout and codec policies, immutable historical shapes, checked conversions, and channel-declared compatibility windows. Live driver replacement runs as a separate component protocol over running providers and retained state.
- **User-mode, contained not trusted.** Drivers run in user mode, confined by capabilities and the IOMMU, so system safety never relies on driver correctness (see above). The driver-to-hardware contract is a `boundary`. Proved Omega is rewarded, not required.
- **Synthetic devices.** Because a driver exposes a device interface, any component can serve a synthetic device to a child—a virtual NIC, framebuffer, sound card, or block device. This is the recursive-provider pattern ([[capability_model]]) at the hardware edge, letting VMs hand virtual hardware to guests and simulators hand mock devices to tests ([[testing_and_simulation]]).
- **Firmware updates, device permissions & certification.** Flashing firmware is capability-gated, device access is explicitly granted, and driver certification flows through the store ([[store_and_economic_control]]).
- **Zero value.** Optional device selection uses an `Empty | Live(Device)` sum. Zero-fill never mints a register extent, DMA loan, IRQ, or provider grant; a synthetic null device is a chosen provider, not forged authority hidden in zero bits ([[omega_substrate]]).

## Key Questions

The confinement model above settles trust. What remains is device behavior and sizing:

- **Device reset residue.** The containment/cleanliness split and core-driven ladder cover the common case. What remains is a wedged device that ignores even FLR—forcing bus or power escalation or mark-dead—and coordinating shared-bus resets that restart sibling devices. This overlaps with hot-swap's device-quiescence corner.
- **The minimal hardware broker.** The core owns IOMMU/MMIO programming and the IRQ stub. How small can that broker stay while remaining device-agnostic ([[kernel_architecture]])?
- **Quiescence for hot-swap, not crash.** Upgrading a live driver, unlike restarting a dead one, still requires quiescing the device enough to snapshot it. Which interrupt and power paths support that cleanly, and which force a brief device pause ([[power_management]], [[updates_and_hot_swap]])?

## Omega Leverage

- **Boundary-trait reach ceilings** turn each driver's hardware access into an audited, checkable fact without special lowercase keywords ([Omega reach](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- **Extents, placed views, linear external loans, and entry-root plans** scope MMIO, DMA, and IRQ access to one device ([[hardware_foundation_profile]]).
- **Numbered schemas and layout/codec policies** keep driver APIs compatible across versions, while component identities and quiescence govern live replacement.
- **Boundary traits** model the hardware edge as a `boundary` whose assumptions are accepted explicitly and whose effects and authority stay bounded.
- **Blocking-boundary modeling** lets a driver waiting on hardware declare what can wake it instead of hiding an opaque wait.

## Open Questions

- Can a device's half-state always be driven to a known-good reset, or do some devices make crash-restart lossy in ways the client cannot fully paper over?
- How much reward should a proved-Omega driver earn over a confined C one (extra trust, lower overhead, fewer IOMMU round-trips), given that safety no longer depends on it?
- What is the IOMMU's real cost on the hot path (remap plus cache-flush), and where does that put the zero-copy/bounce threshold once there is hardware to profile?

## Related
- [[component_model]] — drivers are components; this is the hard case.
- [[error_model_and_recovery]] — driver crash containment and restart.
- [[kernel_architecture]] — what hardware authority the privileged core retains.
- [[capability_model]] — capability-limited register/DMA/IRQ access.
- [[store_and_economic_control]] — driver certification and distribution.
