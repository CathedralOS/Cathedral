# Distribution

[Spec](../../spec/README.md) · [Source](../../../source/distribution/) · [System layout](../repository_layout.md)

Follow [session startup](session.md) into the [workspace](workspace.md)
and [Matrix decisions](policy.md). For persistent state see [documents](documents.md)
and [installation](installation.md).

| Explore | Guides |
| --- | --- |
| Apps | [Chooser](apps/chooser.md), [Notes](apps/notes.md), [Files](apps/files.md), [Folio](apps/folio.md), [desktop apps](apps/desktop.md), [examples](apps/examples.md) |
| Labs | [Matrix](labs/matrix.md), [app checks](labs/apps.md), [compositor](labs/compositor.md), [tasks](labs/tasks.md), [rendering](labs/rendering.md), [network](../../../tools/network-lab/README.md) |

## Desktop composition

The [profile](../../../source/distribution/profile.json) selects the initial program and supplies the
images and grants it may use. Follow the lifetime of a desktop in order.

1. [Boot Matrix](session.md#boot-matrix) starts and supervises providers and the session.
2. [User session](session.md#user-session) owns sign-in and the selected user's Matrix.
   [Recovery](session.md#sign-in-and-launcher-recovery) supplies a fallback UI.
3. [Installed Matrix](#matrix-programs) runs the user's workspace. A nested
   Matrix runs the same [process](workspace.md#matrix-process) behind a parent.
4. [Applications](../../../source/distribution/applications) own their behavior. For example, follow
   [Notes](apps/notes.md#notes-in-omega) from the editor through the storage client.

[Distribution libraries](../../../source/distribution/libraries) own shared UI. Reusable mechanisms and
protocols live in the [platform](../platform/index.md#common-platform). [Labs](../../../source/distribution/lab) select
independent test compositions. The [hosted Windows workspace](../../../tools/native-desktop/README.md)
has its own launch path.

## Matrix programs

[Source](../../../source/distribution/matrix/)

- The [Boot Matrix](session.md#boot-matrix) is the initial program and owns service lifetimes.
- The [user session](session.md#user-session) hosts sign-in and the selected user's Matrix.
- The [installed Matrix](../../../source/distribution/matrix/native/main.omg) runs the user's desktop or a nested environment.

The latter two reuse the [process](workspace.md#matrix-process) and select different
policies at build time. The [policy package](../../../source/distribution/matrix/service/main.omg) picks the next
command from current facts and the authenticated event. [Progress](../../../source/distribution/matrix/service/progress.omg)
sequences follow-up steps.

- [requests](../../../source/distribution/matrix/service/requests/main.omg): routes authenticated requests by caller and family, and picks owner-update effects.
- [children/control](../../../source/distribution/matrix/service/children/control/main.omg): aggregates loss surveys and gates ordinary close.
- [children/launch](../../../source/distribution/matrix/service/children/launch/main.omg): reads, admits, binds, places, activates, and publishes stored programs, with partial-failure cleanup.
- [children/workspace](../../../source/distribution/matrix/service/children/workspace/main.omg): tracks app instances, switches active apps, and restores cancelled scenes.
- [children/startup](../../../source/distribution/matrix/service/children/startup/main.omg): handles local picker/background retries; [realm](../../../source/distribution/matrix/service/children/startup/realm/main.omg) discovers and configures realms, pickers, and backgrounds.
- [children/recovery](../../../source/distribution/matrix/service/children/recovery/main.omg): runs launcher crash recovery, retries, and fallback with async read/admit completions.
- [children/configuration](../../../source/distribution/matrix/service/children/configuration/main.omg): plans live layouts and decodes saved settings; [Launch resources](../../../source/distribution/matrix/service/children/launch/resources/main.omg) sets stock role offers and profile ceilings.

The process holds task and endpoint handles, mappings, late replies and
reclamation state. Shared import validation lives in
[platform contracts](../platform/hosting.md#declared-services).
The [desktop test](../../../tools/boot-harness-rs/qemu-runner/qmp_omega_desktop.omg)
exercises the whole chain.

## Ownership

Owns the one built-in Cathedral experience: shell, settings, bundled applications, defaults and composition. A fork can replace this directory. There is no multi-distribution framework. profile.json is consumed by the boot harness today; desktop packages arrive when implemented. Depends on public platform packages and shared contracts/foundation. Kernel and platform never depend on this implementation. Trusted platform owners retain permission and recovery enforcement.

See [the source layout](../repository_layout.md).

Update chrome requests authorized installation and reports installed artifacts,
changed launch references and notification outcomes. It does not require every
running app to report live adoption. Matrices own cooperative restart, prompts
and deferral within their lifecycle authority; stopping a matrix still tears down
its owned subtree. See [the update contract](../../spec/execution/updates.md).
