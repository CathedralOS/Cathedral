# Chapter 07: Sessions & Login

> How a human becomes an authenticated principal holding a session, where credentials live, and how authentication unseals the user's realm.

## The Legacy Model

Legacy login creates an ambient session: authenticate once and every process runs with your full `uid` authority. "logged in" is just an untyped permission bundle attached to a process tree, so logout kills processes instead of ending a bounded lease. User data is readable on disk the moment the account exists, gated by file permissions rather than cryptographic sealing.

## The Cathedral Model

Initial login authorizes access to **sealed** data and binds a bounded, revocable session to the user's principal. The storage/crypto provider keeps key custody and grants authorized realm access, never raw key bytes. Returning to a locked session is separate: its realm need not have been sealed, and unlocking need not mint new storage grants. Session locking, execution suspension, and explicit realm locking are independent under the [session-lock contract](../../spec/human_surface/compositor_and_seat.md#session-locking).

"User," "account," "login," and "corporate single-sign-on" are policy inside a swappable login program. A Matrix is an ordinary program hosting children, not a kernel category. Authorized storage unlock and seat binding handle initial login regardless of whether authentication uses a local password or corporate identity provider.

## The decided mechanism

### Realm unlocking is a general primitive, not a login feature

`unseal(realm, credential-operation) → authorized realm-access capability` serves three callers uniformly:

- the **boot login program**, unsealing the top-level realm before root binds the seat to the Matrix;
- any **app or shell opening a sealed sub-realm** (such as a protected vault) in place, with no seat rebind; and
- a **nested login**, unlocking a realm for a child program.

The Matrix reads plaintext only through authorized storage operations, never raw encryption keys; the [accepted matrix authority boundary](../../spec/execution/components_and_matrices.md) leaves key custody and the full sealing protocol to the storage/crypto provider.

Initial login combines realm unlock and seat binding; in-place vault unlock skips seat rebinding; unlocking an existing session skips storage unlock.

### The login program is a confined sibling-broker, never the Matrix's host

Login runs as a **transient, confined broker** holding only `Capability<VerifyCredential>` and, briefly, the seat:

1. Root lends the seat to the broker to authenticate.
2. The broker runs its chosen policy (local password, corporate VPN, cloud IdP) and returns an authorization to unseal one realm — never holding the realm key.
3. Root tells the storage/crypto provider to unseal the realm and spawns the Matrix as a direct child of root with the realm-access capability.
4. Root reclaims the seat, binds it to the Matrix, and the broker exits.

The Matrix is a sibling of the broker, not its child. Hosting the Matrix would leave the login program inside the session's trusted base seeing all input and output forever. Making the Matrix a child of root makes "The broker holds no user authority" structural and provable from its reach ceiling.

That confinement makes swappable or corporate login programs safe — a bad broker can only fail to authenticate, never exfiltrate the realm. Two anti-phishing rules back it up:

- **Local credential entry uses root's secure-entry modality** ([[windowing_and_compositor]]), so even a malicious broker learns only "authenticated / not," never the raw password.
- **Remote authentication** runs in a contained webview to the identity provider, keeping broker risk browser-equivalent.

### The session is a seat-bound lease

A session is a leased delegate of the identity-world principal, scoped to a seat for a bounded window — not a new identity kind. Its initial bundle is minimal: realm root, seat routing, and user identity (not "everything the user can do."). Apps started inside it earn narrower grants by gesture ([[human_permission_ux]]). A **personal** session gets the full realm root; a **work** session gets the realm root intersected with the organization's ceiling ([[multi_user_and_org_control]]).

### Sealing, and the fallback without sealing hardware

Realms default to strong envelope encryption: one random data key wrapped under N credentials (passphrase, biometric, disclosed escrow, backup key) and bound to measured-good boot ([[secrets_and_keys]], [[boot_and_trust_chain]]). A tampered boot leaves the realm sealed, and the secure element verifies credentials directly so they never pass through the broker. "Any one of N" is standard key-wrapping.

"Forgot my password" uses a pre-provisioned, disclosed, user-or-host-held escrow (other devices, guardians, or opt-in cloud/org recovery), never an OS backdoor; high-security realms opt out ([[secrets_and_keys]]).

Without sealing hardware, a passphrase KDF keeps the realm encrypted, but boot-binding disappears and the OS marks the session unattestable visibly.

### Compositing is a seat-bind, not a separate right

No "compositing" subsystem gets handed out. The trusted root compositor grants each Matrix a surface and routed input (the bound seat). "Full-screen" just means the parent's full region; parents subdivide regions for children identically for windowed apps and full-screen Matrices ([[windowing_and_compositor]]).

### Locking does not imply suspension or realm sealing

The enclosing owner gates interactive access and arranges an unlock UI without keeping the initial login broker alive. Session policy separately chooses continued execution, throttling, or suspension, without automatically revoking realm access or wiping keys.

Owner-controlled suspension applies to any program's owned subtree, not just a Matrix. Children split their parent's budget, and resuming lifts only that gate without clearing independent ancestor/child suspensions, resetting accounting, or replacing grants. Ordinary task parking is distinct, and independent services continue already-submitted work under their own budgets ([execution rule](../../spec/resources/execution_budgets.md#owner-controlled-subtree-suspension)).

Explicit storage locking is a separate provider operation with its own key-custody contract. Neither screen locking nor suspension proves cryptographic sealing, and logout/teardown stays separate from session locking.

### The login chooser sees only a minimal, opt-in unsealed label

To show a name and avatar while a realm is sealed, the user opts into exporting a minimal label to an unsealed sidecar — never realm read access. Lock screens likewise see only information authorized for them, even when storage stays unlocked.

### The granting structure: Matrices forward, root mints

A Matrix mediates each child request four ways: deny, synthesize (an indistinguishable contained fake), forward through a membrane, or forward whole. It declares only the real authority it forwards; synthesized fakes need no declaration. Specialized portable-world Matrices declare only their exact forwarded subset, while general Matrices hold a broader runtime envelope and attenuate per child. "Matrix" is a role, not a new primitive.

Forwarding stops where a trusted core resource owner mints authority directly against hardware: network flows, compositor surfaces/seats, scheduler budgets, storage realm roots (`unseal`), and device drivers. The **boot-root** ("root = the bare machine," [[identity_and_principals]]) holds the top of every origin with no manifest (its power is hardware-derived) and delegates the first slice to login. Requests walk up the host chain until a Matrix synthesizes them or a resource owner mints them against the metal.

## Concerns & Design Space

- **The session as a leased principal.** A leased delegate ([[capability_lifecycle]]) from which apps receive gesture-minted slices.
- **On-demand and nested sealing.** Any subtree can be a sealed realm opened via `unseal` on the trusted path without rebinding the seat, keeping credentials away from callers ([[secrets_and_keys]], [[filesystem_as_database]]).
- **Continuous and passwordless authentication.** Presence signals (proximity, OS-attested physical seat) renew the session lease, auto-locking when absent; high-stakes actions require **step-up** strong auth ([[human_permission_ux]]).
- **Multi-user and switching.** Switching users rebinds the seat to another identity-world; structural isolation prevents ambient sharing ([[multi_user_and_org_control]]).
- **Remote and federated login.** The OS brokers org/remote credentials so services get scoped auth — and optionally per-relationship identities — never passwords ([[wallet_and_credentials]], [[distributed_boundary]]).
- **Zero value.** A zeroed session is an unauthenticated pre-login principal holding no capabilities over a sealed realm ([[omega_substrate]]).

## Key Questions

- What sits in the initial session bundle? Only realm root (intersected with any org ceiling), seat routing, and identity; everything else is gesture-minted.
- What seals the realm key, and what happens without hardware? Credential operation plus boot measurement; without hardware, passphrase KDF encryption marked unattestable.
- Is a session a new principal kind or a lease? A seat-bound lease over the identity-world principal.
- How is "the broker holds no user authority" guaranteed? By sibling-broker structure, reach ceilings, and root secure-entry.

## Omega Leverage

- Sessions reuse principals ([[identity_and_principals]]), capabilities ([[capability_model]]), and leases ([[capability_lifecycle]]) with no new language feature.
- `Capability<VerifyCredential>` reuses [[secrets_and_keys]], sealing binds to [[boot_and_trust_chain]], and the broker's "no user authority" is a static reach-ceiling fact.
- Cathedral defines the credential and attestation protocols on top.

## Open Questions

- Beyond "Any one of N" wrapped keys, which K-of-M threshold scheme and first-pin guardian trust model should handle recovery?
- How do org-mandated re-authentication intervals and revocations reach a live session lease across a partition ([[distributed_boundary]])?

## Related
- [[identity_and_principals]] — a session is a leased delegate of the identity-world; root = the bare machine.
- [[secrets_and_keys]] — credentials as operations and realm-key sealing.
- [[capability_lifecycle]] — the session as a lease; continuous auth as renewal.
- [[multi_user_and_org_control]] — users as seated principals; the org ceiling-intersection.
- [[filesystem_as_database]] — the user realm the session unseals.
- [[boot_and_trust_chain]] — sealing to a measured boot; visible degradation without sealing hardware.
- [[windowing_and_compositor]] — the seat, the region grant, and secure-entry.
- [[human_permission_ux]] — minting down by gesture; step-up authentication.
