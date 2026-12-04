# Chapter 03: Compatibility & Legacy Execution

> How Cathedral runs software built for other OSes without letting legacy compatibility quietly become the platform.

## The Legacy Model

Every new OS faces heavy pressure to "just run Linux apps." A Linux binary brings far more than a handful of syscalls. It brings an entire world model: ambient authority (uid and root), a global mutable filesystem, `fork`/`exec` processes, signals, `/proc`, and the assumption that any path is reachable. Systems that build Linux compatibility natively (WSL1, microkernels with a Linux personality) get colonized by it: running those apps faithfully forces the host to honor the very ambient-authority model Cathedral exists to reject.

## The Cathedral Model

Cathedral takes a deliberate **stance** on legacy software instead of letting defaults creep in. Native apps use Cathedral's model; legacy apps run inside an isolated compatibility box. A legacy box is a sandboxed tenant under the component and capability models ([[security_policy_and_sandboxing]], [[component_model]]), never a privileged peer. It translates a legacy app's ambient expectations into a finite set of granted capabilities; anything not granted is absent. Software that demands root (installers, init systems, package managers, whole distro images) gets authority over a synthetic system realm ([[filesystem_as_database]]): it rules a fabricated world with zero real root. Its privileged writes hit its overlay, and its real reach stops at the box's granted capabilities. The legacy contract never leaks out to native apps.

### The decided mechanism

The options below are not separate architectures; they sit on one dial measuring how much of the foreign world the box fakes. The default is a **light sandbox** that runs the binary directly and fakes only what it touches: a scratch filesystem by default, exposing real folders only when granted through the standard picker-as-authority UX ([[human_permission_ux]]), plus a scoped network capability. That covers CLI tools, servers, and many GUI apps. When an app needs exotic syscalls, direct devices, or specific kernel features, it turns the same dial up to a **full VM** that fakes an entire kernel. Either way, the rule holds: ambient inside, capability-bounded outside. The guest rules its synthetic world while reaching only the capabilities the box holds.

No special subsystem is needed. A legacy box applies the recursive-provider and synthetic-device pattern ([[capability_model]], [[driver_model]]) to a foreign OS: an ordinary confined component with a capability manifest serves a fake filesystem, network, and devices to its guest. The box is a bridge, not a permanent home. Cheap LLM-assisted porting and reverse engineering move apps onto native Cathedral over time.

## Concerns & Design Space

Each stance trades isolation against adoption:

- **No legacy compatibility.** Cleanest model, hardest adoption; everything is rewritten natively.
- **Linux syscall compatibility.** Broadest app catalog, highest colonization risk if done natively because it imports the ambient world model.
- **WASM-like app target.** Capability-friendly sandbox aligned with Cathedral's authority model, but requires porting.
- **Browser-first / web app model.** Uses the web as the runtime ([[web_integration]]): large catalog and capability-shaped surface.
- **VM / container compatibility.** Cathedral already provides container isolation natively (a synthetic realm plus scoped capabilities, [[filesystem_as_database]]), leaving only foreign ABI emulation inside the box. Isolation is strong, though the guest stays coarse and opaque in the authority graph unless the box attributes internal accesses.
- **Remote app streaming.** Run the legacy app elsewhere and render it on Cathedral: maximum isolation, network-dependent.
- **A compatibility subsystem.** Run a legacy personality inside an isolated box as an ordinary sandboxed Cathedral component.

Across every option, the rule stays the same: isolate the legacy box, enumerate its capabilities, and keep Cathedral's native contract intact.

- **Zero value.** A zero capability set is the safest legal box ([[omega_substrate]]). With nothing granted, the guest's synthetic root touches no real resource and every privileged write lands harmlessly in its overlay. Every real authority arrives through an explicit grant, never ambiently.

## Key Questions

- Where does the dial's knee sit? Compatibility spans a continuum from light sandbox to full VM; the open tuning point is how much a light sandbox fakes before escalating to a full VM.
- How does the authority bridge work? Present an enumerated set of held capabilities inside the box as the ambient world legacy code expects.
- How visible is a legacy box in the authority graph? One opaque node, or can the box attribute its internal accesses?

## Omega Leverage

- Reach and boundaries make the compatibility box a `boundary` provider with a compiler-checked service-reach ceiling.
- Capabilities as values give the box only its granted authority and nothing ambient, even while emulating an ambient API inside.
- The component and sandboxing models host the box as an ordinary isolated tenant.
- Omega or Cathedral may need an **authority-shim** layer that maps a frozen legacy syscall surface onto held capabilities without leaking ambient authority.

## Open Questions

- How faithfully the box must emulate Linux semantics. Authority leakage is not in question, since the box's outward reach is its enumerated capability set (ambient inside, capability-bounded outside). Behavioral fidelity is an emulation-quality trade-off, and the required bar stays open.
- Whether the web app model ([[web_integration]]) makes a native Linux personality unnecessary, letting Cathedral decline it altogether.

## Related
- [[vision_and_non_goals]] — the non-goal: Cathedral is not a Unix.
- [[web_integration]] — the web as a compatibility / runtime target.
- [[component_model]] — the legacy box as an ordinary component.
- [[security_policy_and_sandboxing]] — isolating the box.
- [[governance_and_extension_boundaries]] — where legacy fits the extension story.
