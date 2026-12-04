# Chapter 00: What Cathedral Is

> Cathedral is a clean-slate OS that fixes what operating systems have left broken for decades: viruses, weak security, bloatware, slow boot times, slow upgrades requiring constant reboots, an endless barrage of buggy behavior.

## Stagnation in Software

Operating systems have steadily degraded even though the fixes have been understood for decades. No open research question blocks progress and no regulation forces it. These wounds are self-inflicted.

For a long time, rebuilding an OS from scratch looked too daunting. Better tooling and large language models let seasoned systems engineers move far faster.

The blueprint for Cathedral is already drafted. This project lays the bricks one by one to build a cleaner foundation for future software.

## Why It Can

Cathedral is written in [Omega](https://github.com/CathedralOS/Omega/blob/main/wiki/language_guide/language_guide.md), a systems language co-developed with the OS. Omega combines ownership-based systems programming, proof assistants, state-machine verification, and contracts to enforce memory, thread, and logic safety at compile time with zero-cost abstractions.

Omega checks capabilities, service reach, typed protocols, and versioned state in the compiler. Cathedral's guarantees fall out of that foundation rather than being bolted onto an unsafe base.

Mainstream OSes cannot do this cleanly because their languages do not model authority, behavior, or state change. See [[omega_substrate]].

## Solved Problems

- **Viruses and malware.** Software has no ambient power. A program can touch only what it was explicitly handed: a specific file, device, or connection. A compromised app holds nothing extra, and every grant can be revoked completely. [[capability_model]], [[security_policy_and_sandboxing]]
- **Security.** Permission does not hang off a user account. Because every grant is tracked, the OS always knows what code can reach, through what path, and how to cut it off. [[capability_model]]
- **Bloat.** Components are isolated and individually replaceable, with no monolithic base where everything depends on everything else. [[component_model]], [[kernel_architecture]]
- **Boot time.** The privileged core is small; everything else loads on demand as independent components. [[boot_and_trust_chain]], [[kernel_architecture]]
- **Updates.** Running components swap in place: reach a quiet point, migrate state through checked code, and resume. No reboot, no corrupted state. [[updates_and_hot_swap]], [[versioned_state_and_migration]]

## The Four Properties

Every chapter is accountable to these:

1. **Capability flow.** Authority can be held, passed, narrowed, revoked, and never ambient. [[capability_model]]
2. **Proof-carrying components.** Code ships with a checked account of its own authority and service reach.
3. **Resumability.** Restart, upgrade, and migration are designed operations. [[updates_and_hot_swap]]
4. **Explicit state migration.** A shape change is typed code, not an assumption the bytes still line up. [[versioned_state_and_migration]]

## Scope

Clean slate. Cathedral does not run existing Unix, Linux, or Windows binaries or mirror their syscalls. Any legacy execution runs inside a contained sandbox rather than as part of the platform contract ([[compatibility_and_legacy]]). Adopting a legacy contract would import the exact problems Cathedral exists to eliminate.

How much of the driver mess Cathedral can avoid is still open. Three paths exist:
- Run drivers in user space so they are far less dangerous.
- Adopt the existing driver ecosystem (unlikely).
- Pick narrow hardware wedges and require hardware to follow a small, clean specification so drivers stay tiny and reliable.

## Related
- [[omega_substrate]]
- [[capability_model]]
- [[component_model]]
- [[updates_and_hot_swap]]
