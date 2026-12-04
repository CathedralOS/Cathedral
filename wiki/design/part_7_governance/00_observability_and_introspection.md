# Chapter 00: Observability & Introspection

> You can query the OS about itself. Every component exposes its authority, resources, communication, and history to direct queries rather than guesswork.

## The Legacy Model

Legacy OSes bolt observability on after the fact: `top`, `strace`, `dtrace`, `perf`, `auditd`, `journald`, `lsof`, `iotop`, eBPF probes, and APM agents. Each tool peers through a different keyhole, and none share a model. Because the kernel records only that a syscall happened, never why, these tools reconstruct everything after the fact. Even basic questions turn into detective work. "Why is my battery draining?" takes hours of profiling. "What wrote this file?" rarely has an answer. "What permission path let this app phone home?" has no path to trace, because the OS never tracked one.

## The Cathedral Model

Cathedral builds observability into the OS instead of bolting on an instrumentation layer. Every component exposes a fixed set of facts:

- capability usage and the **authority path** that granted it
- resource usage (CPU, memory, energy, IO)
- IPC calls made and served
- storage mutations performed
- network flows opened
- upgrade / migration state and quiescence status
- crashes, retries, and latency distributions
- the live dependency graph and authority graph
- artifact provenance and which version migrations touched an object

The OS directly answers questions legacy systems cannot:

- *Why is my battery draining?* The OS attributes energy per component ([[power_management]]).
- *What wrote this file?* The mutating principal and its causal chain.
- *What app accessed this record?* Every read logs an event with its holder.
- *What component is blocking upgrade?* Whichever component has not reached quiescence.
- *What permission path allowed this network send?* Walk the edges in the authority graph.
- *What service is retaining this capability?* The stored-authority holders.
- *What version migration touched this object?* Its provenance trail.

Underneath sits system-wide causality. From first boot, Cathedral records a **causal event graph**. An event is not a log line; it is a node linked to the events that triggered it and the authority that permitted it. Observing the system means querying that graph, and audit reads the exact same graph ([[audit_compliance_provenance]]).

## The decided mechanism

Cathedral builds observability out of four existing parts: the authority graph, the causal event graph, the host chain, and capabilities. Two rules structure it: reads split into two families, and the host chain controls who may read.

### Two families: structural (cheap, always-on) and behavioral (armed, expensive)

**Structural observe**, or graph observe, reads structure: the authority graph (capabilities held and their grant paths), the dependency graph (who talks to whom), per-object provenance (what wrote an object and which migration touched it), network-flow capabilities, storage-mutation principals, and lifecycle or quiescence state. Because Cathedral already maintains these structures (the arena, the CoW version history, the state machines), reading them is cheap and always on. They expose only structure, such as "X holds a network capability", never runtime behavior. The host chain scopes them so a host sees only its own subtree. Because structural reads inspect the graph rather than a single component's internals, they use a separate capability rather than the read-only tier of `Debug<X>`.

**Behavioral observe**, or trace observe, reads runtime behavior: per-message IPC, fine-grained resource and energy patterns, latency distributions, and per-event capture. Because these require hot-path instrumentation or sampling, they are expensive, armed on demand, and scoped per component. They reveal what X is computing, which creates side-channel risk. This half is the read-only tier of `Debug<X>`.

This split matches the debugging pattern: a cheap, always-on structured view plus a full recording armed by a grant. Cost and side-channel risk rise together along one gradient: from cheap built-in graph reads, through sampled metrics (latency and resource usage over time), to armed per-message traces. That lets Cathedral coarsen or gate the high-leak axes on demand. Even in the cheap tier, energy is never a raw hardware reading; it uses the proxy-attributed model ([[power_management]]).

### The graph: live is the arena, history is a hash-chained event log

The arena *is* the live authority graph: every capability delegation writes directly to it ([[capability_lifecycle]]), so live queries read it directly. History lives in an append-only, hash-chained causal event log. The hash chain makes tampering detectable and lets the same log back audit ([[audit_compliance_provenance]]): one graph, two views, no second system.

Cross-component causality is the one hard part. Answering "what caused this" across an IPC boundary requires passing a causality token (like trace context) with each call, and recording every cross-IPC edge continuously is too expensive. Cathedral therefore propagates the trace token across IPC and records cross-component chains only when sampled or armed.

### Who may observe, and no see-everything backdoor

Cathedral attenuates `Observe` along three axes: scope (which component or subtree), axis (energy, network, storage, IPC), and fidelity (full detail versus coarse aggregates, where coarsening strips sensitive detail).

The host chain decides who may observe: you observe only what you host. Even the machine owner's broad view is a held, attenuable, auditable capability granted through the host chain, never ambient authority. Cathedral has no un-gated god mode, which would be the prime attack target. Because observation itself requires a capability, every observer appears in the authority graph. You can see who observed what, so even the broadest view leaves a trail instead of acting as a hidden backdoor.

Observing another principal's behavior follows the same rules as `Debug<X>`. You observe what you host; observing a sibling requires an explicit grant, coarsened by default to prevent side-channel leaks, just like power metering.

### Retention: recent-full, old-thinned, raise-on-demand

No machine can keep full causality forever, so the event log follows Cathedral's storage retention curve ([[filesystem_as_database]]). Recent events stay at full fidelity; older ones compact lazily into summaries. During an investigation, a host-chain-scoped capability can raise fidelity for a target scope. You cannot un-compact old history, but you can start recording a suspect component in full. History thins with age rather than promising infinite detail, and compacted details are gone for good.

## Concerns & Design Space

- **Cost of always-on causality.** Recording every causal edge adds overhead. Decide what to sample, what to summarize, what to keep in full, and how to bound retention without losing useful answers.
- **Causal vs. wall-clock ordering.** The graph orders events causally first. Reconciling causality with cross-component timestamps requires trusted time ([[time_and_clocks]]).
- **Query surface.** Expose a stable query language over the authority and event graphs, governed by the same capability checks because observing is itself an authority.
- **Privacy of observation.** "What app read this record" is sensitive on its own. Introspection must not open a side channel ([[data_model_and_privacy]]).
- **Live vs. historical.** Some queries inspect the current graph while others replay history; one event graph should serve both without a second system.
- **Attribution under aggregation.** Shared services act on behalf of callers, so attribution must follow the causal chain back to the caller rather than stopping at the service.
- **Zero value.** A zero `Observe` capability is an inert null-object capability ([[omega_substrate]]). Because it grants no observation authority, queries over it return an empty, well-formed result instead of crashing or leaking the graph. Zero observation is the natural least-privilege default and closes off any "see everything" escape hatch.

## Key Questions

- Is the live graph stored directly or reconstructed? The arena is the live graph, and the append-only event log records its history.
- What is retained, and who may raise fidelity? Cathedral keeps recent events in full and compacts older ones; a held, host-chain-scoped capability raises fidelity for a specific scope.
- Can the record be made tamper-evident cheaply? Yes. The append-only hash chain provides tamper-evidence directly, and audit uses the same log.
- Along which axes does `Observe` attenuate? Scope, axis, and fidelity, all bounded by the host chain, with structural observe kept separate from behavioral observe.

## Omega Leverage

- Omega's authority-flow inference (accepts / uses / derives / stores / acquires / returns / releases) already builds the authority graph. Observing it reads an existing compiler artifact rather than adding probes.
- Reach provides a separate, queryable ceiling per component for "which services may be reached" ([reach](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Value and artifact provenance turn "what wrote this" and "what migrated this" into direct lookups.
- Causal events combine with versioned schemas and conversion identities, so "which migration touched this object" is built in ([historical data](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data)).
- What Omega may need to add: a standard queryable causal-event-graph schema and an `Observe` capability domain that attenuates across axes.

## Open Questions

- How much cross-component causal tracking to pay for. Propagating a trace token across IPC is sampled or armed rather than always full; sizing that overhead is an open implementation trade-off.
- The concrete causal-event-graph schema and query language, which Omega may need to add.

## Related
- [[capability_model]] — the authority graph this surface queries.
- [[error_model_and_recovery]] — crashes and retries as events in the graph.
- [[audit_compliance_provenance]] — the same graph as a compliance artifact.
- [[power_management]] — energy attribution per component.
- [[debugging_and_tracing]] — developer-facing views over the same events.
