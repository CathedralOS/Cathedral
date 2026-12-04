# Chapter 01: Capability Lifecycle

> A capability is a granted permission with a lifetime. This chapter owns how it is held (borrowed, owned, stored), how it ends (revoked, expired, consumed), and the operations that derive new capabilities from it.

The accepted [notification and revocation boundary](../../spec/execution/notifications.md#closure-cancellation-and-revocation) takes precedence over the arena sketches below. Authority owners declare only the effects they can actually withdraw; durable-arena formats and delegation-tree policy remain outside the local IPC contract.

## The Legacy Model

Legacy permissions barely have a lifecycle: a file descriptor is open or closed; a token lives until expiry or rotation. Leasing, attenuation, delegation tracking, and subtree revocation are left to each app. Once a process holds a secret or handle, the OS cannot pull it back; changing an ACL or rotating a credential only affects future checks, not handles already issued.

## The Cathedral Model

A capability's lifecycle has two axes — how it is held and how it ends — plus three derivation operations.

### Holding mode

The security-critical distinction is whether authority outlives a call, which falls directly out of Omega's borrow checker:

- **borrowed**: used during one call, never retained (Omega `&`).
- **owned**: held across calls, with rights to use, attenuate, and delegate.
- **stored**: persisted to disk or across reboots.

`stored` is the risky mode because authority outlives the task that earned it, so the authority graph must highlight it.

### Termination

Every capability is live until it reaches one dead state, distinguished only by cause:

- **revoked**: killed by a holder of revoke authority.
- **expired**: a lease's time or condition ran out.
- **consumed**: a single-use grant was spent.

A **lease** is not a separate state, just a capability with an expiry that must be renewed. Leases are the default for risky, background, or distributed power because they fail safe on their own.

### Operations

Each operation mints a derived capability and records a graph edge:

- **attenuate**: derive a strictly weaker capability — always permitted and the workhorse of least privilege.
- **delegate**: sublease a capability (or an attenuation of it) to another principal. Its entry hangs under yours, so revoking or killing yours takes it down too.
- **transfer**: hand off a capability and step out of the chain. The receiver reparents to your parent, your entry disappears, and you keep no revoke right or lifetime link. Use delegate for helpers; use transfer for handoff-and-exit.

Hot-swap **migration** carries held capabilities across an upgrade with migrated state; [[updates_and_hot_swap]] owns that event.

Together these map onto the static authority-flow verbs (accepts, uses, derives, stores, acquires, returns, releases).

### The mechanism: a generational grant arena

The holder keeps a claim ticket, not the coat. A handle is plain `{slot, generation}` data; the real authority lives in an OS-side **arena** of per-principal tables recording object, rights (domain), optional lease, and **parent edge**. Security comes from the table, not the handle bytes:

- **Bound, not bearer.** A handle redeems only in its owner's table. The kernel identifies the caller from its own scheduled task state using a generational instance ID, never arguments or recyclable PIDs ([[identity_and_principals]]). Stolen handle bits mean nothing to another caller, so leaked or logged handles confer zero power.
- **Authority transfer is mediated.** Installing a grant checks the sender's live rights against the receiver's ceiling; copying handle bytes does nothing. Delegating vs. transferring decides whether the new grant depends on the sender. Revoking dependent grants must enforce their contracted withdrawal; mutating arena entries alone suffices only for calls that consult the arena.
- **Every insert checks the receiver's manifest ceiling.** Because tables hold only manifest-legal grants, redemption skips manifest checks. Every insert also records its parent edge, making the arena the live authority graph ([[capability_model]]). Grants arrive only through endpoints the receiver chooses to read. Arena syscalls happen only when authority changes hands — rare compared to data flow, so moving power traps while moving bytes does not ([[ipc_and_service_invocation]]).
- **Revocation requires control.** A parent edge authorizes withdrawal, but enforcement depends on the resource: future calls, pending waits, and memory mappings have different cutoffs. Revoke completes only once its promised effect is enforced; soft drain, timed expiry, and hard cutoffs are explicit resource contracts, not one blanket rule.
- **Admission and completion are different.** A mediated call checks live rights on entry, and its contract defines when effects commit and what later revocation can cancel. Completed effects stay done, while revoking a wait grant resolves pending waits and closing a notification wakes its waiters; a cancelled wait does not prove application work stopped ([notifications](../../spec/execution/notifications.md)).
- **Mappings have their own enforcer.** Memory loads do not re-check handles on every access. Revoking shared memory requires actual unmapping and TLB/coherence shootdown per the mapping contract; closing IPC never invalidates an accepted safe-language view, and cooperative draining is not hard revocation against an uncooperative peer.
- **The arena is durable.** Persisting the arena as versioned store state keeps revocations intact across reboots. Old handles saved to disk remain inert indexes checked against the live table — no separate serialized capability format is needed.

Enforcement is language-independent: mediated calls check kernel grants, and mappings rely on real page permissions and protocols. Omega proves protocol discipline inside a component, not automatic trust across processes.

## Concerns & Design Space

- **Borrowed vs. owned vs. stored.** Omega's `&` vs. owned already splits call-scoped from retained grants; stored grants remain the main audit target.
- **Leasing.** Defaulting risky, background, and distributed grants to leases requires trusted time ([[time_and_clocks]]) and clear partition expiry rules ([[distributed_boundary]]).
- **Attenuation.** Narrowing must stay cheap and composable (attenuating an attenuation).
- **Revocation.** Each owner states what it can stop and enforces it before reporting completion; arena invalidation, wait resolution, unmapping, and app cancellation solve different problems.
- **Inheritance across components.** Spawned components inherit no ambient authority; every grant is explicitly passed.
- **Serialization.** The durable arena removes local serialization: only inert handles sit at rest. Cross-network transfer still needs remote leases because the remote peer cannot synchronously query the local arena ([[distributed_boundary]]).
- **Transfer over IPC/network.** Capability passing is an IPC primitive that should share one model locally and remotely ([[ipc_and_service_invocation]], [[distributed_boundary]]).
- **Zero value.** A zeroed handle reads as already terminated and a zeroed lease as expired (shape 4 in [[omega_substrate]]). Slot 0, generation 0 is reserved as the canonical null entry, so all-zero handles fail safe with no special case.

## Omega Leverage

- **Ownership / borrowing / moves** deliver borrowed, owned, and consumed modes directly from the type system.
- **Domains** model attenuation by deriving tighter domains (`derives` in the authority-flow report).
- **Edge-resident cleanup** handles release without hidden drop flags: Omega statically classifies every outgoing owned place as transferred, discharged, or automatically cleaned. Because automatic cleanup is infallible, nonblocking, and non-suspending, affine handles can release locally while releases that wait on hardware or remote peers stay linear and call explicit `block`/`suspend` consumers.
- **Historical state shapes + checked conversion** let replacement machines carry live capabilities cleanly across upgrades.
- Because the durable arena handles persistence and revocation, Omega needs almost no new machinery — just typed redemption failures (`CapabilityRevoked` as a normal value, [[error_model_and_recovery]]) and domains over handle types.

## Key Questions

- What are the exact entry schemas and wire shapes for delegate, transfer, attenuate, revoke, and drop?
- Since no entry outlives its parent, is a keep-alive-on-revoke option ever justified?
- Can a lease renew across a network partition, and how does it fail when it cannot?
- What is the polite drain handshake for mapped grants, and how long can a holder stall before hard teardown?

## Open Questions

- Can an outstanding borrow delay a component upgrade, and is that acceptable back-pressure?
- Cross-network lease and durable-grant formats remain open; local notification closure and pending wait withdrawal are already settled by the notification contract.

## Related
- [[capability_model]] — the graph these operations trace.
- [[secrets_and_keys]] — secrets as operation-capabilities with their own leasing.
- [[ipc_and_service_invocation]] — capability transfer as IPC.
- [[updates_and_hot_swap]] — capabilities crossing a migration.
