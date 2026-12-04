# Chapter 00: Capability Model & Authority Graph

> One model of authority. Every grant is a held value, and the OS can always draw the full graph of who is allowed to do what.

## The Legacy Model

A traditional OS piles up overlapping authority systems that never talk to each other: users, groups, file bits, ACLs, sudo, setuid, capabilities(7), seccomp, AppArmor, SELinux, namespaces, cgroups, environment variables, secrets in files, and IPC handles. Most power is ambient: a process acts because of its uid, not because of what it holds. Nobody can ask "who can do what, why, through which path, and can I revoke it safely?" because the OS never modeled authority in one place.

## The Cathedral Model

Cathedral has one authority model. Every right is a **capability**: an unforgeable value conferring one narrow power, obtained through a visible path, held by a principal, and revocable. Nothing is ambient — not the filesystem root, clock, network, or process creation. Code can act only with a capability it holds.

Because every grant records its provenance, the OS maintains a live **authority graph** showing who holds what and where it came from. Walking that graph answers "What can reach the camera?" and "what breaks if I revoke this?"

A capability looks like a type over a stable object plus a domain:

```omega
Capability<File::Write("/users/zach/docs/report")>
Capability<Network::Connect("api.stripe.com:443")>
Capability<Clock::Read>
Capability<Spawn<ComponentX>>
Capability<Observe<EventStreamY>>
```

The type is the easy part; the real work is the capability lifecycle and the graph it builds ([[capability_lifecycle]]).

### A capability is a reference, not a copy

Three things stay distinct: the object (the resource in its home world), the capability (a small handle carrying authority), and the type `T` behind it. Holding a capability grants authority, not data; you **redeem** it to act on the object.

Locally, a capability is a `{slot, generation}` ticket into the holder's arena. On the wire, it is a small descriptor naming the home, slot, rights, and generation. Copying an encoded value under a schema and codec is a separate sharing mode; a capability is the live, revocable reference.

Redemption is a direct lookup, never a search. You pass a specific `{slot, generation}` (like file descriptor 3 instead of a path), and the OS checks `arena[slot]`, its generation, and its rights. It never asks "does this principal hold some capability for resource X", which would require an ACL-style reverse index. That keeps redemption fast and makes holding two independent grants to the same object unambiguous: revoking one slot stops that slot while the other stays live.

### Redemption routes to a provider

Each arena entry names a **provider** that handles redemption:

- OS-core providers (files, packets) trap as a syscall.
- Component providers (a credential manager or custom service) receive an IPC.

Both follow the same path. Any component can mint capabilities for its own operations and act as a provider because the capability carries its provider reference. Holding the capability *is* the permission to call that provider across a confinement boundary — reference and IPC right are one object.

### Delegate through the OS, or proxy in userspace

A component can narrow authority for a caller in two ways:

- **Proxy in userspace:** keep your own capability and forward requests yourself. This is invisible to the OS and fits when you need active mediation.
- **Ask the OS to mint a derived capability:** the caller redeems directly, giving two advantages a proxy cannot:
  - Direct redemption removes the delegator from the hot path and decouples liveness if the delegator is busy or dead.
  - Graph visibility records the delegation so it is auditable and transitively revocable even if the delegator disappears or is compromised.

A compositor handing a window a framebuffer region is the textbook case for minting: proxying every pixel would be fatal, yet the OS must revoke the region on close.

### Two representations, three forgery defenses

Physical representation and anti-forgery enforcement depend on whether the holder shares a protection domain with the resource.

**Same address space** (proved Omega inside the single address space): the capability is a checked reference whose bits hold the endpoint directly, so calls skip the kernel. The checker blocks forgery: checked Omega has no `unsafe` cast to fabricate a reference, and tampered code fails verification before running. CHERI provides the hardware equivalent using tagged fat pointers.

**Across a protection boundary** (walled, foreign, or remote components): the capability is a `{slot, generation}` index into the holder's kernel capability table. The endpoint stays in the kernel table because walled code controls its own memory and could forge raw bits. Kernel indirection blocks forgery: only delegated slots exist, empty slots fail, and generations catch revoked handles, so stolen bits do nothing.

Every representation relies on proof, a hardware tag, or kernel indirection; only the first two put the endpoint in the handle's bits. Direct calls are a localized performance optimization ([[kernel_architecture]]). Without PCC or CHERI, every capability uses kernel handles and traps — slower, equally safe. Source code uses the same `Capability<T>` either way; placement picks the substrate.

### Manifest and grant

Two artifacts answer different questions, resolving most "where does the config live?" confusion.

The **manifest** is the static ceiling shipped in the immutable package: which capability categories (camera, network, files) the component may ever ask for, auditable before download.

The **grant** is what the component actually holds right now (this file, this camera session), accreted in its realm via gestures or expand-on-use. Every grant stays within the manifest; a component can never receive a category it did not declare.

Each is authoritative in its own domain: the manifest governs what is permitted, while realm grants are the live persisted authority graph, not a driftable hint. That delivers up-front legibility and runtime least-authority together. A broad manifest looks suspicious to reviewers, but confers zero power until a grant happens.

A hot-swap may ship a new manifest. Widening the ceiling requires fresh consent for the new categories; holding or narrowing it carries existing grants forward.

### Revocation is a lazy chain-walk

Revoking a capability bumps its root generation in O(1). Redeeming a derived capability walks its parent edges and checks each generation, so bumping an ancestor kills its whole subtree on next use without a reverse child index.

We skip eager subtree walks so revocation stays O(1). Real delegation chains stay short (well under 200 hops), and redemptions can cache "verified live to depth N at generation G".

## Concerns & Design Space

- **Object capabilities.** Designation and authority are identical: holding a reference *is* the right to use it, with no separate ACL check.
- **The authority graph.** Static authority flow from Omega (accepts, uses, derives, stores, acquires, returns, releases) pairs with the live grant arena, whose entries and parent edges materialize the graph automatically because delegation is a syscall ([[capability_lifecycle]]). The event log records its history.
- **Revocation safety.** Recording delegation edges (not just current holders) lets revocation take down a subtree by policy.
- **Attenuation.** Narrowing is always allowed and drives least privilege by deriving tighter domains (`Folder::Writable` to `File::Writable`).
- **Recursive providers.** Because services resolve from a principal's environment, any provider nests: a parent implements the interface, binds a child to its endpoint, and stays bounded by what it holds. Interface-specific invariants survive nesting — OS-drawn trusted paths for the compositor, end-to-end crypto for networking. Synthetic realms ([[filesystem_as_database]]), nested compositors ([[windowing_and_compositor]]), nested networks ([[networking]]), virtual clocks ([[time_and_clocks]]), synthetic devices ([[driver_model]]), and full VMs are all this one pattern at different depths.
- **Where authority is minted.** Only trusted brokers and providers mint fresh authority (prompts, store, loader, OS brokers). Ordinary code only accepts, derives, uses, and releases, as its Omega report proves.
- **Stored capabilities.** Authority stored for later outlives a task and causes most surprise power, so the graph must surface it.
- **Dangerous combinations.** The graph must surface risky pairs such as photo-read plus network ([[security_policy_and_sandboxing]], [[data_model_and_privacy]]).
- **Zero value.** A zeroed capability points to the canonical null object (shape 2 in [[omega_substrate]]): it reaches nothing, treats operations as no-ops, gives a safe zero-initialized default, and shows up in the graph as holding nothing instead of crashing.

## Omega Leverage

- Values plus domains model authority without new keywords ([Omega capabilities](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Authority-flow inference produces each component's accepts/uses/derives/stores/acquires/returns/releases report as the static graph skeleton.
- `reaches` bounds which boundary services a component may contact, letting auditors check reach, authority flow, and boundary providers together.
- Domains express permission levels on one handle type (`Folder::Readable`, `Folder::Writable`, `Folder::ReadWrite`) instead of proliferating wrapper types.

## Key Questions

- Can the OS always answer who can do what, why, through which path, and whether revoking it is safe?
- What is the exact arena entry schema and audit surface over per-principal generational tables?
- How do we reconcile static authority-flow reports with the live arena and flag drift?
- How is the root of authority bootstrapped: what is the first capability, and who is trusted to mint it?

## Open Questions

- Which grant classes — likely mapped grants — need active teardown on revocation instead of lazy discovery on next redemption?

## Related
- [[capability_lifecycle]] — the states a capability moves through.
- [[identity_and_principals]] — who the graph's nodes are.
- [[security_policy_and_sandboxing]] — policy as ceilings over the graph.
- [[observability_and_introspection]] — the graph as a queryable surface.
- [[audit_compliance_provenance]] — the graph as a compliance artifact.
