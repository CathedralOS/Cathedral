# Chapter 00: Component Model

The accepted [matrix policy ownership and supplied-authority contract](../../spec/execution/components_and_matrices.md) governs that boundary; broader design ideas below are not normative.

The accepted [program isolation contract](../../spec/execution/isolation.md) also supersedes this chapter's SAS/PCC assumptions. Current programs run in separate hardware protection domains; a shared-address-space design would require future CHERI support and its own contract.

> The unit Cathedral runs, isolates, restarts, and upgrades is not one unit. It is a family of overlapping ones, and each concern picks its own.

## The Legacy Model

The Unix process overloads one `pid` with an address space, permission identity (uid/gid), file-descriptor table, environment block, signal context, lifecycle (fork/exec/wait/exit), scheduling unit, and crash boundary. Welded together because that was cheap in 1970, they cannot separate afterward: you cannot restart a crash boundary without losing the address space, upgrade code without killing identity, or scope authority finer than a process. Threads, containers, namespaces, sessions, and transactions are all ad-hoc escapes from that weld.

## The Cathedral Model

Cathedral offers a **family** of units so each concern picks its own granularity:

- **Component.** A provider realization selected for independent deployment or replacement, plus the code, state, resources, and metadata it owns. The store ships its artifact; the loader instantiates an era.
- **Instance.** A live running occurrence of a component with its own state.
- **Task.** One running state machine — the unit of concurrency. An instance owns one or more tasks.
- **Actor / Service.** The unit of protocol identity that others invoke.
- **Driver.** A device-bound component with its own trust and restart contract ([[driver_model]]).
- **Session / Transaction / Job.** Work units with their own lifetimes.
- **Tenant.** The unit of isolation and accounting across users and organizations.

Isolation, restart, hot swap, authority, scheduling, persistence, and upgrade stay independent axes — as do package (source/dependencies), component (deployment/replacement closure), and boundary (trust/ABI crossing).

A live instance joins those axes without collapsing them into one identity:

```omega
data ComponentInstance {
    code:      CodeId;        // which versioned component artifact
    state:     StateId;       // which live state lineage (survives upgrade)
    authority: PrincipalRef;  // who it acts as / what it holds
    protocol:  ProtocolId;    // the interface contract it serves
    version:   Version;       // current code+schema version
    budget:    ResourceBudget;// its scheduling/resource envelope
    upgrade:   UpgradePath;   // how it moves between versions
    quiesce:   QuiescePolicy; // how it reaches a swappable rest state
}
```

This record is Cathedral policy, not an Omega primitive. Candidate resource demand is not baked into `ProtocolId`; the loader admits each realization against current provision unless the protocol fixes a budget.

Calls inside a component can name concrete machines. Incoming calls across a replaceable boundary name a requirement contract (which builds may statically fuse elsewhere), with no `slot` keyword or special hot-swap syntax.

### Concurrency: tasks that share nothing

A task is one running state machine; concurrency means many tasks progressing together. Ownership and borrowing make unshared state the default and block unsanctioned concurrent mutation. Shared protocol state can still opt into atomics or library locks visibly.

Tasks coordinate in two ways:

- **Message passing and ownership transfer.** Channels pass messages over shared regions ([[ipc_and_service_invocation]]), transferring ownership with no copy and no shared mutation.
- **Owning actors.** One task owns mutable state and serializes access through a `many_to_one` mailbox ([[ipc_and_service_invocation]]). Handlers run to completion while the receive loop is the `suspend` point, keeping each parked task's fixed `StackPlan` intact and multi-step protocol state explicit in `self`. Bounded mailboxes plus fixed stacks keep storage explicit ([[scheduler_and_resources]]). Simple shared cells can use lock-free atomics directly.

Tasks are **structured**: each belongs to an owning scope and cannot outlive it. Cancellation lands at a semantic safe point (`suspend` or an explicit scheduler poll) carrying the caller's deadline ([[ipc_and_service_invocation]]). A `block` call stops the execution thread visibly, with bounded cancellation only when its contract gives a finite wait ceiling ([[scheduler_and_resources]]).

## Concerns & Design Space

- **Decoupling the axes.** State identity outlives code identity for hot swap ([[updates_and_hot_swap]]); authority attaches to a principal independently of code ([[capability_model]]); crash boundaries can sit below address spaces.
- **Composition.** Should components form a tree, graph, or flat set, and does restarting a parent restart children?
- **Components as hosts.** Any component can implement OS interfaces for its children — compositor, network, clock, realm — running a miniature Cathedral via recursive providers ([[capability_model]]).
- **Instance creation.** Spawning supplies an explicit initial state and capability set, never ambient power.
- **Launch is a sibling-spawn via a launcher-broker.** Nothing spawns itself. A launcher (file browser, shell) invokes a **launch capability** on its host, which spawns the executable as a sibling child of the host — keeping the launcher out of the new component's trusted base, just like the login broker. The host builds the launch context from benign manifest auto-grants (surface, theme) plus scoped grants passed by the launcher (the double-clicked file).
- **The launch context is a typed, manifest-derived record, passed by reference.** Entry is `main(context: &Context)` — the fulfilled manifest as typed `data`, never `argc`/`argv` or raw `&[u8]`. Published context eras are immutable declarations with checked conversion. Trusted values skip parsing; untrusted inputs arrive as `<Untrusted>` and must validate before use ([[ipc_and_service_invocation]]).
- **On a foreign OS the same `main(context)` holds.** Per-target entry stubs build the context from `GetCommandLineW` or `_start`, pass boundary-provided capabilities, and expose the raw command line as an untrusted `[u8]` slice for explicit validation. `char** argv` and its ambient authority stay quarantined in the stub and never reach `main`. On Cathedral (SAS/CHERI), the launcher hands over the context directly without parsing (Omega extern boundary and format domains brief, section 13).
- **Absent optional authority is ordinary state (ZII).** Hosts supply capabilities within the component's declared imports. Optional imports can arrive absent (`None` in the Rust reference), letting apps run headless or stateless; missing required imports refuse launch cleanly instead of panicking later. Revoked or lost providers return normal operation errors (owner clarification, 2026-10-17).
- **Startup composition is a role, not a monolithic matrix process.** An initial orchestrator wires hardware-holding drivers and providers, then delegates restricted handles into user environments. The root environment need not be one executable, and the login picker is not root; optional brokers and on-demand activation arrive as supplied capabilities, never ambient lookup.
- **Rust binding experiment.** [Service imports](../../../source-rs/platform/contracts/imports/README.md) documents the current sealed-image declaration and version-1 endpoint bundle; its numeric interval is experimental IPC wiring, not final manifest or language versioning.
- **Instance lifecycle.** States (start, ready, running, quiescing, migrating, draining, stopped, failed) form an inspectable Omega state graph rather than opaque process states.
- **Crash boundary vs. restart unit.** The failing component and its supervising restarter stay separate — Erlang's lesson ([[error_model_and_recovery]]).
- **Persistence identity.** Separate stateless respawnable components, owners of durable state, and components that *are* their state (databases).
- **Authority binding.** Spawning grants zero ambient authority; every right is passed explicitly ([[capability_model]]).
- **Resource identity.** Instances are billed and budgeted while tasks are scheduled ([[scheduler_and_resources]]).
- **Zero value.** Zero-filled storage names no live component; optional handles use `Empty | Live(instance)` so zero bytes never mint authority, ownership, or cleanup obligations ([[omega_substrate]]).

## Key Questions

- What artifact/manifest format describes a provider-realization closure without equating it to a package?
- Which components use hardware address-space isolation versus single-address-space language isolation ([[kernel_architecture]])?
- Which binding-era and ledger design implements replacement, and how many live eras can coexist?
- Can authority, scheduling, or persistence identity change on a live instance, or only at spawn?

## Omega Leverage

- Ordinary Omega state machines implement component lifecycles while Cathedral owns policy ([Omega Chapter 4: States And Transitions](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md)).
- `reaches` and authority flow audit service reach and held rights at component granularity ([[capability_model]]).
- Immutable historical state shapes and checked migration machines let state survive code swaps ([[versioned_state_and_migration]]).
- Registries, supervision trees, drain policies, and migration scheduling remain Cathedral runtime layers.

## Open Questions

- Which runtime records separate component definition, live era, instance, and owned-closure ledger without fusing them?
- Can crash boundaries sit inside a shared address space safely enough for drivers without hardware isolation?
- How does component identity persist across reboots and device moves without becoming an ambient forgeable handle?

## Related
- [[capability_model]] — a component runs *as* a principal holding capabilities.
- [[scheduler_and_resources]] — the component as a scheduling/budget entity.
- [[error_model_and_recovery]] — crash boundary, restart unit, supervision.
- [[updates_and_hot_swap]] — code identity vs. state identity over upgrades.
- [[driver_model]] — the device-bound specialization of a component.
