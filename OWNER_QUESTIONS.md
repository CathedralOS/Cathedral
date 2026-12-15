# Owner questions

Only unresolved owner-level Cathedral semantic, compatibility, architecture,
or trust decisions belong here. Settled decisions live in the
[specification](wiki/spec/README.md); implementation work and deliberately
deferred research do not.

Before adding a question:

1. Name the concrete product or implementation requirement that is blocked.
2. Cite the specification owners and machine-readable contracts checked and
   found silent.
3. Separate the owner choice from ordinary engineering or extraction work.
4. State the viable choices, their invariant and compatibility consequences,
   and a recommended answer.

A missing specification page is not by itself an owner question. Neither is an
implementation difficulty. Record design conflicts and oddities as they are
encountered when they expose an owner choice affecting an active requirement
or architecture boundary. Ordinary documentation corrections can be fixed
directly; recommendations here remain proposals until accepted.

Questions are a mutable decision queue, not stable contract identities. Code,
tests, and settled documentation must cite the specification clause produced by
the answer rather than an owner-question number. Resolving a question updates
the specification and affected source contracts in the same change, then
removes the question. Git retains the discussion history.

Existing `Key Questions` and `Open Questions` in design chapters are design
inventory. They are not automatically owner questions under this narrower
standard.

## Open questions

### Who may bind a remote identity to a desktop network grant?

The [desktop networking work](TASKS_RUST.md#omega-networking) needs a
trusted source for the expected peer before a stock app can send data.
The [network design](wiki/design/part_3_communication/01_networking.md)
requires named, verified peers and allows a parent Matrix to replace its
child's network provider. The [identity model](wiki/design/part_1_authority/02_identity_and_principals.md)
requires provenance. The [Matrix contract](wiki/spec/execution/components_and_matrices.md)
limits delegation to the parent's grants. The [channel](source/platform/contracts/network/channel.omg)
and [broker records](source/platform/services/network/grants.omg) identify
local owners, interfaces and services. Neither those records nor the
[stock profile](source/distribution/profile.json) says whose approval lets
a provider associate a different public key with the same service.

- **Bind the peer independently of the provider.** An approved application
  or user policy supplies the expected identity. A parent can withdraw
  access or replace the route, but substituting its own peer requires
  separate approval. This preserves the child's identity check across
  provider changes and requires a trusted way to update the binding.
- **Delegate peer selection to a named Matrix.** Explicitly authorize that
  Matrix to provision and change the binding for a service. This supports
  managed environments but makes the Matrix trusted for peer selection.
  Its involvement must be visible to the child and the user.

**Recommendation.** Start with an independently approved binding. Keep
the identity check separate from permission to reach that peer. If the
binding is absent or changes, withhold delivery until the new identity is
approved. The lab's local service numbers and loopback exchange establish
neither peer identity nor desktop permission.
