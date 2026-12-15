# Chapter 01: Networking

> Network access is a per-destination capability: the right to exchange packets with a named, identity-verified peer, enforced where packets meet the shared Network Interface Controller (NIC). The OS owns that demux and the authority; the transport (TCP, QUIC, TLS) is a userspace library.

## The Legacy Model

Traditional networking bottoms out at raw sockets: open an fd to an IP and port, then send and receive anything. Two flaws follow. First, one kernel TCP/IP stack locks every app into shared congestion control, buffering, and per-op syscalls. Second, authority is ambient and binary — any process with socket access reaches whatever the routing table reaches, while DNS, TLS identity, discovery, firewalls, and bandwidth caps sit in disconnected side systems. The OS cannot answer "which services may this app reach, over which protocols, under whose identity, within what budget?" because sockets throw that away.

## The Cathedral Model

Like [[ipc_and_service_invocation]], Cathedral keeps a tiny privileged substrate in the OS and moves protocol stacks into userspace libraries.

### The OS does not own the transport

TCP, QUIC, TLS, and congestion control live in linked userspace libraries (the exokernel / DPDK / AF_XDP / Demikernel direction — QUIC already proved transport belongs in userspace).

### The OS owns demux, authority, and arbitration

Because the NIC is shared hardware, the privileged layer still:

- runs the NIC driver ([[driver_model]]) and assigns per-component queues (multiqueue, SR-IOV, flow steering);
- demultiplexes inbound packets to the right owner;
- prevents spoofing or eavesdropping across components; and
- arbitrates bandwidth, queues, and flow-table capacity (`IP:port` stays a legacy bridge detail, never a Cathedral primitive).

### A network capability is a flow authorization

A **network capability** authorizes exchanging packets with one named, identity-verified peer, enforced at the shared NIC — never "can do network," and never a kernel stack syscall. The broker installs steering rules only for authorized peers, and the NIC drops everything else; even if a userspace stack crafts an unauthorized packet, hardware discards it.

```omega
// The OS broker authorizes a flow to a named, identity-verified peer.
// It resolves the name, pins the peer identity, and installs the NIC flow rule.
let flow = net.authorize(
    peer = Service("api.vendor.com"),   // a name, not 34.117.12.9:443
    identity = VendorIdentity,          // pinned, see [[identity_and_principals]]
    cap = reach_payments,               // Capability<Network::Reach<...>>
);

// Transport is a library over the authorized flow. The component owns it.
let conn = Quic::open(flow, PaymentAPI::v3);
```

Code names a service, never `34.117.12.9:443`, so revoking "may reach this service" is a graph operation, not a firewall edit. Layered with a numbered schema and codec, a remote endpoint matches local IPC ([[ipc_and_service_invocation]]); callers wanting raw packets simply use the flow directly.

## Recursive networking

Suppose Chat asks its Matrix for “Alice”. The Matrix can supply a simulated
Alice and later change its answer. If Chat instead holds an independent
capability to Alice's inbox, sending through that capability still requires
the designated endpoint. A new route can carry the message or prevent
delivery. Naming a local inbox “Alice” cannot make it the recipient of that
invocation. See the [remote peer identity contract](../../spec/execution/components_and_matrices.md#remote-peer-identity).

Like the compositor ([[windowing_and_compositor]]), the network provider is recursive: resolve a name, authorize outbound flows, accept inbound flows, and move packets. Any parent holding network rights can implement that interface for its children, transparently realizing VPNs, firewalls, proxies, NATs, container networks, VM NICs, and fake test internets when children resolve "the network" from their environment:

- **Egress control is attenuation.** Reach narrows down the tree through normal capability algebra ([[capability_model]]).
- **Naming nests.** Parents control child name resolution — split-horizon, blocklists, or fake peers ([[filesystem_as_database]]).
- **Inbound nests.** Parents mediate and publish inbound flows as reverse proxies or ingresses.
- **Proxy or synthesize.** Providers either forward to a real network or terminate locally.

Local termination lowers a flow to shared-region IPC ([[ipc_and_service_invocation]]): a child thinks it called `api.vendor.com` while talking directly to its parent — ideal for test stubs, local-first offline shims, record/replay, or fault injection (provided the parent speaks enough wire protocol and matches any expected TLS cert).

Unlike displays and audio (which end at local hardware), network nesting puts the parent in a man-in-the-middle position. Without encryption — or with parent-supplied trust anchors — the parent can read and modify traffic. With pinned peer keys, the parent drops to a blind carrier that sees only metadata and timing. Capabilities bound who a child reaches; the child's own end-to-end crypto protects content and identity; and the authority graph records "who is my network provider" so every intermediary stays visible ([[observability_and_introspection]]).

## The settled mechanism (networking audit)

This section captures the settled networking audit — ports, two-cap sessions, loopback, egress tiers, exfiltration ceilings, inbound reachability, congestion fairness, QUIC classifiers, open-web clients, legacy public ingress, and hardware steering slots. Open residuals (first-pin, relay economics, recovery) live in [networking_audit_brief.md](networking_audit_brief.md).

### Ports are deleted locally and demoted on the wire

Locally there are no listening integers: a service is its endpoint capability, and "bind" registers an endpoint. Splitting a port's three fused jobs — demux (broker steering), identity (pinned peer key), authority (flow capability) — eliminates `EADDRINUSE`, privileged `<1024`, `SO_REUSEPORT` theft, and ephemeral exhaustion. Only the legacy wire keeps 16-bit ports, where public servers accept on 443/53/22 and demux inward afterward.

### Send and receive are two capabilities; the session is bidirectional

`Reach<Peer>` opens outbound flows; `Serve` accepts inbound flows as an endpoint key. Both grant, attenuate, and revoke independently, while established sessions are bidirectional like IPC. Behind NAT/CGNAT, a server still needs `Reach` to a relay or rendezvous for keepalives; zero-reach `Serve` works only with a public address or IPv6 pinhole.

### Loopback is per-Matrix and recursion-free

Native components have no ambient `127.0.0.1` to guess: local services resolve from each Matrix's own environment without falling through to parents, wiping out CSRF-to-localhost, port squatting, and `loopback == trusted`. Legacy POSIX boxes reproduce `127.0.0.0/8` and ports inside their own walls, confining rather than eliminating them.

### Egress enforcement quality depends on peer class

Key-pinned Cathedral peers enforce egress end-to-end across IP changes. Hardware NICs enforce only the **5-tuple** (IPs, ports, protocol), leaving key identity to post-handshake software. Legacy CDN peers are the weak case: one IP fronts ~50k tenants and **ECH** hides **SNI**, so "the NIC drops everything else" admits the entire shared front.

Legacy internet traffic runs through a transport library over coarse `IP:port` grants with those same CDN/ECH limits. Native benefits grow with the fraction of Cathedral-native peers (near zero at launch; see [networking_audit_brief.md](networking_audit_brief.md)).

### Exfiltration has a hard ceiling

Capabilities bound peers, not payload bytes. Unauthorized endpoints are blocked, and ambient DNS is gone (though authorized resolvers still allow DNS-name smuggling until key-only provisioning replaces DNS). Tunneling stolen data over an authorized flow cannot be blocked at the network layer — only a **conjunction ceiling** (denying `Read<Photo>` plus `Network`) stops it. Metadata (flow existence, timing, social graph) always leaks.

### Inbound reachability is not the local OS's to solve

Behind NAT/CGNAT, upstream middleboxes own public routing. Cathedral's network provider runs standard ICE (host/STUN/relay), happy-eyeballs across IPv4 and IPv6, prefers IPv6 without assuming it, and falls back to an end-to-end-encrypted **relay** (untrusted for content, never free for availability). On CGNAT, relay is the default rather than port forwarding.

### Congestion fairness is the scheduler's job

Because each world runs its own userspace stack, the scheduler enforces per-world fair-queuing over paced `EgressBudget`s ([[scheduler_and_resources]]), keeping local worlds fair regardless of congestion control (though it cannot control off-machine bottlenecks).

### QUIC routing and the classifier discipline

Inbound packets arrive unowned, so the trusted demux must classify them by a cleartext routing token — for QUIC, the invariant **Connection ID** (RFC 8999) — without decrypting payloads, terminating TLS, or parsing streams.

To prevent CID collisions or hijacking, the broker partitions the CID space and issues each world a prefix (QUIC-LB style). Worlds pick CIDs only inside their prefix, restoring provable cross-delivery isolation (stock peers picking arbitrary CIDs fall back to 5-tuple routing and lose seamless migration).

The always-on demux core stays protocol-agnostic. Protocol token offsets live in tiny **proved classifier modules** loaded on first use and unloaded when idle; proof isolation lets them run inside the router domain at hot-path speed with no per-packet IPC and clean hot swap. `Demux::RegisterClassifier` stays privileged TCB while apps hold only `Network::Serve<…>`.

Apps call their resolved **provider endpoint** via normal IPC (`serve()`/`listen()` → write, signal, `suspend`), never the NIC driver directly. Parent providers proxy, attenuate, or terminate locally down to the OS broker, which owns the single user-mode NIC driver and installs `prefix → inbox` rules. "The driver is not in my Matrix" never arises: one NIC, one driver, one broker, N provider endpoints, with optional SR-IOV virtual-function queues for hot worlds.

### The open-web client: contain, don't enumerate

Browsers, `curl`, `git`, and IDEs connect to user-chosen peers unknown at install time. Minting flows from the URL bar fails because the browser draws its own chrome, making "the user navigated to X" an untrusted claim.

Instead, contain the client as a Matrix with full `Network` reach and zero ambient local authority (no files, devices, or secrets) — the canonical `Network` ∧ no `Read` conjunction ceiling. Only the **picker** and scoped downloads cross in.

"Empty" means no ambient authority; the browser can still leak anything typed or picked during that session. Cheap **per-trust-domain instances** (separate banking vs. throwaway Matrices) keep blast radius tight. Legacy tools map `connect(ip:port)` through a POSIX shim, and developer-Matrices grant broad local reach for `localhost:3000` loops without prompt spam.

### Legacy public ingress: the exposed front-end

Native ingress uses published rendezvous plus pinned-key handshakes so strangers cannot connect. Public web servers must still answer unauthenticated browsers hitting `:443` because "anyone may connect" is the point; "Default-deny = absence of a grant" governs which inner world a flow reaches, not whether strangers can dial a public port.

Legacy public ingress is therefore an isolated exception to the demux's "never parse/terminate" rule:

- **A public-ingress front-end** (separate from the core demux) accepts TCP/TLS, reads **ClientHello SNI**, and routes via **SNI-passthrough** without terminating TLS (under ECH it holds only the scoped ECH key, never site TLS keys) — concrete "inbound nests" routing.
- **Dead by default.** Machines hosting no public service run zero front-ends and zero open ports. Running one requires `Serve<Public>` ("be reachable by unauthenticated strangers on a well-known port"), strictly broader than `Serve<Key>`.
- **DoS is inherent and not eliminable.** Answering strangers invites SYN and connection floods, mitigated like `nginx` with SYN cookies, rate limits, per-front-end fair-queue budgets, and upstream scrubbing. Cathedral adds isolation (compromise stays inside the front-end Matrix) and attribution.

### Hardware steering slots as a scheduled capability

Finite NIC hardware flow-steering entries (the zero-copy fast path) are budgeted capabilities representing the right to be scheduled into the pool, not slot ownership. The broker installs and evicts entries dynamically under [[scheduler_and_resources]], overflowing excess flows to the software demux fairly.

The broker hides allocation status — never reporting "you got hardware" vs. "you fell back to software" — closing overt pool probing. The remaining own-latency timing residual (microseconds vs. millisecond network jitter) is negligible in practice. **Opaque dynamic scheduling** is the default; a **partitioned or reserved sub-pool** is an opt-in when even that residual must close.

## Concerns & Design Space

- **Demux and flow rules.** Hardware flow steering / SR-IOV when available, software demux otherwise, and its measured cost.
- **Naming, DNS & discovery.** Brokered resolution yields verified peers, local-first and registry-backed ([[naming_and_discovery]]).
- **Peer identity.** Pinning and attestation happen inside `authorize`, never bolted on after `connect` ([[identity_and_principals]]).
- **Firewall as capability ceilings.** Policy bounds the network capability graph instead of maintaining parallel firewall rules.
- **Bandwidth & budgets.** Budget capabilities, provider accounting, and scheduler fair-queuing govern throughput and fairness ([[scheduler_and_resources]]).
- **Transport as a library.** Components choose QUIC, TLS, multipath, migration, and NAT traversal libraries freely over authorized flows.
- **Observability.** Every flow attributes principal, peer identity, protocol, and bandwidth automatically ([[observability_and_introspection]]).
- **Nested providers.** VPNs, firewalls, NATs, VM NICs, and local termination all compose via attenuated reach plus end-to-end crypto.
- **Zero value.** A zero flow authorization is inert (shape 2): the NIC steers nothing, matching default-deny egress cleanly ([[omega_substrate]]).

## Key Questions

- How small can the demux/broker stay while handling resolution, pinning, and flow rules inside the TCB?
- How much demux work offloads to smartNICs/DPUs vs. a software fast path?
- Do bandwidth budgets attach per principal, per capability, or per flow, and how do they compose?
- Should local flow termination ever be surfaced when a child cannot otherwise tell, and what besides peer-key pinning prevents provider impersonation?

## Omega Leverage

- **Capabilities as values** turn flows into attenuable, revocable grants ([Capabilities, Reach, And Boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)), while **`reaches Network`** marks every crossing.
- **Selected wire codecs over ordinary numbered schemas** give remote endpoints the same versioned protocols as local IPC ([Wire Protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols)).
- **`boundary` providers** host NIC drivers and transport libraries while keeping the demux/broker small in checked Omega.
- **The network provider is a trait** ([Traits](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md)), making recursive nesting ordinary environment binding.
- Metered bandwidth effects and peer attestation facts remain extensions Cathedral drives.

## Open Questions

- Does moving transport into N sandboxed, independently patchable app libraries shrink overall attack surface vs. one kernel stack?
- Is raw packet access driver-only ([[driver_model]]), or an attenuated escape hatch for special components?
- Which capabilities stay usable offline, and how does budget accounting work under partition ([[distributed_boundary]])?

## Related
- [[capability_model]] — a flow authorization is a capability in the graph.
- [[driver_model]] — the NIC is a device with a driver under the demux.
- [[ipc_and_service_invocation]] — an authorized flow carrying a typed protocol is a protocol endpoint.
- [[distributed_boundary]] — networking as the path off the machine.
- [[identity_and_principals]] — peer identity binds both ends of a flow.
- [[scheduler_and_resources]] — bandwidth as a governed budget, and congestion fairness.
- [[filesystem_as_database]] — the per-principal resolution environment that nested naming reuses.
- [[windowing_and_compositor]] — the recursive-provider pattern networking mirrors.
