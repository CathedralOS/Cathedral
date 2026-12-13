# Matrix programs

- The [Boot Matrix](boot/README.md) is the initial program and owns service lifetimes.
- The [user session](../desktop/session/README.md) hosts sign-in and the selected user's Matrix.
- The [installed Matrix](native/main.omg) runs the user's desktop or a nested environment.

The latter two reuse the [process](process/README.md) and select different
policies at build time. The [policy package](service/main.omg) picks the next
command from current facts and the authenticated event. [Progress](service/progress.omg)
sequences follow-up steps.

- [requests](service/requests/main.omg): routes authenticated requests by caller and family, and picks owner-update effects.
- [children/control](service/children/control/main.omg): aggregates loss surveys and gates ordinary close.
- [children/launch](service/children/launch/main.omg): reads, admits, binds, places, activates, and publishes stored programs, with partial-failure cleanup.
- [children/workspace](service/children/workspace/main.omg): tracks app instances, switches active apps, and restores cancelled scenes.
- [children/startup](service/children/startup/main.omg): handles local picker/background retries; [realm](service/children/startup/realm/main.omg) discovers and configures realms, pickers, and backgrounds.
- [children/recovery](service/children/recovery/main.omg): runs launcher crash recovery, retries, and fallback with async read/admit completions.
- [children/configuration](service/children/configuration/main.omg): plans live layouts and decodes saved settings; [Launch resources](service/children/launch/resources/main.omg) sets stock role offers and profile ceilings.

The process holds task and endpoint handles, mappings, late replies and
reclamation state. Shared import validation lives in
[platform contracts](../../platform/contracts/imports/README.md).
The [desktop test](../../../tools/boot-harness-rs/qemu-runner/qmp_omega_desktop.omg)
exercises the whole chain.
