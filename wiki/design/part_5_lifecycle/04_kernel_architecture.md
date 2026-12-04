# Chapter 04: Kernel Architecture

The accepted [program isolation contract](../../spec/execution/isolation.md)
supersedes the earlier SAS/PCC direction. Programs use hardware-separated address
spaces on current targets. PCC-based sharing is off the roadmap; revisiting it
would require future CHERI hardware and a separately specified compartment model.

> The privileged core is the smallest trusted base that can enforce Cathedral's components, capabilities, and updates.

Under the accepted [enforcement/orchestration boundary](../../spec/execution/updates.md#enforcement-and-orchestration),
platform services and component owners orchestrate updates, loading,
transaction recovery, and reporting. Kernel mechanisms enforce admission,
execution, mappings, authority, and authentic observations. Installing a
replacement never requires live kernel adoption; the kernel can defer activation
to a later boot. This supersedes earlier notes that assigned whole update or
transaction subsystems to the kernel. Moving a service out of the kernel does
not by itself remove it from the TCB.

## The Legacy Model

Monolithic kernels fuse everything privileged (drivers, filesystems, network stacks, schedulers) into one address space where any bug is a total compromise. Microkernels split that out into servers but pay in IPC overhead and complexity, and in practice still grow a fat trusted base. Hybrids inherit both sets of problems. Across all of them, hardware rings and address spaces draw the privileged line, and history—not design—decides "what must actually be trusted, and what can crash or be replaced without killing the system?"

## The Cathedral Model

The privileged core is the smallest trusted base that supports components, capabilities, and updates—not the cleanest-sounding diagram. We do not pick an architecture for aesthetics ("microkernel sounds clean"). We ask, for each piece of the system: what must be trusted, what can restart, what can upgrade, what can be proven, and what can crash without killing the system? Today that isolation boundary is hardware address-space separation backed by explicit authority and lifetime contracts.

### The wall separates independent programs

Applications, matrices, and platform providers run in hardware-separated address
spaces; being OS-supplied or written in Omega does not exempt a program.
Explicit shared mappings provide IPC without merging protection domains. The
kernel enforces those boundaries and stays trusted; splitting its modules in the
source tree does not turn them into independent userspace programs.

### The core is trusted, not contained

The privileged core builds the protection boundaries and stays inside the
trusted base. Keep it small and auditable, with proofs where supported and
explicit hardware assumptions. Apps, matrices, providers, and drivers do not
earn trust from their package origin or language. Neither this design nor the
accepted isolation contract claims the current core has a complete
machine-checked proof.

## Historical design space

This section records earlier reasoning, not current admission policy. The
accepted isolation contract supersedes PCC-based SAS, the aspirational
proof-sharing ceiling, and language-isolated OS components. CHERI performance
and assurance notes below are design hypotheses, not an implemented or accepted
compartment contract.

- **The important axis.** Trust, restartability, upgradability, provability, and crash isolation are evaluated per subsystem (drivers, FS, net, scheduler) rather than as one global verdict.
- **Single address space plus language isolation.** Zero-copy IPC and frictionless hot swap, conditioned on proved Omega. The boundary-provider set becomes much of the TCB ([[omega_substrate]]).
- **SAS safety is proof or a capability-ISA.** Cheap calls and proof dependence are two sides of one coin.
  - A single address space buys near-zero "syscalls". Calling an OS service becomes a plain function call: no trap, no ring switch, no TLB flush. Singularity measured roughly 100× over a traditional syscall because there is no MMU boundary to cross.
  - That is why memory safety inside the SAS must come from elsewhere: either PCC checking pointer accesses in software or a CHERI-style capability-ISA where the CPU checks unforgeable hardware bounds on every dereference. CHERI is real; ARM Morello shipped in 2022.
  - CHERI gives both—shared-address-space cheap calls and hardware-enforced isolation without PCC—turning the performance story from a bet into a hardware guarantee. Without it, the SAS rests on software proof.
  - That proof dependence stays localized. App-to-app and app-to-OS isolation uses the MMU (apps are hardware-walled, below), so a checker or PCC bug can never leak one app's memory to another; it could only dent isolation inside the core.
  - Proof is therefore a performance bet over an MMU-safe baseline inside the OS core. If it fails, cross-core calls fall back to IPC cost—a slower capability microkernel, never a safety break.
- **The case against SAS-via-PCC, and the lean toward MMU then CHERI.** As chapters matured, the SAS-on-software-proof bet kept accumulating costs, making CHERI the more grounded path.
  - The costs: recompile-and-hot-swap for live changes, proof-aware foreign boundaries, and debugging. You cannot patch raw bytes (`int3`, trampolines) into the SAS without breaking its rule that only checked code enters, so instrumentation must be checker-verified or the component temporarily walled ([[debugging_and_tracing]]).
  - Scheduler fairness is not one of those costs. Cathedral's timer can preempt native code at any instruction; only structured cancellation and migration latency depend on declared semantic safe points ([[scheduler_and_resources]]).
  - PCC for a real systems language has been built essentially zero times. Necula-style PCC proved narrow type safety on small programs, while CompCert and seL4 do whole-program expert verification rather than modular proofs carried by arbitrary shipped binaries. SAS-via-PCC bets on inventing the unprecedented.
  - CHERI delivers memory safety and compartment crossings cheaper than an MMU, in hardware, with no PCC. Morello shipped in 2022 and CHERIoT covers embedded. A compartment switch still costs more than an ideal SAS plain call, and it bets on capability silicon reaching target hardware—a hardware-availability bet on something real, not a research bet on something unprecedented.
  - The lean: MMU-by-default plus CHERI-where-available is the realistic shipping architecture, with SAS-via-PCC as an aspirational ceiling kept only because the MMU fallback stays safe.
- **Shrinking the compiler in the TCB.** Because SAS isolation rests on proof, the compiler enters the TCB: a miscompile breaks every boundary at once with no MMU backstop. The answer is the same shrink-and-bottom-out move used elsewhere: a hand-audited bootstrap seed so no Thompson trusting-trust binary hides in the lineage; a small proof-checking kernel that re-checks compiled artifacts; and a verified Omega-to-machine translation checked by that kernel, CompCert or CakeML style. Trust bottoms out at a tiny, legible **{seed, checker, specs, hardware}**—never zero, since a system cannot prove its own foundation (Gödel) and proofs only show code meets its spec, not that the spec is right, but small enough to audit by hand. Once Omega self-hosts, this becomes canon; until then, the Rust compiler relies on the differential oracle ([Omega: Cathedral alignment](https://github.com/CathedralOS/Omega/blob/main/wiki/drafts/reference/cathedral_alignment.md)).
- **One first-party checker.** Inside `{seed, checker, specs, hardware}`, the checker is Omega's own bootstrap proof checker, with no third-party tooling. One trust anchor re-checks everything: compiled-code certs (Thompson-resistance), verification certs (inductive proofs), and library proofs (a native `Proofs.lock`-style lockfile). Auditing that single verified-to-machine-code checker is the irreducible human cost, and `cake_lpr`—a SAT checker verified to machine code—shows it is practical.
- **The spec is the soft underbelly.** A proof shows code meets its spec, never that the spec is right; intent cannot be formalized. Keep specs small, legible, and tested so human review gets its best shot, and never sell "proven" as "correct". Certification says "proven against spec S", not "correct". Empirically, failures cluster here: roughly 96% of real zero-knowledge soundness bugs are spec or encoding errors, not proof-checker bugs.
- **Proof is a gradient.** Verification is not all-or-nothing. Every component rides the free floor: memory safety always, bounds and totality cheaply. Deep functional proofs are opt-in for load-bearing code. "Designed to be verified" means code can be verified and the critical parts are, not that everything is proven. Safety is proven unconditionally; liveness rides the trusted scheduler's fairness ([[scheduler_and_resources]]). The bottleneck is authoring proofs, not checking them—the LLM-authoring bet in Omega's `totality_and_bounded_computation.md`.
- **Side channels are parity, not a SAS penalty.** SAS does not worsen microarchitectural leakage. The MMU never stopped side channels (Spectre and Meltdown cross it anyway). SAS drops page-table isolation only between mutually trusting core components while untrusted code stays hardware-walled and unmapped from the core, leaving exposure on par with any OS—arguably better against Meltdown. Proof adds no edge here because proofs are architectural and side channels are microarchitectural. The default is baseline hardware mitigations everywhere plus constant-time crypto backed by the CPU's data-independent-timing guarantee (ARM DIT, Intel DOITM) in the hardware TCB.
- **Isolation classes for hardened domains.** Beyond the default, a domain declares an **`IsolationClass`** on the total-order ladder `baseline → flush → partition → exclusive`. It is an OS-defined `data` value set on a component or raised per span by an ownership-scoped guard, gated by capability at spawn, and metered. The core enforces it ([[scheduler_and_resources]]). Context switches flush caches on outgoing hardened domains and flush predictors before incoming ones to curb temporal leaks. Placement curbs spatial leaks at physical-core granularity (since SMT siblings share L1 and predictors): `exclusive` owns the core, while `partition` co-locates only trusted work and partitions L3. The component declares what it needs; the core enforces the cage.
- **Hardware isolation for app code and for drivers.** Any code not compiled and proved by Omega—most user apps in any language—is untrusted at the instruction level. The MMU, separate address spaces, and instruction traps isolate it, while capabilities confine its system access ([[security_policy_and_sandboxing]]). Drivers follow the same rule by design: user-mode components, contained rather than trusted, so a bad driver corrupts only its own device ([[driver_model]]). Because DMA bypasses the CPU's MMU, Cathedral requires an **IOMMU** as the hardware floor.
- **An LLM-era policy option: only checkable code runs.** A stricter policy rejects foreign binaries outright. That turns the hardware wall into optional defense-in-depth and drops compat-box and SFI complexity. LLMs make generating compliant binaries cheap, letting Omega gain traction before foreign-language compilers catch up—trading a smaller initial ecosystem for stronger coherence and security.
- **What stays privileged.** The minimal core likely owns only: capability enforcement; address-space and extent management (including IOMMU mappings and MMIO register views); loading immutable admitted executables; scheduling primitives; interrupt-entry registration and the external-root ledger; provider admission and selection; and the hardware root-of-trust handoff. There is no general executable-memory or JIT authority. Checked assembly implements the hardware seam while plan and capability contracts keep every operation attributable ([[hardware_foundation_profile]], [[driver_model]], [[boot_and_trust_chain]]).
- **Code injection and control-flow integrity are separate concerns.** The admitted-artifact loader blocks raw bytes from becoming host code. In checked Omega, return integrity comes from memory safety and compiler-owned, non-addressable stack control state, with WCSU proving fixed stack capacity. Indirect calls and tail calls still require sealed, requirement-compatible entry descriptors, while admitted opaque providers must preserve their call/state exits or stay isolated. Independent machine-code transfer checks and CET/PAC/shadow-stack hardening are later PCC/TCB assurance layers, not Omega language or timer prerequisites ([[hardware_foundation_profile]]).
- **Restartable subsystems.** Everything outside the minimal core should be a restartable, upgradable component—including most code monolithic kernels keep privileged.
- **Minimal trusted broker: route tickets, never hold authority.** Unavoidable middlemen (network demux, observability and audit queries, service-activator routing) stay small enough for the TCB by routing capability tickets they cannot redeem. A `{slot, generation}` ticket redeems only in the target's arena, so the broker holds no authority and revocation stays a generation bump in the target. Rules for every broker:
  - Name the one irreducible trusted invariant and prove only that. For demux: each flow reaches the right inbox and never cross-delivers.
  - Keep classification and routing trusted, but push processing to untrusted endpoints. Each world runs its own TCP stack.
  - Inspect headers, never payloads. Seal payloads so the broker sits outside the confidentiality TCB.
  - Never let trusted routing depend on an untrusted driver.
  - Use hardware steering (per-world NIC queues, SR-IOV) to shrink the software broker toward zero.

  The smell test: a broker that asks "am I allowed?" holds power, which is wrong. One that only routes what it is handed does not. If a broker needs a standing capability, the core is missing a primitive—add the primitive instead of fattening the broker.
- **Options on the table.** Monolithic, microkernel, hybrid, exokernel-ish, library-OS-ish, Theseus-style SAS, capability kernel, hypervisor-first—held as candidates, not commitments, until target hardware and workloads narrow the choice.

## Key Questions

- What is the irreducible privileged core—the set whose compromise is fatal—and how small can we make it?
- The accepted program isolation contract settles the isolation baseline; any future CHERI compartment design is separate work.
- How much of a classic kernel can become restartable components without giving up needed performance?
- Is a hypervisor-first base worth it for running a legacy box ([[compatibility_and_legacy]]) safely alongside the native system?

## Omega Leverage

- **Language checking** catches internal bugs but does not replace hardware isolation. Earlier language-isolation notes argued that ownership, borrowing, and effect/authority checking could supply MMU-like isolation ([Omega Chapter 19: Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- **The boundary-provider set is much of the TCB.** Omega's boundary registry makes the trusted base enumerable: registered providers are what you must trust, and the build report lists them.
- **`reaches` + authority-flow ceilings** bound and audit even privileged components, so "privileged" does not mean "unbounded."
- **The hardware foundation** separates inert addresses, extent authority, layout/access plans, checked instructions, entry roots, and external loans, cutting off C's "number equals power" escape ([[hardware_foundation_profile]]).
- **Replaceable providers** ([Omega Chapter 14: Versioned Data](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data)) let core subsystems upgrade in place once Cathedral validates their closed graph, resource provision, entry accounting, and state-exit policy. Existing as a package or machine never makes something a swap point.

## Open Questions

- How small can the irreducible {seed, checker, specs, hardware} base inside the proved core get, and who audits it? TCB minimization answers miscompilation and `IsolationClass` answers side channels (parity plus opt-in flush and placement), leaving this small human-audited base. Drivers sit outside it, confined by hardware rather than trusted by language ([[driver_model]]).
- Where is the empirical performance crossover? SAS wins inside the proved core (potentially by multiples on IPC-heavy, service-mesh, and OS-service workloads), matches Linux at the untrusted-app seam, and matches or trails on compute-bound code until the optimizer matures—accelerated by Omega's higher ceiling and verified-LLM-optimization loop (the verified gated ML optimizer brief). The open question is how seam-dominated a real desktop workload is.
- Does the architecture choice even resolve before the target platform is fixed, or should it wait until then ([[vision_and_non_goals]])?

## Related
- [[omega_substrate]] — the isolation guarantees the architecture rests on.
- [[component_model]] — what becomes a restartable component vs. privileged core.
- [[driver_model]] — the hardest case for the trusted/untrusted boundary.
- [[updates_and_hot_swap]] — upgrading even the core in place.
- [[memory_and_persistence]] — address-space and memory management ownership.
- [[boot_and_trust_chain]] — how the privileged core is brought up and measured.
