# Speculative: Future Browser Design

> **Status: SPECULATIVE.** Forward-looking notes, not committed design. Captures a 2026-06-15 discussion on what "the browser" becomes on a capability-first OS. Touches [[web_integration]], [[compatibility_and_legacy]], [[updates_and_hot_swap]], [[capability_model]], and Omega's `design_briefs/verified_gated_ml_optimizer.md`.

## The reframe: decompose the browser, don't replace it

Today's web browser bundles six separate jobs by historical accident:

| What the browser does | On Cathedral |
|---|---|
| Sandbox untrusted code | dissolves into confinement (the OS) |
| Capability-confine (camera/mic prompts) | dissolves into the capability model |
| Ephemeral, zero-install, run-by-reference | an OS *lifecycle* pattern |
| Cross-OS portability | *universality*, the hard remainder |
| Document / hypertext model | *declarative content* |
| Frictionless zero-trust-decision delivery | a *web-tier capability default* |

Cathedral absorbs isolation and permission prompts into the OS. "Kill the browser" misses the point — the browser splits apart. Its sandbox disappears, leaving four real problems (portability, a content model, ephemeral launch, frictionless safety) served by two thin shells over OS primitives: a **content viewer** and a **program host**.

## The artifact: Omega IR, tiered fidelity

A web artifact is **Omega IR**: a frozen, content-addressed, capability-declaring program rather than HTML+JS+WASM soup. It runs at two fidelity tiers:

- **Capable host (Cathedral).** Compile the IR to native code and run it as a walled child of a sandbox host (the "browser" acts as the recursive gatekeeper, [[capability_model]]), with capabilities granted up front at native speed.
- **Legacy host (today's browsers, vestigial future OSes).** Lower the IR to WASM and run it inside the browser sandbox. Permissions are coarser (manifest mapped to sandbox grants), giving the "works on vestigial OSes" tier.

One artifact, two tiers: capability requirements stay readable everywhere and enforced as tightly as the host allows. Rather than inventing another doomed bytecode like JVM applets, Flash, or Silverlight, we ride WASM on legacy hosts and compile Omega IR directly on Cathedral.

## Why native tabs are fast (not slow)

A native tab only pays for isolation when crossing a boundary, which is rare. Hardware MMU translation runs at full speed through the TLB. A good gatekeeper grants capabilities up front (a framebuffer handle, a network handle) and stays off the hot path so the tab runs directly at native speed.

Native tabs beat traditional browsers because they skip JS parsing, JIT warmup, and DOM overhead. Boundary cost only hurts syscalls-per-pixel loops, which tabs do not do. PCC is unnecessary here: hardware isolation plus capability checks already contain untrusted code. PCC is only for letting foreign code run un-walled inside the core, which tabs never need.

## Content vs. code: keep the commons declarative

Durable content stays declarative typed data rendered by a standard viewer, never locked inside a custom app. Most of today's web is already app soup, so "ship a program" is no step backward — but anything meant to stay searchable, archivable, accessible, and readable in 200 years must stay declarative, because programs die with their platform while declarative formats survive. Letting code swallow content broke web accessibility, indexing, and speed. Cathedral splits them into declarative content plus capability-confined program islands, leaving the web cleaner rather than dead.

## Frictionless + safe: the web-tier default

The web's magic is zero trust prompts: click, run, close, no installer. Cathedral keeps that with a near-empty **web-tier default capability set**. By default a web artifact gets display plus sandboxed compute and nothing ambient (no files, no network beyond its origin, no devices), escalating to camera or storage only through a user picker.

## 200-year durability

Durability comes from a frozen, formally specified, content-addressed core IR. Native binaries die with their CPU ISA; a specified IR can be re-implemented on any future machine. Freeze the core IR as a permanent commons: apps stay ephemeral while the format and data last. This is the same "freeze a small core, evolve above it" rule used for the bootstrap and TCB.

## Profile-guided artifact replacement (it falls out of hot-swap)

Because the IR stays around as re-compilable source, later builds can feed an exported workload profile into AOT compilation. Cathedral never JIT-compiles IR inside a running component; every update goes through normal validation, admission, and quiescence ([[updates_and_hot_swap]]):

1. ship a baseline prebuilt artifact;
2. record hot paths and input profiles (the scheduler and observability already see them);
3. pass an authorized profile into an external/package rebuild;
4. verify and admit the new immutable binary;
5. hot-swap the running component through normal replacement.

This improves on V8 and HotSpot in three ways. Retaining the IR makes re-optimization possible at all. Swapping in a re-optimized build is a trivial identity hot-swap (same data layout, no state migration). And hot-swap replaces speculative deopt: each build is proved equivalent (faster, identical behavior), so profile drift just swaps the whole component instead of sprinkling speculative guards at every call site. Caching builds by `(IR hash + profile)` lets the OS accumulate fast versions of popular artifacts over time.

Constraints: swaps happen only at quiescent points (between messages or explicit suspension points, never mid-instruction on a timer tick) and only for long-lived hot components (`remaining runtime × speedup > recompile cost`). Determinism and the TCB stay untouched because re-optimization changes speed, never behavior.

## Non-goals and limits

- **You don't kill the global web.** Network effects and the cross-OS commons matter; ride HTTP and WASM as the best host, and run legacy web pages in the sandbox/legacy-box ([[compatibility_and_legacy]]).
- **Keep it ungated.** Running unsigned artifacts must stay allowed, or you recreate the app-store gatekeeper the web escaped.
- **Legacy tier is coarse.** Legacy hosts map manifests to coarse sandbox permissions rather than fine Cathedral capabilities — best-effort, like WASM today.

## Open questions

- **Where to freeze the core IR.** Too low couples to hardware; too high pushes heavy codegen onto load time.
- **The portable capability-manifest format.** Express "this program needs these capabilities" so Cathedral enforces it natively, a 2026 browser maps it to sandbox permissions, and a 2226 host still parses it — the serialized-capability gap ([[distributed_boundary]]) in web form.
- **The content/code boundary.** Where declarative content ends and confined program islands begin.
- **Optimized-build cache privacy.** Sharing `(IR + profile)` builds across users leaks usage profiles; keep them local or aggregate carefully.

## Related
- [[web_integration]] — current-web integration (origin-as-principal, WebView); this doc is the long-term sibling.
- [[compatibility_and_legacy]] — sandbox-to-VM ladder for the legacy web.
- [[updates_and_hot_swap]] — hot-swap machinery used for profile-guided replacement.
- [[capability_model]] — recursive-provider / sandbox-host gatekeeper pattern.
