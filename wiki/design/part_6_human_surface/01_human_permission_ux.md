# Chapter 01: Human Permission UX

> The hardest part of a capability OS is not the type system but the human gesture. This chapter owns how people mint, delegate, and revoke authority through interface actions they already understand.

## The Legacy Model

Mainstream permission UX is a tax bolted onto an ambient-authority OS. Either an app already has broad access (on the desktop, it can read any file the user can), or modal prompts ("App X wants to access your Photos") train users to click allow blindly. Prompts are vague, unattributed, easy to spoof, and grant whole categories ("all photos") instead of single objects ("this photo"). Revocation hides in settings panels nobody opens, and "what does this app currently have?" has no honest answer. The deepest failure is the file picker: the most important permission UI ever built, yet treated as a plain file chooser with its authority-granting role ignored.

## The Cathedral Model

Human gestures are the main way authority gets minted and delegated. In a capability OS, the file picker is not a dialog—it is an **authority mint**. When you pick `report.pdf`, the OS mints a narrow `Capability<File::Read("report.pdf")>` for that exact object and passes it to the requesting app. Nothing broader exists. The same pattern covers everyday actions:

- **Drag-and-drop.** Dragging an object delegates a capability for that object to the drop target.
- **Share sheet.** Picking a recipient delegates a one-shot capability for the shared payload.
- **"Open with".** Picking a handler mints a capability for that file and delegates it to that app.

Each gesture turns user intent into a narrow or attenuated capability for the exact object chosen ([[capability_lifecycle]] covers minting, delegation, and attenuation). There is no ambient grant and no blanket category. Prompts become rare and meaningful because everyday gestures carry most authority grants.

These gestures run on the compositor's trusted path ([[windowing_and_compositor]]), so apps cannot spoof the picker, the share target, or the caller identity.

### What the model actually fixes

Comparing permission systems gets muddy when separate axes are conflated:

| Axis | Windows (UAC) | macOS (TCC) | Cathedral |
|---|---|---|---|
| Un-spoofable surface | Strong (secure desktop) | Weak (system-drawn but occludable) | Strong, without a full takeover |
| Who initiates | The app | The app | The user's gesture; a prompt only when no gesture fits |
| Scope of the grant | Blanket administrator | A category ("all photos") | The one object named |
| Tied to user intent | No | No | Yes, the action is the grant |
| CLI inheritance | Elevate once, children inherit everything | `sudo`: once, then inherited | No ambient authority to inherit |

Two conclusions follow. First, a trusted path does not need Windows's screen-dimming takeover; it needs an OS-drawn surface the compositor keeps focused and unoccludable, reserving full takeovers for session events like login ([[sessions_and_login]]). Second, the app should not initiate most grants: the user's own gesture mints a scoped grant, and prompts appear only when no natural gesture fits.

### Synthetic grants: defeating permission coercion

Apps often coerce users ("no full photo access, no launch"). Cathedral removes that leverage by offering three fidelities for a request, with the third as the everyday "deny":

- **Real.** The actual objects.
- **Only what I pick.** A curated subset chosen via the picker.
- **Blank.** A real-looking empty realm ([[filesystem_as_database]]). When the app checks "do I have photos?" the OS says yes, the app boots, and it sees nothing.

Because Blank is the default deny, an app cannot tell "the user said no" from "the user has nothing," so blocking launch on a grant stops working. A hard deny—telling the app it lacks access—remains only as an advanced toggle for cooperative apps that should show a "grant access to enable X" prompt, not as a defense. One caveat: if a blank slot is writable, the app's saves land in its own overlay, so the UI must show the user where those files went.

### The world chooser

Because sandboxing is the default ([[security_policy_and_sandboxing]]), the UI is not an on/off switch but a choice of the app's **world**—a handful of slots, each at a chosen fidelity. Right-clicking an app and choosing "Run sandboxed…" exposes Files, System, Network, Devices, and Identity (each Real, Curated, Blank, or None) plus presets (Default, Locked down, Throwaway, Trusted). A live per-app panel shows what the app holds and uses right now, with one-click revoke and live fidelity flips backed by rebinding the app's resolution environment ([[filesystem_as_database]]). Throwaway (discard on exit), clone, and reset come free because a world is just capabilities, roots, and an overlay. Under the hood, a world is an object owning its realm, instantiated from a template closure, browsable in the file browser, and reclaimed by reference counting ([[security_policy_and_sandboxing]]). Everyday users only see the picker and prompts; the world chooser stays out of the way until wanted, and runs on the trusted path so an app cannot fake being sandboxed.

### Granting at the command line

A shell applies the same minting model in text. It runs as the user's session principal ([[sessions_and_login]]) with the user's authority, and typing a path is the gesture. When you run `cat ./report.pdf`, the shell resolves the path, mints `Capability<File::Read("report.pdf")>` for that file alone, and passes it to `cat`. Arguments are grants: `rm a.txt b.txt` gives `rm` delete capabilities for those two files and nothing else.

A spawned command receives only three things: capabilities for paths named on the command line, a scoped standing delegation to the current working directory, and whatever its manifest declares and policy allows (such as network access for a downloader). Nothing beyond the working directory is ambient. "It needs everything" means "the user can name anything they already hold," scoped to what they type; naming `/` passes the user's own realm root, never the system realm or another user's.

This closes the `sudo`/UAC inheritance hole. The shell holds broad authority as the user, but never hands it down wholesale: `rm a.txt` cannot also read photos. Touching the system realm takes a per-operation trusted-path mint for that specific object, not an elevated shell that every child inherits.

### Gesture mechanics: the picker's reach, drag, and the clipboard

**The picker.** Even opening the picker requires a capability. An app without a picker capability cannot summon it, and a narrowed capability ("pick an image") restricts selection to matching objects. On accept, the OS records the grant and returns a handle for later use—standard [[capability_lifecycle]] delegation. Because each pick mints a fresh per-use grant, an app using the picker holds zero standing file access, making least authority the path of least resistance. Over-asking only appears when an app requests standing or ambient access, where scarier prompts and visible manifests (a developer asking "why does this library want the network?") apply social and review pressure. The remaining hard problem is legibility: showing held authority clearly enough that users scrutinize it instead of clicking past. The picker also hides from screen capture by default, with an in-dialog toggle for recording tutorials. Revoking a picked grant bumps its generation so the next read fails with `CapabilityRevoked`, surfaced to the app as an ordinary IO error as if the file disappeared.

**Drag.** Dragging re-mints authority the source already holds. Mouse-down on an object creates a drag operation inside the source principal's arena, so no separate staging buffer exists and a crashing source cancels the drag automatically. The drag carries whatever grant the source derives and the target's manifest accepts: `Copy` by default (a new cell pointing to the same content-addressed body, leaving the original untouched), `Read` (shared live access), `Move` (copy plus the source dropping its cell), or `Write` (dropping into an editor). Ordinary replaceable apps like the desktop or file explorer mint this grant themselves by attenuating what they hold (`Folder::Read` → `File::Copy` for one file), never exceeding their own authority. The OS and compositor act only as courier and policy check: they draw the drag image, route the drop, and deliver the grant into the target's arena.

**Copy versus move.** Copy versus move expresses user intent, not filesystem layout. The old "same-drive = move, cross-drive = copy" rule existed only because move flipped a pointer while copy duplicated bytes. Content-addressing makes copy O(1)—just a new cell on a shared body—so the choice reduces to "does the source keep its cell?", chosen by modifier key or drop menu. Moving bytes across physical devices belongs to storage relocation, independent of the drag gesture.

**Across a Matrix boundary.** The enclosing owner re-mints any cross-boundary drag. A drag carries a resource handle (the grant) and a drag image. At a Matrix edge, the inner compositor clamps the cursor; from inside, the drag simply sits at the screen edge and the inner Matrix cannot detect or probe anything outside. Only the enclosing owner sees the edge hit with an active drag, checks its directional policy (`may_drag_in` and `may_drag_out` are independent, giving one-way rules for free), and—if allowed—mints a fresh drag in the adjacent frame with the same resource handle while handing off the drag image. Root closes its boundary (no drag between user and root); user-owned sub-Matrices set their own rules. Only file and realm-object capabilities cross boundaries; in-app drags like widget reordering stay inside the app.

**The clipboard.** The clipboard is a durable drag grant stored as a realm plus handle, never a RAM buffer. Because clipboard items outlive the source app, they live in a Matrix-owner realm holding content-addressed copy grants. Content-addressing makes copy O(1), and immutability gives a stable snapshot automatically: pasting still works if the source edits its cell, exits, or the machine reboots, because the handle pins the old body by refcount. Cross-Matrix propagation mirrors drag: a handle moves up the Matrix tree only if each owner opts in, each level controls sibling fan-out, and root controls cross-user visibility. Only the handle travels while the bytes sit once at the highest accepting backing, avoiding per-level copies. Per-entry retention follows the [storage deletion contract](../../spec/storage/deletion_and_erasure.md): a sensitive clipboard policy can request short-lived storage and explicit erasure, though `wipe`/`transient` labels alone guarantee neither cryptographic erasure nor absence from disk, and unsupported guarantees must fail rather than pretend. Ordinary copies follow normal history policy. Format conversion belongs to the pasting app, not a clipboard format-negotiation protocol. A network clipboard is just cross-machine serialized capability transfer with its usual partition caveats, deferred for now.

### Action-confirm: minting authority for an irreversible act

The picker names a passive resource. Irreversible actions—pay, send, delete, sign, wipe—need a separate gesture. Payments are the hardest case, so they serve as the worked example here; [[secrets_and_keys]] covers the credential side.

**One-shot and parameter-bound.** The gesture mints a one-shot, parameter-bound action capability. The app holds no standing power to spend. It asks ("charge $48 to Acme"), the OS renders the exact terms on the trusted path (one of the few cases that justifies a full compositor takeover, like login), and the user's confirm mints `Charge(≤$48, payee=Acme, once)`, redeemable once. It is picker-as-mint applied to a verb instead of a noun.

**WYSIWYS.** The OS mints the capability from what it rendered, not from the app's request. What-you-see-is-what-you-sign guarantees the displayed amount and payee match the minted capability, so an app cannot display "$48" and charge "$480". This applies the hardware-wallet "verify on the device's own screen" rule; without it, confirmation dialogs are theater.

**Friction scales with stakes.** A $5 purchase takes a tap. High-value or trust-changing acts—a large wire, "wipe this device", granting standing authority—escalate to re-authentication, a delay, or out-of-band confirmation, matching the staking tiers in [network_trust_fabric](../../speculation/network_trust_fabric.md).

**One signed chain for money.** Payment uses one continuous signed chain rather than a local grant plus a separate remote call. Confirming unlocks the [[secrets_and_keys]] Warden's on-device key, which signs a fresh cryptogram over `(amount, payee, nonce)` as the remote authorization request. The issuer checks fraud, authorizes and captures purchases in one step, and returns "approved" to the app. Signing `(payee, nonce)` prevents replaying or redirecting "$50 for X" into "$50 for Y". Retries deduplicate on the idempotency key; timeouts return `Unknown` ([[error_model_and_recovery]]), requiring a status check before retrying instead of blind resends.

**Auth, capture, settle.** This maps cleanly onto the output-commit pattern of [[transactions_and_consistency]]. Remote authorization is a scoped, expiring, attenuable capability held by the merchant: one-shot for a purchase, or bounded with incremental draws for hotels, fuel, and tips. Capture is its idempotent redemption up to the cap. Settlement is the banks' asynchronous netting—invisible to the app, whose view ends at "approved", after which the outbox commits and treats settlement as the downstream irreversible effect.

**Agents get a capped lease.** An autonomous agent cannot tap-confirm every purchase, so the human mints one leased, capped action capability ("≤ $50 per charge, ≤ $200 this session, this merchant")—mechanically a merchant-locked, revocable virtual card ([[agents_as_principals]]). Dependent bounds on the capability enforce the spend limit; service reach only controls which payment endpoint it can contact.

**Reversibility is a service, not a primitive.** One-shot push authorization is clean and final. Chargebacks and disputes are a separate adjudication layer; if Cathedral's payment ecosystem wants consumer protection, a dispute service runs over the ledger rather than pretending reversibility falls out of the capability primitive.

## Concerns & Design Space

- **The picker as a mint.** A trusted OS-drawn surface that returns a freshly minted, object-scoped capability without exposing the broader namespace to the app.
- **Drag/drop, share, open-with.** One underlying delegation primitive exposed through everyday gestures.
- **Revocation UI.** A discoverable panel answering "what does this app hold, from which gesture, and can I take it back?", read straight from the live authority graph ([[capability_model]]).
- **No blessed file manager.** The file browser is an ordinary replaceable app, not a special "it is the user" carve-out. It holds an enumerate bundle (including `private` only if granted) to list trees, while double-clicking mints a read capability to the preview pane or target app so the browser itself never reads files ambiently (matching [[filesystem_as_database]]'s enumerate/read/write split). Any replacement granted the same bundle works identically.
- **Legibility is the hard residual.** Raw authority graphs are hard for humans to read, and every permission system fails when users approve reflexively. Five levers help: roll capabilities into human nouns (Photos, Documents, money), emphasize observed use over static grants, highlight anomalies ("an app you haven't opened in months still holds your camera"), show revocation blast radius, and trace each grant to its originating gesture.
- **The legibility agent.** An ordinary, replaceable local app holding a read-only capability over the authority graph—never content or decryption keys. It is advisory, not enforcing, and may use an on-device LLM to explain "why is this risky?" at grant time. Anomaly surfacing must resist hostile apps trying to look benign.
- **App identity and anti-spoofing.** Every picker and prompt displays the real requesting principal ([[windowing_and_compositor]], [[identity_and_principals]]), stopping hostile apps from impersonating trusted ones.
- **Background-task consent.** Authority for unseen work (sync, background location) is a visible, renewable lease rather than a permanent grant.
- **Grants persist or lease by sensitivity.** Everyday grants persist in the app's realm—you do not re-pick your home folder on every launch—while sensitive devices (camera, microphone) use leases tied to active use, timers, or "while using." One-shot actions (payments, wipes) never persist and always go through action-confirm. The leasing model ([[capability_lifecycle]]) sets default persistence by sensitivity.
- **The assistive tier.** Screen readers and switch input hold the heaviest grant in the system: structure and input across everything, including grant prompts, plus named dispatch ([[windowing_and_compositor]]). Enrollment uses its own high-friction trusted-path flow, never a casual prompt. Its secure-entry carve-out (masked echo and focus position, never content) keeps accessibility working inside password fields.
- **Being watched is visible.** Every active observation grant (capture, structure, input, injection) shows an OS-chrome indicator no shell can hide—another view of the same live grants as the revocation panel ([[windowing_and_compositor]]).
- **Purpose at the gesture.** A grant can carry a declared purpose ([[data_model_and_privacy]]) so later use is checkable against why it was issued.
- **Least-surprise defaults.** When intent is ambiguous, mint the narrowest plausible capability and let the user widen it, never the reverse.
- **Synthetic grants vs. coercion.** "Blank" (a real-looking empty realm, [[filesystem_as_database]]) is the default deny, so coercive apps cannot distinguish denial from emptiness. Hard deny stays an advanced toggle for cooperative apps.
- **The world chooser.** Sandbox setup presented as fidelity slots (Real / Curated / Blank / None) plus a live per-app revoke panel. Throwaway, clone, and reset fall out of representing worlds as capabilities plus roots ([[security_policy_and_sandboxing]]).
- **The command line is a textual mint.** The shell runs as the session principal and turns named paths into scoped capabilities per command, eliminating elevate-once-inherit-everything holes ([[sessions_and_login]]).
- **Trusted path without takeover.** Unspoofability comes from an OS-drawn, unoccludable surface rather than dimming the whole screen; full takeover stays reserved for login and unlock ([[windowing_and_compositor]]).
- **Zero value.** The Blank grant is a grant's ZII zero value ([[omega_substrate]]): a valid capability over the canonical null realm rather than a hostile denial, so an app handed a zeroed grant boots and sees an empty world.

## Key Questions

- How should the revocation UI display delegation edges from the authority graph? The core pieces—noun rollups, observed use, anomaly alerts, revocation blast radius, originating gestures, and a local read-only legibility agent—are set in Concerns; the exact UI layout is deferred to implementation.
- How should background-task consent appear as a lease the user can inspect and cancel?
- At the command line, how does the shell balance working-directory delegation and declared command needs without per-file prompts while still scoping each child to its named arguments?

## Omega Leverage

- Picker, drop, and share results are capabilities plus domains minted by a trusted broker and delegated to apps, following Omega's broker/acquire pattern ([capabilities chapter](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Object scoping is attenuation to a narrower [domain](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_8_domains.md) (`Folder::Readable` → `File::Readable`).
- Background grants are leases bound to trusted time and user renewal.
- The revocation UI reads the same live authority graph as [[capability_model]], with no parallel bookkeeping.
- Omega does not specify the interaction layer; mapping human gestures to mints is Cathedral's design, bottoming out in standard delegation.

## Open Questions

- Can the picker become reliable enough that category-wide grants ("all photos") disappear, or do some workflows inherently need them?
- How much authority can gestures infer without prompting before users feel the OS acts behind their back?
- Is "Blank" the right default for pushy apps, and how should the UI surface files saved into a blank writable slot so users find them?
- How can the live world panel show an app's fidelities and active usage without overwhelming non-expert users?

## Related
- [[capability_model]] — the held authority these gestures mint and move.
- [[capability_lifecycle]] — minting, delegation, attenuation, revocation.
- [[security_policy_and_sandboxing]] — ceilings that bound what a gesture can grant.
- [[windowing_and_compositor]] — the trusted path the picker must run on.
- [[data_model_and_privacy]] — purpose carried alongside the granted capability.
