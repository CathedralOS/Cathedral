# Split: an ordinary nested matrix (standalone Omega)

Standalone pure-Omega port of the installed Split matrix. From F5, enter a user
and choose **Split**: it runs two persistent Notes windows side by side under
sibling `Left` and `Right` realms, supports **DEEPER** (same-code nesting under
`Nested`), **AUTO / STOP** (separate input participant with private focus group
and owner-funded cursor), **HIDE RIGHT / SHOW RIGHT** (visibility and render
demand), **CAPTURE / CLEAR** (masked 200x104 crop viewer over the left column),
and asynchronous owner/child **LOSS** checks before close.

- `process/`: independent matrix session importing only `platform/` packages
  (`user-runtime`, `matrix/world`, `matrix/capture`, `bitmap-font`, and
  platform contracts — zero `distribution/` dependencies, enforced by
  `tools/source-layout/build.omg`).
- `native/`: ordinary F5 Split executable (`43` channel/notification allowances,
  `4` descendant slots).
- `probes/render-demand/`: disposable render-demand observer variant used by
  `tools/boot-harness-rs/desktop_test.py --render-demand` and `--capture`.
