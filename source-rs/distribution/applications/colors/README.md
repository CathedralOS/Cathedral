# Colors

The [distribution profile](../../profile.json) installs the standalone
[Omega entry point](../../../../source/distribution/applications/colors/native/main.omg).
The [Rust executable adapter](main.rs) runs the same
[app behavior](../../../../source/distribution/applications/colors/app)
through the [scoped Omega app host](../../../platform/libraries/omega-app/README.md).
Existing stock copies are refreshed through the ordinary installer upgrade,
preserving object identity and saved color data.

The [recursive desktop lab](../../desktop/lab/desktop.rs) starts the
[Rust probe session](session/session.rs) with `run_probe` and supplies its
control-command handler. The session sends drawing commands and image attachments
over the shared interaction connection owned by `Services`. A separate shared
storage client checks that storage refuses interaction requests, then moves into
`Scope` so binding discovery and writes continue on the same connection.
The lab funds both connections. The probe checks that it can wait on the input
notification and that attempts to signal or close it are denied. It then uses
that notification to exercise physical input and nested rendering.
