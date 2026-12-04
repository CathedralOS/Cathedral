# Chapter 01: Scheduler & Resource Governance

The accepted [execution-budget contract](../../spec/resources/execution_budgets.md) bills CPU time to the running program and its enclosing ownership ceilings. Services and matrices are ordinary programs that admit requests by policy; caller-funded CPU execution is deferred. Broader resource and timing ideas below remain design.

That contract also defines owner-controlled subtree suspension: every program and its descendants share the ancestor's execution gate, with no Matrix special case. Resuming preserves independent gates, ceilings, and accounting; ordinary task parking (`suspend`) never closes the subtree gate; and session locking may suspend without requiring it or revoking storage grants. These rules govern scheduling only — never migrating or rewriting paused state outside semantic safe points.

The accepted [memory-budget contract](../../spec/resources/memory_budgets.md) separately defines conserved backing envelopes, direct delegation, optional interception, and retention accounting; its backing ceiling is not automatically a total-memory or working-set bound.

> Every finite resource is authority. CPU, memory, IO, energy, and the rest are budgeted capabilities, declared by intent and enforced by the OS.

## The Legacy Model

Traditional schedulers govern CPU reasonably well and everything else poorly. Memory runs until the OOM killer strikes late; IO, network, GPU, wakeups, battery, thermal limits, and flash wear scatter across `nice`, cgroups, `ionice`, QoS classes, wakelocks, and throttling daemons. Almost none of it is capability-gated — any runnable process can burn memory, disk, wakeups, and battery ambiently.

## The Cathedral Model

Cathedral makes two shifts. First, components declare resource intent in a shared vocabulary:

```omega
data ResourceIntent {
    class:    WorkloadClass;   // latency_sensitive | interactive_ui |
                               // realtime_audio | background_sync |
                               // batch_compute | power_saving
    deadline: Optional<Duration>;
    priority: LatencyPriority;
}
```

Second, every resource right is a budgeted **capability**: no storage write without a write budget, no background work without a power-admitted budget, no allocation past your memory envelope:

```omega
Capability<Cpu::Budget(share, deadline_class)>
Capability<Memory::Budget(working_set_max)>
Capability<Storage::WriteBudget(bytes_per_window)>
Capability<Background::Run(power_policy)>
Capability<Gpu::Budget(compute_share)>
Capability<Accelerator::Budget(npu_share)>
```

This keeps resource governance inside [[capability_model]] — the scheduler is simply the enforcement arm of resource capabilities.

### Tasks and the notification facility

The task is the schedulable unit; an instance may own many, billed against its program and enclosing ceilings.

The accepted [notification contract](../../spec/execution/notifications.md) handles parking via a funded kernel object with separate wait and signal rights, used uniformly within and across processes. Neither a PID nor a shared page authorizes waking another task.

A task checks its library predicate and waits using a lost-wakeup-free protocol: wait registration atomically consumes a remembered signal or parks, without interpreting shared memory or lock layouts. Signal-one and signal-all wake registered waiters, leaving queue counts and selection to libraries. Waking makes a task runnable without guaranteeing immediate execution or that the predicate still holds.

The same facility offers signal, wait, and combined signal-and-wait over two authorized handles (after userspace publishes the payload), letting a client and server alternate without extra syscalls ([request/reply example](../../spec/execution/notifications.md#combined-signal-and-wait)).

Wait results separate signal, object closure, authority loss, cancellation, and deadline — none of which implies application success or cancels already-signalled work. Peer death affects a wait only through an explicit lifecycle link, and dropping one handle never closes an independently held object.

Timers and admitted device events plug into the same wake path without pushing mailbox or RPC protocols into the kernel. Spinning vs. parking stays a library choice; shared-state atomics and mutexes stay separate from wake rights; priority inversion and deadlock remain protocol concerns.

### Preemption, suspension, and semantic safe points

Cathedral keeps preemption, suspension, and blocking distinct:

| Mechanism | What happens | What it proves |
|---|---|---|
| architectural preemption | the timer saves opaque machine state and resumes the exact interrupted instruction | fairness; a compute loop cannot monopolize a core |
| suspension | an explicit `suspend` call parks the activation and later resumes it | a continuation boundary visible to source, carry checking, and lifecycle policy |
| blocking | an explicit `block` call stops the current execution thread without creating a continuation boundary | a visible wait site; bounded response only when the callee publishes a finite wait ceiling |

Every local task runs on one fixed, nonmoving stack sized by Omega's whole-call-graph `StackPlan` and reserved by Cathedral's `StackLease`. Parking keeps that stack, eliminating continuation resizing, address-stability flags, or a separate async dialect.

Hardware timers preempt native and foreign code at any instruction while the checked context-switch plan restores CPU state exactly. Preemption is purely for fairness — it never exposes half-finished transitions or permits cancellation, migration, or replacement.

All checked Omega tasks share one floating-point control mode, so the scheduler saves float registers as required without swapping rounding or FTZ/DAZ modes; foreign-call trampolines own that save/restore boundary.

A **semantic safe point** is an explicit `suspend` call or scheduler poll where cancellation, migration, and replacement may happen. The compiler never inserts safe points on loop backedges: a tight SIMD loop stays timer-preemptible for fairness, and authors chunk and poll explicitly if they want bounded cancellation latency.

`suspend` and `block` mark calls whose contracts *may* wait, surfacing what values, guards, and capabilities stay live across the wait. `suspend` requires a direct-call or simple-let site (since it builds continuation state), whereas `block` may nest.

CPU, thread, and address carry are per-value requirements checked at task start: portable tasks need nothing special, while live `SameCpu` or `SameThread` values require the chosen start/scheduling op to preserve them or fail closed. Cancellation comes from a cancellable runtime conformance, never an arbitrary boolean flag.

Totality rules out nontermination, not long runs between safe points. Omega's fixed-work checker bounds constant segments in canonical-IR fuel; other segments report `Unknown`, and unbounded `block` or foreign edges report `NoFiniteGuarantee` naming the edge. Turning fuel into wall-clock time requires a target timing model — future WCET must analyze real target paths, not equate fuel with cycles.

### The decided mechanism: the budget-check path

There is no central budget trap. Authority ("no budget capability, no effect") is enforced by reach ceilings and `{slot, generation}` arena lookups at existing boundaries; quantity enforcement sits where each resource already lives:

- **Logical execution.** Sponsors meter canonical-IR fuel; exhaustion triggers sponsor policy rather than a catchable error.
- **Metered service quantity.** Providers (storage, network, NPU, GPU, DPU) atomically decrement the caller's counter while serving.
- **Share.** The scheduler enforces CPU/GPU weights directly during dispatch.
- **Memory.** Sponsors hand out bounded `Region` or allocator capabilities checked on allocation. Bump/arena headroom can track `CountedQuantity<Bytes>` with natural magnitude and `Bytes` as the unit; fragmented heaps stay fallible without placement reservations.

A closed core vocabulary (cpu, memory, storage, network, gpu, npu, power) extends when drivers register new resource kinds — the same closed-core/open-extension pattern as effects, failure causes, and input. Budgets take the shape each resource needs: ceilings for depletable quantities, weighted shares for time-sliced engines, reservations for latency guarantees.

Declared intent is a soft hint: canonical-IR PCC verifies fixed-fuel bounds for Omega code, while foreign code is measured and demoted if it violates its class (e.g., `power_saving` burning battery). Budgets enforce hard limits; hard real-time needs separate whole-graph target WCET analysis.

Because the hardware timer always fires, fairness needs no source cooperation — even a forked compiler cannot starve cores by omitting polls. Memory safety remains mandatory for unwalled SAS execution, while semantic safe points govern structured lifecycle response only where promised.

Instance death invalidates its grants immediately, but bumping a generation does not physically reclaim retained resources; independently held grants stay charged until their custody ends ([notification funding](../../spec/execution/notifications.md#funding)). Shared global energy and thermal arbitration belongs in [[power_management]].

### Deferred hard-control profile direction

Cathedral's default multicore scheduler optimizes utilization and responsiveness. A future hard-control profile is a stricter deployment choice, not a universal mode or new syntax: fixed core pinning, no migration, per-core fixed priorities, and core-local blocking only. Cross-core interaction uses certified bounded ownership-transfer channels (backed by proved atomics internally, never cross-core app locks) to designated device cores, with bounded pools and queues turning exhaustion into clean admission failure or backpressure.

Single-core priority-ceiling proofs hold only inside one partition; adopting a multiprocessor locking protocol changes scheduler equations and revalidates every deadlock and response certificate. Dynamic spawning stays legal only within a closed interference envelope (fixed topology, conserved permits, enforced admission rate, or quantified proof), and external arrival rates remain admitted premises unless an ingress limiter bounds accepted and rejected work.

Building bounded ownership-transfer channels early avoids retrofitting shared locks later. Replacing the scheduler invalidates scheduling proofs, never ordinary source or ABI. Hard-control profiles must also isolate or bound shared-cache, memory-bus, interconnect, and interrupt interference.

## Concerns & Design Space

- **Capability-gated resource access.** No budget means no effect, audited like any capability.
- **Per-component budgets & accounting.** Every instance ([[component_model]]) is billable, answering "what is this spending."
- **Heterogeneous compute.** CPU, NPU, GPU, and DPU are all isolated, budgeted engines ([[driver_model]]), metering agent inference identically to CPU ([[agents_as_principals]]).
- **Deadline & realtime-ish scheduling.** `realtime_audio` and `interactive_ui` need tight latency without universal hard-RT guarantees.
- **Capability-controlled parking.** Built on [notifications](../../spec/execution/notifications.md) (signal, wait, signal-and-wait with remembered signals); libraries own predicates and queues, and peer lifecycle links stay explicit.
- **Side-channel isolation class.** Each domain declares an `IsolationClass` (`baseline → flush → partition → exclusive`, [[kernel_architecture]]). On context switch, the scheduler flushes caches leaving hardened domains (PRIME+PROBE) and flushes branch predictors entering them (Spectre-v2), skipping flushes for `baseline↔baseline`. For `partition` and `exclusive`, it schedules on whole physical cores (due to SMT L1/predictor sharing) plus L3 partitioning. Raising above `baseline` (statically or per-span) requires a capability and fails admission if missing rather than downgrading silently.
- **Priority inversion.** Model inheritance or donation explicitly instead of discovering it in production.
- **Backpressure propagation.** Saturated downstream budgets return typed signals upstream ([[error_model_and_recovery]], [[ipc_and_service_invocation]]).
- **Task storage is provider custody, not task-handle identity.** `Task<T>` is a linear lifecycle claim; runtimes like `ArenaTaskPool` provision fixed stacks from `StackPlan`s via `start` or `try_start`, while supervisors hold Task claims without owning stacks.
- **Memory pressure & OOM policy.** Negotiate reclaim from declared shrinkable caches instead of killing processes blindly.
- **Energy & thermal accounting.** Attribute and surface energy and thermal spend per component ([[power_management]], [[observability_and_introspection]]).
- **Fairness across tenants.** Hierarchical budgets stop one tenant starving another ([[component_model]]).
- **Nested budgets.** Parents carve attenuated slices for children — recursive providers ([[capability_model]]) applied to resources.
- **Abuse prevention.** Components cannot widen their own budgets; only brokers mint or grow them ([[capability_lifecycle]]).
- **Zero value.** A zero executor domain inherits its parent's envelope, and a zero reservation means best-effort (shape 3), so zero `ResourceIntent` runs under sensible defaults ([[omega_substrate]]).

## Key Questions

- Where do deadlines originate, and who may claim `realtime_audio`?
- Accelerators (NPU/GPU/DPU) multiplex queues like NICs ([[networking]], [[driver_model]]); can they even be preempted cleanly?

## Omega Leverage

- Resource budgets are ordinary capabilities plus domains (`Storage::Writable` + budget) ([Omega Chapter 19: Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- `reaches` lists reachable services (`Storage`, `Network`, devices), each gated at runtime by its budget.
- Component `state` graphs expose structured scheduling state, not just runnable bits.
- Omega models logical fuel and conserved arena capacities; Cathedral owns runtime shares, accounting, reservations, and deadline policy (with hard deadlines requiring target WCET evidence).

## Open Questions

- **Execution profile implementation.** Semantics are settled (fixed WCSU stacks, timer preemption, explicit safe points, `suspend`/`block` ceilings); implementation remains for context switch, `StackLease`, fuel metering, fixed-work checks, and response reports.
- **The proof relationship.** This scheduler supplies fairness, wake, placement, and timing premises for Omega's progress theorems, while race freedom holds under any scheduler. Future hard real-time builds on the partitioned multicore profile above.
- Can budgets prove realtime deadlines, or stay runtime best-effort?
- How should shared global energy and thermal budgets arbitrate fairly under contention?

## Related
- [[capability_model]] — resource rights are capabilities in the same graph.
- [[component_model]] — the instance as the unit of budget and accounting.
- [[power_management]] — energy, thermal, and wakefulness as governed resources.
- [[observability_and_introspection]] — resource use as a queryable surface.
