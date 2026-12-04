# Phase 5: Components and Services

> Cathedral's "init": how OS processes start, where their authority comes from, and how they supervise each other without ambient power or startup scripts. Part of the [boot sequence](boot_sequence.md). Planned, not yet implemented.

Once the store is mounted ([phase 4](04_mounting_the_store.md)), the kernel can read component code from the system realm and start userspace.

## The root supervisor

The kernel starts one component first: the **root supervisor**. It heads a *supervision tree* where supervisors watch workers and restart them on failure ([component model](../design/part_2_components/00_component_model.md), [error model](../design/part_2_components/04_error_model_and_recovery.md)). Like init or systemd on Unix, it brings the system up — except it is an ordinary restartable component, keeping the code that fails separate from the code that restarts it.

## What "fail" means here

A *fault* means a component can no longer be trusted to make correct progress; that is what supervisors handle. Expected typed errors (missing file, refused connection, declined allocation) stay in-band inside the caller and never reach a supervisor. Proofs eliminate memory corruption, capability escapes, and many logic bugs, but faults still happen: dying hardware, out-of-resource traps, wrong assumptions at a firmware or hardware edge, deadlocks, or bit flips that break an invariant after proof assumed good hardware. Foreign apps can also crash outright. When a component's state is no longer trustworthy, recovery restarts it to a known-good state ([error model](../design/part_2_components/04_error_model_and_recovery.md)).

## A declarative startup, not scripts

The supervisor reads a typed startup spec from the system realm ([configuration & policy](../design/part_4_storage/02_configuration_and_policy.md)): which components to launch, what capabilities and resource budgets each gets, and what it depends on. There are no boot shell scripts. Bringing the system up is a declarative state transition, just like installing a package ([package system](../design/part_5_lifecycle/00_package_system.md)).

## Spawning with explicit authority

Each component starts from initial state plus the capabilities its supervisor passes in ([component model](../design/part_2_components/00_component_model.md)). The supervisor grants only what the manifest declares — nothing ambient — so a new service reaches only what it was handed. Components start in dependency order: anything needing networking waits for the network stack.

## Drivers and services

- **Drivers** are ordinary components ([driver model](../design/part_5_lifecycle/02_driver_model.md)). Device discovery lists hardware, matching binds each device to a driver, and the driver receives capabilities for only its own registers, DMA (direct memory access) regions, and interrupts.
- **Services** register a protocol and identity so callers can find and invoke them ([IPC](../design/part_3_communication/00_ipc_and_service_invocation.md), [naming](../design/part_6_human_surface/03_naming_and_discovery.md)). If a service crashes, the fault stays contained and its supervisor restarts it.

## Where this phase ends

The machine is up: memory, scheduling, IPC, drivers, and core services are running and the authority graph is live. No human has logged in yet; the system realm and core services wait at the login screen.

## Next

[Phase 6: Session and login](06_session_and_login.md).
