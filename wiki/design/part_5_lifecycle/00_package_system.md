# Chapter 00: Package & Component System

> A package is a proof-carrying object, not a tarball plus scripts. Installing it is a declarative, checked state transition, never code execution.

The [installation and activation contract](../../spec/execution/updates.md)
governs update completion. An updater can publish a new immutable version for
future launches while each instance owner controls adoption. The
[native executable contract](../../spec/execution/executables.md) applies to
programs in the package, including the transition from ELF. The packaging
details below describe design direction.

## The Legacy Model

Linux packaging is the clearest example of the problem. A package is an archive plus a set of imperative hooks (`preinst`, `postinst`, `%post`, `pkg_postinst`) that run as root with full ambient authority. Install is arbitrary code execution. Around that core sit dependency solvers, dynamic-linker search paths, signature schemes, trust databases, and per-distro policy, and none of them can constrain the one thing that matters: what the postinstall script actually does. The system cannot answer "what authority does this package require, what state does it own, is this upgrade compatible, and can I revoke it?" because none of that was ever declared. It was buried in a shell script.

## The Cathedral Model

Installation is a **declarative state transition**, not a program. A package is an Omega artifact that declares everything the system needs to admit it, and the compiler and loader check the declaration before anything is written. There is no install-script escape hatch. The manifest is the only way in.

A package declares what it exports and imports; the capabilities it requires, stores, and delegates; the protocols it speaks; its persistent state schemas and migration functions; its resource demands and any fixed policy budgets; upgrade-compatibility facts; security invariants; and the tests and proofs backing them. For opaque runtime values, it also publishes their normalized carrier class, creation contracts, backing and provider needs, and reachable authority. Signed build provenance records how reproducible the build inputs were, and content hashes pin every dependency. Because the manifest structures all of this up front, the installer only verifies provenance, checks policy, validates representations and publication compatibility, and commits or refuses. State migration and live-instance provisioning happen at activation, not on every install. No ambient install script runs.

This is the core divergence. Every other OS treats the package as an opaque payload whose effects are discovered only by running it. Cathedral treats it as a checkable contract whose blast radius is computed in advance.

## The decided mechanics

The thesis above sets the frame: declarative, checkable, no scripts. Most of the mechanics below are prior art. Delta updates, A/B slots, atomic snapshots, and content-addressed generations all ship in macOS (the sealed System Volume), Android and ChromeOS (A/B), and NixOS and Silverblue (generations). Cathedral combines them with four pieces of its own: content-addressed chunked closures, proof-carrying components re-checked on update, capability manifests (declarative install, no scripts), and versioned interfaces so partial updates stay valid.

### Fetch is a chunk-level delta

A package is a content-addressed closure, and content-addressing works at the chunk level rather than the whole object. **Content-defined chunking** uses a rolling hash to pick boundaries, so an insertion re-syncs after the edit instead of shifting every later chunk. Each chunk has a hash, and a file is a Merkle manifest of chunk hashes. A 10 KB patch to a 2 GB file fetches only the changed chunks—tens to hundreds of KB instead of the whole file. Chunks deduplicate globally across components, versions, and apps, in the casync and borg style. A new OS version pulls only the closures, and within them only the chunks, whose hashes differ.

Dependencies are content-addressed, chunked, and pinned. Versions coexist by hash, eliminating solvers and dependency hell. Content addressing alone does not make the source graph hermetic or reproducible; the recorded build-input classes decide that.

### What is checked at build and what at install

The manifest combines the authority-flow report (accepts, uses, stores, derives, acquires) with state schemas, protocols, upgrade-compatibility facts, and proof certs. The build proves the certs, and the installer re-checks them. The installer also checks schema, protocol, and manifest compatibility against the live system.

Omega and Cathedral split authority-evidence checks. Omega validates public data shapes, checked claim transformations, and boundary-domain evidence. Cathedral checks the final artifact's transitive trust and authority growth before admitting it. Policy decides who may receive authority; it never replaces the contract constraining how that authority is used.

Declared schemas determine which versions can safely talk or share durable data. Installing an immutable candidate never migrates a live database on its own. Publishing or activating an incompatible version requires an explicit bridge or coordinated migration so it cannot silently break supported readers.

### The update pipeline and its gates

An update stages alongside the running system and must clear five gates before committing. Staging overwrites nothing, so the machine keeps running the old version, and any failed gate refuses cleanly:

- **Integrity.** The loader rejects any chunk whose hash does not match.
- **Attestation and proof re-check.** The loader verifies the closure signature and re-checks the proof certs locally. Cathedral never trusts the publisher's "it's proven", so forged proofs die here (Thompson-resistance).
- **Manifest delta.** Any widened ceiling—authority the old version did not declare—requires fresh consent and cannot land silently.
- **Opaque-representation delta.** The installer diffs normalized manifests for inline-vs-handle changes, new introduction rules, mutable carrier access, admitted backing, generation or revocation hooks, and the authority they reach transitively. Any new privileged reach requires policy approval.
- **Publication compatibility.** Publishing a candidate must preserve the contracts of every supported coexisting version. The state owner checks and runs any required migration at activation; storing the candidate does not run it or mutate live state.

If any gate refuses, the system stays on the working old version with nothing half-installed.

### Installation finishes without live adoption

The updater reports what it installed, which launch or boot references changed, and whether authorized notifications succeeded or failed. It does not wait for every process to switch to the new code. Sending a notification proves neither readiness nor replacement.

Running instances keep their existing executable backing; new launches pick up the new version. Each owner chooses how its running instance responds: wait for natural exit, save and restart, prompt the user, or run a supported live replacement. That control path uses ordinary notification rights rather than a special kernel signal, so an app that ignores notifications cannot block installation.

### Live replacement is optional; reboot is a separate activation path

A component opting into live replacement must meet the entry, migration, custody, and reclamation rules in [[updates_and_hot_swap]]. Neither timer preemption nor a standby buffer proves quiescence. If preparation fails before cutover, the old version keeps running; once an irreversible step runs, the component's recovery contract takes over.

Kernel modules and the kernel image follow the same boundary: a supported live mechanism may adopt the new image, or activation can wait for reboot. This contract does not promise that most services hot-swap, that only core layout changes need a reboot, or that rebooting makes migration safe on its own. A/B boot selection and boot-health fallback belong to boot recovery, not to updater live-adoption guarantees.

### Independent updates require compatible contracts

Apps, distribution services, and platform services should normally activate independently across compatible versioned interfaces. Matching wire encodings is not enough: shared persistent formats and resource contracts must also work across every allowed coexisting version.

A breaking change across coupled components uses an explicit bridge, version coexistence, or a coordinated migration or restart scoped to those participants (potentially on reboot). Ordinary updates never impose global quiescence or an OS-wide live-upgrade transaction. Restarting a matrix still retires its owned subtree; installing a new matrix executable neither restarts it nor silently adopts its children.

### The setup-transition: a confined computation, not a script

First-run setup is the one place imperative code tries to sneak back in—seeding a database or building an initial index. Because not everything is purely declarative, Cathedral runs a **confined setup machine** instead of a `postinstall` script. It is a computation `{ fresh realm } + { explicitly-granted input capabilities } → initial-state value` with no ambient authority and no side effects. It holds a write capability to its fresh blank realm plus any inputs granted by gesture or manifest, such as reading a prior install's data or querying hardware, and commits the resulting initial state atomically. Side-effect setup—registering a service or a file association—stays declarative: the manifest declares it and the activator registers it ([[service_activation]]). Setup computes a value from granted inputs and never acts on the wider system, closing the postinstall hole.

### Migration with extra inputs is the same shape: Omega's `capture` plus pure `upgrade`

A migration that needs external data captures an owned typed context first, while the old state stays recoverable. A checked migration machine then deterministically converts `(old, context)` into the new state. A package may expose `Upgradable<Old, New, Context>` for convenience, but Omega blesses neither that trait nor a migration DSL. The rule is capturing external inputs before the point of no return, as described in [Omega Versioned Data](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data).

### Foreign and native components

The package manager rejects opaque native code by default. Policy can admit a legacy package only as a walled closure with an attested, unproven manifest—contained, not trusted ([[compatibility_and_legacy]]). Because it cannot prove quiescence, updates require a restart or reboot rather than live hot-swap. An uncontained opaque in-process provider leaves its address space's manifest incomplete, so Cathedral safety profiles disallow it.

## Concerns & Design Space

- **No install scripts, ever.** Any install-time side effect must be a declared state transition the loader runs under bounded capabilities, never package-supplied code. This is the load-bearing rule of the chapter.
- **Capability manifest.** What the package `accepts`, `uses`, `stores`, `derives`, and `acquires` ([[capability_model]]) forms the core of the manifest. Install gets no ambient filesystem, network, or device access.
- **Final-artifact admission.** After resolving exact dependencies, policy checks the full transitive authority the artifact can reach, not just direct declarations. Dependency paths pinpoint who introduced every new privileged reach.
- **Executable TCB manifest.** Each selected provider records its exact executable identities, whether they come from static builds or Cathedral-mediated runtime loading, their implementation evidence, their execution scope, and separate evidence for memory, termination, fault, and resource containment. The manifest states whether that entry set is complete for the scope and explains every gap. Platform baselines are explicit policy allowlists, not hidden exceptions.
- **Severity-ranked review.** The full normalized manifest stays machine-readable, while human diffs fold away checked local inline tokens and make system authority, admitted foreign providers, boundary-domain evidence, provider-owned backing, and revocation paths loud or blocking.
- **State schemas & migration.** A package keeps immutable historical state shapes; upgrades add envelope cases and checked conversion or replacement machines ([[versioned_state_and_migration]]).
- **Atomic install / uninstall.** Commit or refuse as one transaction ([[transactions_and_consistency]]). No half-installed state, no orphaned hooks.
- **Receipted builds + signed provenance.** Hermetic builds produce deterministic outputs from source and target alone. When `build.omg` calls scoped host providers, each operation records a receipt marked hermetic, content-replayable, or volatile. Release policy checks the statically reachable class before running, then records the realized class and receipts. Graph-wide reproducibility from source requires every dependency artifact to build without volatile inputs ([[audit_compliance_provenance]]).
- **Hermetic realization closure.** A package is not automatically a component. When Cathedral selects a provider implementation to deploy independently, the compiler checks its closed code, state, and resource graph along with every import bound to a requirement contract. There is no ambient dynamic-library search path, though identical immutable cohorts still deduplicate by content hash ([[filesystem_as_database]]).
- **Machine-checkable compatibility.** Each installed channel or store declares which schema versions and codecs it must still read or write. The distribution service retains those demands and every published historical schema, so admission checks a candidate against the real rolling-upgrade, relay, or storage horizon it must support ([[store_and_economic_control]]). Storage formats usually demand the longest readable history because on-disk data outlives the code that wrote it ([[versioned_state_and_migration]]).
- **Revocation & staged rollout.** Package-level revocation, staged/canary rollout, and rollback are built in and gated by the store/control plane ([[store_and_economic_control]]).
- **Zero value.** The zero package is a valid empty manifest with no exports and no capabilities; it needs zero authority and installs as a no-op, matching both least-privilege admission and ZII-coherence ([[omega_substrate]]).

## Key Questions

- What does the manifest contain, and what is checked at build versus install? The build proves the certs; the installer re-checks them and validates compatibility against the live system.
- Who admits authority evidence? Omega validates data shapes and claim transformations; Cathedral checks the final artifact's transitive authority growth.
- How does a declarative install express legitimate side effects? The activator applies declarative registrations; computational setup runs in a confined setup machine that maps a fresh realm and granted inputs to an initial state.
- What is the dependency model? Content-addressed, chunked, and pinned, with versions coexisting by hash and fetch as a chunk-level delta.
- How is compatibility enforced? Published candidates must satisfy supported mixed-version wire and storage contracts; breaking changes require an explicit bridge or coordinated migration.

## Omega Leverage

- **Authority-flow inference** produces the capability manifest directly: the accepts/uses/stores/derives/acquires report is what the package declares.
- **Authority-evidence manifests** publish each authority value's shape, boundary-domain permissions, checked transformations, provider and backing needs, and transitive authority while keeping proof details behind the evidence firewall (see Omega's authority-value brief).
- **`reaches` ceilings** bound which services an install transition may call; excluding ambient `Storage` access outside the supplied setup capability is a checkable fact.
- **Immutable historical `data` shapes + checked conversion machines** express persistent format lineages and upgrades as ordinary typed code with checked obligations.
- **Ordinary numbered schemas plus selected wire codecs** ([[ipc_and_service_invocation]]) declare spoken protocols in the manifest, making protocol compatibility checkable.
- Omega does not yet define a package-manifest format or a "declarative install transition" primitive; Cathedral adds that loader contract in the runtime.

## Open Questions

- What is the concrete package-manifest format and the loader's declarative install-transition contract? Omega defines neither, so Cathedral must specify both as a runtime extension.
- Under what policy is a legacy package admitted as a walled closure, given that its manifest is attested but unproven and its updates can only be restart-class?

## Related
- [[capability_model]] — the capability manifest is authority-flow made durable.
- [[transactions_and_consistency]] — atomic install/uninstall.
- [[updates_and_hot_swap]] — the operational act the package enables.
- [[audit_compliance_provenance]] — signed, receipted build provenance and reproducibility policy.
- [[store_and_economic_control]] — distribution, revocation, staged rollout.
- [[governance_and_extension_boundaries]] — what a package may and may not be.
