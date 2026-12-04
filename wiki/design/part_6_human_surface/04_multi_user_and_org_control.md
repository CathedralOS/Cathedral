# Chapter 04: Multi-User, Multi-Tenant & Org Control

> Whether a device serves one person, a family, a fleet, or a kiosk is a foundational decision. It shapes storage, identity, permissions, UI, and update policy, and cannot be bolted on later.

## The Legacy Model

Legacy multi-user support grew out of Unix timesharing UIDs and never escaped them. "User" mixes together a human, a login account, a permission bundle, and a home directory. Enterprise management (MDM, group policy, domain join) bolts a competing authority on top that the OS only half understands. Family devices, shared TVs, guest sessions, and work/personal splits each invent their own ad hoc mechanism. Because tenancy was never a real isolation boundary, goals like "wipe only the work data", "this kiosk owns no personal state", and "the org may set this policy but not see that data" are hard or impossible to express cleanly.

## The Cathedral Model

A **tenant** is an isolation domain for data, policy, and authority ([[vocabulary]]), settled early because it touches every layer. It bounds which data exists, which policies apply, and which capabilities are reachable; principals ([[identity_and_principals]]) act inside it. One primitive covers every deployment:

- personal device (one tenant), family device (several), shared TV (profiles plus guest), enterprise-managed device (org tenant with inherited policy), kiosk (ephemeral single-purpose tenant), server tenant (hard data and authority isolation), guest sessions, and work/personal separation on one machine.

Org control layers policy onto tenants ([[configuration_and_policy]]) with clear inheritance, and fleet actions (remote wipe, policy push) stop at tenant boundaries. An organization can govern the work tenant without reaching into the personal one.

### The decided mechanism

A tenant is a Matrix, not a separate primitive: a confined world ([[identity_and_principals]]) plus its realms (data) and ceiling (policy). A work tenant is a Matrix, a personal tenant is a sibling Matrix behind a hard wall, a kiosk is an ephemeral Matrix wiped on exit, a guest is the zero Matrix, and a server tenant is an isolated Matrix. That collapses "one primitive or a family of kinds?" into one primitive—the confined world—tuned by how you provision it. A shared parent with soft rules gives a lightweight profile; an isolated Matrix with no shared exposure gives a hard wall. It is the same axis as the window-to-VM spectrum.

A user is a seated principal, not a separate primitive either: a principal (an identity world) paired with the input devices routed to its seat ([[identity_and_principals]], [[windowing_and_compositor]]). Multi-user and multi-agent share this exact model, differing only in input source—consumers see the same input contract for physical and virtual sources, while the OS attests physical seats. One person can keep separate, unlinkable worlds (work, personal, anonymous). Switching tenants is an audited transition with an unspoofable trusted-path indicator showing which tenant is active; a session never spans tenants ambiently, because that would leak across them.

Isolation is structural, not a runtime tag. One Matrix cannot name another's objects because there is no global root and it holds no capability into the other's realm ([[filesystem_as_database]]). Cross-tenant access is unexpressible rather than caught at runtime; deliberate cross-tenant sharing is a recorded capability grant like any cross-realm share.

Shared services isolate callers in userspace rather than through kernel policy. One printer or network stack serving multiple tenants is a userspace service that hands each tenant an attenuated **per-caller view capability**: tenant A cannot see tenant B's queue because the service scopes each caller's view, while the OS guarantees capabilities never leak across tenants. Preventing leaks in shared services comes from service design and capability attenuation. Minor queue contention is the service's concern; OS-level side channels are hardware-contention problems like `SteeringSlot` in [[networking]], not print queues.

Remote wipe revokes a realm's access grants and asks storage to erase that realm.
Under the [deletion contract](../../spec/storage/deletion_and_erasure.md),
storage may report cryptographic erasure only when every relevant key and
recovery path actually becomes unusable—never on a single key-deletion record,
and not necessarily instantaneously. Independently owned personal copies survive
even when sharing backing storage, because a work-realm wipe holds no authority
over them. Cached plaintext and copies already outside the realm cannot be
recalled. Sealing realms while supporting per-reference erasure requires
compatible key machinery that the current realm design does not yet prove.

Org control is a scoped ceiling capability, and effective policy is the intersection of ceilings. The chain org → device → tenant → app is most-restrictive-wins ([[security_policy_and_sandboxing]], [[configuration_and_policy]]): any layer can tighten, and only a layer's owner can loosen. The org holds a ceiling capability scoped to the work Matrix alone, which structurally cannot reach the sibling personal Matrix. "Govern the work tenant without seeing the personal one" holds by construction.

Common tenant setup requires no code. Spawning a Matrix uses a capability to create a confined child inside your world. The OS ships a configurable default Matrix, so you right-click, choose New, pick a preset (Default, Locked-down, Throwaway, Trusted—from [[human_permission_ux]]), and drag apps in via cross-Matrix drag ([[windowing_and_compositor]]), which re-mints them into the new realm. The child's `system:` binds to a copy-on-write overlay of the system realm ([[filesystem_as_database]]), O(1) and shared by content hash. Custom setups override only the providers they care about (compositor, network, realm view) and inherit OS defaults for the rest.

## Concerns & Design Space

- **Tenant as isolation domain.** Data, policy, and authority partition cleanly per tenant, with nothing crossing ambiently.
- **Profiles vs. tenants.** Lightweight profiles (family TV) and hard tenants (work/personal, server) share one model with provisioning strength dials.
- **Policy inheritance & layering.** Org → device → tenant → app, with explicit resolution order and override rules ([[configuration_and_policy]]).
- **Data separation.** Per-tenant storage and privacy boundaries so "wipe the work tenant" is exact and complete ([[data_model_and_privacy]]).
- **Guest & ephemeral sessions.** Tenants that keep no persistent state and leave no residue on exit.
- **Remote wipe & managed deployment.** Fleet actions scoped to one tenant, plus managed enrollment via the store or control plane ([[store_and_economic_control]]).
- **Work/personal separation.** Two tenants on one device behind a hard authority wall with an unspoofable indicator showing which is active.
- **Fleet policy.** Tenancy is the unit a distributed control plane manages ([[distributed_boundary]]).
- **Zero value.** A zero tenant is a valid-empty isolation domain ([[omega_substrate]] ZII): it owns no data, reaches no capabilities, and applies no policy—matching an ephemeral guest or fresh kiosk cleanly without cross-tenant faults.

## Key Questions

- Should tenancy use one primitive with strength dials or a small family of tenant kinds, and what minimal model covers personal devices, kiosks, and servers?
- How does policy inheritance resolve conflicts across org, device, and tenant layers?
- What exactly does "remote wipe a tenant" guarantee about residual data and held capabilities?
- How do humans move between tenants—can one principal span tenants, or must crossing always be an audited switch?
- Can static capability scoping prevent cross-tenant naming entirely, or is a runtime tenant check still needed at boundaries?
- How do shared services (one printer, one network stack) serve multiple tenants without leaking across them?

## Omega Leverage

- A tenant boundary maps to a domain or proof predicate ([domains](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_8_domains.md)): capabilities and data carry their tenant, and cross-tenant flow requires audited mediation.
- Tenant scoping builds directly on capabilities—authority is reachable only if held inside the tenant ([capabilities](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Per-tenant state uses immutable historical schemas and checked conversions ([historical data](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data)).
- Omega has no built-in tenancy primitive; Cathedral builds tenants out of capabilities, domains, and storage.

## Open Questions

- What should we finally name "tenant" and "Matrix"? Both terms are still placeholders.

## Related
- [[identity_and_principals]] — principals acting within a tenant.
- [[data_model_and_privacy]] — per-tenant data separation.
- [[configuration_and_policy]] — policy layering and inheritance.
- [[distributed_boundary]] — tenancy as the unit of fleet policy.
- [[store_and_economic_control]] — managed deployment and enrollment.
