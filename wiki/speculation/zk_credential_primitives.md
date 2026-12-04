# Speculative: ZK Credential Primitives

> **Status: SPECULATIVE.** Future tier, not v1 scope (2026-07-01). The wallet design in [wallet_and_credentials](../design/part_1_authority/08_wallet_and_credentials.md) models a credential as a narrowed operation-cap over a Warden-held secret, presented on the trusted path with per-peer pseudonyms. This note outlines the optional zero-knowledge tier on top — selective-disclosure and predicate primitives, the wallet API, and why running provers on commodity secure elements waits for a crypto specialist. Companion to first-pin/recovery and the proof-transmissibility trilemma in Omega `proof_caching.md`.

## Why it is a top tier, not load-bearing

Without ZK, the wallet already delivers most of the win on today's hardware: operation-not-bytes (secrets stay in the Warden), attribute-level selective disclosure (like mDL / SD-JWT), and per-peer pseudonyms. ZK closes the last two gaps: proving a derived predicate over a hidden value, and hiding the issuer's signature so presentations cannot be linked. It shines when proving a fact to a stranger without creating a tracking trail — age checks, anonymous verified membership, one-person-one-action: "prove a fact, reveal no identity."

## The one invariant: statement public, witness private

The statement is never secret. The verifier must know what claim they accept ("over 21", "member of set S", "income > 3× rent"). Only the **witness** stays hidden (birthdate, which member, exact income). Every scheme below proves a public claim over private values offline against the issuer's public key.

## Two families

### Tier A: algebraic credential schemes (a bounded predicate menu)

Issuer signs an **attribute vector**, and the holder proves claims from a fixed menu rather than arbitrary code:

- **BBS / BBS+ signatures.** Standardizing for W3C Verifiable Credentials: selective disclosure plus fresh unlinkable proofs per presentation — the natural default.
- **CL signatures, Idemix (IBM), U-Prove (Microsoft).** Older anonymous credentials with rich predicates and unlinkability.
- **Range proofs (Bulletproofs).** Prove a value ∈ [a, b] without disclosing it ("age > 21").
- **Accumulators / Merkle membership.** Prove "Member of set S" or "not on the revocation list" without naming the element.

The menu covers disclose, hide, range, set membership, cross-credential equality, and unlinkable presentation — efficient and SE-friendly, though not arbitrary logic.

### Tier B: general ZK ("prove this snippet of code ran on hidden inputs")

General proofs of computation:

- **zk-SNARKs** (Groth16 / PLONK / Halo2). Arbitrary circuits, tiny proofs, fast verify, heavy prover (per-circuit setup for Groth16, universal for PLONK/Halo2).
- **zk-STARKs.** No trusted setup, larger proofs, better post-quantum profile.
- **zkVMs** (RISC Zero / SP1 / Jolt). Literally "prove this program executed correctly on secret inputs."

Tier B proves arbitrary expressions (`hash(secret) ∈ set` ∧ `secret[3] > 5` ∧ …) at the cost of a slow, memory-heavy prover (seconds to minutes).

## The mechanism the wallet would expose

The wallet invents no crypto; it wraps those primitives in three pieces:

1. **Credential.** An issuer-signed attribute vector (e.g., BBS+), held in the Warden and encoded from a numbered schema under a chosen wire codec.
2. **`present(predicate)`.** Takes a public predicate (Tier-A menu or Tier-B circuit/program) plus the hidden credential and emits a **proof**.
3. **Verification.** Verifier checks `{statement, proof}` against the issuer's public key.

Because a predicate is just an attenuation of a credential, this rides the existing operation-not-bytes model with no new authority machinery.

## The hardware crux: why it is parked

Commodity secure elements cannot run a general Tier-B prover:

- **Tier A (algebraic).** Light enough to run in or alongside the SE — the "practical on commodity secure elements" sweet spot.
- **Tier B (general zkVM).** Runs in software on the main CPU, reducing the SE to key storage and pulling sensitive witness data into RAM. Zeroizing transient buffers or splitting work with the SE helps, but weakens hardware isolation.

Deciding what runs in the SE vs. main CPU is a crypto-engineering specialist call, not armchair design.

## The tie-in to the proof-transmissibility trilemma

Tier B matches the "cryptographic argument" regime in Omega `proof_caching.md`: succinct and shippable, but only cryptographically sound (Fiat-Shamir/ROM, FRI, trusted setup), with ~10⁶× prover overhead and a spec-encoding gap. Tier A is the practical default; Tier B is an opt-in software fallback for exotic predicates where unconditional soundness is not required.

## What would move this from parked to designed

- A crypto specialist to choose the SE-runnable Tier-A subset, the Tier-B software fallback, and how to limit RAM witness exposure.
- Answers to recovery-without-a-backdoor and issuer first-pin (shared with the rest of the security work).
- Real SE hardware shipping the pairing and accumulator primitives Tier A needs.

Until then, the wallet ships with operation-not-bytes, attribute selective disclosure, and per-peer pseudonyms.
