# Chapter 02: Configuration & Policy

The [matrix policy ownership and supplied-authority contract](../../spec/execution/components_and_matrices.md)
governs that boundary. The broader design below is not yet a complete specification.

> Configuration is typed, owned, capability-scoped data in distinct homes, not one global mutable namespace. Policy is a ceiling over those homes, not another store.

## The Legacy Model

Mainstream OS configuration is a junk drawer: `/etc` text files in a dozen ad-hoc formats, the Windows registry, plist blobs, dotfiles, environment variables, CLI flags, and per-app databases nobody can enumerate. Nothing is typed, so bad values surface only at runtime—as a log line if you are lucky, or a silent default if you are not. There is no schema, no checked migration when a key changes meaning, no diff, no rollback, no audit trail, and no coherent rule for layering user, organization, device, and app defaults. Secrets end up pasted beside ordinary settings. Answering "what is the effective value of X here, and why?" means reading source code and guessing precedence.

Two mechanisms concentrate the mess. Environment variables are an ambient, inherited, untyped, globally readable string bag—a secrets-exfiltration vector (`/proc`, crash dumps, child inheritance) where you "just update a string and try not to fuck yourself." The registry makes the same mistake persistent: one mutable tree mixing kernel settings, app settings, security policy, and file associations, where one typo can brick the machine.

## The Cathedral Model

Configuration is not a single store. Each setting lives with its owner, and policy applies the same ceiling-intersection rule used for all authority, key by key. Every setting is typed through domains, versioned for migration, capability-scoped with separate read and write rights, and recorded as a transactional graph edit. Settings differ only in where they live and how callers read them. Cathedral has no global config tree, no `/etc`, no registry, and no native environment variables.

## The decided mechanism

### Environment variables and the registry die

Environment variables and the registry share the same anti-pattern—a global, ambient, untyped, mutable string namespace—and Cathedral eliminates each flaw by design:

- **Ambient.** Children inherit nothing they were not explicitly handed.
- **Untyped.** Settings are typed `data` checked by domains.
- **Global flat namespace.** Every setting has a specific owner.
- **Mutable by anyone.** Writes require a write capability.
- **Silent failure.** Commit-time domain checks reject invalid values.
- **A secrets vector.** Secrets live behind operation-capabilities.

Every legitimate job they served has a dedicated home:

| Legacy use | Cathedral home |
|---|---|
| `HOME`: where my data is | the realm-root capability handed at session start |
| `PATH`: find an executable | capability-mediated launch (resolve by identity/manifest) |
| `LD_LIBRARY_PATH`: find libraries | the content-addressed closure (resolve by hash); kills the hijack vector |
| `LANG`, theme, accessibility | the shared preferences service |
| `AWS_SECRET_KEY`, `DATABASE_URL` | operation-capabilities ([[secrets_and_keys]]), never raw bytes in a string |
| `DEBUG=1`, `RUST_LOG=trace`: flags | typed launch parameters, or a scoped override lease |
| `PORT`, `REDIS_URL`: discovery | service capabilities (hold the flow, not a string address) |

Passing startup parameters from parent to child remains necessary, so Cathedral makes it a typed, non-inherited spawn argument ([[component_model]]). Legacy code calling `getenv()` or reading a registry key sees a **synthesized projection** over the real typed settings—mostly read-only, with validated write-back. Just as a compatibility box hands legacy apps a synthetic `/etc`, providing this view keeps compatibility intact. Editing a setting cannot brick the machine either: there is no shared mutable tree, and boot-critical settings belong to the measured TCB rather than editable config ([[boot_and_trust_chain]]).

### Config has five homes, and policy is an orthogonal sixth

A setting lives in exactly one place, determined by its owner:

| Setting kind (example) | Owner | Mechanism | How a consumer reads it |
|---|---|---|---|
| Resource tunable (scheduler weight, energy/egress budget) | a trusted-core resource owner | rides inside the capability you hold, not in a store | you hold the cap; the resource owner enforces it |
| Device/hardware setting (brightness, resolution) | the device driver/service | service-owned state in the service's realm, changed via an IPC operation-capability | call read or subscribe on the service |
| Per-app preference (theme, keybinds) | the app, in its own realm | private realm data; no IPC or sharing | the app reads its own realm directly |
| Cross-cutting user preference (locale, light/dark, accessibility) | the user-Matrix | shared preferences service exposing a scoped read+subscribe capability | read or subscribe through the service for live updates |
| Secret-valued setting (API key, token) | the secrets subsystem | exposed via [[secrets_and_keys]] as an operation-capability, never inlined | invoke the operation without seeing the bytes |

Organization and device policy is the sixth element: a ceiling, not a store. A governing authority holds a **scoped ceiling capability** over a key, capability, or service and clamps any of the five homes when a value is set. This is the same ceiling-intersection from [[security_policy_and_sandboxing]] and [[multi_user_and_org_control]], applied per key. Two nearby things are not app config: boot and firmware settings belong to the static measured TCB, and `Config::Valid`-style domains check structural validity inside each home.

### Precedence is two operators, total and explainable

Layered resolution is not "highest layer wins." It uses two operators:

- **inherit** (fill-absent): an unset key falls through to the next layer, ending at a built-in default. The chain is totally ordered, and the zero value acts as the identity element.
- **constrain** (cap/pin): a governing authority imposes a ceiling. A ceiling clamps values; it does not supply defaults.

Resolution walks the inheritance chain and then enforces every governing ceiling. Because each layer's write is recorded in the authority graph, answers like "X is 5 because device policy pins it" come straight from a query rather than guesswork.

A cap is a typed predicate over the key's domain (`Config::OrgAllowed`: a range, enum subset, or pin). When a user writes outside the cap, the transaction's domain check rejects the commit with a clear reason ("rejected: org caps this at ≤ 8")—never silently ignoring or rewriting it. A pin makes the user layer read-only for that key. A range cap rejects out-of-bounds writes by default; automatic clamping is opt-in.

Config and app state differ by role, not storage mechanism. Both are typed, versioned realm data migrated the same way. A key counts as "config" when layers can override or constrain it—such as an app default an organization may pin.

When multiple authorities govern the same machine, separate Matrices usually keep them apart (employer and school never touch the same key). Where two authorities govern one shared key, their ceilings intersect so the stricter rule wins (employer ≤ 80 ∧ school ≤ 60 → ≤ 60). Compatible caps always intersect cleanly. Conflicting pins (employer pins A, school pins B) leave an empty intersection, which the OS surfaces rather than inventing a tie-breaker.

The layers are the source of truth; the resolved value is a derived cache invalidated whenever a contributing layer commits. Audit and rollback act on the layers, never the cache. The resolution function itself is static and total, while its inputs come from live org and user state.

### Config is authored by augmenting machines, not a file format

Cathedral has no config file formats—no TOML, YAML, INI, or dotfile parsers. A settings object is a typed `data` value populated by an **augmenting machine**, `machine configure(settings: &mut Settings)`, which sets the fields it cares about and leaves the rest at their zero-initialized (ZII) defaults. This reuses Omega's build manifest pattern (`build.omg` augments a `Build`; see Omega's build and package model brief). Bespoke config formats turn into untyped, weakly validated mini-languages; an augmenting machine is ordinary typed Omega with real compiler errors and can compute values from context instead of string lookups.

Layering runs augmenting machines in order—org defaults, then user, then local—mutating the same settings struct. That implements `inherit`: untouched fields keep the prior layer's value or fall back to ZII. A ceiling machine then applies `constrain`. Because mutating a passed-in struct has no external effects, the resolver runs these machines safely and reads back the result. Authors write code, consumers receive typed data, and each machine is a named contribution in the authority graph—giving you "explainable for free" provenance.

Each owner defines its own settings type: services expose their `Settings`, the platform exposes shared ones in `contracts/`, and apps define their own. A `configure` machine imports the type it modifies. Ownership and type evolution are ordinary dependency details; the invariant is that config is always typed data built by a machine, never a parsed text format.

## Concerns & Design Space

- **Declarative typed config.** Settings are typed `data` constrained by domains, making invalid configurations unrepresentable.
- **Schema validation & migration.** When a key's shape or meaning changes, versioned migrations update stored config ([[versioned_state_and_migration]]) instead of silently misreading old values.
- **Temporary overrides.** Scoped, expiring overrides (like a one-session debug flag) use leases ([[capability_lifecycle]]) rather than permanent edits.
- **Auditable changes, diff, rollback.** Every edit records who changed what and when, and can be rolled back in the versioned object graph ([[filesystem_as_database]]).
- **Search.** Effective-value and provenance queries inspect named, authorized layer contributions across the config graph.
- **Zero value.** A zeroed configuration inherits defaults. Unset keys fall through to the next layer instead of failing or masking built-ins, making zero the identity element of precedence ([[omega_substrate]]).

## Key Questions

- Can the system always answer "what is the effective value of X here, and why?" from recorded provenance rather than guesswork?
- Which settings types belong to the platform in `contracts/`, which belong to services and apps, and how do those types evolve without breaking the `configure` machines that import them?

## Omega Leverage

- **Typed `data` + declared historical shapes** match long-lived configuration that evolves through immutable schema versions and checked conversions. See Omega [Historical Data And Component Replacement](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#versioned-data).
- **Domains** model validity and policy states (`Config::Valid`, `Config::OrgAllowed`) so layering, caps, and validation become compiler-checked facts. See Omega [Domains](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_8_domains.md).
- **Capabilities as values** separate read and write rights per key through explicit authority flow rather than file permissions ([[capability_model]]).
- **Ordinary numbered data plus a selected codec** give stable cross-version serialization when config is exported, synced, or read by external tools. See Omega [Wire Protocols](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_14_traits.md#wire-protocols).
- **Build-time evaluation + the complete normalized contract** keep config machines safe. Each concrete `configure` call must stay within the evaluator's rules: no service reach, total termination, no unresolved failure or trap paths, and no blocking, suspension, or ambient authority. The output is plain typed data rather than an opaque script. See Omega's build and package model brief and its build-time evaluation brief.

## Open Questions

- Exact interface for the shared preferences service (key set, change notifications, and per-key read attenuation).
- Whether conflicting pins should ever auto-resolve via a declared precedence order or always escalate to a human.

## Related
- [[capability_model]] — resource tunables are capability parameters; read/write are distinct capabilities.
- [[security_policy_and_sandboxing]] — org/device policy as the ceiling-intersection.
- [[multi_user_and_org_control]] — the governing authorities and separate-Matrix isolation.
- [[secrets_and_keys]] — secret-valued settings routed out, never inlined.
- [[component_model]] — the typed, non-inherited launch context that replaces env vars.
- [[transactions_and_consistency]] — config changes as atomic, rollback-able transactions.
- [[versioned_state_and_migration]] — typed migration when config schema changes.
- [[audit_compliance_provenance]] — who changed which config, when, and why.
