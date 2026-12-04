# Appendix: Open Questions Register

Cross-cutting unknowns that span multiple chapters live here; local unknowns belong in each chapter's `## Open Questions`. When a question is answered, move the rationale into the relevant chapters and delete it from this register. An entry here does not block work on its own: when implementation hits a real semantic or trust choice, promote that narrow question to [`OWNER_QUESTIONS.md`](../../OWNER_QUESTIONS.md) and land the accepted ruling in the [specification](../spec/README.md).

## Scope

- **How much legacy compatibility, if any.** The answer in [[compatibility_and_legacy]] shifts the risk profile of nearly every contract. Native-only is cleanest; any Linux/POSIX surface risks letting legacy semantics bleed into Cathedral.

## Architectural

- **Single address space vs. hardware isolation.** Theseus-style language isolation buys zero-copy IPC and clean hot swap, but it collides with untrusted code, drivers, and the kernel's trusted base. Recurs across [[kernel_architecture]], [[memory_and_persistence]], [[ipc_and_service_invocation]], [[driver_model]].
- **Runtime representation of a held capability.** How should a capability look in memory, at rest, and on the wire so it stays unforgeable and revocable across IPC, reboot, and migration? Drives [[capability_lifecycle]], [[ipc_and_service_invocation]], [[distributed_boundary]], [[updates_and_hot_swap]].
- **Durable and distributed grant representation.** Local revocation follows the [accepted enforcement rule](../spec/execution/notifications.md#closure-cancellation-and-revocation), not a blanket eager or lazy policy. Durable delegation graphs and cross-host leases still need concrete formats and failure contracts ([[capability_lifecycle]], [[distributed_boundary]]).
- **Replaceable-realization representation.** The unit of replacement is a selected provider implementation plus its owned code, state, and resources — separate from package, boundary, task, and principal. Cathedral still needs concrete choices for its binding-era algorithm, live-era limit, replacement and disposition receipts, mapping-cohort manifest, stack provisioning, and migration/cancellation interfaces ([[component_model]], [[updates_and_hot_swap]]).

## Proof & Language

- **Remaining Omega OS-foundation contracts.** An `Extent` is linear data carrying a base address and `u64` length; domain facts track its grant, address space, rights, and provenance. Cathedral's platform provider mints its first `Granted` extent under an admitted provider-plan receipt and hands it linearly into owned idle storage. Qualification must also prove `base + length` fits the target address space, using proof-level natural interval bounds for unique content projection. Physical-space and rights qualification, plus checked transforms that preserve those claims, remain unfinished.
  Bodyless boundary domains, exact boundary-result authorization, transparent domain aliases, and state-local constrained parameters already work. Package-owner coherence, compiler-owned per-claim carry checks, and resource-frontier inference remain to be built. Accepted claims start strictly pinned and gain portability only through positive provider contracts.
  The placed-view model, demand-driven carry admission, fixed-stack tasks, and admitted loader ladder are specified. Return integrity in checked Omega follows from memory safety and non-addressable live stack and control state. Local `dyn Trait` dispatch stays inside one artifact and cannot cross a replaceable boundary. External callbacks use a named static machine satisfying `Calling<C>`, with plan-driven thunk lowering and linear registration. The Windows/platform adapter canary and target stack policies still need implementation ([[hardware_foundation_profile]]). Component calls use boundary bindings and the era protocol in [[updates_and_hot_swap]].
- **Fuel, fixed work, and foreign-entry completion.** WCSU bounds stack space, not CPU work or response latency. Cathedral needs Omega's canonical IR fuel meter, fixed-work checking for hard roots and safe-point segments, and attributed reports for unbounded edges. Same-stack firmware calls use admitted ceilings. Where a hosted blocking executor is needed, it is an ordinary package with separate worker stacks, bounded queues, and attributable exhaustion ([[hardware_foundation_profile]], [[scheduler_and_resources]]).
- **Formal atomics and modular protocols.** Proving Cathedral's mailboxes, scheduler, and reclamation first requires Omega's complete atomic-event model and verified x86-64/AArch64 mappings; existing instruction selection is not that proof yet. Whole-composition protocol certificates will later consume Omega's deferred sealed composition model, though no current Cathedral milestone requires it.
- **Static authority flow vs. live held grants.** The compiler shows what code *could* hold; the runtime graph shows what it *does* hold. How tightly do we reconcile them, and what flags drift? ([[capability_model]], [[observability_and_introspection]].)
- **Hot-swap evidence split.** Omega proves closure, contract, layout, resource-demand, and liveness facts statically. Cathedral still must decide which era, device, health, drain, transfer, and reclamation facts come from provider receipts versus the runtime ledger ([[versioned_state_and_migration]], [[updates_and_hot_swap]]).

## Hardware Profile

- **Privileged broker split.** How do we split address-space mapping, placed-view minting, artifact installation, interrupt registration, and IOMMU control without duplicating admission checks or building one giant broker? ([[hardware_foundation_profile]], [[kernel_architecture]].)
- **Executable installation target.** Which AP, I-cache, and W^X guarantees are mandatory on the first real hardware target, and which are unavailable or convention-only? How does the provider distinguish dormant local installation, a future remote fetcher that needs visibility, and cores already running the range that require replacement? ([[hardware_foundation_profile]], [[boot_and_trust_chain]].)
- **Device reset domains.** When FLR is missing or resets a whole bus, how much sibling disruption do we tolerate before marking a device or domain dead? ([[driver_model]], [[updates_and_hot_swap]].)

## Trust & Governance

- **The trusted computing base is the boundary-provider set.** Listing, shrinking, and auditing those providers is ongoing work across [[kernel_architecture]], [[driver_model]], [[boot_and_trust_chain]].
- **Whether OS-level code is itself bound by the capability model.** Or does it sit outside? Whether OS observation and data collection obey the same authority rules as user code is a structural choice, not a policy detail ([[telemetry_and_feedback]]).

## How to use this register

- Add an entry only when the question spans multiple chapters.
- Link the chapters it touches.
- When answered, record the decision in those chapters and remove it here.
