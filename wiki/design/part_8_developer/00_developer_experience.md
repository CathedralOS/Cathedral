# Chapter 00: Developer Experience

> Cathedral hands developers an opinionated distributed-systems IDE, not an editor plugin bolted onto Unix, that shows authority, versions, and liveness before anything ships.

## The Legacy Model

Unix gives developers a loose pile of disconnected tools: a compiler, a libc, CLI utilities, `gdb`, `strace`, `valgrind`, a package manager, a CI runner, and a store. None know about the others, and none can answer the questions that break production. What authority does this binary need? Where does it stash a credential for later? Is this schema migration total? Can this upgrade deadlock? Which protocol field did I break? The answers lie scattered across ELF symbols, runtime behavior, and tribal knowledge. The tooling sees bytes, so it shows you bytes.

## The Cathedral Model

Cathedral ships one SDK built directly on the facts the Omega compiler already produces. It feels less like a text editor and more like a control room for a distributed system. Instead of "edit / build / run", the default verbs are "inspect authority / diff a protocol / simulate an upgrade / replay a trace."

Developers see failures before users feel them: which capabilities an app needs, which function stores an authority, where a migration misses a case, how an upgrade can deadlock, which component blocks hot swap, and which protocol change breaks compatibility. Every one of these is a pre-ship report.

## The decided mechanism

Most of the SDK simply displays facts the compiler already emits. [[debugging_and_tracing]], [[testing_and_simulation]], [[package_system]], and [[store_and_economic_control]] cover the debugger, simulator, replay, package tooling, and certification gate. Six decisions govern the rest.

### Stable-for-tooling = the frozen tier-1 contracts, nothing new

Tooling builds only on artifacts already frozen for platform identity ([[governance_and_extension_boundaries]]): the manifest (the saved authority-flow report), numbered external schemas and selected codecs, proof certs, historical `data` shapes with their conversions, and the source state graph. Changing any of them would break the ABI, so stability is already guaranteed without freezing anything extra for tooling. Compiler internals (IR, lowering) stay free to change. Formats like debug-info are built on the tooling side from exported raw material, the lesson of RAD Debugger's RDI.

### Every report is a typed artifact; the IDE, CI, and an agent are three lenses

Every report (authority graph, protocol diff, migration totality, quiescence) is a typed artifact encoded with a numbered schema. A human GUI, a CI gate, and an LLM agent all consume that same artifact. Because Cathedral expects LLMs to author proofs, the agent is arguably the primary consumer. Structured typed data is therefore canonical, and the IDE renders it. That dissolves the choice between a fused view and separate lenses: there is one fact base, and any fused view is just a saved query.

### Opinionated about facts and gates, permissive about tools

Cathedral is strict about one thing: canonical facts and re-checked gates. The manifest enforces the capability ceiling, admission re-verifies proofs, published external schemas and selected codecs must stay compatible, and migrations must be total. CI runs these checks and the store's admission gate re-runs them no matter what tool built the artifact, so bad facts cannot ship. Everything else (editor, frontend language, GUI or CLI, reference IDE or not) is up to you.

That keeps a strong default from becoming a wall developers route around. Routing around presentation is harmless, while routing around facts is impossible because gates re-check them. Letting N independent tools share one canonical typed fact base avoids the Unix mess because the fact base, not the tools, holds the shared model. Identity stays frozen; the surface stays free.

### A tool is a core component plus thin frontends: there is no library-vs-CLI distinction

"Runnable" is not a binary format; it is a conventional interface, `main(args) -> ExitCode`, that the shell invokes. A "library" exposes a domain interface such as `search(...)`; a "CLI" exposes `main`. Both use the same component artifact, differing only in which interface gets called and by whom. There is no split between executables and `.so` libraries and no `x` bit, which is also why an "executable" is not a blessed file kind ([[cathedral-no-blessed-apps]]).

A tool therefore pairs a typed core component with thin frontends in one package, much like Cargo groups `[lib]` and `[[bin]]`. The `cli` frontend wraps the core in `main`; the `gui` frontend puts a `surface` over it. `import` pulls only the core, `run` pulls the core plus `cli`, and unused frontends are never fetched. Dual use is the default. Splitting `git` from `libgit2` makes sense only across a provenance boundary, when a third-party frontend wraps the core in a separate package. The single address space also removes the gap between linking and calling: embedding the core and calling it as a walled service use the same interface, turning the choice into a placement decision.

Monoliths are still legal: one component may expose `main`, `surface`, and `search` together. You pay on two axes, though, because a component is both one dependency closure and one trust boundary. Every consumer, even a headless server calling `search`, pulls the union of all frontends' dependencies (dragging along a GUI toolkit it never renders) and inherits the GUI's code and authority inside its trust boundary. Splitting into separate components shrinks both closure and attack surface, so it is the default for heavy frontends. Cathedral does not ban monoliths; its dependency and capability graphs make the cost visible instead of hiding it as legacy bloat.

### Dependencies are pinned closures with content-dedup, never namespace fishing

A Cathedral program cannot "expect grep on the system" and link it by name. There is no global namespace, no `PATH`, and no `LD_LIBRARY_PATH`. Legacy dynamic linking bundled two ideas; Cathedral keeps one and drops the other. Content-addressed dedup keeps physical sharing without static bloat, while ambient name resolution is gone.

A program reaches outside code in two ways. Usually it pins a dependency by hash in its closure: `grep@hash` ships in the app's complete closure, so "not found" cannot happen and the app never gets the wrong version. When it needs a live service from its environment, it holds a capability handed to it by its host or a broker.

Physically, Cathedral stores identical objects once and refcounts them. Installing fetches only missing chunks; an already-present object just increments `refcount++`, and GC reclaims it when the last reference drops. Every app logically owns its full closure while physically deduping bit-identical files by exact content hash. Different pinned versions stay separate with zero conflicts, giving all the storage savings of shared libraries with no DLL hell.

### ABI evolution: additive by default, versioned-coexistence for breaks

Tier-1 contracts still evolve. Additive changes (new numbered fields, stable identities, tolerant readers) preserve forward compatibility and handle most evolution without breaking anything. A breaking change introduces a new contract version, and the OS serves both across a bounded deprecation window. Because every component pins its target version in its manifest, the OS lists which installed components still use the old contract, migrates or auto-ports them with proof-carrying conversion machines, and retires the old version. That steers between Linux fragmentation (one versioned contract set, not N variants) and Win32 cruft (bounded, visible deprecation). Mechanically, it reuses the versioned-interface and multi-component-update machinery from [[package_system]].

## Concerns & Design Space

- **SDK & package tooling.** One toolchain builds components, resolves versioned dependencies, and publishes to a local store ([[package_system]], [[store_and_economic_control]]) instead of N disconnected tools.
- **Proof tooling.** Surface Omega's proof obligations directly: which `requires`/`ensures` pass, which need a `relax` scope, and which failed proof blocks the build.
- **Capability visualizer.** Render each component's authority-flow report (accepts, uses, derives, stores, acquires, returns, releases) as a graph, highlighting stored authority because it is the dangerous, long-lived case ([[capability_model]]).
- **Protocol explorer.** Diff numbered schemas and wire policies across versions and flag breaking changes (moved fields or broken compatibility rules) before publish ([[ipc_and_service_invocation]]).
- **Migration tester.** Verify that a versioned-state migration covers every prior state and flag any missing case ([[versioned_state_and_migration]]).
- **Deadlock / quiescence checker.** Check whether an upgrade can reach quiescence and name any outstanding borrow or wait blocking the swap ([[updates_and_hot_swap]]).
- **Debugger, tracer, simulator, deterministic replay.** Built into the platform and governed by capabilities rather than bolted on ([[debugging_and_tracing]], [[testing_and_simulation]]).
- **Resource profiler & certification tool.** Run effect ceilings and resource bounds locally as a pre-certification checklist before hitting the store gate ([[store_and_economic_control]]).
- **CI integration.** Run the same authority, protocol, migration, and deadlock checks as CI gates so the control-room view is enforced, not advisory.

## Key Questions

- Which artifacts are stable enough to build tooling on? Only the frozen Tier 1 contracts: manifest, numbered external schemas and codec policies, proof certs, historical data with conversions, and the source state graph. Compiler internals stay unstable, and tooling builds formats like debug-info from exported raw material.
- Is there one product surface or many? One typed fact base. Every report is a schema-encoded artifact over it, consumed by the IDE, CI, and LLM agents; a fused view is a saved query, not a monolithic UI.
- Is the canonical output a GUI or structured data? Structured typed artifacts are canonical (since agents are primary consumers), and the GUI renders them. Each tool pairs a core component with thin frontends in one package (`import`, `run`, and `gui` pull only what they need); "runnable" is just the `main` interface, not a separate binary format.

## Omega Leverage

- Authority-flow reports feed the capability visualizer unmodified.
- Effect ceilings drive the resource profiler and certification checklist.
- Historical-schema and conversion reports drive the migration tester and protocol explorer ([Omega Chapter 14: Versioned Data](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data)).
- Quiescence and borrow-safety facts drive the deadlock checker.
- Proof obligations ([Omega Chapter 9: Proof Obligations](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_9_proof_obligations.md)) supply the proof tooling's content; tooling surfaces compiler facts rather than re-deriving them.

## Open Questions

- How long the bounded deprecation window for a breaking Tier 1 contract lasts, and who sets it.
- Who builds tooling-side formats like debug-info over the exported raw material, and whether the reference IDE ships one.

## Related
- [[capability_model]] — the authority graph the visualizer renders.
- [[versioned_state_and_migration]] — what the migration tester checks.
- [[updates_and_hot_swap]] — quiescence facts the deadlock checker surfaces.
- [[ipc_and_service_invocation]] — protocols the explorer diffs.
- [[debugging_and_tracing]] — the debugger and tracer surfaces.
- [[testing_and_simulation]] — the simulator and deterministic replay.
