# Phase 2: Early Kernel Bring-up

> From firmware handoff to a kernel that owns the machine: real virtual memory, a heap, fault handling, and the point of no return. Part of the [boot sequence](boot_sequence.md). The bounded Omega memory lab is implemented; the full kernel facilities below are still planned.

## The state at entry

At raw x86-64 UEFI entry, Cathedral runs in ring 0 with firmware paging already active. The boot adapter calls Boot Services to fetch and validate the final memory map. After `ExitBootServices` succeeds, Boot Services disappear and the Omega kernel entry starts, still running on firmware page tables while checking the memory and tables needed for its own mappings.

Standard UEFI entry passes only an image handle and System Table pointer — not Omega-qualified extents. Cathedral's separate semantic entry accepts image and initial-storage authority, so a generated ABI shell and target adapter must pull the raw values from UEFI and pair them with checked or admitted ownership evidence before crossing over. Cathedral binds `CathedralBootstrap` to `UefiPhysicalEntry`; after firmware exit, `ProgramStorageEntry::enter` hands the two admitted roots to `Kernel::start`, which owns the local context and runs the bounded memory lab via `Kernel::enter`. The [fresh QEMU result](omega_uefi_qualification.md) tests only that lab, not the general kernel facilities below. See the [entry-handoff specification](../spec/boot/uefi_entry_handoff.md).

One term anchors the rest of this phase: virtual memory relies on **page tables**, the in-memory trees the CPU's memory management unit (MMU) walks to map virtual addresses to physical ones. Owning the page tables means owning the address space.

## First jobs

- **Page tables.** Build the kernel's own page tables and load them into the MMU (`CR3` on x86, the translation base register on ARM). Real virtual memory starts here, before any storage work ([memory & persistence](../design/part_2_components/02_memory_and_persistence.md)).
- **A heap.** Bring up a dynamic allocator so the kernel can allocate memory beyond fixed buffers.
- **Fault handling before the timer.** Build and install the full exception table before unmasking external interrupts: give every defined exception at least a diagnostic/fatal handler, and put double fault, NMI, and machine check on dedicated IST emergency stacks. Only after that floor is live does boot wire the shared maskable-IRQ stack and start the timer ([early IDT handoff](02a_idt_handoff.md), [hardware foundation](../design/part_0_foundations/03_hardware_foundation_profile.md)).
- **Per-CPU state and a console.** Stand up per-core state and early output so boot failures can report what went wrong.

## ExitBootServices: the point of no return

Calling `ExitBootServices()` permanently ends UEFI Boot Services and their temporary drivers. It marks a handoff of control, not a blanket proof that Cathedral owns every device and address: runtime firmware regions, reserved ranges, devices, and bootstrap buffers still follow their own rules. Capture everything needed from Boot Services — above all the final memory map — before the call succeeds. After exit, Cathedral must use its own drivers to read storage for [phase 4](04_mounting_the_store.md).

The memory map and its `MapKey` form one transaction. Boot first checks the EFI System Table and Boot Services table for standard signatures, a shared UEFI revision at or above the x86-64 2.0 floor, minimum consumed header sizes, and zero reserved header fields; bad metadata halts before calling any Boot Service. (Whole-table CRC checks are not implemented yet.) If `ExitBootServices` rejects a stale `MapKey`, boot throws away the whole candidate map and refreshes the map/key pair once; a second stale error halts with no grant. Only a successful exit reaches the first extent grant.

The boot image reserves a static 64 KiB buffer but first offers 16 KiB; an exact `EFI_BUFFER_TOO_SMALL` status raises the window once up to 64 KiB. No allocator runs here, and malformed results or maps over 64 KiB fail closed. The buffer starts on an 8-byte boundary; the reported descriptor stride must keep 8-byte alignment, and the map size must be an exact multiple of the stride before Cathedral reads typed descriptors. Cathedral currently accepts UEFI descriptor revision 1 only and rejects any other revision before inspecting it.

Boot also checks the chosen conventional-memory descriptor before exit. It cannot carry `EFI_MEMORY_RUNTIME`, `EFI_MEMORY_HOT_PLUGGABLE`, or `EFI_MEMORY_SP`. It must cover at least one page, start on a 4-KiB boundary, convert from pages to bytes without overflow, and have a representable one-past-the-end address. Runtime, removable, and specific-purpose regions are excluded. That checked start and length cross `ExitBootServices` to today's transitional root provider — enough to prove the qualification flow, though not yet the final external-ownership contract.

Before exit, a second pass checks every descriptor's physical and virtual alignment, end address, and standard/OEM/OS-loader memory type. It rejects attribute bits outside the revision-1 standard and ISA-specific masks, rejects ISA-specific bits without their validity flag, and checks that every other physical range sits strictly before or after the chosen span. Any invalid type in `16..0x6fffffff`, reserved attribute, misalignment, overflow, or overlap halts without a grant. These checks catch malformed firmware maps; they do not by themselves prove physical backing or ownership. The final design will pair that checked geometry with the entry and exit receipts before minting a post-exit inventory or qualified extent.

Normally Cathedral builds and checks the IDT after final virtual addresses are fixed and before `ExitBootServices`, while firmware services still exist, then installs it only once every referenced address is stable in the page tables Cathedral will keep. That leaves a short post-exit critical window with maskable interrupts disabled: switch to the final mappings and stack if needed, flush visibility, record the external roots, execute checked `lidt`, and finalize the receipt.

## What is Omega and what is not

Most of the kernel is ordinary Omega code in one address space ([kernel architecture](../design/part_5_lifecycle/04_kernel_architecture.md)), isolated by the type system rather than the MMU. Early bring-up holds the tiny slice of direct hardware access the rest of the OS avoids, routed through Omega's audited inline-assembly boundary instead of ambient privilege. The goal is to keep this low-level layer tiny and reach ordinary Omega quickly.

## Next

[Phase 3: The kernel becomes itself](03_kernel_subsystems.md).
