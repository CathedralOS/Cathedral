# Chapter 03: Distribution & Revocation

> Who may let an app run, and who may stop it. Mechanically, the host chain decides: you can see or kill only what you host. A store recommends, warns, and curates its own shelf; the machine owner decides what runs and what dies. Commercial policy is out of scope.

## The Legacy Model

Legacy OSes answer "can this run?" using provenance instead of behavior. A signature identifies who shipped a binary, not what it does. After that come a trust-on-first-use prompt, an antivirus heuristic, and almost no ongoing control once installed. Revocation is weak: a certificate revocation list clients may ignore, or a kill-bit that works only if the program phones home. And because one store acts as the mandatory gate, one company holds both buttons (let it run and remotely kill it) for every machine. That produces the walled garden and delist-equals-dead power.

## The Cathedral Model

Admission and revocation are not a store subsystem. Both fall directly out of two existing primitives, the **host chain** and capabilities, so this chapter is intentionally thin.

### Kill and visibility both follow the host chain

The one rule:

> *X may see or kill Y iff X is in Y's host chain* (X hosts Y, transitively).

A Matrix sees and kills only its own children. To reach anything outside, it sends a request up to its host, which honors or refuses it through a held capability. Root sees and kills the whole tree because it transitively hosts everything, giving the owner a nested task tree to inspect. A child querying upward gets only what its host chooses to return, so seeing "beyond the Matrix" is cooperative disclosure by a parent, never a forced breach.

"Kill" means two concrete steps: the supervisor stops the running instances ([[service_activation]]) and the authority graph revokes every capability they held ([[capability_lifecycle]]), so restarting the app cannot regain withdrawn authority.

### A store kills only what it hosts

"Can the store kill it?" follows the same host-chain rule. If a store launches an app inside a store-owned Matrix (the **Steam model**, where Steam runs your game as its child), the store sits in the host chain and can kill it like any host. If you merely installed the app from a store and run it in your own realm, the store is not in the host chain and cannot touch it. It can delist the app from its own catalog so new users cannot fetch it there, leaving installed copies and other sources untouched. It can publish an advisory ("this version is malicious"), and you, or a policy you opted into, decide whether to act. There is no delist-equals-dead and no remote kill over your sovereign realm. With no mandatory single host-of-everything, the walled-garden monopoly cannot form.

### Admission is a mechanical, sovereign gate

Because packages carry proofs ([[package_system]]), admission is a cheap mechanical check of the declared contract: compare the capability manifest against policy, check reach ceilings, re-verify the proof certs (de-Bruijn cheap since proving happened at build time), and verify provenance. It runs once at install, not per run. The machine owner holds the gate, with an optional org ceiling over the work realm ([[configuration_and_policy]], [[multi_user_and_org_control]]). A store supplies attested packages; it is never the mandatory gate. Keeping admission sovereign rather than central prevents the walled-garden monopoly, the only "economic" decision in scope here. Commercial terms (revenue splits, curation as a business) are out of scope.

### Re-evaluation after admission

Running components need no second admission check: live reach ceilings handle ongoing policy changes. Tightening a policy clamps the component's authority immediately ([[configuration_and_policy]]), and revoking authority mid-migration stays clean because migrations run as atomic transactions ([[package_system]]).

## The one thing that does not derive: trusting the advisory

Everything mechanical falls out of the host chain and capabilities. One hard piece remains at the information layer: is this app actually malicious? Acting on that verdict is already solved (kill follows the host chain), but deciding to believe "this app is spyware" and trusting its publisher is the cold-trust / first-pin problem shared across security. A store, security vendor, community, or org may each publish advisories. Your opt-in policy decides which sources you trust and whether to auto-act; grounding that initial trust remains open.

The rest of Part 7 follows the same shape: apply the host chain, capabilities, and the authority graph to a new domain. These chapters stay thin because the core primitives already do the work.

## Concerns & Design Space

- **Admission is a re-check, not a review.** Before first run, the gate mechanically re-verifies the manifest, reach ceilings, and proof certs against policy: no human source review, and fast enough to run at install.
- **Admission authority is sovereign.** The machine owner holds the gate, and an org holds a scoped ceiling over the work realm. Stores supply packages rather than acting as a mandatory bottleneck.
- **Kill is stop plus revoke, along the host chain.** The supervisor stops instances and the authority graph withdraws grants; host-chain membership decides who may trigger it.
- **Revocation cost.** Lazy by default (an O(1) generation bump that fails on next use) plus active teardown for kills, using the same mechanism as any capability ([[capability_lifecycle]]).
- **Staged rollout & health.** Roll new versions to a subset first and check health before wider admission ([[updates_and_hot_swap]]).
- **Advisories are information, not enforcement.** Anyone may publish "this app is evil"; the owner's policy decides whether to act, while trusting the source stays the open first-pin question.
- **Zero value.** A zero capability manifest passes the gate trivially and runs fully sandboxed, setting the least-privilege baseline against which every other component is measured ([[omega_substrate]]).

## Key Questions

- What does the gate check, and how fast is it? Once at install, it mechanically checks the manifest against policy, reach ceilings, proof certs, and provenance. It stays cheap because it re-checks rather than re-proves.
- Is revocation eager or lazy? Lazy by default (O(1) generation bump, failure on next use), with active teardown for kills ([[capability_lifecycle]]).
- How is kill-switch abuse prevented? Host-chain membership bounds kill authority: a store kills only what it hosts (the Steam model), never your sovereign realm. It holds advisories and shelf delisting; you hold the kill.

## Omega Leverage

- Capability manifests and proof artifacts turn admission into a mechanical check over the package's contract rather than a trust heuristic.
- Because the authority graph tracks every grant a component holds, a kill withdraws all of them.
- Effect ceilings and authority-flow reports give the admission policy exact inputs to evaluate.

## Open Questions

- Trusting an "app is evil" advisory. Acting on it is a host-chain kill, but grounding trust in the source remains the open first-pin / trust-bootstrap problem.

## Related
- [[package_system]] — the proof-carrying package the gate evaluates.
- [[capability_lifecycle]] — revocation semantics and cost.
- [[service_activation]] — the supervisor that stops instances on a kill.
- [[identity_and_principals]] — publisher/provenance binding.
- [[updates_and_hot_swap]] — staged rollout and health.
- [[governance_and_extension_boundaries]] — what admission must not let be redefined.
