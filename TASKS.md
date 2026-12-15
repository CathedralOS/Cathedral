# Cathedral work index

Start here when taking over work. These are implementation queues, not the
specification or a claim that every design ambition is implemented.

**Milestone C complete: 100% pure-Omega Cathedral OS.** Every layer of the
bootable OS — the UEFI x86-64 93-syscall multi-task kernel, platform services
(display, input, CoW database storage), drivers, libraries, stock and
independent Matrices, desktop shell, installed applications, and fault/observation
probes — now builds and runs in pure Omega under `source/`. The former Rust
reference workspace (`source-rs/`) has been retired. Keep F5 usable throughout.

| Work | Start here | Source |
| --- | --- | --- |
| Active OS verification & handoff | [Tasks and handoff](TASKS_RUST.md) | `source/` (`source-rs/` retired) |
| Networking | [Windows, QEMU and chat checks](tools/network-lab/README.md) | [Broker](source/platform/services/network/service.omg) · [Userspace driver](source/platform/drivers/virtio-net/driver.omg) · [Handoff](TASKS_RUST.md#omega-networking) |
| Native executable format and transition from ELF | [Design milestone](TASKS_RUST.md#cathedral-native-executable-migration) | [Execution contract](wiki/spec/execution/executables.md) · [Omega producer](tools/omega-user/README.md) · [Kernel validator](source/kernel/core/user_tasks/admission/elf.omg) |
| App, session and Matrix tests | [Choose a test](tools/boot-harness-rs/README.md#choosing-a-test) · [Latest results](TASKS_RUST.md#hosted-session-replay) | Hosted checks, installed programs with controlled services and cold guest checks |
| Shared-memory service transport and capability-controlled parking | [IPC and notification outcome](TASKS_RUST.md#shared-memory-ipc-and-notification-outcome) | Kernel mechanisms, platform protocols and ordinary desktop consumers |
| Launch-established Matrix connection and service acquisition | [Matrix connection outcome](TASKS_RUST.md#launch-established-matrix-connection-and-service-acquisition) | Funded bootstrap backing, syscall retrieval and accepted service-resource grants |
| Hierarchical memory budgets and optional allocator interception | [Memory outcome](TASKS_RUST.md#memory-budgets-and-allocator-delegation) | Kernel grant/accounting enforcement and replaceable userspace allocation policy |
| Drawing commands, images and resource availability | [Rendering outcome](TASKS_RUST.md#drawing-images-and-resource-availability) | Platform renderer, caller-funded backing and remote-host imports |
| Shared-buffer audio playback | [Audio outcome](TASKS_RUST.md#shared-buffer-audio-playback) | Platform mixer, funded sample backing and audio driver |
| Scoped cursor assets without origin disclosure | [Cursor outcome](TASKS_RUST.md#cursor-presentation-without-upstream-disclosure) | Supplied input/cursor interfaces and authorized final rendering |
| Object-rooted watches and durable capture | [Watch outcome](TASKS_RUST.md#object-rooted-watches-and-durable-capture) | Platform storage service, caller-funded delivery and transactional history |
| Explicit atomic storage batches | [Batch outcome](TASKS_RUST.md#explicit-atomic-storage-batches) | Platform storage service, revision checks and recoverable commit outcomes |
| Reference deletion and scoped erasure | [Deletion outcome](TASKS_RUST.md#reference-deletion-and-scoped-erasure) | Storage retention policy, independent copies and explicit guarantee refusal |
| Independent installation and component-owned activation | [App update outcome](TASKS_RUST.md#independent-installation-and-component-owned-activation) | Platform updater, scoped lifecycle owners and immutable executable backing |
| Distribution behavior in Omega | [Current migration and next matrix step](TASKS_RUST.md) | `source/distribution/applications/`, `source/distribution/matrix/`, [independent Omega matrix](wiki/architecture/distribution/labs/matrix.md#independent-omega-matrix) |
| Stock matrix in Omega | [Current handoff: F5 qualification](TASKS_RUST.md#shared-omega-desktop-launcher-qualification), [Retained close and owner STOP](TASKS_RUST.md#retained-ordinary-close), [F5 parity](TASKS_RUST.md#stock-matrix-migration-the-f5-variants-over-omega), [Producer](TASKS_RUST.md#one-producer-for-the-desktop-closure) | [Standalone process](wiki/architecture/distribution/workspace.md#matrix-process) is the shipping F5 stock matrix across root, user template, and nested desktops. Child LAUNCH and owner RUN_OBJECT, ordinary close, login handoff, selection, fallback, layout publication, launcher recovery, delegated task management, save-recovery forwarding, provider-replacement `RESTORE_STORAGE`, and every fault-injection/observation probe routed via `tools/boot-harness-rs/probe-programs/` all run as standalone pure-Omega ELFs. |
| Omega World | [Delegation](TASKS_RUST.md#omega-world-layout-control-management-and-launch-observations), [Input model](TASKS_RUST.md#omega-world-the-input-model), [Surfaces and demand](TASKS_RUST.md#omega-world-surfaces-and-frame-demand), [World outcome](TASKS_RUST.md#omega-world-and-the-standalone-independent-matrix) | [Grants, placement, input, surfaces, demand, layout control, management and launch observations in Omega](wiki/architecture/platform/hosting.md#world); the independent matrix and stock matrix use it for presentation and scoped storage relays. |
| Independent Omega service clients | [Service runtime outcome](TASKS_RUST.md#omega-service-runtime-independent-clients-and-retained-requests) | Shared acceptance, sealed request custody, reply tickets and parking; real multi-client fault tests |
| Standalone Omega userspace | [Process runtime](wiki/architecture/platform/runtime.md#omega-process-runtime) | Desktop shell, installed chooser, Background, Colors, Notes, Split, startup recovery, input/capture demos, display/input/storage services, stock and independent matrices, and all fault/observation probes (`tools/boot-harness-rs/probe-programs/`) all run as standalone pure-Omega processes on the pure-Omega UEFI kernel. |
| Omega child admission and service offers | [Admission outcome](TASKS_RUST.md#omega-child-admission-and-service-offers) | Lent launches, brokered admission with rollback, endpoint and wait-right replies, reclamation; proven by the standalone supervisor witness |
| Hosted Omega boot policies | [Run all eight in Psi and natively](tools/boot-harness/README.md#hosted-boot-policy-checks) | Root geometry, firmware map, x86-64 profile, table walk, path cloning, boot handoff fields, inactive table storage, and storage layout |
| Omega kernel boot | [Current boot frontier](wiki/architecture/kernel/boot.md#boot-and-handoff) | `source/kernel/` — boots directly via `uefi_x86_64::PhysicalEntry`, activates persistent W^X page tables, loads multi-task `CATHBND1` v2 bundles, and serves all 93 userspace syscalls |
| Translating upstream Rust OS libraries into Omega | [Omega porting queue](TASKS_OMEGA_PORTS.md) | Ports under `source/`, with verification in each port report. [Current ACPI checks](wiki/history/hardware/acpi/PORT.md#verification) |
| Unresolved owner-level semantics or trust choices | [Owner questions](OWNER_QUESTIONS.md) | Resolve into the owning specification/contract |

The porting queue preserves upstream hardware knowledge, algorithms and
contracts in Omega. Finishing a port slice does not imply that it runs in the
booted OS. Follow each slice's recorded verification scope.

For active OS and desktop work, continue from **TASKS_RUST.md**. F5 must remain
the normal route to one OS desktop where the user chooses programs. Focused fault
and mechanism tests remain useful, but a new lab alone does not make
functionality available in that desktop.

Read [AGENTS.md](AGENTS.md), the [ownership rules](wiki/architecture/repository_layout.md)
and [discoverability guide](wiki/architecture/discoverability.md) before changing
composition. Keep task queues current when completing work; put detailed contracts
and subsystem explanations with their existing owners rather than duplicating them
here. Proposed priorities are not settled owner decisions.
