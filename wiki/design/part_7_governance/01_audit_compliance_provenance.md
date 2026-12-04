# Chapter 01: Audit, Compliance & Provenance

> Compliance reports come from direct queries over the OS's authority and event graphs, not manual paperwork.

## The Legacy Model

On legacy systems, compliance is theater performed around the OS rather than by it. Teams satisfy SOC 2, ISO 27001, HIPAA, FedRAMP, and GDPR data-residency rules with spreadsheets, vendor questionnaires, periodic screenshots, agent-scraped inventories, and MDM policies that assert claims the OS cannot prove. Audit logs are append-mostly text files that a privileged process can edit. Investigators reconstruct provenance ("where did this binary come from, what touched this record") from whatever logs survived. Because the OS lacks the structure an auditor needs, humans manufacture evidence by hand, expensively and unreliably.

## The Cathedral Model

Cathedral gives compliance its own domain because the OS can derive evidence directly instead of asking humans to reconstruct it. Cathedral already tracks authority and a causal event graph ([[observability_and_introspection]]), so an auditor's artifacts are either built in or one query away:

- signed builds with hermetic, content-replayable, or volatile input receipts
- SBOMs and component provenance ([[package_system]])
- proof artifacts and capability manifests per component
- data-access logs tied to the accessing principal and its authority path
- policy attestations and runtime attestation ([[boot_and_trust_chain]])
- tamper-evident audit logs and chain of custody
- organization policy enforcement, data residency, retention, legal hold, and secure deletion ([[data_model_and_privacy]])

A compliance report becomes a query. "Prove no component with network authority ever read records tagged `EU-personal` outside an EU region" walks the authority and event graphs and returns either a witness trail or a proof of absence.

## The decided mechanism

### The purpose is honesty, not paperwork

First, the record serves the machine's owner. The OS tells you the truth about what happened: what an app read, where it sent data, what deleted a file, and what drained the battery. You verify instead of trusting. The log either witnesses an app's privacy claim or proves a violation impossible, such as proving a component never held a network flow while reading photos.

Second, the record supports forensics. Because Cathedral hash-chains and externally anchors the log, an attacker cannot `rm` their tracks, and investigators can reconstruct a breach.

Third, and least interesting, it gives regulated users compliance-as-a-query for free rather than as a separate product.

This is not a data-change log; it is an authority-and-causality graph. A change log says "row X changed". Cathedral's graph says "app A changed X because it held capability C, granted via path P, triggered by event E". The point is capturing *why* and *under whose authority* an action happened.

### It does not grow forever

Cathedral bounds audit growth in three ways:

- **The structural graph holds current state, not history.** Who holds what, who wrote an object, and who talks to whom live in the live arena and CoW history. Size scales with existing objects, not elapsed time, keeping this always-on layer cheap.
- **Event history uses a rolling window that compacts with age.** Cathedral keeps recent events in full, compacts older ones lazily into summaries, and rolls the oldest into aggregates along the storage retention curve ([[filesystem_as_database]]). Fidelity decays with age.
- **Only flagged events stay long-term.** Routine reads and ordinary IPC expire after a short rolling window. Policy retains only the small security-relevant subset (sensitive-data access, authority grants, deletions, and similar actions) in tamper-evident, anchored form. Behavioral per-event tracing turns on only when armed.

Retention is a policy knob. A personal machine keeps a modest, auto-compacting rolling window; a regulated enterprise retains the small who-touched-what compliance subset for years; a throwaway machine keeps nothing.

### The two mechanisms with real content

- **Tamper-evidence: local hash chain, external anchor against the operator.** The append-only hash chain ([[observability_and_introspection]]) detects silent edits. Because a sovereign machine owner controls local storage, and third-party audits must hold even against the operator, Cathedral periodically anchors the chain head to an external witness the operator does not control, such as a transparency log or notary. Rewriting and re-hashing the log breaks agreement with that anchor.
- **Scoped cryptographic erasure under replication.** The [deletion contract](../../spec/storage/deletion_and_erasure.md) requires actually destroying every declared cryptographic access and recovery path. An audit event records an outcome; by itself, it does not prove that every covered key copy, cached key, or recovery path is unusable. Copies held by independent owners lie outside the operation's authority. If a retention or legal-hold obligation bars the caller from deleting data, the OS refuses the conflicting erasure guarantee rather than destroying held data.

### The rest composes

Graph facts derive mechanically (by querying the graph or checking a PCC proof that a flow cannot exist), while human intent does not. Deciding whether a classification or policy is the *right* one still requires human attestation. That spec-versus-intent gap is irreducible ([[kernel_architecture]]); better tagging shrinks the human boundary but never to zero.

Compliance queries run under a host-chain-scoped `Observe`-family capability, with no god mode. Because querying requires a capability, the OS audits every compliance query too. An external auditor receives a scoped, time-boxed query capability.

Evidence strength forms a clear gradient: proven-absent, then anchored witness trail, then human-attested. Every tier is stronger than legacy screenshots.

Build reports separate artifact-graph replay from independent source reproducibility. Hermetic evaluation is deterministic over its source and target, while scoped host operations attach hermetic, content-replayable, or volatile receipts. A build can replay identically from recorded dependency artifacts without being reproducible from source if an upstream artifact relied on a volatile input. True source reproducibility is a graph policy over pinned toolchains and dependencies with zero volatile inputs anywhere in the graph, bottoming out at the bootstrap seed in [[kernel_architecture]].

## Concerns & Design Space

- **Tamper-evidence.** Audit logs must be append-only and verifiable (hash chain or Merkle log), ideally externally anchored, so "the log was edited" is detectable.
- **Chain of custody.** Every build, package, or data record carries provenance from origin through every transform; gaps are findings on their own.
- **Data residency & retention as policy.** The OS enforces and proves residency jurisdiction and lifetime as properties of the data rather than documentation ([[data_model_and_privacy]]).
- **Legal hold vs. secure deletion.** Two opposing obligations must coexist: a legal hold must suspend deletion verifiably and reversibly.
- **Attestation scope.** Runtime attestation proves "this exact, signed, proof-carrying component is running", booted from a trusted chain ([[boot_and_trust_chain]]).
- **Query trust.** The compliance query engine is in scope too: its results must be reproducible and its own queries audited.
- **Standards mapping.** Map derived facts onto named control frameworks (which graph query satisfies control X) without letting that mapping rot.

## Key Questions

- What makes the record tamper-evident, and against whom? An append-only hash-chained log anchored to an external witness the operator does not control, detecting even the owner's tampering.
- Which compliance facts derive mechanically and which need a human? Queries and PCC proofs derive graph facts; humans attest to intent.
- What must erasure evidence cover? Under the [deletion contract](../../spec/storage/deletion_and_erasure.md), it must cover the declared key and recovery scope; a key-destruction event alone proves nothing about arbitrary replicas.
- Who may run a compliance query? Anyone holding a host-chain-scoped `Observe`-family capability, or an external auditor holding a scoped, time-boxed grant.

## Omega Leverage

- Intrinsic provenance makes chain of custody a property of values and artifacts rather than a side log.
- The compiler generates capability manifests and authority-flow reports (accepts / uses / derives / stores / acquires / returns / releases) as per-component evidence ([capabilities & boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Build artifacts already list reach, authority flow, boundary providers, and capability manifests; these are the SBOM and proof artifacts.
- Proof obligations let each build carry evidence that policy held ([proof obligations](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_9_proof_obligations.md)).
- What Omega may need to add: a tamper-evident at-rest log format and a standard vocabulary for residency, retention, and hold tags on data.

## Open Questions

- Which external witness anchors the chain head. It must lie outside the operator's control; choosing it is a governance decision, not an OS mechanism.
- Whether a given regulator accepts an anchored witness trail. That is a mapping and governance question, not an OS mechanism.

## Related
- [[observability_and_introspection]] — the event/authority graph audit queries.
- [[capability_model]] — authority paths as the unit of compliance evidence.
- [[data_model_and_privacy]] — data residency, retention, and deletion.
- [[package_system]] — SBOMs and component provenance.
- [[boot_and_trust_chain]] — boot and runtime attestation.
