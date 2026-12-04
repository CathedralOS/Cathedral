# Chapter 02: Telemetry & Update Feedback

> The OS reports to its vendor under the same capability rules it enforces on every app, so vendor observation is never ambient.

## The Legacy Model

Legacy telemetry is hard to trust by design. Vendors ship an opaque, privileged channel that users cannot inspect, narrow, or truly turn off. "Off" often means "less", and nobody outside the vendor can verify what crosses the wire. Crash reporters scoop up raw memory that may hold secrets. "Anonymized" analytics are routinely re-identified. Organizations get a coarse switch, not real control. The root flaw is that telemetry runs outside the OS's authority model: the vendor acts as an unmodeled super-principal with ambient reach, the exact ambient authority Cathedral rejects everywhere else.

## The Cathedral Model

An OS still needs telemetry (crash reports, performance data, upgrade health, and security signals) without breaking user trust:

- crash reports and performance telemetry
- upgrade health and rollout signals ([[updates_and_hot_swap]])
- security events and capability-usage summaries
- privacy-preserving analytics (possibly differential privacy)
- organization/tenant-controlled telemetry policy ([[multi_user_and_org_control]])
- user-visible telemetry policy and local-first diagnostics

Because Cathedral already records structured events ([[observability_and_introspection]]), telemetry never scrapes raw log text. Each telemetry stream is a typed projection of the event graph. Most diagnostics stay **local-first** on the device, and only narrowed summaries leave under an explicit grant.

The core rule is simple: the capability model governs the OS vendor too. The vendor is an ordinary principal in the authority graph. A telemetry upload uses a held, attenuable, revocable network capability visible in the same introspection tools as any app. Exempting OS-level observation would void every proof elsewhere in the system: [[vision_and_non_goals]] depends on this rule, and [[capability_model]] explicitly models the vendor as a principal.

## The decided mechanism

### Telemetry is not a primitive: it is two capabilities already in the system

"Telemetry" is not a special channel. It composes two existing capabilities: an observe capability that reads the event graph ([[observability_and_introspection]]) and a network capability that sends the result out. The vendor's telemetry collector is an ordinary app holding both grants, revocable, attenuable, and visible in the authority graph like any other principal. The whole rule is that the vendor gets no exemption. Cathedral needs no new mechanism here.

Three properties follow directly:

- **Local-first is the zero default.** Your device holds its full event graph, so most diagnostics run locally. Without a telemetry capability, nothing leaves the machine. Because the vendor needs fleet-level aggregates (such as whether an update crashes across many machines), exports carry aggregates rather than raw events.
- **Revocable without breaking updates.** Revoking the vendor's telemetry capability does not stop updates, because updating is fetch, verify, and hot-swap ([[package_system]]) and requires no vendor observation of your machine. Telemetry helps the vendor stage rollouts safely by catching bad updates on canary machines. That safety net relies on fleet aggregates, not on every individual machine reporting in, so opting out carries no penalty.
- **Differential privacy is opt-in.** Use it only when cross-user aggregation risks re-identification; on-device aggregation handles most signals without it.

### Crash reports and core dumps are a separate, harder problem, still open

Crash dumps are not ordinary telemetry, and saying "it's a capability" does not solve them. A core dump snapshots raw runtime memory outside the type system, so a static `Secret<T>` wrapper cannot keep secrets out of it: a decrypted secret sits in plaintext in a buffer when the process crashes, regardless of its static type. Security-conscious systems rely on three imperfect tools:

- **Known secrets** (key material and credential buffers) can live in no-dump memory regions that the dumper skips (Linux `MADV_DONTDUMP`, mlock-excluded pages, or enclaves). That gives real exclusion "by construction", but only for statically known secret regions.
- **Incidental sensitive data** (user data sitting in a working buffer at crash time) still lands in a raw dump, and neither types nor regions prevent it. Mitigations include structured capture instead of raw memory (Breakpad/Crashpad-style stacks plus typed state, at a fidelity cost) and local-first handling so dumps stay on-device and only aggregates leave.
- **`reproduce-don't-dump` works only for native Omega code.** A native Omega app needs no memory dump to replay a crash: Omega guarantees the app is deterministic given its declared effects (no hidden nondeterminism, enforced rather than voluntary), and Cathedral records and replays those effect providers. Foreign or walled code breaks that guarantee with internal thread races or raw `rdtsc`, requiring rr-style heavyweight capture instead. Worse, foreign code is where crashes with secrets in memory are most likely, concentrating the secret-leak risk in the hardest place.

This problem remains open and needs prior-art review (Crashpad/minidump scrubbing, no-dump regions, `zeroize`/`secrecy`). Cathedral does not claim to have solved it.

## Concerns & Design Space

- **Vendor as principal.** The telemetry collector holds named, attenuated capabilities; its flows appear in the authority graph, and the device owner or org admin can revoke them.
- **Local-first by default.** Compute answers on-device and export aggregates rather than raw events unless a specific capability grants more.
- **Crash report hygiene.** Scrub secrets and capability material from crash payloads by design rather than best-effort redaction ([[secrets_and_keys]]).
- **Privacy-preserving analytics.** Weigh whether differential privacy or k-anonymity earns its accuracy cost, and decide where aggregation runs.
- **Organization control.** Organizations and tenants set telemetry rules as enforced, attested policy, not a UI checkbox ([[multi_user_and_org_control]]).
- **User visibility.** Users can inspect exactly what telemetry may leave and trace its authority path like any other flow.
- **Zero value.** A zero vendor telemetry capability is an inert null-object capability ([[omega_substrate]]). With no authority, the event-graph projection is empty and nothing leaves the device, without triggering upload errors. Local-first is literally the zero default; granting telemetry is an attenuated step away from it.

## Key Questions

- What is the default? Local-first is the zero default: with no capability nothing leaves, and telemetry requires an attenuated, inspectable grant over a typed event-graph projection.
- What stays local and what is exported? Most diagnostics stay local at full fidelity; only fleet-level aggregates leave.
- Can a machine revoke telemetry and stay updatable? Yes. Updates are fetch, verify, and hot-swap, and rollout safety relies on fleet aggregates rather than individual machines.
- Can crash payloads be proven secret-free? Not yet. Raw core dumps bypass the type system, so `Secret<T>` cannot protect them, and incidental working-buffer data remains an open risk concentrated in foreign code.

## Omega Leverage

- The vendor sits in the same authority graph, obeying capabilities, reach, and boundaries like any component ([capabilities & boundaries](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/chapter_19_capabilities_effects_boundaries.md)).
- Structured causal events make every telemetry stream a typed projection of the event graph rather than parsed text.
- Reach bounds the telemetry component (for example, read-summaries plus network), keeping its ceiling auditable.
- Attenuation and leasing keep telemetry grants narrow and expiring by default ([[capability_lifecycle]]).
- What Omega may need to add: standard differential-privacy and aggregation combinators if privacy-preserving exports become a first-class requirement.

## Open Questions

- Crash-report and core-dump secret safety. No-dump regions exclude known secrets, but incidental working-buffer data remains unprotected, especially in foreign code, where crashes are most likely and native Omega `reproduce-don't-dump` replay (Cathedral plus Omega) does not cleanly apply. This needs grounding in Crashpad/minidump scrubbing and no-dump-region practice before designing a Cathedral-specific answer.
- Whether differential privacy earns its utility cost for exports that risk re-identification; local-first aggregation already covers most signals without it.

## Related
- [[observability_and_introspection]] — the event graph telemetry projects from.
- [[data_model_and_privacy]] — what may leave the device and how.
- [[capability_model]] — the vendor is a principal, not an exception.
- [[multi_user_and_org_control]] — organization/tenant-controlled telemetry policy.
- [[updates_and_hot_swap]] — upgrade health as a telemetry signal.
