# Speculative: Post-DNS Resolution

> **Status: SPECULATIVE.** Forward-looking notes, not committed design (2026-06-19). Explores naming and endpoint lookup built on self-certifying keys plus an untrusted commons. Companion to [network_trust_fabric.md](network_trust_fabric.md): the trust fabric handles auth and secrets, while this handles naming and location. The URL bar of the [future browser](future_browser.md) is the main consumer of the hard part.

## The core move: split identity from location (from trust)

DNS fuses three jobs: **identity** (`bank.com`), **location** (which IP), and, via CAs, **trust** (this cert belongs to that name). Splitting them gives:
- **Identity is a self-certifying key.** The ID is or derives from a public key, so it cannot lie about who it is; ownership is proved by signing a challenge nonce.
- **Location is an untrusted lookup.** `key → current endpoints` runs on untrusted infrastructure because the key signs every record — a wrong answer simply fails the handshake.
- **DNS-as-addressing may survive as a dumb hint**, one endpoint among several, while DNS-as-identity and CAs disappear.

Real systems already do this: Tor v3 `.onion` addresses are Ed25519 keys, libp2p peer IDs are key hashes, Nostr `npub` is a pubkey, and W3C DIDs standardize "self-certifying id plus pluggable resolver."

## Two lookups: only one is hard

- **key to location** runs on an untrusted Kademlia-style DHT. No consensus or authority: nodes store signed endpoint records, so lying nodes can misdirect (harmless — the wrong host fails the handshake) but never forge. Most traffic looks like this: apps ship with their backend key and only look up where it lives.
- **name to key** binds a scarce human name (`amazon`) to a key, which needs governance and consensus (squatting, transfers, global names). That is the hard problem, and it only matters for cold discovery by typed name in a URL bar; apps, links, bookmarks, and known peers already hold keys.

That shrinks the CA/DNS problem to one opt-in plugin: a CA bootstrap notary (TOFU over TLS, pinned once), a ledger like ENS/Namecoin/Handshake, or GNS/petnames (no global names, introductions only). That is a product choice, not a core dependency.

## How phone-home works

```
app holds:  { backend_key: 0xAB…, seed_hints:[dht_bootstrap, relay_R3] }   // shipped by the store
  1. records = DHT.lookup(backend_key)              // untrusted directory, keyed by the exact key
  2. keep only records whose signature verifies against backend_key   // O(1) discard of spam
  3. connect(endpoint); challenge-response vs backend_key             // wrong box can't complete it
```

Because the resolver is untrusted, servers move freely by republishing signed records, and no central registry can censor them. Spam cannot break integrity: queries target exact keys and drop bad signatures. The remaining threat is availability — publish-cost, TTLs, and per-key sharding blunt flooding, while K-way replication, independent bootstraps, and shipped seed hints blunt **eclipse** attacks (which can censor, never impersonate).

## Who hosts it

Participants host it together: records live on the K nodes closest to each key, and routing tables stay fresh via liveness pings and peer-exchange gossip. Because records are signed, hosts hold no authority, turning "who hosts it" into an availability question rather than a trust one.

One seed remains irreducible: a new node needs a hardcoded, plural, replaceable bootstrap list — the network twin of first-pin. A bad bootstrap node can eclipse or censor a newcomer, never impersonate a peer.

## The availability answer only an OS can give: a contribution commons

Availability takes honest nodes staying online. An OS can make participating the default: capable Cathedral machines automatically serve the routing and resolution commons so the network scales with the install base without central servers or payment rails:
- **Capability-weighted, not flat.** Always-on, plugged-in, unmetered machines store and route; battery and metered devices mostly query (libp2p's DHT-server vs. DHT-client split, set by OS policy).
- **A budgeted, capped, governed resource** ([[scheduler_and_resources]]). A strict slice that never starves user work.
- **Default-on beats precise ratio-metering.** BitTorrent built the largest DHT on earth just by turning it on by default. Exact "give 110% of what you use" accounting is overkill; making capable defaults net-positive is enough.
- **Vendor-seeded baseline as an availability floor.** Well-provisioned bootstrap and storage nodes cover cold start and sparse regions without holding any integrity authority.

## Apps need no naming authority at all

The app store acts as **introducer**, shipping each app with its backend's self-certifying key. Apps authenticate by pinned key and locate endpoints via the DHT — no CA, no DNS trust. Human names live only in the store's catalog; one OS-install store pin (protected by measured boot) bootstraps every app.

## Reliability

A K-way-replicated overlay with no central resolver degrades more gracefully than DNS, which still causes major single-point outages. Young overlays have churn, eclipse, and cold-start issues, so "beats DNS" takes maturity rather than coming free on day one.

## Value capture: an open, per-layer business dial, not decided

"Anti-authoritarian" is not a premise; economics differ by layer:
- **Resolution / DHT is a cost center.** Pushing it to the commons sheds cost — nobody gets rich running DNS.
- **Store, identity/attestation/introducer, and payment rails are moats.** Dropping tracking cookies trades ad surveillance for a paid/premium model (Apple's playbook).
- **Adoption elasticity and regulatory risk set the dial per layer**, not ideology. A new OS starts open to build network effects and captures value later.
- **One hard technical rule.** Capturing the trust root re-creates single-point supply-chain risk and breaks the promise ("no central authority can betray you"). Monetize services above a neutral root, not the root itself.

The architecture stays agnostic: the store-as-introducer supports both curated cuts and permissionless pinning, and identity supports both paid attestation and free pinning.

## Prior art
libp2p / Kademlia (plus IPNS signed mutable pointers); BitTorrent Mainline DHT (scale); Tor onion v3 / HSDir (self-certifying name + DHT + censorship-resistance, blinded-key privacy); ENS / Namecoin / Handshake (blockchain name-to-key); GNUnet GNS (petnames/delegation, no chain); W3C DIDs (self-certifying id + pluggable resolver); Nostr (key-as-id, relay discovery); Hyperswarm / Hypercore. The novelty is combining them and making participation an OS default, not inventing crypto.

## Related
- [network_trust_fabric.md](network_trust_fabric.md) — auth/secret layer above this.
- [future_browser.md](future_browser.md) — URL bar is the main consumer of name-to-key lookup.
- Cathedral [[naming_and_discovery]], [[networking]], [[distributed_boundary]], [[scheduler_and_resources]], [[identity_and_principals]].
