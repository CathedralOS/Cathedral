# Chapter 01: Debugging & Tracing

> Observe, pause, and step a live Cathedral component without per-breakpoint kernel round-trips, stopping the world, or ambient root. Everything here remains open to reconsideration.

## The Legacy Model

Legacy debuggers rely on `int3`, overwriting an instruction with a one-byte trap into the kernel. Every hit pays a full kernel round-trip: trap, context-switch to the debugger, check the condition, and resume. A conditional breakpoint ("stop when `id == 4071`") pays that round-trip on every iteration, making hot loops unusably slow. The model also rests on ambient authority: `ptrace` and root let one process inspect and rewrite another's memory based on identity rather than a held grant. Tracing tools (`strace`, `dtrace`) sit off to the side as unstructured, ephemeral text streams you cannot query or replay.

## The Cathedral Model

Cathedral rebuilds the stack from scratch. Breakpoint predicates compile and run in-process with no kernel round-trip on false hits, keeping conditional breakpoints and watchpoints fast. Deterministic replay, shared with [[testing_and_simulation]], brings time-travel debugging so you re-examine a bug instead of re-hunting it. Tracing emits durable, structured events into the same pipeline as observability ([[observability_and_introspection]]). Debugging also survives hot swaps, stepping across live migrations and versioned state while a component upgrades underneath.

Debugging itself requires a capability. Debugging component `X` requires `Capability<Debug<X>>`, granted, attenuated, leased, and revoked like any other capability, never ambient `ptrace`. Live introspection works without stopping the world; pausing is one mode, not the default.

## Debug authority is "become X": governed, not contained

```omega
// Debug authority is a held, attenuable value — not a uid check.
Capability<Debug<PaymentService>>      // full: pause, step, read AND write/inject
attenuate -> Capability<Observe<PaymentService::Events>>  // read-only trace, no write
```

Full `Debug<X>` is not "read X." It grants memory writes and code injection, which means arbitrary execution as X, so the debugger inherits every capability X holds. If X holds a network flow and a `Charge` capability, an injected predicate can exfiltrate data through X's network. No sandbox can prevent that because real debugging requires writes: setting variables, skipping frames, and patching live state. Cathedral therefore governs debug access instead of pretending to contain it.

- **Read-only is available, not the common case.** `Observe<X::Events>` is the safe, attenuated tier. Cathedral offers it, but most debugging requires writes, so the dangerous grant is the one that matters.
- **Consent at attach.** First attach triggers a permission gesture listing every capability the session will inherit (X's flows, secrets, and charge authority) using the standard permission UX ([[human_permission_ux]]). The user explicitly consents to "become X" with full visibility.
- **Visible risk.** Answering "How dangerous is `Debug<X>`?" is just asking "what does X hold?" Debugging a sandboxed component is cheap; debugging a network-and-secrets service is high-stakes, and the OS gates it like an irreversible action.
- **Hard ceiling.** Injected code still runs as X, bounded by X's own capability bundle and never above it.

## The fast path: evaluate the predicate in-process

The real bottleneck in a conditional breakpoint was never the trap itself; it was evaluating the condition in a separate debugger process. Every hot-loop iteration pays a cross-process round-trip even when the condition is false. Fleury's RAD Debugger spends about 2 s on 10 000 iterations. Moving the predicate into the target process eliminates that loop: escalate to the debugger once, only on a true hit. GDB's in-process agent and "fast tracepoints" already ship this, and `UDB` measures roughly a 1000× speedup.

Because Cathedral owns the loader and address space, it builds this in instead of hacking it together with `ptrace` and library injection. On a hit, the kernel reflects back into the same process to a small **debug agent** carrying only the debug capability's authority. The agent evaluates the predicate against the stopped thread and resumes locally. Two details keep it fast:

- **Continue without a second trap.** Restoring the original byte, single-stepping, and re-arming `int3` triggers a second kernel trap on every hit. Instead, the agent copies the displaced instruction into a small trampoline, relocates any instruction-pointer-relative operands, executes it out of line, and jumps back, cutting kernel entries in half.
- **Native vs. foreign predicates.** For Omega components, the toolchain compiles the predicate inline and type-checks it against the component's `data` fields. For foreign binaries, the agent interprets platform-independent bytecode (like GDB), avoiding a per-platform compiler inside the target.

### Fleury's plea: "user-level `int3`", and the two costs inside it

Debugger authors ask OS designers for user-level `int3`: handle breakpoint traps inside the target process instead of bouncing through the kernel to a separate debugger on every hit. That request conflates two separate costs, only one of which an OS can remove:

- **The cross-process round-trip** is pure OS overhead: waking a separate debugger process and servicing its register reads. Cathedral eliminates it everywhere via the in-process agent.
- **The ring transition** is hardware. Stock x86 and ARM route breakpoint traps to ring 0 or EL1; no OS can deliver them straight to user mode. Only binary rewriting (patching in a branch) or a custom ISA with a user-mode exception vector removes the ring transition.

Cathedral removes the cross-process round-trip everywhere and removes the ring transition on a custom ISA. The matrix below breaks down each target.

## Trap-free breakpoints are an ISA-dominated story, not a pre-baked-probe one

A runtime breakpoint can land at any address long after compilation, so a compiler cannot pre-reserve probe slots everywhere. Trap-free breakpoints therefore rely on runtime in-place patching: overwrite the target instruction with a branch to a fresh trampoline holding the predicate and the relocated original instruction. Whether that patch is safe depends on the ISA, not the compiler. The compiler supplies **safe-patch metadata** (instruction boundaries, instruction-pointer-relative sites, relocations) rather than pre-baked probes.

Every row below shares the same baseline: the in-process agent eliminates the cross-process round-trip, evaluates the predicate locally, escalates only on a true hit, holds a debug capability, and runs the displaced instruction from a trampoline. Only the differences appear in the table.

| Target (ISA · code) | Trap-free runtime breakpoint? | Safe in-place single-instruction patch? | Kernel entry on hot/false path | Predicate lowered to | Default → trap-free path |
|---|---|---|---|---|---|
| x86 · Omega | Not by plain patch | No: a 5-byte `jmp` clobbers trailing bytes, and code may branch into the patch | One per hit (`int3` default); zero if recompiled or rewritten | Inlined native (toolchain codegen, type-checked vs `data`) | `int3`, in-process handled. Trap-free only via recompile-the-function-and-hot-swap, coarse pre-reserved slots, or dynamic binary instrumentation |
| x86 · Non-Omega | Only via heavy dynamic binary instrumentation | No: the same hazard, and no metadata, so variable-length x86 must be decoded | One per hit (`int3`) unless instrumented | Portable bytecode in the injected agent's virtual machine (GDB-style) | `int3` plus bytecode VM. Trap-free only via full dynamic binary instrumentation (relocate to a code cache) |
| ARM64 · Omega | Yes | Yes: fixed-width, atomic `NOP`↔`B`, architecturally blessed under concurrent execution | None (stays in EL0) | Inlined native; instruction-pointer-relative fixups known from metadata | In-place branch patch at runtime, no pre-reservation. `BRK` fallback only for an un-relocatable site |
| ARM64 · Non-Omega | Yes | Yes: fixed-width; instruction-pointer-relative fixup recovered by (easy) decode | None | Portable bytecode in the injected agent's virtual machine | In-place branch patch (decode-driven). `BRK` fallback for an un-relocatable site |
| Custom ISA · either | Yes, including the actual stop | Yes: fixed-width, with a reserved breakpoint encoding by design | None, ever | Inlined (Omega) / virtual machine (foreign) | User-mode breakpoint exception vector: literal user-level `int3`, zero ring transition |

Key takeaways:

- **ISA dominates, not Omega-ness.** ARM64 gives trap-free runtime breakpoints even to foreign code, while x86 denies them even to Omega code without recompile-and-swap or dynamic binary instrumentation. Fixed instruction width matters more than language provenance.
- **Omega adds two advantages.** Predicates compile to inline native code instead of interpreted bytecode, and the compiler hands over safe-patch metadata instead of forcing runtime decoding. On ARM64 that is a convenience; on x86 it makes coarse pre-reserved slots and recompile-and-swap possible.
- **Only a custom ISA eliminates the final kernel entry** (on a true stop) by routing breakpoint traps directly to a user-mode handler. On stock hardware, a true hit still takes one ring transition; trap-free rows remove it only from the false hot path.
- **On x86, the default is `int3` with in-process handling** (the OS-solvable half of Fleury's plea). Reaching trap-free on x86 requires recompiling the function with the predicate inlined and hot-swapping it, making it a hot-loop optimization rather than the default.
- **The "Omega" rows assume walled native code.** Raw in-place patching is forbidden inside the single address space (below), so those rows apply to walled or temporarily walled code.

### Native code in the SAS: checked instrumentation, never raw patches

Raw in-place patching writes arbitrary branches and trampolines into target memory, which the single address space forbids. The SAS stays safe only because every instruction admitted to it passes the checker; an unchecked trampoline would escape the entire address space with no MMU wall to stop it. SAS-native trap-free debugging therefore installs **checked instrumentation**: a recompiled, re-checked, hot-swapped function or a toolchain-generated, checker-verified patch, never raw bytes. Because the checker verifies the patch, it confines the instrumentation to the debugged component's references and capabilities, keeping `Capability<Debug<X>>` bounded to X instead of exposing the whole address space.

The cheap raw path (`int3`, hand-written trampolines) runs only behind a hardware wall, where injection can compromise only that isolated domain. Practically, debugging an app becomes a placement choice: temporarily wall it in an MMU domain for the session, use the cheap raw path, and re-admit it afterward. Slower walled execution is fine while debugging. Only the SAS core itself must pay for checked instrumentation per breakpoint, since it enforces the walls and cannot be walled. That is also where you want every instruction checked anyway, and proof caching keeps one-function re-checks cheap.

This adds to the SAS's running cost and informs the MMU→CHERI versus SAS-via-PCC trade-off ([[kernel_architecture]]): walled and CHERI systems get cheap in-place debugging for free, while a proof-isolated SAS must work to recover it.

## Stopping, snapshots, and swapping under a live system

Stopping a component stops its time, all-stop: a breakpoint halts every thread in the component, because freezing a single thread is rarely useful. Because the debugger hosts the component in a Matrix and owns its clock ([[time_and_clocks]]), "stopped" means virtual time does not advance. Any hot-swap requested while stopped stays pending until resume. When time resumes, the pending swap applies and breakpoints over changed code get the standard "binary changed, this breakpoint moved or is no longer active" re-bind or invalidation. If an abandoned debug session blocks a critical patch, the host never forces a swap through a freeze; it revokes the debug Matrix, tears down the session, and relaunches patched.

Consistent snapshots without stopping use a separate, best-effort mode. Live production introspection never freezes execution; it takes a best-effort Chandy–Lamport **consistent cut**. Each task snapshots at its next transition boundary while capturing in-flight channel messages, which is well-defined because Omega uses message passing over owned state with no shared mutable memory. Any task stuck in long IO or foreign code is flagged as a straggler rather than stalling the snapshot, keeping live inspection free of freeze stalls.

## Debugger as a Matrix

Replay, time travel, and fault injection share one mechanism: the debugger hosts the component in a Matrix and controls its clock, randomness, network, and inputs ([[testing_and_simulation]]). Replay feeds the recorded input stream; time travel ("what if time jumped,") and partition injection feed edited streams; adversarial testing feeds hostile ones. Debugger, replayer, and hostile simulator are the same recursive provider building a synthetic world. Recording stays cheap because Cathedral components are deterministic given their effects: you log only the bounded nondeterministic inputs (clock, randomness, message arrivals, scheduler interleavings), not full state. Production keeps a light structured trace always on, the debug grant arms full recording, and the simulator always records in full.

## Cross-version breakpoints: the OS supplies material, the debugger author builds the format

Breakpoints targeting the source state graph or `data` fields survive a hot swap by following stable field numbers from V1 to V2. A removed field flags its breakpoint; a restructuring migration (splitting or computing a field) carries a **debug projection** mapping V1 watchpoints onto V2. Turning this into a fast, versioned debug-info format is a debugger-author problem, not an OS deliverable. The OS exports the raw material (native IR, immutable historical schemas with stable field numbers, and checked conversion and replacement machines), leaving formats to tooling (study RAD Debugger's RDI, which dropped PDB and DWARF for speed and structure).

## Concerns & Design Space

- **Data / watchpoints.** Trigger on typed-state mutations over Omega `data` fields rather than raw memory addresses.
- **Structured durable tracing.** Emit trace events with numbered schemas and a durable codec into the observability pipeline so they remain queryable later ([[observability_and_introspection]]).
- **State-graph debugging.** Step the source state graph and inspect the lowered graph directly, answering "which state am I in, which transition fired" without reconstructing it from a stack.
- **Zero value.** A zero `Capability<Debug<X>>` is an inert null-object capability ([[omega_substrate]]). With no debug authority, pause, step, and read succeed as no-ops returning nothing rather than crashing or escalating, making least privilege the natural default.

## Key Questions

- Can a breakpoint predicate be sandboxed? No. Full `Debug<X>` is "become X": write and code injection running as X, bounded only by X's capabilities, uncontainable because debugging needs writes. Defenses are the attach-time consent gesture listing inherited capabilities, visible risk (what X holds), and `Observe<X::Events>` as the read-only tier.
- How is a consistent snapshot taken? Two modes: debugging uses all-stop by halting the Matrix's clock; live introspection takes a best-effort Chandy–Lamport cut across message boundaries, flagging stragglers instead of stalling.
- How does a breakpoint survive a version change? By following the migration's stable field correspondence, with a debug projection for restructured fields. Tooling builds the debug-info format (study RDI) from OS-exported IR, versioned schemas, and migrations.
- How much must replay record? Only the bounded nondeterministic input stream, not full state, since native components are deterministic given their effects. Production runs a light always-on trace, debug grants arm full recording, and the simulator records in full.
- What happens to a hot swap during a debug session? Stopped time holds the swap pending until resume, when breakpoints re-bind or invalidate. If an abandoned session blocks a critical patch, the host revokes the debug Matrix instead of forcing the swap.
- Is the last kernel entry removable? Not for trap-based breakpoints on stock hardware, where ring transitions are hardware-enforced. Trap-free hot paths use in-place patching: clean on ARM64, requiring DBI or recompile-and-swap on x86. Literal user-level `int3` with zero ring transitions even on a true stop requires a custom ISA.

## Omega Leverage

- Inspectable source and lowered state graphs ([Omega Chapter 4: States And Transitions](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_4_states_transitions.md)) make "where is execution, and why" a direct query.
- Capabilities as values make `Capability<Debug<X>>` an ordinary attenuable grant instead of a privileged syscall.
- Virtual time and deterministic state graphs make replay sound, with the debugger Matrix owning clock, randomness, network, and input.
- Historical schemas and checked replacements carry sessions across hot swaps and preserve cross-version breakpoints.
- What Omega likely must add: a sanctioned in-process probe form (compiled predicates with explicit effect and authority ceilings) plus safe-patch metadata (instruction boundaries, IP-relative sites). Native predicates inline; foreign predicates run as portable bytecode in the agent.

## Open Questions

- On x86, whether per-breakpoint recompile-and-hot-swap beats accepting one `int3` kernel entry on hot loops; no default yet.

## Related
- [[observability_and_introspection]] — tracing as durable structured events.
- [[testing_and_simulation]] — deterministic replay and the synthetic-world machinery.
- [[time_and_clocks]] — virtual time the debugger-as-Matrix owns.
- [[capability_model]] — debug as a held, governed capability.
- [[human_permission_ux]] — the attach-time consent gesture for "become X".
- [[updates_and_hot_swap]] — debugging across a live swap.
