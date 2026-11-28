# Stock matrix behavior in Omega

The stock matrix is moving out of its Rust host into a standalone Omega
process: start at [process/README.md](process/README.md). That program owns its
connections, tasks and World and is admitted by the desktop supervisor at the
display root today; children, presentation, storage and nested operation follow
slice by slice, and F5 keeps the Rust host until the program reaches parity.
The policy below still executes inside the Rust host through the bridge.

Start at [service/main.omg](service/main.omg): it chooses work from named commands,
current facts and the authenticated event kind. [progress.omg](service/progress.omg)
shows what follows each completion. The [service boundary](service/README.md)
connects these operations to the Rust host that still owns connections and tasks.

The service is one package. Descend by responsibility, following the Rust tree:

- [requests](service/requests/main.omg): route from authenticated caller facts,
  select the request family and decide the consequences of owner operations.
- [children/control](service/children/control/main.omg): aggregate loss answers
  and decide whether an ordinary close can stop a child.
- [children/launch](service/children/launch/main.omg): read, admit, bind, place,
  activate and publish a child; recover resources after partial failure.
- [children/workspace](service/children/workspace/main.omg): catalogue instances,
  switch selection and restore the scene after cancellation.
- [children/startup](service/children/startup/main.omg): local picker/background
  retries; [realm](service/children/startup/realm/main.omg) discovers and configures
  the realm, picker and background.
- [children/recovery](service/children/recovery/main.omg): launcher crash/retry and
  fallback policy, including asynchronous read and admission completion.
- [children/configuration](service/children/configuration/main.omg): authorized
  live layout; its sibling codec owns saved settings.
  [Launch resources](service/children/launch/resources/main.omg)
  selects stock role offers and profile ceilings.

[bridge/policy/main.omg](bridge/policy/main.omg) is the temporary native dispatcher;
[bridge/native/main.omg](bridge/native/main.omg) selects its compiled export for
Rust. Service-turn, close/loss, startup, launcher recovery, launch workflow/roles
and resource adapters serialize named domain values there. The
[launch bridge](bridge/policy/launch/main.omg) also owns admission/import encoding
and image/declaration codecs; launch policy uses named facts and shared contract
values. The [workspace bridge](bridge/policy/workspace/main.omg) translates the
instance catalogue and switch workflow to named domain values as well. The [request bridge](bridge/policy/requests/main.omg) likewise translates host
connection facts, control decisions and owner effects. Request policy uses named
values; its wire decoders handle the actual IPC formats. The [realm adapter](bridge/policy/realm/main.omg) also translates setup jobs,
completions and outcomes; startup sequences use named state. The
[configuration adapter](bridge/policy/configuration/main.omg) translates file and
layout envelopes; geometry and live policy use named rectangles, requests and plans.

Rust retains exact task/endpoint identity, authenticated connections, mappings,
late replies, yielding transport and resource reclamation. Common import-record
validation lives in [platform contracts](../../platform/contracts/imports/README.md).
The chooser imports the distribution configuration codec directly. Neither this
bridge nor the stock matrix policy is a new platform API.

The [hosted matrix policy test](../../../tools/omega-user/matrix-policy-test) sends a layout request through the shipping packet dispatcher and checks both output rectangles. The [independent native consumer](bridge/native) sends the same request across the provider boundary used by the Rust host.

From the Cathedral root, run the hosted check with the current Omega compiler.

```sh
omega packages update --project tools/omega-user/matrix-policy-test --target linux_x86_64
omega run --target linux_x86_64 tools/omega-user/matrix-policy-test/build.omg
omega build --target linux_x86_64 --build-dir build/matrix-policy-test tools/omega-user/matrix-policy-test/build.omg
build/matrix-policy-test/omega-program
```

On x86-64 Linux, the Rust conformance suite links the packaged native export using the guest's assembly entry. From `source-rs/`, run `cargo test --locked -p cathedral-stock-matrix --lib` with `OMEGA_BIN` pointing to the selected compiler. The suite covers admission, caller identity, lifecycle, scope, configuration, launch, recovery, session progress and workspace switching.
