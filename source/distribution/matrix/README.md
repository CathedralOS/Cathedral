# Stock matrix behavior in Omega

The stock matrix is migrating from its Rust host to a standalone Omega process ([process/README.md](process/README.md)) that owns its connections, tasks, and World. It already runs at the display root and nested under F5's supervisor while F5 keeps the Rust host until parity finishes. The policy package below still runs inside the Rust host over the native bridge.

Start at [service/main.omg](service/main.omg), which picks the next command from current facts and the authenticated event kind; [progress.omg](service/progress.omg) sequences follow-up steps, and [service boundary](service/README.md) documents the Rust host contract.

The service package mirrors the Rust tree by responsibility:

- [requests](service/requests/main.omg): routes authenticated requests by caller and family, and picks owner-update effects.
- [children/control](service/children/control/main.omg): aggregates loss surveys and gates ordinary close.
- [children/launch](service/children/launch/main.omg): reads, admits, binds, places, activates, and publishes stored programs, with partial-failure cleanup.
- [children/workspace](service/children/workspace/main.omg): tracks app instances, switches active apps, and restores cancelled scenes.
- [children/startup](service/children/startup/main.omg): handles local picker/background retries; [realm](service/children/startup/realm/main.omg) discovers and configures realms, pickers, and backgrounds.
- [children/recovery](service/children/recovery/main.omg): runs launcher crash recovery, retries, and fallback with async read/admit completions.
- [children/configuration](service/children/configuration/main.omg): plans live layouts and decodes saved settings; [Launch resources](service/children/launch/resources/main.omg) sets stock role offers and profile ceilings.

[bridge/policy/main.omg](bridge/policy/main.omg) is the temporary native dispatcher, exported to Rust by [bridge/native/main.omg](bridge/native/main.omg). Dedicated bridge codecs—[launch bridge](bridge/policy/launch/main.omg), [workspace bridge](bridge/policy/workspace/main.omg), [request bridge](bridge/policy/requests/main.omg), [realm adapter](bridge/policy/realm/main.omg), and [configuration adapter](bridge/policy/configuration/main.omg)—translate packet words so policy code works exclusively on named domain values (while wire decoders handle real IPC formats).

Rust keeps task/endpoint handles, authenticated links, mappings, late replies, async transport, and reclamation. Shared import validation lives in [platform contracts](../../platform/contracts/imports/README.md), and chooser imports the settings codec directly. Neither the bridge nor stock policy is a platform API.

The [hosted matrix policy test](../../../tools/omega-user/matrix-policy-test) runs a layout request through the packet dispatcher and verifies both output rectangles; [independent native consumer](bridge/native) runs the same request across the Rust boundary. Run from the Cathedral root:

```sh
omega packages update --project tools/omega-user/matrix-policy-test --target linux_x86_64
omega run --target linux_x86_64 tools/omega-user/matrix-policy-test/build.omg
omega build --target linux_x86_64 --build-dir build/matrix-policy-test tools/omega-user/matrix-policy-test/build.omg
build/matrix-policy-test/omega-program
```

On Linux x86-64, run `cargo test --locked -p cathedral-stock-matrix --lib` from `source-rs/` with `OMEGA_BIN` set to test the linked native export across admission, caller identity, lifecycle, scope, configuration, launch, recovery, session progress, and workspace switching.
