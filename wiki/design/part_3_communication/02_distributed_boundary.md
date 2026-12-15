# Chapter 02: The Distributed Boundary

> The point where the OS model leaves the machine, and the bet that if local IPC and remote protocols share one abstraction, Cathedral becomes a node in a typed, capability-secured distributed runtime.

## The Legacy Model

A traditional OS stops at the machine edge. Reaching another node throws away OS types, handles, and permissions for a pile of sockets, RPC frameworks, service meshes, OAuth/mTLS glue, discovery, and ad-hoc consistency. Every distributed system re-implements access control, versioning, liveness, and failure handling poorly. The machine boundary is a cliff.

## The Cathedral Model

Cathedral turns that cliff into a seam. Because local IPC is already typed, versioned, and capability-bearing ([[ipc_and_service_invocation]]) and networking carries schemas and peer identity ([[networking]]), a remote call is the same operation over a slower, partition-prone link. Capabilities transfer over the wire, numbered codecs bridge versions, and **leases** bound remote power so dropped or hostile peers cannot keep access forever:

```omega
// A capability granted to a remote principal, time-bounded by a lease.
let remote: Capability<OrderService::place> =
    grant_remote(peer = node.identity, cap = local_cap, lease = 30s);
```

That turns a Cathedral machine into a node in a typed, capability-secured distributed runtime where objects replicate, authority delegates with provenance intact, and one authority graph ([[capability_model]]) spans the fleet ([[multi_user_and_org_control]]).

### The decided mechanism: capabilities are remote-native

The [same authority rules](../../spec/execution/components_and_matrices.md#remote-peer-identity)
apply across machines. An authenticated session can identify the caller and
select a specific grant held at the provider. A caller can use the same
service interface locally and remotely when it allows asynchronous completion.
If a reply is lost, the caller may know only that the deadline passed. The
operation may already have taken effect.

A detached capability is a **live reference into its home grant arena** (CapTP / Cap'n Proto style), never raw authority. Invocations route back to the home world, which checks the entry's generation and acts or refuses — so cross-node revocation is the exact same O(1) generation bump as local revocation. Attenuation across the boundary uses a **membrane** (a narrower forwarding proxy).

When the home world is unreachable, the degraded fallback is a detached **content-addressed cryptographic token** naming the object's CAS hash with Tahoe-LAFS-style read/write/verify attenuation. Revocation uses a short TTL plus an epoch tied to the home generation, keeping one generation number for both modes.

Unacquainted worlds connect via **third-party handoff**: a router forwards a **sealed** capability it cannot open itself (sealer/unsealer), preserving "no ambient authority" across introductions.

This unifies sibling Matrices with remote hosts and settles serialization and cross-node revocation; wire formats, token encoding, and handshakes remain engineering work.

### Local first; cross-machine is a separable crypto layer

Local cross-world sharing needs zero crypto because the OS owns both arenas, checks kernel-truth caller identity ([[identity_and_principals]]), chains attenuated entries to parent generations, and keeps couriers out of real authority.

Cross-machine uses the exact same structure with crypto swapped in for the trusted OS: an encrypted CapTP channel, sealing only when traversing untrusted intermediaries, and crypto tokens for offline fallback. Build the local path first over the existing arena and IPC, then layer cross-machine crypto on top.

### Offline is a niche policy knob, not a mechanism

"Use a remote resource while offline" is mostly moot when the resource lives on an unreachable host; what matters is avoiding spurious invalidation on brief blips. Each capability picks **fail-closed** (default: pause until reconnect, discover revocation on next redeem) or **fail-open** (a root-owned local **interim arena** caches the grant for offline-first replicas and reconciles on reconnect). Both carry the same staleness bound.

### Attestation is the critical-path dependency

Cross-machine security rests on holding the peer's authenticated identity key (key-as-principal). Obtaining and trusting that key is the open distributed-identity / first-pin problem; once solved, the crypto is straightforward. Local sharing needs none of it because the OS vouches for both worlds.

## Concerns & Design Space

- **Remote capabilities.** Serializable, unforgeable authority that preserves attenuation and revocation ([[capability_lifecycle]]), cryptographically bound to a principal.
- **Distributed identity & attestation.** Recognize principals and attest remote code across nodes ([[identity_and_principals]]).
- **Leases for distributed authority.** Default to bounded remote leases with clear partition expiry rules.
- **Secure RPC & protocol migration.** Numbered schemas and wire codecs let rolling fleet upgrades interoperate cleanly across versions.
- **Object replication & conflict resolution.** Converge via CRDTs or declared merges, surfacing unresolvable conflicts as typed obligations rather than silent last-writer-wins.
- **Offline-first state.** Define which operations stay safe while partitioned and how they reconcile.
- **Causal ordering.** Propagate happens-before metadata across calls for distributed tracing and reasoning.
- **Multi-device sync.** Treat a user's devices as nodes in one authority graph rather than a separate cloud account.
- **Fleet / org policy.** Enforce organizational ceilings across the whole fleet ([[multi_user_and_org_control]]).

## Key Questions

- What exact wire protocol, token format, and handoff handshake preserve attenuation and revocability over the network?
- What is the staleness bound and lease-expiry contract under partition with TTL + epoch revocation?
- What default consistency model governs replicated objects, and how do unresolvable conflicts surface to callers?
- How small can the cross-node attestation and RPC TCB stay?

## Omega Leverage

- **Capabilities as values** carry the same grant abstraction locally and remotely ([Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- **Selected wire codecs over ordinary numbered schemas** ([Wire Protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)), **leases** ([[capability_lifecycle]]), and **immutable historical schemas plus checked conversions** ([Historical Data And Component Replacement](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data)) cover wire skew, expiry, and rolling fleet upgrades.
- Cryptographically bound wire capabilities, remote attestation facts, and partition-tolerant leases remain runtime extensions Cathedral drives.

## Open Questions

- Does conflict-resolution policy live in the data type, protocol, or OS policy, and can the type system enforce it?
- When a remote node holding a valid lease is compromised, how fast and completely can authority be revoked?
- How does a node first learn and trust a stranger's identity key (first-introduction / first-pin)?

## Related
- [[ipc_and_service_invocation]] — the local twin of remote invocation.
- [[networking]] — the transport the boundary rides on.
- [[capability_lifecycle]] — leases and serialized capability transfer.
- [[identity_and_principals]] — distributed identity and attestation.
- [[multi_user_and_org_control]] — fleet and organization policy across nodes.
