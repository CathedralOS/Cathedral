# Phase 6: Session and Login

> Where a human enters: the login process, where credentials live, and what logging in creates. Part of the [boot sequence](boot_sequence.md). Planned, not yet implemented. The design contract lives in [Sessions & Login](../design/part_1_authority/07_sessions_and_login.md).

After [phase 5](05_components_and_services.md), the machine is running unattended at a login screen with no user authority active.

## Before login: a sealed user realm

Each user or tenant on a shared device has a **realm** ([multi-user & org control](../design/part_6_human_surface/04_multi_user_and_org_control.md), [filesystem](../design/part_4_storage/00_filesystem_as_database.md)). Before login, the user realm sits **sealed** on disk: encrypted, with no running process holding its root capability. The data is unreadable, not merely permission-denied, because no decryption key is loaded yet.

## There is a login process

A trusted **session broker** draws the login screen on the compositor's trusted path so nothing can spoof it ([windowing & compositor](../design/part_6_human_surface/00_windowing_and_compositor.md), [permission UX](../design/part_6_human_surface/01_human_permission_ux.md)). It is OS code, not a user app, and holds no user rights of its own: it can trigger authentication, but it cannot read user data or mint user capabilities by itself.

## Where credentials live

Credentials are **secrets** stored in the keychain and backed by hardware where available ([secrets & keys](../design/part_1_authority/04_secrets_and_keys.md)). "Hardware-backed" means kept inside a tamper-resistant chip (a Trusted Platform Module, "TPM", or a secure element) that the CPU cannot read out. Secrets never sit in plaintext on disk, and the session broker never sees raw secret bytes. Instead, the broker holds a narrow `Capability<VerifyCredential>`, or a secure enclave checks a fingerprint or face template internally so biometric data never leaves it. Passkeys, biometrics, and passwords all work the same way: an operation on a sealed secret, never a value handed around.

## Authentication unseals the realm

For a sealed realm, successful authentication lets the storage/crypto provider
unlock access and start a session. The provider keeps the key; the session gets
authorized storage operations, never the raw realm key. Measured boot and key
sealing belong to the [trust design](07_trust_and_measurement.md). Unlocking a
locked screen does not always mean unlocking storage again.

## What login produces: a session

Login creates a **session**: a short-lived, revocable principal carrying a bounded slice of the user's authority ([identity & principals](../design/part_1_authority/02_identity_and_principals.md), [lifecycle](../design/part_1_authority/01_capability_lifecycle.md)). It receives the user realm's root capability and whatever authority the user delegates to it, nothing more.

## Launching the user's world

The session starts the user's initial components inside the user realm — per-session compositor, shell, and autostart apps — delegating capabilities down from the session ([components](05_components_and_services.md)). The desktop is now live.

## Lock, logout, switch

Under the [session-lock contract](../spec/human_surface/compositor_and_seat.md#session-locking),
locking blocks interactive input and routes unlock input to the trusted screen.
Locking does not automatically revoke storage grants, wipe keys, or re-seal the
realm; session policy decides separately whether background programs keep
running, throttle, or suspend.

Suspending a program pauses its owned children under the general
[execution rule](../spec/resources/execution_budgets.md#owner-controlled-subtree-suspension).
Resuming keeps budgets, grants, and child suspension flags intact. A Matrix is
not a special kernel object, so independent providers do not have to stop with
it.

Logout ends a session via its lifecycle policy; re-sealing storage is an
explicit provider call, not an automatic side effect of a UI change. Switching
sessions updates seat routing without letting one session touch another's
realm. Starting sealed before login does not mean every later lock or session
switch re-seals storage.

## Next

[Phase 7: Trust and measurement](07_trust_and_measurement.md).
