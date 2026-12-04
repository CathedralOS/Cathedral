# Chapter 06: Service Activation & Lifecycle

> A service is its endpoint capability: it exists while something that holds the capability is using it, and quiesces when idle. This chapter owns how services are named, activated on demand, supervised, and torn down, replacing both the resident daemon and the central service manager.

## The Legacy Model

Traditional OSes run services through SysV init, launchd, Windows SCM, or systemd, defaulting to resident daemons started at boot. Even idle daemons consume gigabytes of RAM across dozens of processes, widen the standing attack surface, and wake CPUs with heartbeats.

Resident daemons exist largely because process spawn (fork, exec, dynamic linking, runtime init) is expensive. And central managers inevitably bloat: systemd absorbed logging, devices, login, DNS, networking, timers, and mounts into one privileged blob because soft OS boundaries reward centralization.

## The Cathedral Model

A service *is* its endpoint capability. The endpoint exists whether an instance is running or not, and calling it activates the service on demand. **Access is activation**: nobody can spawn a service without holding authority to call it, eliminating both idle daemons and the "any local process can poke any daemon" attack surface.

Each endpoint pairs a **registration** (component content hash, launch capabilities, and triggers) with a nullable **live-instance** pointer. Calls to a live service go straight over IPC ([[ipc_and_service_invocation]]) without touching the activator; only a cold miss wakes the activator to spawn, record, and deliver.

Activators are plural, confined userspace **supervisors** — Cathedral's structural answer to systemd. The privileged core supplies only trusted spawn and unforgeable capability invocation; registries, routing, and quiesce policy stay in ordinary components. Supervision trees nest ([[component_model]]), each holding only the rights it may delegate, so no activator can absorb logging or networking.

Triggers reuse the scheduler's wait primitive ([[scheduler_and_resources]]): an endpoint message, device hot-plug ([[driver_model]]), clock deadline ([[time_and_clocks]]), or watched object change ([[filesystem_as_database]]). Dependencies activate transitively when a caller invokes their capabilities, eliminating manual After/Requires graphs.

The result is a small **resident core** (compositor, input, audio, store, network demux, root supervision) plus a **demand-activated tail** governed by adaptive quiescence. That tradeoff leans on **cheap spawn** from deduplicated content-addressed code, single-address-space OS components, and language isolation.

## The decided mechanics

An endpoint is a small boundary binding, not a cross-component vtable. Calls check the current era: warm calls enter directly via the published boundary plan; cold calls ask the activator, `suspend` while starting, then proceed once the live era publishes. Inside one statically linked SAS artifact warm calls nearly inline; across replaceable or hardware walls they keep full ABI and lease checks, never passing local `dyn Trait` descriptors ([[updates_and_hot_swap]]). Cold cost depends on the SAS-vs-walled placement in [[kernel_architecture]], which tunes where the resident-core line sits.

Each activator is a single actor on one mailbox. Interrupts, `TimerFired` events, endpoint messages, and watched-object changes normalize into one `TriggerEvent` sum so one parked actor handles every trigger without per-trigger tasks ([[ipc_and_service_invocation]]).

Timers are tickless with a hard-root/task split. The timer service arms a single one-shot hardware timer for the earliest deadline. The fixed-work interrupt root acknowledges, reads time, flips one per-CPU wake flag, and returns; a suspendable timer-service task drains due deadlines (`expiry ≤ now`) in bounded batches, wakes endpoints, and rearms the next deadline. Zero ticks between deadlines let the machine deep-sleep ([[power_management]], [[hardware_foundation_profile]]).

Quiescence uses a cost model, not a fixed timeout: the activator weighs warm-residency cost against respawn cost (including wake/sleep wear from [[power_management]] and state rehydration from [[memory_and_persistence]]) as a scheduler budget, giving natural hysteresis.

Registrations persist durably in the activator's realm while live-instance pointers stay soft. Under the [matrix lifetime contract](../../spec/execution/components_and_matrices.md#matrix-failure-and-subtree-lifetime), matrix failure tears down its owned subtree, and recovery spawns fresh instances from registrations rather than reattaching orphans; independently owned external services survive if reached via supplied authority.

Registration is declarative-first via boot manifests so services need not boot just to register triggers. Dynamic registration requires `Capability<Activator::Register>` in the launch context. Predictive pre-warming stays opt-in for privacy.

Each Matrix stores its boot manifest as a typed config object in its own realm ([[security_policy_and_sandboxing]], "A Matrix is an object owning its world-realm"). On boot, the mediator spawns the resident core, registers triggers, and hands out register caps; watched-object triggers can hot-apply edits. Exact manifest schema waits for implementation.

## Concerns & Design Space

- **Service as an endpoint capability.** Endpoint identity outlives instances; access triggers activation ([[capability_model]], [[ipc_and_service_invocation]]).
- **The activation manifest.** Typed, content-addressed config binding endpoint, component hash, launch caps, and triggers ([[configuration_and_policy]]).
- **Triggers are the wait primitive.** Endpoint messages, hot-plug, clocks, and watched objects eliminate polling daemons ([[scheduler_and_resources]], [[time_and_clocks]]).
- **Cold-path route-or-spawn.** Steady-state calls bypass the activator completely.
- **Transitive dependency activation.** Invoking a dependency capability activates it without static ordering graphs.
- **Adaptive quiesce.** Cost-based hysteresis keeps hot services warm without spawn-quiesce thrashing.
- **Stateless versus stateful activation.** Rehydration cost enters the quiesce formula ([[memory_and_persistence]]).
- **The activator is a confined supervisor.** Bounded to trusted spawn and its subtree's capabilities ([[component_model]], [[error_model_and_recovery]]).
- **Plural and capability-bound.** Nested bounded supervisors structurally prevent a systemd monolith.
- **Capability-gated trigger registration.** Components cannot secretly register "activate me on everything," without holding that right; idle residency stays visible ([[observability_and_introspection]]).
- **Activation as a denial-of-service surface.** Rate limits and budgets stop callers from spawn-bombing endpoints ([[scheduler_and_resources]]).
- **The resident core.** A small, explicit list of latency-critical services rather than unchecked bloat.
- **Cheap spawn is load-bearing.** Content-addressing, SAS, and language isolation keep instantiation object-cheap.
- **Zero value.** A zero registration is inert ([[omega_substrate]]): an unregistered endpoint drops silently instead of crashing.

## Key Questions

- What is the measured cold-start cost, and where does the resident-core/demand-tail boundary settle once [[kernel_architecture]] fixes SAS vs. walled placement?

## Omega Leverage

- Triggers reuse wait primitives ([[scheduler_and_resources]]), and registrations run as inspectable machines (`registered`, `activating`, `live`, `quiescing`, `dead`) ([machines](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_3_machines.md), [states](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md)).
- Endpoints and registration rights are ordinary capabilities ([capabilities chapter](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)), manifests use numbered wire/durable schemas ([wire protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)), and activators run as ordinary Omega over the core's trusted spawn boundary.

## Open Questions

- What is the exact schema of the per-Matrix boot manifest? (To be settled during development.)

## Related
- [[component_model]] — the supervisor and instance kinds, and the nesting supervision tree.
- [[ipc_and_service_invocation]] — the endpoint and invocation primitive a service capability names.
- [[scheduler_and_resources]] — the wait primitive behind triggers, and the budgets that gate and quiesce.
- [[capability_model]] — service-as-capability and capability-gated activation.
- [[driver_model]] — device hot-plug as a trigger; drivers as demand-activated handlers.
- [[memory_and_persistence]] — persisting and rehydrating a quiesced service's state.
- [[configuration_and_policy]] — the activation manifest as typed config.
- [[observability_and_introspection]] — activation and idle-residency as attributable facts.
- [[power_management]] — wake-to-run triggers gated by the wakefulness capability, and maintenance-window batching.
