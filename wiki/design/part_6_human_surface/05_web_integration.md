# Chapter 05: Web Integration

> Where Cathedral targets a browser-class device, the web is the largest existing app surface. The strong move is to make web origins into principals in the capability system.

## The Legacy Model

Legacy OSes treat the browser as one opaque, maximally trusted app and the web as a parallel universe with its own bolted-on security model. Same-origin isolation, web permissions, passkeys, service workers, and browser storage form a capable security system, yet it stays trapped inside the browser—invisible to the OS and poorly duplicated when a web app is "installed". WebViews embedded inside native apps reintroduce classic confused-deputy bugs. The OS cannot inspect what a web origin holds, safely grant it native authority, or show the user one coherent view across web and native apps.

## The Cathedral Model

Cathedral unifies the two models: every web origin is a principal in the OS capability system. `https://app.example.com` holds capabilities just like a native app, component, or device ([[identity_and_principals]], [[capability_model]]). The OS recognizes the browser's same-origin boundary as a principal boundary, and routes web permissions through the same human gestures as native grants ([[human_permission_ux]]). That collapses duplicate security models into one authority graph and turns "what can this origin do?" into an ordinary query.

One early choice shapes the architecture. Web apps can be **first-class** (origins act as full installable principals holding native capabilities under the same [[security_policy_and_sandboxing]] ceilings as native code), **second-class** (running with a narrower capability menu), or **isolated legacy** (the browser sits inside a compatibility sandbox like other legacy runtimes in [[compatibility_and_legacy]]). Cathedral targets first-class web apps while keeping isolated legacy as the fallback.

### The decided direction (deferred: web is late-stage)

Web integration reuses machinery designed elsewhere, so its overall shape is clear even though the full mechanics wait until the native stack exists.

Origins become first-class through nesting: born low, promoted on install. Each origin starts as a nested principal inside the browser Matrix (the recursive sub-principal pattern from [[identity_and_principals]]). A newly visited origin is **born-low**: ephemeral and nearly empty, with web reach but no native authority—cheap because nested Matrices are cheap ([[networking]]). Installing an origin is a deliberate user act that **promotes** it to its own Matrix, where OS gestures can grant it attenuated native capabilities just like a native app. Every origin is a principal, casual browsing stays cheap, and extra weight arrives only on promotion—settling first-class, second-class, and the long tail in one move.

An origin's identity is its key: its TLS certificate identity on the legacy web or its pinned key natively, matching [[networking]]. That turns "How is an origin authenticated" into the same deferred first-pin problem in [network_trust_fabric](../../speculation/network_trust_fabric.md).

One authority graph yields one revocation surface, and web permissions become OS gestures. Because origins live in the same graph, web and native grants appear as identical edges in the Warden and legibility UI and revoke the same way. Native browsing replaces the browser's internal permission prompts with OS pickers and action-confirm dialogs, while legacy browsers keep their old permission UI contained inside their sandbox ([[compatibility_and_legacy]]). File System Access maps to the OS file picker; passkeys expose WebAuthn as an origin-bound use-not-read capability ([[secrets_and_keys]]).

The WebView confused deputy dies by nesting. An embedded WebView runs as a child Matrix holding only its own attenuated capabilities, never its host's, so host authority cannot leak in ambiently and identity never propagates through intermediaries ([[identity_and_principals]]).

What remains deferred is small and explicit: first-pin origin authentication sits with network security, the legacy web runs sandboxed with near-zero native coverage at launch, and WebGPU/WebCodecs wait on the deferred GPU stack.

## Concerns & Design Space

- **Origin as principal.** Same-origin identity maps to an OS principal, placing web grants directly in the unified authority graph.
- **Browser as app runtime / WebView security.** Embedded WebViews stay isolated so each origin keeps its own principal identity instead of borrowing its host's.
- **Permissions mapping.** Web permission requests go through [[human_permission_ux]] so web and native grants look and revoke identically.
- **Passkeys.** WebAuthn credentials are OS-managed capabilities bound to the origin principal ([[secrets_and_keys]]).
- **Filesystem access.** The File System Access API uses the OS picker to mint the same narrow file capabilities as native apps.
- **Web app installation & service workers.** Installed web apps register as principals; background service workers run as leased, consented background tasks.
- **Notifications & media DRM.** Routed through the same compositor and media boundaries as native apps ([[windowing_and_compositor]], [[media_and_graphics]]).
- **WebGPU / WebCodecs.** Bridged through native media capabilities and their device services.
- **Sandboxing & native capability bridge.** A typed bridge ensures origins gain native authority only through held capabilities, never ambiently.

## Key Questions

- Should web apps be first-class, second-class, or isolated legacy, and what fallback applies if first-class proves too costly for the first device?
- How does same-origin identity map to an OS principal, and how does authentication work across TLS and [[naming_and_discovery]]?
- How do web permissions and native capabilities share one revocation surface?
- How do we prevent an embedded WebView from acting as a confused deputy for its host app?

## Omega Leverage

- An origin is simply another principal holding capabilities plus domains in the same authority graph ([capabilities chapter](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- The native bridge is a boundary provider: crossing it requires a held capability and appears in the authority-flow report.
- Web messages cross boundaries using numbered wire schemas and codecs ([wire protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)).
- Origin-scoped authority uses [domains](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_8_domains.md) for attenuation.
- Omega does not model HTTP or TLS origins; mapping origin identity onto principals is Cathedral's bridge work on top of the capability model.

## Open Questions

- Can the OS permission model fully replace the browser's internal model, or must both stay reconciled? The plan replaces it for native browsing while keeping the legacy model sandboxed, with mechanics deferred.
- Does making every origin a principal scale to the long tail of one-off sites, or should only installed and granted origins become principals? The plan uses cheap born-low nested principals for every visit and promotes on install.

## Related
- [[identity_and_principals]] — origins as principals.
- [[capability_model]] — origins holding capabilities in the authority graph.
- [[security_policy_and_sandboxing]] — ceilings over web and native alike.
- [[human_permission_ux]] — web permissions mapped to the OS grant gestures.
- [[compatibility_and_legacy]] — the browser as an isolated legacy runtime fallback.
