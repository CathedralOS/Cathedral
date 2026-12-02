# Proposals

Concrete candidate changes to Cathedral contracts belong here. A proposal does
not define current behavior.

Use `NNNN_short_descriptive_name.md`, beginning with `0000`. A proposal names
its status, affected specification owners, concrete requirement, proposed
behavior, compatibility and trust consequences, viable alternatives, unresolved
questions, and acceptance evidence.

IDs are stable and are not reused after removal. The next available ID is
`0004`. A substantial proposal may have a same-named companion directory. Its
entry page maps the responsibilities; companion pages do not become independent
contracts or competing sources of truth.

Acceptance requires an owner decision. The accepting change updates
the specification, machine-readable contracts, implementation work, and links
that the decision affects. Once incorporated, remove the proposal; Git retains
its history.

Temporary investigations belong in [drafts](../drafts/README.md). A narrow
semantic or trust choice blocking a concrete requirement belongs in
[`OWNER_QUESTIONS.md`](../../OWNER_QUESTIONS.md).

## Open proposals

- [0000: Rendering, composition and resource custody](0000_rendering_and_composition.md)
  separates retained scene submission, app-funded backing, read leases, resource
  budgets and software/GPU presentation. Commands alongside images, prepared glyph
  drawing and resource-miss feedback are accepted in the specification. Exact
  wire protocols and internal cache policies remain proposed. Final-target writes stay
  with the renderer; caller-funded command backing uses explicit read custody.
- [0001: Input sources and scoped pointer leases](0001_input_and_pointer_leases.md)
  separates source bindings, logical pointers, cursor visuals and action rights.
  Pointer-to-seat association and keyboard-focus authority remain proposed.
- [0002: DBFS storage foundation](0002_dbfs_storage_foundation.md) separates
  object identity, content and placement, compares established engine families,
  and defines the first chunk-layout measurements. No engine or disk format is
  selected; sharing, retention and isolation promises remain proposed.
- [0003: MARKII platform compositor protocol & PerfAware UI stack](0003_markii_platform_ui_and_compositor.md)
  establishes the two-tier boundary (minimal `platform/` render commands, shared
  font atlas, input primitives, and raw bitmap slots; optional widget-free thin
  layout library) and records the PerfAware baseline audit and phased plan toward
  4K @ 240 Hz (4.167 ms/frame).
