# Boot Sequence

> How a Cathedral machine comes up from power-on to a logged-in user, phase by phase. This is an explainer, not a design chapter: it walks through the order of events across multiple design chapters.
>
> Status: **explainer over a partially implemented path.** Today's Omega-emitted
> UEFI image validates a bounded firmware memory map, exits Boot Services, hands
> the image and initial-storage roots to its Omega memory lab, and prints
> `Mapping checked` after restoring the original CR3, then idles while keeping
> that storage. The [qualification record](omega_uefi_qualification.md) logs
> that boot, the fresh negative control, and what is still missing. The full
> kernel, store, service, and login phases below are still planned. Normative
> rules for the implemented handoff start in the [UEFI entry-handoff
> specification](../spec/boot/uefi_entry_handoff.md) and [UEFI boot-services
> specification](../spec/boot/uefi_boot_services.md).

## The arc

At power-on, firmware loads the Cathedral image — external UEFI in production,
or an Omega-authored UEFI on the reference path. Cathedral exits Boot Services,
takes only the resources that handoff passes, brings up virtual memory and core
services, and mounts the content-addressed object store. From the store it
starts components and drivers with declared authority until the system is up and
idle at login. Logging in authenticates the user, unseals their realm, and
creates the session that runs their desktop. A trust chain spans every stage,
with a defined recovery path if any stage fails.

Boot is a chain of **bootstrap** handoffs: each layer cannot run or read the
next until the layer below hands it one anchor. Firmware needs a standard
filesystem to load the kernel. The kernel needs a fixed superblock to enter the
object store. The user needs a credential to unseal their realm.

## The phases

1. [Firmware and handoff](01_firmware.md) — what runs before the kernel, what it provides, and why the kernel image lives in the EFI System Partition instead of the store.
2. [Early kernel bring-up](02_kernel_entry.md) — taking over from firmware: real page tables, the heap, exceptions, and `ExitBootServices`.
3. [The kernel becomes itself](03_kernel_subsystems.md) — memory manager, scheduler, IPC, capability enforcement, and the boundary-provider registry.
4. [Mounting the object store](04_mounting_the_store.md) — the superblock, the log that maps hashes to disk addresses, and the realm registry coming online.
5. [Components and services](05_components_and_services.md) — Cathedral's "init": starting OS processes from the system realm with declared authority and supervision.
6. [Session and login](06_session_and_login.md) — the human: where credentials live, how authentication unseals the user realm, and the session that runs the user's world.
7. [Trust and measurement](07_trust_and_measurement.md) — the hardware-anchored chain that verifies and seals every phase above.
8. [Recovery and failure](08_recovery_and_failure.md) — how each phase fails safely, including surviving a half-applied update.

## See also (design contracts)

- [Boot, Trust Chain & Recovery](../design/part_5_lifecycle/03_boot_and_trust_chain.md)
- [Kernel Architecture](../design/part_5_lifecycle/04_kernel_architecture.md)
- [Filesystem as Database](../design/part_4_storage/00_filesystem_as_database.md)
- [Component Model](../design/part_2_components/00_component_model.md)
- [Memory & Persistence](../design/part_2_components/02_memory_and_persistence.md)
- [Early IDT handoff](02a_idt_handoff.md)
