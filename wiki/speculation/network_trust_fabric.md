# Speculative: Network Trust Fabric

> **Status: SPECULATIVE.** Forward-looking vision, not committed design. Capabilities replace the submit-a-secret web (2026-06-19 panel). Defines the **Warden** (the OS capability wallet) and the trust, identity, and credential model under [future browser](future_browser.md). Sibling to [future_browser.md](future_browser.md) and [code_shipping_capability.md](code_shipping_capability.md).

## The core inversion

Today's web fuses three acts into one: to prove you may act, you send the secret itself to a party picked by a forgeable name string. Proof means surrender, to whoever wears the name — the root cause of phishing, credential theft, and server breaches.

We split proof, transmission, and naming: prove without sending secrets (redeem-don't-read), and bind trust to a pinned key instead of a typed string. "Submit a secret to a stranger" stops being an operation, and "who am I talking to" stops being a costume. Every web action (login, payment, age check, subscription) redeems a sealed capability locally, emitting a single-use proof or a revocable home-routed leash — never raw secret bytes.

## The layers

- **L0: principal is key, name is petname.** Every party is a hardware-rooted keypair (SPKI/SDSI's "the key is the principal"). Human names are local **petnames** over pinned keys — no global namespace, no CA, no DNS-as-truth. Phishing works because forgeable names resolve fresh every visit; removing global names closes spoofing for known peers, because a lookalike has a different key and is not in your Warden.
- **L1: authorization, not authentication.** Drop "identify, then look up rights." Every request carries a capability narrowed to audience, time, and scope, rooted in the user's sealed key. Servers stay stateless about accounts. Standing grants (like subscriptions) are live refs into the user's home arena, `Capability<Charge(≤$X, payee, lease)>`, revoked with a generation bump and visible in the user's authority graph. That makes "no secret submitted" apply to payments and disclosures too, and limits breach damage to the grant's caveats.
- **L2: redeem-don't-read, origin-bound (the no-submission spine).** Auth uses challenge-response signatures from a per-peer hardware-sealed key bound to the pinned principal — WebAuthn/passkeys generalized everywhere, with OPAQUE where a human factor is needed so breached servers hold nothing crackable. Only a scoped, one-time proof crosses the wire; secrets never leave the device. For paired peers, replay, cross-site reuse, MITM, and password dumps disappear because the sealed key refuses to sign for the wrong principal.
- **L3: consent on the compositor trusted path.** Approving sensitive redemptions happens on a compositor-owned prompt that pages cannot draw, spoof, or click. No web form ever asks for a secret, killing phishing forms and clickjacking by construction.
- **L4: custody as ciphertext-under-revocable-cap (the fenced exception, not the default).** When data must live remotely (offline docs, regulatory KYC), it travels as a self-confidential Tahoe-style cap: the server stores ciphertext, the holder narrows access, and plaintext decrypts only inside attested, audited code. Use this sparingly, since it shifts trust onto a TEE vendor, silicon side-channels, and auditors. Prefer L1 leashes and L2 proofs whenever possible.
- **L5: hardened-federation fallback at the legacy boundary.** Against non-Cathedral servers, fall back to the strongest deployable tools: passkeys, tokenized payments, TOFU key-pinning with petnames, refusing to type secrets into web pages, and mDL/VC predicate proofs. The OS owns the trusted path, pin store, petnames, and grant graph. Without L5, today's legacy web would collapse back to "POST the secret." L5 is the **adoption gradient** that delivers unilateral wins today.

## The Warden (the OS capability-wallet)

The Warden is an active OS agent, not a folder of viewable passwords. It keeps keys inside the secure element (usable for signing, never readable), stores petname-to-key pins, and persists **durable standing capabilities** in the filesystem-db. It signs challenges, mints narrowed leashes, and owns the trusted-path consent prompt — `ssh-agent + password-manager + Apple-Wallet + the consent dialog` fused, except you never view a secret; the Warden redeems it for you.

## Cookies die

Cookies are the worst capability: bearer, ambient, server-stateful, steal-to-impersonate tokens. Here:
- **The auth/session cookie** becomes a bound, revocable OS capability redeemed by signing. Nothing reusable sits on disk or crosses the wire, ending session hijack, CSRF, and session-store leaks.
- **The tracking cookie** disappears: per-peer pseudonymous keys leave no cross-site ID to correlate.
- **The preference cookie** stays local on the device.

## What needs both ends (deployment reality)

| Capability | Needs both ends? | Today |
|---|---|---|
| Warden; trusted-path consent; key-pinning; sandboxing fetched code | No (client-side) | Buildable now; pure unilateral wins |
| Phishing-resistant no-password login | Mostly no (rides WebAuthn/passkeys) | Works against servers that already speak passkeys |
| "Merchant never holds my card" | Mostly no (rides tokenization) | Degraded leash works against tokenized merchants |
| Full leash (arena-rooted, generation-revocable, attenuated) | Yes | Tokenization is the stand-in |
| Authorization-not-authentication (accountless) | Yes | Legacy servers have account models |
| CapTP cross-machine references; mutual stack attestation | Yes | Both ends must run arenas / be attestable |

Most user-facing gains (no passwords, no phishable forms, no card-on-file, unspoofable consent) work unilaterally or via existing standards; full capability purity waits on servers. Enterprise can deploy both ends right away because one org owns both gateway and devices. At legacy edges, the client must fail closed rather than silently falling back to sending a secret. The catch: legacy CA/DNS currently handles first-introduction (badly), and removing it leaves that gap open.

## The residual (load-bearing, not footnotes)

Four hard problems underlie everything above:

1. **First-introduction / first-pin, the keystone.** Every guarantee assumes you already pinned the right key, yet cold contact with a stranger has no clean replacement for CA/DNS. Pin an attacker as "bank" once and the trusted path serves the thief faithfully forever.
2. **The local sealed key is a single, silent, total point of compromise.** Because it anchors every relationship, a side-channel, fault-injection, or below-measurement firmware attack compromises everything silently.
3. **Recovery-without-a-backdoor is unsolved.** Deleting recoverable copies buys breach immunity, so recovery is **reset-not-restore**: enroll a new device through first-contact so peers issue fresh caps to the new key and revoke the old one. Bolting on escrow or social recovery brings back secret submission.
4. **Attestation must stay asymmetric.** Servers prove their code to you; symmetric attestation would hand every server the "attest your machine" weapon Cathedral refuses ([[wallet_and_credentials]], [[identity_and_principals]]).

So without overclaiming "no secret is ever submitted": steady-state Cathedral-to-Cathedral pairs transmit no bearer secrets, while first-pin and recovery stay the core open problems.

## Sample flows (condensed)

- **Company VPN (enterprise, deployable both-ends now).** IT enrolls your device in person, issuing `Capability<VPN::Connect>` tied to attested boot state. To connect, the secure element signs a challenge, the stack attests, and local biometrics unlock the key. The gateway verifies and grants a tunnel cap. No password; theft is one generation bump; rooted devices fail attestation.
- **Banking.** Pin the bank's key out-of-band, storing a standing `Capability<Charge>` in your Warden. To pay, the Warden mints a one-shot `Charge(≤$48.20, payee, once)` leash for the merchant to redeem at the bank — the merchant never sees a card. Subscriptions use `lease=monthly`, revoked with one bump.
- **Tweet.** Fresh pseudonymous key per service; posting just signs the message (no account or password). A scheduler app gets `Capability<Post(only: queue, expires: 30d)>` redeemed via your Warden — it never holds your key and cannot post elsewhere.

## Relation to committed design

- Extends local operation-capabilities (redeem-don't-read) across the network ([[secrets_and_keys]], [[data_model_and_privacy]], [[agents_as_principals]]).
- Uses CapTP remote capabilities plus generation-bump revocation ([[distributed_boundary]]), with standing grants stored in the filesystem-db ([[filesystem_as_database]]).
- Identity uses the Matrix root key plus per-peer pseudonyms ([[identity_and_principals]]); consent runs on the compositor trusted path ([[windowing_and_compositor]], [[human_permission_ux]]).
- None of the crypto is novel (WebAuthn/passkeys, OPAQUE/PAKE, SPKI/SDSI, CapTP/Spritely, petnames/Zooko's-triangle, Tahoe-LAFS, macaroons/UCAN/Biscuits, TEE attestation, EMV tokenization). The bet is uniting them into one fabric without central naming authorities under one rule: no bearer secret leaves the device.

## First-pin: born-low, provenance-gated ceiling

> **PROVISIONAL.** Needs crypto/security review before commitment (2026-06-19 panel).

Never ask humans "trust this?" — they click yes. Instead, every cold pin is **born low-assurance**: the OS gates capability classes on pin provenance and refuses (never merely warns) to let a weak pin hold dangerous authority. Capability scoping makes a wrong pin survivable; born-low makes new pins safe by default.

Tiered by reversibility of harm:
- **Tier 0: read, identity-proof, one-shot `Charge(≤$X)` against an already-pinned rail.** Instant TOFU off a self-certifying record; dangerous grants do not exist here.
- **Tier 1: standing authority** (subscriptions, recurring charges, standing delegation). Small caps still accumulate, so durable grants off a low pin need independent corroboration, a probation window, and a clear review UI — never cold-contact to recurring billing in one click.
- **Tier 2: irreversible emission** (KYC, gov-ID, biometrics, custody bytes) **or trust-transitive roles** (IdP, "my bank", introducer, recovery channel). Scoping cannot undo leaking an ID or vouching for an attacker, so TOFU is forbidden and the OS refuses until out-of-band upgrade.

Crypto alone cannot stop the main attack: a lookalike (`acmebаnk`, Cyrillic) with a harvest page passes every signature and transparency check. So anti-phishing must include two non-cryptographic guards: (a) block new pins whose names are confusable or mixed-script against higher-assurance pins; (b) refuse secret-entry prompts from low pins. Transparency logs and CA-notaries boost consistency, not truth, and at cold start still trust the OS vendor. Agents may use existing pins but never mint new trust roots.

Four irreducible gaps remain: the out-of-band root starts with whoever shipped the OS (spread across a k-of-n quorum, never zero); the name-to-intent gap never fully closes; total MITM during pinning still wins; and device-loss recovery forces re-pinning everything while a thief may hold your SIM or email. Mitigations: social re-introduction, off-device authority-graph backups (pins, petnames, fingerprints — never keys — turning cold re-pins into fingerprint checks), and minimal caps on re-pins. Transparency logs catch impersonators at population scale for brands watching them, not in time for the first victim.

Needs expert review: transparency-log consistency vs. truth limits, tier boundaries, recovery-coupling threats, Unicode confusable defenses, and unmodeled attacks against born-low refusal.

## The trust-bootstrap surface: the DAG, the collapse, and the build root

> **PROVISIONAL.** Extends first-pin from network peers to the full trust-bootstrap DAG, including the OS image.

First-pin recurs at every layer as a trust DAG: "Establish trust in X the first time, with no prior pin to lean on" chains down to three irreducible roots:
- **Irreducible roots (assumed, not derived).** The **silicon/firmware vendor** (a backdoored CPU or firmware defeats everything above); the **OS image itself** (a hostile OS turns capabilities into theater); and the **bootstrap channel** (website, store, friend, USB delivering the first bits).
- **Derived pins.** Boot chain (to firmware); OS updates (to the install pin); bundled apps (to the OS image); third-party apps and publishers (to the store as introducer: artifact plus publisher pin); dependencies; network peers; contacts; your other devices; account recovery; content provenance; and trust infrastructure (CAs, transparency logs, DHT, DNS, time servers).

Two problems need separate defenses: "Is this artifact authentic?" (OS, app, update, doc) uses signatures, reproducible/checked builds, and transparency; "Is this live counterparty who I meant?" (service, person, device) faces lookalike attacks and uses confusable-blocking, out-of-band checks, and multi-path checks.

### The collapse

Because self-attestation is worthless and proofs bound rather than bless, the DAG shrinks dramatically:
- **Self-attestation is a no-op.** A hostile OS signs "I'm honest" with its own keys and swaps its own verification code. Trust roots must sit outside what they attest (vendor signatures, TPM measured boot). Without hardware roots, software cannot defend against a malicious OS, so the OS is an **assumed-honest root**.
- **Proof bounds, it does not bless.** PCC proves declared properties, never "non-malicious" — an app with input + network caps is a valid keylogger. PCC plus capabilities turn "is this good?" (unanswerable) into "what is the worst a thing confined like this can do?" (boundable). Confine rather than judge intent.

The DAG collapses to two cores: (1) the assumed OS/hardware root (spread, never zero), and (2) unconfineable irreversible or trust-transitive choices (the Tier-2 first-pin core). Everything in between is confinement.

### The build root

Trust-by-checking via the Omega bootstrap lattice closes the deepest build gap. Any compiler — even a hostile one — emits a binary plus a certificate checked by a tiny audited checker against reference interpreters. You trust the checker, not the builder, closing the Thompson / trusting-trust attack that k-of-n signing and transparency miss (since they happily sign a backdoored binary). Keep its three layers distinct:
- **#1 Build integrity** ("the binary correctly implements this source's meaning"). Supplied by the lattice, down to its residual: **seed diversity** (multiple independent `alpha` VMs on different ISAs), the true "spread the root," defense against Thompson attacks.
- **#2 Source identity** ("is this the real Cathedral source/release?"). Not solved by checking; requires publisher pins or k-of-n signing later.
- **#3 Source goodness** ("is the genuine source non-evil?"). Irreducible: valid certificates pass on malicious source. Because the OS cannot confine itself, humans must audit the source.

Provisional v1 stance:
- **Build root.** The Omega lattice (trust-by-checking + audited seed), which also neutralizes most download tampering.
- **Source: auditable but gated.** Open, auditable source is mandatory so anyone can verify builds, while distribution stays one canonical trademark-controlled "Cathedral," release. Auditable source and avoiding distro fragmentation are separate choices.
- **Deferred.** k-of-n signing (#2, less urgent when a stolen key can only sign auditable source) and multi-path delivery wait for later hardening.
- **Irreducible residue.** Hardware axiom, seed diversity, and #3 author intent — small, explicit, never zero.

## Related
- [future_browser.md](future_browser.md) — client built on this fabric (capability wallet + trusted-path compositor, not a form-POSTing renderer).
- [code_shipping_capability.md](code_shipping_capability.md) — sibling "ship verified IR to run elsewhere" pattern.
- Cathedral [[distributed_boundary]], [[identity_and_principals]], [[secrets_and_keys]], [[wallet_and_credentials]], [[data_model_and_privacy]].
