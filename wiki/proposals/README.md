# Proposals

Candidate changes to Cathedral contracts live here. A proposal does not define
current behavior.

Name files `NNNN_short_descriptive_name.md`, starting at `0000`. Each proposal
states its status, affected specs, concrete requirement, proposed behavior,
compatibility and trust impact, alternatives, open questions, and acceptance
criteria.

IDs are permanent and never reused after deletion; the next free ID is `0004`.
A large proposal may add a same-named folder. Its top-level page maps the
pieces; subpages are not separate contracts or rival sources of truth.

Accepting a proposal takes an owner decision. The accepting change updates the
specs, machine-readable contracts, implementation tasks, and links, then deletes
the proposal (Git keeps its history).

Short-lived notes belong in [drafts](../drafts/README.md). A narrow semantic or
trust question blocking concrete work belongs in
[`OWNER_QUESTIONS.md`](../../OWNER_QUESTIONS.md).

## Open proposals

- [0000: Rendering, composition and resource custody](0000_rendering_and_composition.md)
  splits retained scenes, app-funded buffers, read leases, budgets, and
  software/GPU presentation. Drawing commands alongside images, prepared glyph
  drawing, and missing-resource reports are now in the spec; wire formats and
  cache policies remain proposed. Only the renderer writes the final target,
  and caller-funded command buffers use explicit read leases.
- [0001: Input sources and scoped pointer leases](0001_input_and_pointer_leases.md)
  splits input sources, logical pointers, cursor visuals, and action rights.
  Pointer-to-seat links and keyboard-focus rules remain proposed.
- [0002: DBFS storage foundation](0002_dbfs_storage_foundation.md) separates
  object identity, content, and placement, compares storage engines, and sets
  initial chunk-layout tests. No engine or disk format is chosen yet; sharing,
  retention, and isolation rules remain proposed.
- [0003: MARKII platform compositor protocol & PerfAware UI stack](0003_markii_platform_ui_and_compositor.md)
  sets the two-tier split (minimal `platform/` render commands, shared glyph
  atlas, input primitives, raw bitmap slots; optional widget-free layout
  library) and logs the PerfAware audit and plan toward 4K @ 240 Hz (4.167
  ms/frame).
