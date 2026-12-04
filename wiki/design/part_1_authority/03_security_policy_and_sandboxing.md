# Chapter 03: Security Policy & Sandboxing

> Sandboxing is not a feature to add. It is what the capability model already produces. This chapter owns the policies that ceiling the authority graph.

## The Legacy Model

On legacy systems, isolation is a stack of afterthoughts bolted onto ambient uid power. A process starts with most of its user's authority, and then seccomp, AppArmor, SELinux, namespaces, cgroups, and entitlements try to claw it back. None of those layers sees the others, and none can answer the real questions per permission: why does this app have the camera, who granted it, can it store or pass it on, can it run in the background, and can it pair that access with the network? Photo-read plus network is far riskier than either alone, yet legacy engines do not reason over pairs.

## The Cathedral Model

Sandboxing comes for free from [[capability_model]]: a component holding no capability has no power, so the default is already isolated. Policy is therefore a set of **ceilings** over an already minimal, visible authority graph — bounding which capabilities a principal may hold, store, or delegate, which services it may reach, and which providers may back them.

The hard case is **dangerous combinations** such as `Read<Photo>` ∧ `Network`. You could imagine writing formal conjunction rules:

```omega
// A ceiling can forbid a conjunction even when each grant alone is allowed.
deny Principal::App when
    holds Capability<Read<Photo>> and
    reaches service Network;
```

Cathedral rejects that approach. Deciding danger by formula fails because intent is not in the capability set. Instead, Cathedral handles conjunctions with containment, judged real grants, and LLM-advised legibility (see "The decided mechanism").

Every surface — apps, services, drivers, secrets, clipboard, screenshots, audio, camera, storage, hardware, and IPC — obeys the same ceilings. There is no separate "sandbox engine," and no ambient power left to claw back.

### The decided mechanism

A formal policy engine for "dangerous combination" solves the wrong problem. "Dangerous" depends on intent: `Read<Photo>` ∧ `Network` describes both a photo-backup app and spyware, and no rule can tell them apart because human purpose is not in the graph (the same limit as "proof cannot prove non-malicious."). Formulaic rules either break good apps or miss novel attacks. Cathedral enforces conjunction ceilings three ways instead:

- **Default containment defuses combinations without guessing.** Apps receive the capability types they request, but inside a Matrix those resolve to synthetic or contained resources by default (virtual realms in [[filesystem_as_database]]; Blank and Curated tiers in [[human_permission_ux]]). "Photos" points to a blank or curated realm and "the network" is contained. Because holding a type does not mean reaching real data, `Read<Photo>` plus `Network` is harmless until real resources are punched through, while the app runs normally and cannot easily tell it is contained.
- **Real hole-punches are per-resource, gestural, and judged.** Granting a contained `Read<Photo>` type is separate from punching a hole to your actual photo library. Real access is minted one resource at a time by user gesture (a picker for a file, an explicit allow for a network peer), so holding both real grants happens only deliberately.
- **An LLM-advised human judges "is this real combination sketchy?".** When a real grant would complete a risky pair, the legibility agent ([[human_permission_ux]]) flags it in context ("a calculator is asking for real photos and real outbound network; that is suspicious"). The flag is advisory; the human decides.

A tiny hard-block floor remains only for never-legitimate pairs (such as global keystroke capture ∧ unconstrained network without a gesture). Because everything else stays contained by default, even a bad call has a small blast radius.

The exfiltration rule — "do not co-locate real-sensitive-read ∧ real-unconstrained-egress in one principal" — still holds (and explains why the browser is a Matrix with network and no real local files in [[networking]]). Enforcement happens at handoff and containment, not at use; runtime deny-at-use by provenance is deferred information-flow control ([[data_model_and_privacy]]). The real challenge is legibility UX ([[human_permission_ux]]), not a rule engine.

### A proof can lift a specific conjunction ceiling

While intent is unprovable, a concrete data-flow property — "does any photo-derived value reach a network sink?" — *is* provable. A cooperative Omega app can carry a proof that the flow is absent, lifting that specific ceiling so it holds real `Read<Photo>` ∧ `network` at zero runtime cost. This is static, opt-in information-flow control (stronger than runtime `Secret<T>` taint in [[data_model_and_privacy]]): prove the channel closed or stay contained.

Proof composes across IPC between proven components via reach-ceiling composition, stopping only at the first unproven or foreign node. Because reach ceilings compose downward, a sender proving "photo-data exits only via channel C" plus a receiver subtree whose ceiling excludes `Network` yields an end-to-end proof across any number of hops. "Share photos over IPC to a component that writes them to disk" is provably safe when that subtree cannot reach the network. Delegating `Read<Photo>` itself is different: passing authority rather than data is governed by "may-pass-onward" on the authority graph.

### Chains proof cannot reach

When data crosses into an unproven component (app A writes files to X; app B reads X and has network), no single proof spans the gap. Because the OS owns the capability graph, it still sees the structure for free and surfaces it ("A puts your files where B, who has the network, can read them"). The legibility agent scans for likely chains, the human decides, and boundary containment limits the damage. Proof handles intra-graph flows, human+LLM judgment handles cross-boundary intent, and containment backs both.

### The mediating Matrix: generic by default, dangerous in proportion to what it forwards

A Matrix hosts children and mediates their capability requests (forward, synthesize, or deny). Two facts govern its safety:

First, a generic data-driven mediator is not over-privileged. An instance holds only what its parent delegated at spawn, so blast radius matches delegated grants, not code generality — refuting the worry that "a configurable default Matrix would need every capability". One small, audited mediator parameterized by config plus attenuated delegation handles the common case. Cathedral never compiles custom sandboxes to host code at runtime; specialized Matrices ship tight AOT artifacts at package/update time, and bespoke Matrices (like debuggers) declare their own manifests.

Second, a Matrix's risk scales with the real authority it forwards. A synthesizing Matrix handing out blank realms and fake networks is a low-value target; a thin pass-through Matrix forwarding all your real grants is a high-value one. Keep the mediator small and audited, synthesize whenever possible, and attenuate anything forwarded — the danger is never "a Matrix" itself, only "a thin forwarding Matrix in the path of everything."

Hosts choose how to fulfill child requests: auto-grant a contained resource, show a picker, synthesize fakes (Real, Curated, Blank in [[human_permission_ux]]), or escalate upward. A picker is just one strategy, not a special OS surface. Outside resources flow down through normal delegation chains, attenuated or refused at each host.

### A Matrix is an object owning its world-realm

Because every object is content plus children ([[filesystem_as_database]]), a Matrix is an app owning a folder. Its content is the stock mediator by hash; its children are the world's state — typed boot-manifest config (resident set, triggers, apps and grants), system overlay, hosted app instances with their own nested state, and accreted grants. Browsing a Matrix in the file browser simply browses that tree. At boot, the mediator reads its manifest, spawns its resident set, and mediates requests — letting worlds nest to any depth.

Creating a world instantiates a template closure (right-click, New World, pick a preset). The fresh realm references stock system objects by hash (`refcount++`, zero bytes copied) and allocates only overridden entries, costing roughly one manifest object; deleting it is refcount-GC. Per-component settings live as typed config objects under each instance ([[configuration_and_policy]]), never tags on executables or dotfile siblings, and configuring never forks shared content-addressed code ([[component_model]]). Shipping the realm's closure produces a portable world.

## Concerns & Design Space

- **Ambient-authority elimination.** Any remaining ambient surface (clock, network, root filesystem, device tree) breaks the entire sandbox model.
- **The six per-permission questions.** Every grant must answer: why held, who granted it, may it be stored, may it be passed on, may it run in the background, and may it combine with other grants.
- **Dangerous combinations.** Risks live in pairs (photo-read + network, mic + background, location + storage), so ceilings must inspect the whole graph.
- **Effect and boundary ceilings.** Policy also bounds which boundary services (`Storage`, `Network`, devices) a component can reach and which providers may back them ([[driver_model]]).
- **Secrets, clipboard, capture, media devices.** All are ordinary capabilities under the same lifecycle, never special cases ([[secrets_and_keys]], [[capability_lifecycle]]).
- **Inter-app communication.** Because IPC transfers capabilities, policy must govern what an app can hand to peers ([[ipc_and_service_invocation]]).
- **Containers are synthetic realms.** Handing an app virtual realm roots ([[filesystem_as_database]]) plus scoped grants replaces namespaces, cgroups, and seccomp with one default primitive.
- **Transparent sandboxing.** Because every OS observation routes through host providers, a sealed sandbox is undetectable to trusted-toolchain code. Only raw CPU instructions in foreign binaries require hardware trapping ([[kernel_architecture]]), while system-access confinement holds for all languages.
- **Policy introspection & revocation UX.** Unreadable policies and unpredictable revocations fail in practice ([[human_permission_ux]], [[observability_and_introspection]]).
- **Auditing.** Every grant, denial, and conjunction check lands in the provenance log ([[audit_compliance_provenance]]).
- **Zero value.** A zeroed policy is an empty ceiling set on a principal holding nothing (shape 1 in [[omega_substrate]]) — deny-all by default.

## Key Questions

- Can the OS answer why / who / stored? / passable? / background? / combinable? for every permission an app holds?
- How does revocation UX explain consequences ("this will break X") before a human confirms?

## Omega Leverage

- Ceilings directly constrain Omega's inferred authority-flow reports ([[capability_model]]).
- Effect ceilings bound reachable services independently of specific object grants.
- Boundary-provider ceilings block unapproved drivers from satisfying device requirements.
- Conjunction checking over held grants goes beyond per-unit static checks and lives in Cathedral's runtime graph and legibility layer.

## Open Questions

- Are conjunction rules global, per-publisher, per-org, or per-data-class ([[data_model_and_privacy]]), and who wins on conflict?
- Can "no dangerous combination is reachable" be proved statically in general, or only checked on the runtime graph?
- How do policy ceilings version and migrate when an app update changes its authority footprint ([[updates_and_hot_swap]])?
- For native binaries executing raw instructions (`rdtsc`, `cpuid`), is full sandbox transparency impossible without hardware trapping or virtualization ([[kernel_architecture]])?

## Related
- [[capability_model]] — policy is ceilings over this graph.
- [[data_model_and_privacy]] — data classes the combination rules range over.
- [[human_permission_ux]] — how ceilings and revocation are shown to humans.
- [[observability_and_introspection]] — reading policy and authority back.
