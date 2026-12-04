# Speculative: Code-Shipping Capability

> **Status: SPECULATIVE.** Forward-looking idea, not committed design. Captures "execute verified code outside the Matrix" (2026-06-19). Sits beside [future_browser.md](future_browser.md): both ship verified Omega IR to run elsewhere under tight bounds.

## The idea

Code-shipping sends computation to the resource instead of sending the resource to the computation. Code starts inside a Matrix and runs outside it in a context holding rights the Matrix must not have, like a credential. The Matrix ships verified Omega IR; the host re-checks it (PCC) for capability bounds and termination, runs it within its grant, and returns only the result. The Matrix never sees the secret.

This generalizes eBPF. eBPF sends checked code from userspace into the kernel to run with access userspace lacks; code-shipping sends checked Omega IR across capability boundaries. Linux networking, tracing, and security already prove the pattern works.

## Why Cathedral is well-positioned

Code-shipping needs no new kernel primitive. It is just a `Capability<ExecuteIn<X>>` provider accepting IR ([[capability_model]]), built on two pieces Cathedral already has:
- **Verified Omega IR** as the shippable payload, the same format used by the future browser.
- **PCC** (proof-carrying code). The receiver checks that the IR obeys its declared capabilities and terminates within bounds before running it. Admitting dynamic, untrusted code into a higher-trust host is where PCC actually pays off, and totality guarantees no runaway loops in someone else's process.

## The payoff (stronger agent-credential model)

Instead of exposing N separate operation-capabilities, an agent ships one verified program that runs a full workflow against a credential and returns the output. The program never extracts the credential, is bounded by the verifier, and stays revocable: computation moves to the credential ([[agents_as_principals]]).

## Scope and limits

- **Dynamic code only.** Useful for late-bound logic — an agent composing a workflow, a user query, or a plugin. If the code is static and you own both ends, deploy a normal service instead.
- **Verification is the hard part.** Power is capped by what the small TCB checker can verify plus termination bounds. eBPF's verifier is strict because verifying arbitrary code is hard; Omega's PCC gives a stronger version.
- **Not an OS primitive.** Just a library pattern over verified IR, PCC, provider-capabilities, and IPC.

## The unification

"Ship verified Omega IR to run in a bounded capability context" is one pattern covering many cases: a web tab ([future_browser.md](future_browser.md)), an agent's credential workflow, or eBPF-into-a-service. Seeing the same primitive recur is a good sign.

## Related
- [future_browser.md](future_browser.md) — sibling application (ship verified IR to render/run).
- Cathedral [[agents_as_principals]] (credentials as operation-capabilities), [[capability_model]] (provider-capability / recursive provider).
- Omega `verified_gated_ml_optimizer.md`, `totality_and_bounded_computation.md` (verified-IR + bounded-code base).
