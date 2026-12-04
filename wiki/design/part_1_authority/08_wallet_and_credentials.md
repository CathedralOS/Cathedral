# Chapter 08: Wallet & Verifiable Credentials

> The user-facing face of the credential model: the things you hold and present, payment, identity, passkeys, tickets, keys, modeled as scoped operations over sealed secrets, disclosed minimally and unlinkably.

## The Legacy Model

Today's credentials leak and overshare by default. Reused passwords cascade across breaches; proving you are over twenty-one exposes your entire driver's license; payment cards hand reusable numbers to every merchant; and one shared email or account lets services link you everywhere. Passkeys, mobile IDs, and secure-element wallets fix pieces, but stay bolted onto OSes as vendor silos instead of native scoped operations.

## The Cathedral Model

A wallet item is a **held credential**: an operation-capability over a sealed, hardware-backed secret ([[secrets_and_keys]]). You never hand over bytes; you present a minimal proof built on three rules:

- **Operation, not bytes.** Signing a challenge, presenting an ID, or paying executes inside hardware. Keys, card numbers, and documents stay sealed; verifiers receive only proofs.
- **Minimal disclosure.** Presentations prove only the needed predicate (over twenty-one, valid ticket, spending cap) via selective disclosure or predicate proofs — capability attenuation ([[capability_lifecycle]]) applied to identity claims.
- **Unlinkable per-relationship identity.** Each relying party sees a fresh pseudonymous principal by default ([[identity_and_principals]]), blocking cross-service correlation. The gesture chooses between "a new pseudonym" and "your stable identity for X", and warns when a verifier refuses unlinkability ("this verifier requires a stable identity; you will be correlatable here.").

The disclosure ladder runs from operation-not-bytes → selective attribute disclosure → zero-knowledge predicates with unlinkability. How far commodity secure elements reach is open (see Key Questions).

Wallet attestation is deliberately different from machine attestation Cathedral refuses elsewhere: presenting a minimal claim you chose on your trusted path empowers you; remote parties attesting your machine state against your will disempowers the owner ([[security_policy_and_sandboxing]]). Cathedral provides the first and refuses the second.

Every presentation runs on the compositor's trusted path ([[human_permission_ux]], [[windowing_and_compositor]]): you approve exactly what is disclosed, and apps see only the resulting proof.

## The decided mechanism

The wallet is simply the **Warden** ([[secrets_and_keys]]) holding credentials — and "Warden" is an interface, not a privileged program.

Any component implementing the operation-not-bytes contract (`sign`, `decrypt`, `present`, `attenuate`) is a Warden, differing only by backing store: **hardware-backed** (root Warden over the secure element), **software-backed** (per-Matrix realm keys), **synthesized** (sandbox fakes), or **remote HSM**. This is tier-2 frozen interface, open implementation ([[governance_and_extension_boundaries]]). The root Warden is not blessed; it simply holds the secure-element device capability like any driver ([[driver_model]]) and swaps normally. Children talk to whichever Warden their host forwarded (real hardware keys, directly after grant so the Matrix stays off the hot path) or synthesized (contained fakes).

Cathedral holds and presents credentials; ecosystem issuers (governments, banks, venues) issue them. Because the issuer's signature travels with each credential, verification works offline.

Agents hold operation-caps (`Capability<Credential::Present(scope)>`, `Payment::Authorize(limit, payee)`), never raw keys, making credential exfiltration impossible even under full prompt injection ([[agents_as_principals]]). Effect stays bounded by attenuation plus either a **WYSIWYS gesture** ("present your ID to X?") or a leased spending ceiling (a virtual card).

## Concerns & Design Space

- **Credential as operation-capability.** Payments, IDs, passkeys, tickets, and keys are all scoped operations over sealed hardware secrets ([[secrets_and_keys]]).
- **Minimal disclosure.** Verifiable credentials and predicate/ZK proofs expose only the requested fact.
- **Unlinkable per-relationship identity.** Distinct pseudonyms per verifier by default; stable cross-service identity is opt-in ([[identity_and_principals]]).
- **Payment as a scoped operation.** Tokenized amount- and payee-bound operations prevent merchant replay.
- **Issuer, holder, verifier.** Three distinct principals; issuer signatures allow offline checks, and revocation uses graph and revocation lists ([[capability_lifecycle]]).
- **The good-versus-bad attestation line.** User-controlled claim presentation is built in; remote machine-state gatekeeping is declined ([[security_policy_and_sandboxing]]).
- **Presentation on the trusted path.** Consent cannot be spoofed, and callers see only the approved proof ([[human_permission_ux]]).
- **Offline presentation.** Carried issuer signatures verify without contacting the issuer.
- **Recovery and rotation.** Lose-device recovery works without a backdoor, and per-relationship keys rotate cleanly ([[secrets_and_keys]], [[identity_and_principals]]).
- **Cross-device sync.** Wallets sync as sealed content-addressed state ([[filesystem_as_database]]); hardware keys stay per-device or re-provision, never sync in the clear.
- **Zero value.** A zero credential fails safe (shape 4 in [[omega_substrate]]): presenting it produces an invalid proof verifiers reject.

## Key Questions

- Which predicate and ZK proofs fit on commodity secure elements? [zk_credential_primitives](../../speculation/zk_credential_primitives.md) maps the algebraic Tier-A vs. zkVM Tier-B landscape beyond initial release.
- What is the OS's role relative to issuers? Hold and present; never issue.
- How do credentials recover without a backdoor? Reset-not-restore plus disclosed escrow from `secrets_and_keys`; wallet crypto stays parked with first-pin.
- Where does unlinkability break? At verifiers demanding a stable ID, surfaced in the gesture.

## Omega Leverage

- Credentials are capabilities plus domains (`Credential::Present`, `Payment::Authorize(limit, payee)`), so minimal disclosure is ordinary attenuation ([capabilities chapter](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Secure-element operations use the same boundary provider model as [[secrets_and_keys]].
- Numbered schemas and wire codecs carry versioned credentials and presentations ([wire protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)).
- Issuer, holder, and verifier are principals ([[identity_and_principals]]) linked by provenance edges; predicate-proof protocols live above Omega.

## Open Questions

- How should the gesture default between "a new pseudonym" and "your stable identity for X" without making stable logins clumsy?
- What is the minimum issuer trust root? Same cold-trust/first-pin problem as [[boot_and_trust_chain]].
- Can org-issued credentials avoid cross-context correlation? Yes: work presentations stay scoped to the work ceiling, so the org never sees personal contexts ([[multi_user_and_org_control]]).

## Related
- [[secrets_and_keys]] — the operation-not-bytes credential model the wallet is the user-facing face of.
- [[identity_and_principals]] — per-relationship pseudonymous principals and unlinkability.
- [[sessions_and_login]] — authentication as a credential operation, and federated login.
- [[human_permission_ux]] — disclosure approved on the trusted path.
- [[data_model_and_privacy]] — purpose and minimal disclosure.
- [[security_policy_and_sandboxing]] — the machine-state attestation Cathedral declines, versus user claim presentation.
- [[capability_lifecycle]] — attenuation, leasing, and revocation of credentials.
