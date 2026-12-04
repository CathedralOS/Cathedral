# Chapter 03: Naming & Discovery

> A name resolves to authority, and a spoofed name steals it. Cathedral resolves authority by unforgeable value—a capability, content hash, or key—not by string. Names barely exist: internals are nameless, local names are mundane, and the one hard case—a human-memorable global name for a stranger—is network trust bootstrap and belongs to security.

## Current storage boundary

The [accepted storage contract](../../spec/storage/realms_and_objects.md)
overrides this chapter's broader claims about stable IDs for stored files.
Ordinary file references use paths inside an authorized view, so renaming or
moving a file can break them; stable persisted file IDs are deferred. Names and
declared media types live in directory metadata, and type indexes only see
metadata the caller is allowed to view. A content hash identifies bytes but is
not an access grant, and a scoped namespace alone does not stop misleading names
or hostile updates. The wider identity and network designs below are not yet a
completed contract.

## The Legacy Model

Legacy systems accumulate a dozen uncoordinated naming schemes that harden into permanent compatibility burdens: filesystem paths, DNS names, D-Bus service names, device nodes, package names, usernames, MIME types, URL schemes, and port numbers. Each grew separately with different uniqueness, ownership, and spoofing rules. None was designed as a security boundary, yet every one resolves to authority: a path to a writable file, a service name to a trusted process, a package name to runnable code. Homograph domains, dependency confusion, and service-name hijacking are all the same bug—a name resolving to the wrong authority. Meanwhile, the OS burns CPU repeatedly parsing strings that no human ever reads.

## The Cathedral Model

Cathedral designates things by unforgeable value, not by string: either a **capability** held directly by reference (no name at all) or a **content hash or key** that supplies a stable, unforgeable identity. That removes most of the attack surface for "what authority does an attacker gain by making me resolve their name instead of the intended one", because there is no string lookup to hijack. Human-readable strings appear only where a person must read, type, or share them, acting as aliases layered over the unforgeable identity rather than the identity itself.

As a result, naming is not one subsystem. It splits into three parts, and only the third is hard.

### 1. The internals are nameless

Capabilities designate by reference ([[capability_model]]). You call a service, open an object, or talk to a principal because you hold its capability, not because you looked up a string. Persistent identities across reboots or machines are content hashes or keys: an app is its closure hash or signing key, an object its content address, a protocol its schema hash, and a principal its realm key. Labels like `com.vendor.app`, `service://…`, and `protocol://…/v3` are display strings for stores and developers, never runtime authority lookups. You never "resolve Spotify" at runtime; you already hold the closure. Internal code has no names to spoof and pays no string-resolution cost.

### 2. Local names are mundane, scoped, and owned

Human names still exist locally: a realm path is a chain of filenames, and an environment binds "default printer" or "default camera". These live in scoped, owned namespaces. A realm path resolves to an object capability inside your realm; an environment binding resolves inside your per-principal environment (the recursive provider from [[capability_model]]). Because the namespace is yours, global uniqueness and name spoofing do not arise. All it needs is a path separator disallowed inside names and per-principal resolution so a host can give children split-horizon, synthetic, or blocked views. The host controls its children's namespace—honoring the sandbox for names just like everything else. Paths are human-friendly traversals whose leaves are object capabilities; names label edges, never identity.

### 3. Human-memorable global names are the one hard case, and they are the network problem

The only place a human-memorable string must resolve to authority you do not already hold is first contact with a stranger: a URL, a person's handle, or a remote service. Only here is naming a real security problem (homographs, squatting, hijacking), because the string stands in for unverified authority. That is not an OS naming subsystem—it is network trust bootstrap, the **first-pin** problem explored in [[networking]] and [post_dns_resolution](../../speculation/post_dns_resolution.md). The self-certifying half is straightforward: a name that is a key authenticates end-to-end to that key with no middleman. The hard, open half is binding a memorable string to a cold stranger's key. One speculative option for the "reference a known remote endpoint" case is an untrusted distributed hash table of public keys—recorded as a possibility, not a near-term commitment.

## The through-line

Everywhere the OS resolves authority, it uses an unforgeable value—a capability, content hash, or key—leaving nothing to spoof and no string parsing to pay for. Strings appear only where humans read them, as aliases over real identities: mundane local labels, or first-contact handles handled by network trust bootstrap.

## Concerns & Design Space

- **Unforgeable identity underneath.** Each kind of resource uses a typed unforgeable value: a key or closure hash for an app, a content address for an object, an endpoint capability for a service, a schema hash for a protocol, and a realm key for a principal.
- **Human names as aliases over stable IDs.** Display names alias the unforgeable identity, so renaming an alias leaves what the authority graph tracks untouched.
- **Per-principal resolution.** Each principal resolves local names in its own environment, letting a host control what names mean for a child—the same recursive provider used for realms ([[filesystem_as_database]]) and nested networking ([[networking]]).
- **Spoof resistance is structural.** Homographs, confusables, squatting, and dependency confusion fail by construction because authority binds to the unforgeable ID, never the string.
- **Renaming, aliases, deprecation.** Renaming rebinds a local alias to the same stable ID. Stable IDs (keys or hashes) are never reused, so a freed name cannot inherit old authority. Only an owner can rebind a local alias, and pinning (trust on first use) detects any rebind to a different key rather than silently passing authority along.
- **No global namespace authority.** The OS runs no central global resolver; first contact relies on federated self-certifying names (names that are keys).
- **Zero value.** A zero name resolves to the canonical null object ([[omega_substrate]] ZII), returning the zero capability over nothing—valid-empty rather than a fault, and never accidentally resolving to another principal's authority.

## Key Questions

- What stable identifier backs each kind of human name? The chapter uses typed unforgeable values (keys, content hashes, capabilities) with human strings strictly as display aliases.
- What proves ownership of a name locally and globally, and what does resolution return? Local names resolve in the host's per-principal environment, self-certifying global names authenticate to their key, and both return an attenuated capability.
- How do aliases and renames interact with the authority graph?
- What prevents a reused or rebound name from inheriting earlier authority?

## Omega Leverage

- Names and IDs are ordinary values, and resolution returns a capability plus domain so the caller gets only the exact authority resolved ([capabilities chapter](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Self-certifying authenticity maps to a domain or proof predicate ([domains](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_8_domains.md)): a name is `Resolvable::Authentic` only with proof that it authenticates to its key.
- Versioned names use immutable historical data, and names crossing boundaries use numbered wire schemas and codecs.
- Omega defines no global namespace authority; first-contact uniqueness is a network and security problem outside the language.

## Open Questions

- How should a human-memorable global name bind to a cold stranger's key? Self-certifying names (keys as names) are settled, but first-pin binding still needs dedicated security design; an untrusted distributed hash table of public keys remains a speculative option rather than a commitment ([post_dns_resolution](../../speculation/post_dns_resolution.md)).

## Related
- [[capability_model]] — designation by reference; per-principal resolution.
- [[filesystem_as_database]] — realm paths as local label chains over object capabilities.
- [[identity_and_principals]] — app/principal identity as keys.
- [[ipc_and_service_invocation]] — services reached by capability, discovered via a scoped broker, not a global name.
- [[networking]] — first-contact and the network trust-bootstrap.
