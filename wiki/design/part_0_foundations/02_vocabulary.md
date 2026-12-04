# Chapter 02: Vocabulary

> A glossary where each term names one concept. Chapters link back here rather than redefine terms locally. This chapter is a stub to be filled as the design firms up; below is the seed vocabulary.

## The Legacy Model

In legacy OSes the core nouns are overloaded into mush. "Process" means address space, authority, scheduling identity, and crash boundary. "User" means a human, a uid, a permission bundle, and a home directory. "Permission" means a file bit, an ACL entry, a sandbox rule, and a capability all at once. Ambiguous nouns produce ambiguous systems.

## Cathedral Seed Glossary

**Principal.** An entity that can hold authority and to whom actions are attributed: a human user, an app, a component instance, a publisher, a device, an organization, a session, or a remote peer. Distinct from identity bytes. See [[identity_and_principals]].

**Capability.** An unforgeable value that confers a specific authority, such as write to this folder, connect to this service, or sign with this key. Held, not implied. Modeled in Omega as a value plus domain facts. See [[capability_model]].

**Attenuation.** Producing a strictly weaker capability from a stronger one: folder-write to single-file-write, "connect anywhere" to "connect to one host". A holder can always narrow and never widen. See [[capability_lifecycle]].

**Delegation.** Passing a capability, or an attenuation of it, to another principal. The authority graph records the edge.

**Revocation.** Invalidating a capability so future use fails, ideally with the whole sub-tree of delegations it seeded.

**Lease.** A capability that is valid only for a bounded time or condition and expires unless renewed. The default shape for risky or distributed authority.

**Effect ceiling.** The normalized set of boundary services an Omega machine may transitively reach. Separate `suspends` and `blocks` clauses declare waiting ceilings. None of these ceilings grants authority; callers still need the matching capability values at use sites.

**Authority flow.** The compiler's record of what a unit accepts, uses, derives, stores, acquires, returns, and releases — the raw input to the authority graph.

**Authority graph.** The system-wide, queryable graph of which principals hold which capabilities, obtained from whom, through which path. See [[capability_model]].

**Component.** Cathedral's primitive unit of code, state, and authority, replacing the Unix process. A component may carry distinct identities for code, state, authority, protocol, and version. See [[component_model]].

**Instance.** A live, running incarnation of a component with its own state.

**Quiescence.** A proved state where no thread, callback, interrupt handler, parked task, or queued transition can still execute inside a retiring version, making reclamation safe. Publishing a replacement and reclaiming the old era happen separately. See [[updates_and_hot_swap]].

**Architectural preemption.** The scheduler pauses execution at an arbitrary instruction, saves raw CPU state, and later resumes at that same instruction. It delivers fairness, not a source-level suspension or lifecycle event.

**Semantic safe point.** An explicit `suspend` call or scheduler poll where the program exposes a structured lifecycle boundary. Cancellation, migration, and replacement happen here; the compiler never invents safe points on loop backedges.

**StackPlan / canonical-IR fuel.** Separate bounds for stack space and logical work. `StackPlan` gives the fixed nonmoving stack size and alignment for one task; canonical-IR fuel counts logical work so a restricted checker can prove fixed-work bounds for hard roots or safe-point segments. Neither measures wall-clock time, and WCSU implies neither.

**Migration.** Typed Omega code that turns old state into new state across a version change while meeting effect, ownership, and invariant proofs. See [[versioned_state_and_migration]].

**Boundary.** The audited edge where proved Omega code meets an external provider (syscall, firmware, loader, broker). Cathedral's shipped boundary providers form most of its trusted computing base.

**Extent.** Authority over one concrete address range, including its rights, provenance, and lifetime. Raw address bits are inert; an extent makes a range eligible for mapping, typed views, or narrowing.

**Allocation strategy.** An ordinary checked package that carves qualified backing extents into package-defined owned storage. Bump, pool, slab, and general allocators are strategies, not language primitives or different kinds of `Extent`.

**Placed view.** Typed access built by checking an extent against a `LayoutPlan` (memory geometry) and an `AccessPlan` (access rules). MMIO registers and shared pages use the same layout machinery with different access contracts.

**Boundary binding.** A handle to a selected service or component entry carrying its ABI, operational contract, lease, and replacement-era protocol. Unlike a local `dyn Trait` vtable, it safely crosses replaceable component boundaries.

**External root.** A machine entry registered for hardware or foreign code to call directly without an Omega caller. Installed roots enter effect, trust, stack, preemption, and lifecycle checks.

**External loan.** A linear token for a borrow held outside the checker's view, such as by a DMA device. Completing the operation returns the borrow and discharges its sync obligations.

**Provider / Broker.** A trusted component that mints fresh authority by opening hardware, prompting the user, or consulting the store. Ordinary code only accepts, narrows, and uses grants.

**Provenance.** The recorded origin and history of a value, capability, package, or piece of data: who produced it, through what, and when. See [[audit_compliance_provenance]].

**Purpose.** A declared reason data is accessed, carried alongside the capability so the OS can check why, not just whether. See [[data_model_and_privacy]].

**Tenant.** An isolation domain for data, policy, and authority on a shared device: personal vs. work, family member, kiosk, or server tenant. See [[multi_user_and_org_control]].

**Zero value (Zero Is Initialization).** A preference for zero-fillable layouts where all-zero is a useful value whenever safe. Establishment gates zero bytes when exposing them would forge authority or validity, so authority slots typically use `Empty | Live(value)`. See [[omega_substrate]].

## Concerns & Design Space

- Which terms are load-bearing enough to deserve a domain or type in Omega, and which are documentation conveniences.
- Keeping this list small. A glossary that grows to 200 terms has failed.
- Resolving collisions with established industry meanings. Our "capability" is the object-capability sense, not POSIX capabilities(7).

## Key Questions

- Where is the line between principal and identity?
- Is component one noun or a small family (component, instance, service, driver, session)? See [[component_model]].

## Open Questions

- Do we need a distinct word for a capability serialized for storage or transport, as opposed to a live held one?

## Related
- [[capability_model]], [[identity_and_principals]], [[component_model]].
