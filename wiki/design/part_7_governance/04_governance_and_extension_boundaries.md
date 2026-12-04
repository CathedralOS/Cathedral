# Chapter 04: Governance & Extension Boundaries

> What you can replace and what you cannot: developers build inside stable contracts, without redefining what an app, service, driver, or component *means*.

## The Legacy Model

Legacy OSes decide "what is replaceable" by accident. Linux shows the cost: the package manager, init and service manager, display stack, filesystem semantics, and even the C library can all be forked at the platform level, splitting the "platform" into N incompatible variants. A component built for one variant cannot assume it will run on another. Locked monoliths fail the other way by blocking useful extensibility: you cannot add a driver or service without vendor approval. Neither approach drew a clear line between extending inside a contract and redefining the contract itself.

## The Cathedral Model

Cathedral fixes up front what can be replaced. Seven load-bearing contracts stay closed because forking them splits what the platform means:

- the package manager and install model ([[package_system]])
- the UI toolkit and compositor contract
- the service manager and app lifecycle
- the permission / capability model ([[capability_model]])
- the driver API ([[driver_model]])
- the IPC protocol model
- filesystem semantics

Forking these at the platform level fragments Cathedral into incompatible variants. The rule:

> Developers can build apps, services, drivers, and components. They cannot redefine what an app, service, driver, or component *means*.

Extensibility happens inside stable contracts. A driver can talk to any hardware, but what a driver is and how it binds authority stays fixed. This matches the vision's commitment against infinite forkability ([[vision_and_non_goals]]) and gives store certification a stable target ([[store_and_economic_control]]).

## The decided mechanism

"What can be replaced" splits into three tiers based on one question: does anything else interoperate through you?

### Tier 1: frozen semantics, the platform ABI

Root and the trusted core serve Tier 1, the contracts everything builds against: **capability model semantics** (delegation, attenuation, revocation, arena behavior), the **component/Matrix model** (manifest shape, startup, lifecycle, host-chain rules), the **IPC primitive** (shared regions, endpoints, numbered protocol schemas, and selected codecs), **realm/filesystem semantics** (object model, CoW commits, sealing), the **package unit** (closure plus manifest), the **compositor/seat contract**, the **driver contract**, and the **checker's admission requirements**.

These stay singular and stable the way the Win32 or Linux syscall ABI does, avoiding Linux's userland fragmentation, where competing init systems, display protocols, and package formats make "runs on Linux" meaningless and force apps to target distros.

Frozen contracts evolve only through versioned interfaces (support N and N+1, migrate), never by in-place redefinition. Each contract is identified by content hash, and each component manifest declares the contract versions it targets. Compatibility reduces to ordinary dependency versioning, leaving no separate "fork detection" problem: a system either serves the declared contracts or it does not.

### Tier 2: frozen contracts, open implementations

When components interoperate across an interface, the interface stays fixed while implementations swap freely behind it. Drivers behind the driver contract, the compositor behind the surface/seat protocol, the network stack, and stores all sit here. This is ordinary provider replacement.

### Tier 3: frozen capability bundles, freely swappable binaries

Most of the visible OS has no interface contract at all because nothing calls into it; it is a leaf role defined purely by the capabilities it holds. The file explorer is the canonical case: it holds a capability bundle (enumerate-without-content-read, execute/launch, mint-open-with-by-gesture, [[human_permission_ux]]) with no ABI behind it. Swap in any binary holding the same bundle and you get identical behavior, identical safety, and the same bounded blast radius. The shell, login broker, task manager, and legibility agent work the same way. Defining a role by what it holds rather than what it serves makes no-blessed-apps work: nothing is privileged, and any leaf binary is trivially replaceable.

### Enforcement and the experimentation valve

Enforcement reuses existing rules. The type system handles half: writing a driver means implementing the driver boundary contract, and you cannot mint a new component kind because Tier 1 fixes the kinds. The host chain handles the other half: you cannot redefine a contract you do not serve. Root serves the platform contracts to everyone, and nothing below root can alter what root provides.

Your own Matrix is the experimentation valve. Inside it, you can invent whatever contracts you like for your children. That redefinition stays sandboxed inside your subtree and forks nothing outside it.

Cathedral stays deeply customizable without fragmenting: customization lives in Tiers 2 and 3 (swap implementations, reassign roles), while platform identity stays fixed in Tier 1. Whoever ships the OS governs Tier 1, bound by versioned evolution: additive changes and migrations, never rug-pulls. While closed source, multi-steward governance does not arise.

## Concerns & Design Space

- **Fixed vs. open, drawn on purpose.** Publish which contracts stay frozen (semantics) and which surfaces stay open (implementations), making the boundary deliberate rather than accidental.
- **Extension as implementation, not redefinition.** Developers implement the component contract, driver contract, and protocols; they cannot invent new kinds the rest of the system must learn.
- **Capability gates on extensions.** Every extension point requires a capability: "Register a driver" or "provide a service" is a held, reviewable grant ([[capability_model]]), never an ambient hook.
- **Versioning the contracts.** Evolve stable contracts through versioning without opening a path to forks ([[versioned_state_and_migration]]).
- **Component model as the universal shape.** Apps, services, and drivers are all components: one meaning, many behaviors ([[component_model]]).
- **Escape valves.** Allow contained experimentation inside a sandbox without creating a back door to platform redefinition.

## Key Questions

- Which contracts are frozen? The Tier 1 list: capability semantics, component/Matrix model, IPC primitive, realm semantics, package unit, compositor/seat contract, driver contract, and checker admission. Changes must be additive and migrated through versioned interfaces, never redefined in place.
- How do contracts evolve without de facto forks? Contracts carry content hashes and versions, components declare their targets in manifests, and compatibility reduces to dependency versioning.
- Who holds governance authority? Whoever ships the OS governs Tier 1, constrained by versioned evolution so upgrades never pull the rug out.
- Can extension be told from fork mechanically? Nothing needs detection: a component implements the contracts it declares or fails, "redefining a kind" fails to type-check, nothing below root can alter root's contracts, and redefinition inside your own Matrix is contained and legal.

## Omega Leverage

- Boundaries and providers anchor stable contracts: an extension implements a fixed boundary contract rather than inventing one ([capabilities & boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Machines and states pin down what "an app" or "a driver" means as a checked lifecycle shape, so "redefining the meaning" fails to type-check ([machines](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_3_machines.md)).
- Wire protocols make the IPC contract a language object that extensions implement rather than reinvent ([wire protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)).
- Capability manifests make every extension's authority reviewable before admission.
- What Omega may need to add: a platform-enforced distinction between frozen contracts and open implementation surfaces.

## Open Questions

- Exact Tier 1 contract versions and content-hash rules. These get pinned when the interfaces are implemented, making this an implementation task rather than an open design question.

## Related
- [[vision_and_non_goals]] — not infinitely forkable, by commitment.
- [[package_system]] — the package/install contract, closed by design.
- [[component_model]] — the single meaning of "component" extensions implement.
- [[store_and_economic_control]] — the contract certification leans on.
- [[capability_model]] — extension points governed by held authority.
