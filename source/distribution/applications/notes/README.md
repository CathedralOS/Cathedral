# Notes in Omega

Normal F5, Split and nested desktops install this Notes component. The existing
editor remains deliberately small: 240 ASCII characters, eight documents per
realm, F1 save/reconcile, F2 reload, F3 duplicate, F4 next, F6 cursor preference
and an app-owned X with Save/Discard/Cancel. Optional storage can be withheld;
temporary notes retain drafts and close protection.

Click a line to place the caret. The top row exposes the existing F1 Save,
F3 Copy and F4 Next commands. Save before copying or switching documents.
The cyan underline marks the current saved document. If storage was
withheld, this row explains that the draft is temporary. Save on an
uncertain write first checks the stored revision and keeps the draft.

Start at [app/main.omg](app/main.omg): advance completed work, retaining storage
uncertainty and optional service refusal. Then follow:

- [session/session.omg](app/session/session.omg): acquire scoped services,
  receive input, dispatch editor work, render and answer owner control.
  Initial storage binding waits for valid placement, allowing the owner to finish
  assigning the realm; the first placed input is retained across that load.
  [input.omg](app/session/input.omg) handles pointer edges and close choices;
  [keys.omg](app/session/keys.omg) dispatches editor commands;
  [cursors.omg](app/session/cursors.omg) scopes preferences to the keyboard group.
- [document/document.omg](app/document/document.omg): insertion, deletion,
  caret and draft comparison. Up/Down use the same 30-column wrapping and
  line breaks as the renderer. A short row stops the caret at its end, and
  the next vertical move can return to the preferred column.
  [encoding.omg](app/document/encoding.omg) owns
  the `NTS1` schema and validates incoming bytes before replacing a document.
- [storage/storage.omg](app/storage/storage.omg): realm enumeration, revision-
  pinned bulk reads, publication, duplication and explicit reconciliation.
  A failed write may have committed; the next F1 reads confirmed state while
  retaining the draft, and another F1 deliberately publishes any difference.
- [rendering/rendering.omg](app/rendering/rendering.omg): retained surfaces,
  frame demand and publication. [pixels.omg](app/rendering/pixels.omg) draws
  three rows around the caret using the distribution's
  [8 × 16 typeface](../../libraries/typography/face.omg). The 240 × 48
  editor and 180 × 64 close dialog each fit the same text object. Text is
  staged in two bounded chunks. Unchanged decorations stay at the compositor.
- [state.omg](app/state.omg): app-owned state and typed continuation points.
  [operations.omg](app/operations.omg) describes requested work, completed replies,
  input, images and document bytes without native packet offsets.

The installed executable starts at [native/main.omg](native/main.omg), which
selects the [process entrance](process/main.omg). That entrance establishes
installed authority, runs the editor, and releases local custody. Descend into:

- [application/application.omg](process/application/application.omg): one editor
  state and reusable command/result workspace. [operations.omg](process/application/operations.omg)
  dispatches real editor requests to their owners. Borrowing this workspace avoids
  retaining large sum-type return buffers at every process dispatch step in the
  current compiler; the process still uses the kernel's unchanged 32 KiB stack.
- [services/services.omg](process/services/services.omg): obtain the supplied
  interaction and optional storage endpoints. [exchange.omg](process/services/exchange.omg)
  publishes once and multiplexes owner control with the selected service wait;
  [control.omg](process/services/control.omg) answers HEALTH/LOSS from editor state.
  [waiting.omg](process/services/waiting.omg) parks until actual input or owner
  work, retaining MORE across bounded input batches.
- [storage/requests.omg](process/storage/requests.omg): bind the scoped store and
  encode requests. [records.omg](process/storage/records.omg) reads immutable
  document attachments, checks transport extents, and releases reader custody.
  Schema/revision validation stays in the editor's storage and document modules.
- [presentation/presentation.omg](process/presentation/presentation.omg): encode
  geometry and presentation requests. [images.omg](process/presentation/images.omg)
  constructs the 46,080-byte text image in private pages with at most 8 KiB of
  pixel scratch per chunk, then seals and unmaps it. No pixel array spans an IPC
  wait. Accepted compositor readers have independent lifetimes.

The installed process uses the native x86-64 adapter, the common Omega
runtime and a launch-established Matrix connector.

The [component bridge](bridge/component/main.omg) remains as an explicit hosted
comparison fixture. Disposable fault, admission, producer, control-delay,
receiver, management, and render-gate probes live under `probes/` as thin
pure-Omega wrappers over [process/main.omg](process/main.omg); harness fixture
setup selects them explicitly via `probe_programs.notes`.

Run the [hosted Notes check](../../../../tools/hosted-notes/README.md)
for a lost create reply and a stale readback. Run
[`omega-apps-test`](../../lab/omega-harnesses/README.md#notes-readback)
for a failed acknowledgement after updating a sealed record, including
the 240-byte draft limit. It checks owner replies, display changes,
idle waits, wakes and collection. The desktop harness checks exact pixels, independent
drafts, successful saves, duplication, close protection and cold reopen. See
[the current handoff](../../../../TASKS_RUST.md) for qualification scope and
remaining work.
