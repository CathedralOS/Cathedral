# Chapter 04: Secrets & Key Management

> Every OS eventually grows a keychain; this one is designed in from the start. The chapter owns secrets, and the idea that a secret is an operation, not bytes.

## The Legacy Model

Legacy systems leak secrets by design. Credentials sit in dotfiles, config files, and environment variables; private keys sit on disk readable by anything under your uid; keychains hand raw bytes to any process that asks. Sharing means copying the secret itself, so the OS loses control immediately and rotation means hunting down every copy. There is no per-component scoping, no leasing, and no distinction between holding a key and signing with it.

## The Cathedral Model

A secret is an **operation capability**, not a byte buffer. Components receive narrow authority to invoke a specific operation while a holder keeps the raw key material — ideally in hardware that never exports it.

```omega
Capability<SignWithKey(K, suite: SuiteId)>
Capability<DecryptWithKey(K)>
Capability<UseToken(T, scope: "read:contacts")>
```

Code that authenticates gets `UseToken(T, scope)`, not the token; code that signs gets `SignWithKey(K)`, not the private key. Leasing, attenuation, and revocation work like any other capability ([[capability_lifecycle]]): a signing grant can expire, lock to one algorithm suite (including composite hybrids), and be revoked without rotating the underlying key. Boot anchors the hardware root of the key chain ([[boot_and_trust_chain]]).

### Realm sealing: envelope encryption with N wrapped keys

A sealed realm encrypts once under a single random data key. Each unlock method stores its own wrapped copy of that data key under a separate key-encryption-key: a passphrase (through a slow, hardware-entangled, rate-limited KDF so weak PINs resist offline guessing), a biometric (the enclave releases a key it already holds), an escrow credential, or a backup key. Adding a method wraps another copy without re-encrypting the realm; revoking one deletes its copy (and rotates the data key if it may have been cached). "Any one of N" is standard key-wrapping; "K-of-M required" is threshold secret sharing, parked with first-pin.

### Recovery is pre-provisioned escrow, not a backdoor

The accepted [storage deletion contract](../../spec/storage/deletion_and_erasure.md) separates realm unlock from scoped reference erasure. One realm data key with multiple wrapped unlock copies does not provide per-file cryptographic erasure. Ordinary deletion with history is not cryptographic erasure; cryptographic erasure must destroy every covered access and recovery path or refuse the request, while independently owned copies stay valid even on shared backing. This chapter does not choose the key hierarchy for that stronger policy.

Strong sealing is on by default — never a weak gatekeeper — so a stolen device reveals nothing. Recovery relies on pre-provisioned unlock methods, not an OS backdoor: by default, a disclosed user-or-host-held escrow (other devices, chosen guardians, or opt-in cloud/org recovery). High-security realms opt out, accepting permanent loss if the factor disappears (as in iOS Advanced Data Protection). Escrow is always disclosed and user-or-host-held, never a covert vendor key.

## Concerns & Design Space

- **Operation-not-bytes as the default.** Raw key export is the rare, audited exception; brokered operations are the norm.
- **Hardware-backed keys.** Keys live in a secure element or TPM and never leave it; hardware acts as the crypto boundary provider ([[driver_model]]).
- **Per-app / per-component scoping.** Every principal ([[identity_and_principals]]) gets narrow derived operations instead of an ambient keychain.
- **Delegated decryption.** Granting decryption over one blob delegates an operation recorded in the graph without exposing the key.
- **Human / biometric unlock.** Unlock mints a leased operation capability. Biometrics never derive a key from fuzzy fingerprint data; the secure element verifies the template and releases a held key, acting as a presence-gated convenience over the passcode (which remains the post-reboot cryptographic root).
- **Realm sealing.** N unlock paths are N wrapped copies of one data key (see "Realm sealing" above).
- **Recovery & rotation.** Recovery uses disclosed escrow (see "Recovery is pre-provisioned escrow" above). Rotation updates which key backs an operation without invalidating valid holders where policy allows.
- **Leasing.** Network credentials, API tokens, and session secrets default to leases whose expiry is the primary revocation path ([[capability_lifecycle]]).
- **The credential zoo.** Network credentials, API tokens, certificates, passkeys, and org keys all share one shape: a scoped operation over a secret held elsewhere.
- **Payments: the Warden as a secure element.** Following the Apple Pay model, the Warden holds tokenized device credentials — never raw card numbers (PANs) — keeping the OS out of PCI-DSS scope. Paying signs a one-time cryptogram over `(amount, payee, nonce)` gated by local biometric presence. The Warden runs outside the user Matrix at root and forwards into apps via normal capability grants.
- **Authorizing a charge.** A WYSIWYS confirm mints a one-shot `Charge` capability ([[human_permission_ux]]), driving auth, capture, and settle as output-commit ([[transactions_and_consistency]]). Chargebacks remain an adjudication service, not a primitive property.
- **Org-managed keys.** Organizations ([[multi_user_and_org_control]]) own keys and delegate bounded operations to enrolled devices and users.
- **Crypto-agility & post-quantum posture.** Warden interfaces, capability tokens, and realm key-wrapping must be algorithm-tagged, variable-length, and hybrid-capable across distinct mathematical foundations rather than pinned to one algorithm family or 32/64-byte sizes (per CIRG Statement 1 on Anthropic's November 2026 structured-lattice findings). Favor cross-foundation hybrids for key exchange and wrapping (leaving room for unstructured-lattice or code-based KEMs alongside ML-KEM), hash-based or hybrid signatures for long-lived identities, and public-key hashes for fixed-width peer IDs.
- **Zero value.** A zeroed signing or decryption capability fails safe (shape 4 in [[omega_substrate]]): calling it returns an invalid result verification rejects, never a forged signature or silent plaintext.

## Key Questions

- What is the canonical form of a secret operation capability, and how does it bind a hardware key without exposing it?
- When is raw-secret access justified, and how is it audited?
- How does key rotation swap the backing key without a revocation window for legitimate holders?
- Which threshold scheme backs K-of-M realm unlock, and how is guardian-key trust bootstrapped (first-pin)?

## Omega Leverage

- Secret operations are ordinary capabilities plus domains (`Key::Signing`, `Token::Scoped`) — no new keyword.
- Leasing, attenuation, and revocation reuse [[capability_lifecycle]] directly (`SignWithKey` with expiry).
- Hardware crypto is a `boundary` provider whose service identity appears in `reaches`; ordinary code invokes it only with a held capability.
- Wire codecs over numbered schemas carry scoped tokens and certificates across boundaries.
- Omega still lacks a native "operation handle over an at-rest, hardware-held secret that survives reboot without becoming forgeable" — the same persistence gap from [[capability_lifecycle]], sharpened for keys.

## Open Questions

- Can the type system guarantee a component holding only an operation never obtains raw bytes, even across IPC and serialization?
- How are operation capabilities revoked while the holder is offline or partitioned ([[distributed_boundary]])?
- Where does the first key come from at boot, and who attests it ([[boot_and_trust_chain]])?

## Related
- [[capability_model]] — secrets are capabilities like any other.
- [[capability_lifecycle]] — leasing, rotation, and revocation of operations.
- [[identity_and_principals]] — the principals keys make unforgeable.
- [[boot_and_trust_chain]] — the hardware root of the key chain.
