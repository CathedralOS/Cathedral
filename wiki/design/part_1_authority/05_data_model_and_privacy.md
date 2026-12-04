# Chapter 05: Data Model & Privacy Boundaries

> Privacy is not a permission sheet stapled to a filesystem. This chapter owns data classification as structure, and access scoped by the purpose it serves.

## The Legacy Model

Legacy systems store undifferentiated bytes in a flat tree and bolt coarse per-app switches on top ("this app may access Contacts," "this app may access Photos."). Because a medical record JPEG and a meme JPEG look identical to the OS, permissions stay binary and blind to intent. Once an app gets "Contacts," it can read every field for any reason forever, and the log records only the grant — never why.

## The Cathedral Model

Cathedral makes data classification structural. Every datum belongs to a **data class** the OS recognizes (documents, media, contacts, messages, location, health, credentials, telemetry, app state, org data, personal data, shared data), and every access capability is typed by that class.

Capabilities also carry **purpose-scoped access**, checked and logged on use:

```omega
Capability<Read<Contact.Email>, Purpose<SendMessage>>
Capability<Read<Location.Coarse>, Purpose<ShowNearbyStores>>
```

Holding `Read<Contact.Email>` for `Purpose<SendMessage>` never authorizes `Purpose<BuildAdProfile>`. Purpose is part of the capability, not a comment, and lands in the provenance log ([[audit_compliance_provenance]]) so auditors can answer "why was this contact's email read?" rather than just "was Contacts granted?".

### The decided scope: the guarantee is confinement, not IFC

Core Cathedral mechanisms — not information-flow control — deliver the guarantee that "an app cannot exfiltrate your data,":

- **Confinement at the capability boundary.** Without a network capability, an app has no exit channel. "Don't let it exfiltrate" is mostly "don't hand it a channel," enforced at the boundary ([[capability_model]], [[security_policy_and_sandboxing]]).
- **Operation-capabilities for secrets.** Keys, credentials, wallet, and login never hand raw bytes to callers — only `Capability<Sign>` or `Capability<Unseal>` ([[secrets_and_keys]], [[wallet_and_credentials]]). Never holding a secret beats labeling a held one.

Information-flow control (propagating `Secret<T>` taint) is therefore not required to ship the OS, wallets, or login. It remains a fine-grained opt-in for one narrow case: an app holding both sensitive data and an output channel that may upload a picked photo without exfiltrating the whole library. Following Jif/HiStar prior art, labels travel in content-addressed envelopes so stripping a label yields a different object. **Declassification** (lowering a label) is gated and must pin input integrity to avoid laundering, unlike free capability attenuation; purpose works identically on the integrity axis.

Because label propagation requires compiler support, IFC is deferred. Future work should explore a lighter scheme than classical IFC (coarse labels re-anchored at world boundaries) to avoid label creep. Purpose-scoped capabilities and class domains provide the audit surface; the capability boundary provides enforcement.

## Concerns & Design Space

- **Data classes as types, not folders.** Class belongs to the datum ([[filesystem_as_database]]), not its path, so moving or copying a health record never strips its class.
- **Purpose as a scope.** Capabilities bind class × operation × purpose from a shared vocabulary; the challenge is keeping purposes enforceable rather than self-asserted checkboxes.
- **Field-level granularity.** Access can grant `Contact.Email` without exposing `Contact.*`.
- **Derived and shared data.** Outputs computed from classified data inherit class and purpose rules; "Shared data" and "organization data" carry their own propagation rules ([[multi_user_and_org_control]]).
- **Interaction with combination rules.** Conjunction ceilings in [[security_policy_and_sandboxing]] operate over data classes — `Read<Photo>` plus `Network` is risky because of the class.
- **Telemetry and credentials as classes.** Telemetry ([[telemetry_and_feedback]]) and credentials ([[secrets_and_keys]]) follow the same purpose-scoped model, binding the OS vendor too.
- **Minimization and expiry.** Pairing purpose with leasing enables "read for this task, then the grant lapses" ([[capability_lifecycle]]).
- **Zero value.** A zeroed purpose authorizes nothing (shape 4 in [[omega_substrate]]): unclassified data defaults to the strictest class, and unpurposed reads fail closed.

## Key Questions

- What is the canonical set of data classes, and is it closed or extensible by apps and orgs?
- How does class stay attached across copy, transform, serialization, and IPC without being laundered away?
- What defines a "purpose," who maintains the vocabulary, and what stops a holder from repurposing data?
- How do class and purpose flow into derived state (for example, app state computed from location)?

## Omega Leverage

- Data classes map to domains over `data` (`Datum::Health`, `Datum::Contact`) instead of runtime tags.
- Purpose-scoped capabilities make the authority-flow report show both *what* flows and *why*.
- Wire codecs over numbered schemas carry class and purpose across boundaries.
- This chapter marks the clearest Omega gap: enforcing (not just recording) purpose-tagged authority will likely need language support.

## Open Questions

- Can the type system enforce purpose, or only audit it after the fact?
- How do we classify data imported from outside (network, legacy box) with no existing class?
- Who wins when an org's data policy conflicts with a user's privacy preference on the same datum ([[multi_user_and_org_control]])?

## Related
- [[capability_model]] — purpose-scoped reads are capabilities.
- [[security_policy_and_sandboxing]] — dangerous combinations range over classes.
- [[filesystem_as_database]] — where classified data actually lives.
- [[audit_compliance_provenance]] — purpose makes "why was this read?" answerable.
