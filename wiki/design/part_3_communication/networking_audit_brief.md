# Networking: Audit Brief & Crunch List (WORKING, NOT CONVERGED)

> Status: working notes from a multi-agent networking audit, kept for deep-dives rather than as a design chapter. Promote items into `00_ipc_and_service_invocation.md`, `02_distributed_boundary.md`, or the networking chapter only once agreed.

## The spine (already implied by existing chapters)

- **Flow-as-capability.** A network capability authorizes packet exchange with one named, identity-pinned peer, enforced at the shared NIC — never "can network," never raw sockets, and default-deny by absence of grant.
- **Ports deleted locally, demoted on the wire.** No local listening integers: services are endpoint capabilities and "bind" registers an endpoint, eliminating `EADDRINUSE`, `<1024`, `SO_REUSEPORT` theft, and ephemeral exhaustion. A port's three jobs split into broker demux, pinned peer identity, and flow authority. Only legacy wires keep 16-bit ports (443/53/22), demuxed after accept.
- **Send and receive are two capabilities; the session is bidirectional.** `Reach<Peer>` (egress) and `Serve` (ingress by key) grant and revoke independently, while live flows are bidirectional like IPC.
- **Per-Matrix `127.0.0.1`.** Loopback resolves inside each Matrix without falling through to parents, wiping out localhost-daemon attacks for native code.
- **Demux's four-line contract.** (1) Admit authorized peers at flow install; (2) enforce cross-delivery isolation (the one provable invariant); (3) arbitrate finite hardware steering slots with software overflow; (4) pace and fair-queue egress. It must never parse or terminate transport, hold standing redeemable authority, see plaintext, or trust the NIC driver for routing — routing strictly on tokens (flow-handle, QUIC CID, or 5-tuple).
- **Transport lives in each world.** TCP, QUIC, TLS, congestion control, and NAT traversal live in userspace libraries; the scheduler enforces fairness via per-world paced `EgressBudget`s.

## The hard residuals (the crunch list)

1. **First-pin / cold-stranger trust.** Crypto is solved; cold human trust is not. The main threat is a transparency-logged lookalike name, requiring confusable/mixed-script blocks against user pins, refusing secret entry on low pins, born-low ceilings, a k-of-n OS-vendor root, and store-introducer quorums. Parked for security review; see `../speculation/network_trust_fabric.md`.
2. **Relay economics and the commons.** Inbound behind CGNAT needs a relay, and demand concentrates on the exact battery/CGNAT devices that cannot serve as relays — making vendor-seeded relays a permanent cost and centralization/censorship chokepoint. "No central servers" holds for integrity, not availability behind CGNAT.
3. **Legacy public-ingress front-end.** Covered under "Legacy public ingress: the exposed front-end": an isolated minimal front-end accepts unauthenticated TCP/TLS, reads ClientHello SNI, and steers via SNI-passthrough without terminating TLS (holding only a scoped ECH key when ECH is used). Dead by default — gated by `Serve<Public>` (broader than `Serve<Key>`). DoS is inherent and mitigated like nginx; Cathedral adds isolation and attribution.
4. **Demux token discipline under QUIC.** Covered under "QUIC routing and the classifier discipline": the broker partitions CIDs (QUIC-LB) so cross-delivery isolation holds for broker-minted CIDs (5-tuple fallback for stock peers). A protocol-agnostic router loads tiny proved classifiers on demand at hot-path speed with hot swap. `RegisterClassifier` stays OS TCB while apps hold `Serve`. Requests walk up Matrix providers to one broker and one driver, with optional SR-IOV.
5. **The open-web client tier.** Covered under "The open-web client: contain, don't enumerate": skip URL-bar minting because the browser controls its own chrome. Run the client as a Matrix with full `Network` reach and no `Read<sensitive>`, using the picker as the only inbound bridge and cheap per-trust-domain instances (banking vs. throwaway). It can still leak what you actively type or pick in that session; POSIX shims and developer-Matrices cover legacy tools and local dev.
6. **"Locally-terminated / synthetic" fact versus Matrix indistinguishability.** A "this flow never left the machine" indicator means something only with the child's own pinned anchor; confined code must never reliably answer "are you really online". Do not promise a trustworthy offline indicator.
7. **Finite steering-slot allocation.** Covered under "Hardware steering slots as a scheduled capability": the capability buys fair-shared scheduling into the hardware fast path (with software overflow), not slot ownership. Hiding allocation status closes overt probing; the microsecond latency residual is swamped by network jitter, with a partitioned sub-pool opt-in when even that matters.
8. **Recovery without a backdoor**, plus cross-device per-relationship keys — unlinkable by default, linked only when the user explicitly requests it via the authority graph.

## Ceilings (cannot be engineered away)

- **Tunnel-over-authorized-flow exfil is not closeable.** Capabilities bound peers, not bytes; only conjunction ceilings (e.g. denying `Read<Photo>` plus `Network`) structurally help.
- **Metadata always leaks.** Pinning hides payloads and identities, never existence, timing, or social graphs.
- **Per-peer egress is unenforceable at the legacy CDN edge.** Shared ~50k-tenant IPs plus ECH hide hostnames, authorizing the whole shared front.
- **Inbound reachability is not the local OS's to solve.** Upstream CGNAT/ISPs own public mappings; the OS runs ICE, prefers IPv6, and relays.
- **Native wins scale with the Cathedral-native peer fraction** (near zero at launch): mobility, zero port config, no phoning home. Day-one value against the legacy web is no ambient exfil, per-app egress attenuation, one authority graph, and QUIC mobility.

## p2p / future, grounded (commit-now vs speculative)

- **Commit now:** bind flows to self-certifying peer keys (onion-v3, libp2p PeerID, npub) and carry identity in QUIC CIDs (WireGuard's `peer-key→allowed-IPs` generalized; Tailscale/Nebula-style resolve/authorize/relay providers).
- **Urbit:** keep key-as-identity and read-only scry namespaces; reject scarce address space, bespoke VMs, and sponsorship hierarchies.
- **Speculative (keep parked):** UDP/QUIC is blocked on some networks (TCP fallback restores 4-tuples); stranger `name→key` needs consensus; flat `address=pubkey` routing (Yggdrasil/cjdns) does not scale internet-wide.

## Capability-purity flags to resolve

- **Contribution commons.** "Default-on by being a device" is ambient authority — replace it with a visible, revocable `Commons::Serve(budget)`.
- **Rendezvous DHT.** Quarantine this flat global namespace strictly as a location hint, never identity or authority.
- **Root resolver.** Require a held `Resolve<namespace>` capability instead of ambient "resolve any name" access.
