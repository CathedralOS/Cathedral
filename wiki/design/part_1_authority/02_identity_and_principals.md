# Chapter 02: Identity, Principals & Trust

> Capabilities answer what may be done. This chapter owns who holds them: the principals that are the nodes of the authority graph, and why we trust them.

## The Legacy Model

Unix reduces identity to a small integer (`uid` plus a few `gid`s) carrying ambient authority: you act because of who you are, not what you hold. It has no native concept of an app, publisher, build, device, organization, or session — those get stitched together outside the OS with service accounts, install-time certificates, and MDM profiles. Questions like "Is this really the vendor who shipped the last update?" or "is this the same device that enrolled last week?" sit outside the OS, and rotating an identity means creating a new account and moving files by hand.

## The Cathedral Model

A **principal** is any node in the authority graph that can hold capabilities: human users, sessions, apps, components, builds, publishers, devices, organizations, services, and remote peers. Every principal carries a stable, unforgeable identity and recorded **provenance** showing who vouches for it ([[capability_model]]).

Local usernames matter least. For distributed software, **publisher identity** and **component provenance** carry the real weight: tracing a running component back to a signed build and attested publisher underpins real trust decisions.

```omega
data Principal {
    kind: PrincipalKind;     // User | App | Component | Publisher | Device | Org | Service | Session | Remote
    id: PrincipalId;         // stable, unforgeable
    provenance: Attestation; // who vouches, and how it was established
}

domain Principal::Attested
    requires self.provenance in Attestation::Verified;
```

### The decided mechanism: identity is the confined-world primitive

A principal is a **confined world** — the same primitive as a sandbox, realm, tenant, or legacy box. "User" is not special: root mints user-worlds, and worlds nest uniformly (bare machine → user → app → tab) via the recursive-provider pattern ([[capability_model]]).

That collapses the trust roots into one anchored chain:

- **Root is the measured bare machine,** vouched for by the hardware root of trust and measured boot ([[boot_and_trust_chain]]). It owns only the login chooser and bare services.
- **Root mints user-worlds and grants their initial capabilities,** uniting the roots of identity and authority. Logging in selects and unseals a world and starts a session inside it.
- **A user-world's identity is its sealed realm plus the credential that unseals it** ([[sessions_and_login]]).

So the full chain is: hardware root → measured-good boot → root → user-worlds → app-worlds.

Consequences:

- **"Run as root" is essentially not a thing.** Root shrinks to login plus bare services and never hosts user software; it is the minimized single point of compromise because you cannot cage the cage ([[kernel_architecture]]). Only a bare server skips login and runs a world directly.
- **Confinement is informational, not only authoritative.** Worlds cannot list sibling worlds or share an ambient filesystem namespace — "Browse every account's files" disappears. Only root knows the world list, and exposes it only to login.
- **Cross-world sharing is cross-machine sharing.** Because worlds are opaque from outside, a sibling world looks just like a remote host. Sharing sends a capability to a content-addressed object using an out-of-band identity, unifying local multi-user with distributed sharing ([[distributed_boundary]]). Co-ownership (a family computer) uses a **shared world** that both identities hold capabilities into — nearly free locally because content-addressed storage shares blocks zero-copy.
- **Indistinguishability.** Because everything lives in a world, being inside one signals nothing unusual, denying malware an easy tell ("no reliable tell," not "impossible to tell.").
- **Per-persona unlinkability.** One human can keep separate, unlinkable worlds for work, personal, and anonymous use.
- **A user is also a seat, not only a world.** A confined world holds identity and authority; a **seat** routes input devices to a principal. "The user," at the UI, is simply whoever holds input ([[windowing_and_compositor]]). Consuming surfaces cannot distinguish physical from virtual seats — letting you drive, test, or replay a world via a virtual seat just like a synthetic clock or network — while the compositor labels each seat by principal and the OS attests which seat owns real hardware. Agents are seated principals too ([[agents_as_principals]]): "Let it drive" delegates a visible, revocable input capability. The hardware-rooted OS key reclaims physical devices exclusively, severing every other consumer and serving as the one proof of human presence no software agent can forge.

## Concerns & Design Space

- **What an identity is per kind.** Users, apps, publishers, devices, and components have different lifecycles; each needs clear rules for what survives reinstall, rebuild, or reboot.
- **Caller identity is kernel bookkeeping, not a claim.** Because the kernel scheduled the trapping thread, "who is calling" comes straight from the task object — never from arguments and never forgeable. Live instances use **generational instance ids** rather than recyclable PIDs, so stale references never collide with new instances. The kernel links instance → measured image → manifest at spawn ([[boot_and_trust_chain]]), letting the arena check manifest ceilings at delegation ([[capability_lifecycle]]).
- **Identity does not propagate through intermediaries.** When A asks B to act, the kernel sees B; "on behalf of A" is a delegation edge, never impersonation — killing confused deputies.
- **Provenance over names.** Trust comes from attestation chains (publisher → build → component), never bare strings.
- **Rotation.** Rotating keys or identities without orphaning valid authority is a graph rewrite tied to key management ([[secrets_and_keys]]).
- **Compromised publishers.** Revoking a publisher must quickly find and re-evaluate every descendant build and instance via graph edges.
- **Organizations & delegated administration.** An org delegates bounded administrative caps without becoming an ambient super-uid ([[multi_user_and_org_control]]).
- **Nested principals.** An app owning a synthetic realm ([[filesystem_as_database]]) mints its own sub-principals, its "users," with the same primitive, confined to its realm.
- **Remote attestation.** Network peers ([[distributed_boundary]]) must prove identity to the same bar as local principals — never "Trusted because it's on the LAN".
- **Per-relationship identity.** Presenting a distinct pseudonymous principal per relying party (like per-site passkeys) blocks cross-service tracking unless a human opts into a shared identity ([[wallet_and_credentials]]).
- **Federated login.** Org or remote login mints a standard session; the OS brokers the credential so services get scoped authentication, never the raw secret ([[sessions_and_login]]).
- **Sessions.** A login session is a short-lived, revocable, leasable principal carrying bounded authority ([[capability_lifecycle]]).
- **Zero value.** A zeroed principal is anonymous nobody: an unattested node (shape 1 in [[omega_substrate]]) holding zero authority, failing safe instead of matching a real principal.

## Key Questions

- What concretely defines each principal kind, and what survives reinstall, rebuild, device move, and reboot?
- How do we rotate an identity without breaking legitimate delegated authority?
- When a publisher is compromised, how do we compute and contain the blast radius?
- How do organizations delegate administration without introducing ambient superuser power?

## Omega Leverage

- Principals are plain `data` with domains for trust state (`Principal::Attested`, `Publisher::Revoked`); no new keyword.
- Binding authority-flow reports to typed principals turns static flow into a named graph.
- Numbered data under a chosen codec carries identities and attestations across boundaries and reboots.
- Cathedral supplies cross-principal attestation chains and rotation on top ([[boot_and_trust_chain]]).

## Open Questions

- **The local-network-sharing facade.** Cross-world sharing looks like talking to a remote host. Should it use loopback (`127.0.0.1` permitted) or a dedicated local path? Does labeling a sibling world "remote" blur real network sharing? Is "share with exactly one other world" a credential choice, and is "a whole OS to share a file" the right unit even if cheap?
- **Recovery without a backdoor.** A sealed world is lost if its credential disappears. Root needs reset-not-read power, and humans want recovery unbound from a single device ([[secrets_and_keys]], [[wallet_and_credentials]]).
- **Rotation.** We still lack a concrete graph-rewrite algorithm for rotating a key or identity without orphaning valid grants.

## Related
- [[capability_model]] — principals are the graph's nodes.
- [[secrets_and_keys]] — the keys that make an identity unforgeable.
- [[multi_user_and_org_control]] — organizations and delegated administration.
- [[audit_compliance_provenance]] — identity as a provenance record.
- [[store_and_economic_control]] — publisher identity in the distribution path.
- [[wallet_and_credentials]] — credentials and unlinkable per-relationship presentation.
