# Desktop applications

[Distribution guide](../index.md) · [Specification](../../../spec/README.md)

## Replaceable background

[Source](../../../../source/distribution/applications/background/)

Start at [app/main.omg](../../../../source/distribution/applications/background/app/main.omg): acquire presentation, verify the refused
storage request, paint a changed grant, then wait for a wake or lifecycle request.
[model.omg](../../../../source/distribution/applications/background/app/model.omg) names the session, completed operations and requested
work. The app keeps one surface per grant and paints the current matrix-local
dimensions. It owns no input keys, storage or descendants.

The matrix resolves `Background` in its own realm, so replacing that executable
changes the backdrop without changing the kernel, compositor or chrome. The
current app is a solid fill. Wallpaper, animation and role-selection UI remain
distribution choices; retry and fallback belong to the owning matrix.

The installed process starts at [process/main.omg](../../../../source/distribution/applications/background/process/main.omg).
It establishes owner control before the broker, drives this same app model,
and waits on owner requests plus presentation notifications.
[exchange.omg](../../../../source/distribution/applications/background/process/exchange.omg) keeps answering owner control while a broker
request is pending, without replaying that request or advancing the app model.
`presentation.omg`
encodes actual service packets; there is no Rust host packet between it and the
runtime. [native/main.omg](../../../../source/distribution/applications/background/native/main.omg) supplies component packaging and
`native/process.json` declares the existing interaction-only import and channel
request. This path passes the candidate ordinary desktop, three-level fresh/cold
nesting and startup-failure recovery. An intermittent nested close timeout also
reproduces in the Rust baseline. Normal F5 installs this process: see
[the current tasks](../../../../TASKS_RUST.md).

The [independent control test](../../../../source/distribution/lab/omega-harnesses/background/main.omg)
in [`omega-apps-test`](../labs/apps.md#installed-app-scenarios) holds a real
poll while issuing HEALTH, LOSS and malformed owner requests. Background
receives interaction alone. The runtime must refuse its storage probe.
The fixture changes the display grant and checks a fresh surface and exact
paint dimensions, including after owner disconnect. It also refuses a
create or paint request. The app polls once to recheck the grant. A changed
grant allows a fresh surface. A withdrawn view makes the app wait for a wake.
An unchanged grant must end the task with the original error. The fixture
checks collection and budget recovery after each launch.
[The hosted desktop policy tests](../../../../tools/omega-user/policy-test/README.md)
exercise the app model directly in Omega.

## Colors in Omega

[Source](../../../../source/distribution/applications/colors/)

This is the Colors program installed by normal F5, including copies inside
nested desktops. Enter toggles a persisted color; X closes it. Failed writes
keep confirmed pixels, turn the indicator red and require close confirmation.
Enter then reconciles committed storage before allowing another mutation.

Start at [app/main.omg](../../../../source/distribution/applications/colors/app/main.omg): resume completed service work, preserving
storage uncertainty while stopping on transport loss elsewhere. Descend into:

- [session/session.omg](../../../../source/distribution/applications/colors/app/session/session.omg): service acquisition and the
  receive/act/present loop; [input.omg](../../../../source/distribution/applications/colors/app/session/input.omg) tracks independent
  scoped pointer edges and handles Enter and close.
- [storage/storage.omg](../../../../source/distribution/applications/colors/app/storage/storage.omg): the app's six-byte `MC01`
  schema, creation, revision-checked writes and uncertainty reconciliation.
- [rendering/rendering.omg](../../../../source/distribution/applications/colors/app/rendering/rendering.omg): local surface lifetime
  and publication; [pixels.omg](../../../../source/distribution/applications/colors/app/rendering/pixels.omg) supplies the checker
  image and close glyphs. The confirmation button accommodates the whole label.
- [state.omg](../../../../source/distribution/applications/colors/app/state.omg): app-owned state and typed storage/rendering phases.
  [operations.omg](../../../../source/distribution/applications/colors/app/operations.omg) names completed replies, scoped input,
  requested work and app-owned geometry. No native packet offsets appear here.

The standalone executable starts at [native/main.omg](../../../../source/distribution/applications/colors/native/main.omg). Its
[process entrance](../../../../source/distribution/applications/colors/process/main.omg) establishes installed authority, runs the
app and releases custody. [application.omg](../../../../source/distribution/applications/colors/process/application.omg) supplies
native services to the [resumable driver](../../../../source/distribution/applications/colors/process/driver/application.omg).
The [host test](../../../../tools/hosted-colors/README.md) uses the same driver
and [owner replies](../../../../source/distribution/applications/colors/process/driver/owner.omg) on a two-task kernel session.
[operations.omg](../../../../source/distribution/applications/colors/process/operations.omg)
dispatches those decisions to service acquisition, storage, presentation and
waiting. Follow that dispatch into:

- [services.omg](../../../../source/distribution/applications/colors/process/services.omg): interaction and storage endpoint grants,
  including half-pair cleanup. The platform runtime owns grant validation.
- [storage.omg](../../../../source/distribution/applications/colors/process/storage.omg): bound requests and immutable `MC01` backing.
  The platform's [storage scope](../../../../source/platform/libraries/user-runtime/storage/main.omg)
  encodes the child-local binding; app policy still owns retries and persistence.
- [presentation.omg](../../../../source/distribution/applications/colors/process/presentation.omg): drawing packets and image backing.
  Pixel staging ends before any wait; only the sealed handle stays live.
- [exchange.omg](../../../../source/distribution/applications/colors/process/exchange.omg): publish once, then service the independent
  owner connection while waiting. [control.omg](../../../../source/distribution/applications/colors/process/control.omg) answers
  HEALTH/LOSS without advancing the app. A pending save reports BUSY.
- [transfer.omg](../../../../source/distribution/applications/colors/process/transfer.omg): retain/release attachment custody and
  reject unexpected reply grants. [replies.omg](../../../../source/distribution/applications/colors/process/replies.omg) decodes the
  64-byte protocol into named app completions.

The common [Omega runtime](../../platform/runtime.md#omega-process-runtime)
provides startup, kernel calls, transport and waits. The installed x86-64
process uses the native assembly adapter. Its [owner reply](../../../../source/distribution/applications/colors/process/driver/owner.omg)
currently supplies zero for the HEALTH CPU counter. Colors uses rectangles
and sealed images directly.

Build the independent process with [tools/omega-user](../../../../tools/omega-user/README.md).
[`omega-apps-test`](../labs/apps.md#installed-app-scenarios) holds a save,
checks owner replies and returns an I/O error after recording the write.
The next Enter must recover amber at revision 2 without another write.
A second case retires the owner and rejects the save. Both check the submitted
colors, image backing and resource refunds. The fixture also verifies idle parking and
draining multiple queued batches after one wake, with owner progress between
batches. The desktop harness additionally
checks successful saves and cold reopen; nested testing checks that inner and
outer Colors remain independent.

The [hosted policy test](../../../../tools/omega-user/policy-test) executes the shipped state machine through service acquisition and the read of an existing MC01 document. From the Cathedral root, run:

```sh
omega packages update --project tools/omega-user/policy-test --target linux_x86_64
omega run --target linux_x86_64 tools/omega-user/policy-test/build.omg
omega build --target linux_x86_64 --build-dir build/desktop-policy-test tools/omega-user/policy-test/build.omg
build/desktop-policy-test/omega-program
```

## Split: an ordinary nested matrix

[Source](../../../../source/distribution/applications/split/)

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
- `probes/render-demand/`: [disposable observer](../../../../source/distribution/applications/split/probes/render-demand/) for render demand and capture experiments.
