# Cathedral desktop shell

Standalone pure-Omega initial session supervisor for the F5 desktop composition
in `source-rs/distribution/profile.json`.

Boot enters [native/main.omg](native/main.omg), which forwards the kernel gate
table into [process/main.omg](process/main.omg) and [process/session.omg](process/session.omg):

- [process/admission.omg](process/admission.omg) runs bounded two-attempt
  pre-user bootstrap for the display compositor, funded root matrix, and
  physical input service, verifying zero resource leaks via
  [process/funding.omg](process/funding.omg) and rendering a display-only
  restart screen when root or input admission exhausts its retries.
- [process/control.omg](process/control.omg) owns the retained v4 shared
  control connection to the root matrix and bounded synchronous exchanges.
- [process/provider.omg](process/provider.omg) and
  [process/persistence.omg](process/persistence.omg) poll storage startup and
  automatic replacement nonblockingly, enforce the three-restart session cap,
  poll explicit launcher save-retry requests, and restore explicit matrix
  storage grants once a replacement provider reports `ready`.
- [process/shell.omg](process/shell.omg) manages the root sign-in slot
  (`Stopped`, `Starting`, `Picker`, `Recovery`) over `Login` and `Users`,
  retires the picker on user selection, installs the bundled recovery fallback
  on the user matrix, and configures the user's saved desktop realm.
- [process/protocol.omg](process/protocol.omg) and
  [process/diagnostic.omg](process/diagnostic.omg) define desktop wire
  constants and bounded serial diagnostic records.
- [process/probes.omg](process/probes.omg) and `probes/<case>/` provide the
  standalone pure-Omega fault-injection and observation probe wrappers selected
  by `tools/boot-harness-rs/probe_programs.py::desktop`; the shipping F5 entry
  at [native/main.omg](native/main.omg) stays probe-free.

The Rust crate under `source-rs/distribution/desktop/` stays only for legacy
non-shell lab profiles (`tools/boot-harness-rs/profiles/{matrix*,notes*}.json`).
