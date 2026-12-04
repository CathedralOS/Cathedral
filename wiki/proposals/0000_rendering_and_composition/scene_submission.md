# Scene submission and nested Matrices

A retained scene describes what to draw and points to resources, without
needing a private pixel buffer for every scene node or Matrix.

Status: proposed behavior under [rendering and composition](../0000_rendering_and_composition.md).
The accepted [presentation contract](../../spec/human_surface/rendering.md)
covers placement authority, forwarding without parent pixel buffers, optional
bounded drawing alongside images, and prepared glyph rasterization. The exact
scene vocabulary and revision scheme below stay proposed. Its hit-test rule
does not wait for a matching displayed frame, so the revision scheme here does
not require cross-matrix atomic display/input commits or exact
screenshot-to-click alignment. This page covers submission and nesting;
lifetimes live in [resource custody](resource_custody.md), and execution lives
in [execution and presentation](execution_and_presentation.md).

## Drawing vocabulary

A small drawing vocabulary covers ordinary UI without prescribing a widget
system. Vello's [scene API](https://docs.rs/vello/latest/vello/struct.Scene.html)
is a useful reference point: paths, glyphs, images, clips, and layers.

| Candidate operation | Meaning and limits to specify |
| --- | --- |
| Fill rectangle or rounded rectangle | Geometry, brush, corner rules, and antialiasing |
| Fill or stroke path | Bounded curves, winding rule, stroke geometry, and supported brushes |
| Draw positioned glyph run | Font/version ref, glyph IDs, positions, and paint |
| Draw retained image | Resource/version ref, source rect, transform, sampling, and color space |
| Place child scene | Authorized scene ref, transform, clip, and z-order |
| Group content | Opacity and blending; allocate an intermediate buffer only when needed |

This is a candidate set, not a fixed opcode table. Version 1 can leave out
gradients, arbitrary path clips, or filter effects while reporting unsupported
ops cleanly. Full SVG, scripting, arbitrary shaders, and every blend mode are
separate work.

Layout, styling, widgets, text editing, and input stay outside the drawing
vocabulary. A copied IPC message and a shared command buffer carry the same
commands; transport choice does not change authority.

## Command storage

The accepted [command-backing contract](../../spec/human_surface/rendering_resources.md#command-backing-and-submission-custody)
requires caller-funded shared buffers with stable read access — never an
unbounded renderer-owned command queue. Retained scenes keep their funded
buffers alive until all readers finish; one-shot batches release once consumed
and any async work finishes. Remote hosts allocate local buffers for incoming
commands. Derived renderer state has its own budget. Any revision scheme below
must obey these rules.

## Retention and updates

Retained scene descriptions and retained bitmaps have separate lifetimes. A
scene can name a resource ID without pinning its decoded pixels, and a retained
path avoids re-sending commands even when redrawing after output changes.

Apps submit batches against a named base revision. The receiver checks
authority, geometry, resource generations, and budgets before publishing the
new revision. A failed batch leaves the previous revision untouched; a stale
base revision fails explicitly instead of silently mutating newer state. These
names describe behavior, not wire fields.

Acceptance, resource readiness, render completion, and scanout are separate
events. Acknowledging a scene update does not mean pixels are on screen or that
the app can overwrite its buffer; the resource and execution pages cover those
transitions.

Under backpressure, the compositor may coalesce superseded full snapshots
before drawing, but never drop dependent deltas as if they were full frames.
Unchanged scenes do not need resubmission every refresh. Damage tracking and
occlusion cut work, though neither guarantees a tiny message renders cheaply.

## Authority through the host chain

Each Matrix controls its own subtree. A child cannot name a sibling's resource,
widen a parent's clip, or draw on a protected layer. The root derives identity
from capability grants, never caller-supplied labels. Resource IDs are not
capabilities; importing a resource requires delegation under
[resource custody](resource_custody.md).

To flatten a tree, hosts forward authorized scene and resource references with
placement bounds. The platform composes transforms and intersects clips before
drawing: a host can restrict its child further, never widen what its own parent
granted. Validation must bound finite numbers, transform overflow, cycles,
depth, and node counts.

For example, a game inside a launcher inside a desktop Matrix can submit one
image reference. The launcher adds a border and clip; the desktop places that
subtree. The renderer samples the game's image straight into the final target
alongside both decorations, with neither parent needing an intermediate image
just for positioning.

Flattening is opt-in for each host. A host may intercept, replace, hide, or
rasterize its subtree into an image before forwarding it; a foreign guest may
expose only a framebuffer; a subtree-wide effect may need an intermediate
buffer. Those are reasons to allocate an offscreen buffer — nesting alone is
not. Forwarding never lets a child bypass its host.

Hosts can still observe their children's output. Flattening must keep that
power without exposing unrelated windows: readback or subtree capture does
extra work when requested, without forcing eager copies on every frame.

## Trusted callers and shared targets

Trusted sub-compositors can use the same submission API as untrusted ones. The
standard API keeps final-target writes inside the renderer; callers do not need
a writable framebuffer mapping just to lay out or draw UI.

If a renderer delegates direct writes internally, its scope and isolation stay
explicit in the trust model. Rust row borrows check cooperating code, but a
process name or folder path never turns them into hardware isolation.

## Text commands and legibility

A glyph command draws pre-shaped, positioned glyphs. Shaping, line breaking,
font fallback, and locale rules stay in libraries or separate services — just
as [HarfBuzz](https://harfbuzz.github.io/what-is-harfbuzz.html) separates
shaping from rasterization.

The linked [font-rendering experiment](https://mccloskeybr.com/articles/font_rendering.html)
tests TrueType parsing and an SDF atlas for Latin letters and digits. It does
not cover shaping, fallback, emoji, or small-size legibility. Both CPU and GPU
backends need a tested quality bar before locking in a rasterizer.

Drawing data and accessibility metadata are separate authorities. Submitting a
glyph run does not expose the underlying string, offscreen document, or
hit-test tree to other clients. Annotation rules stay with
[[windowing_and_compositor]] and [[media_and_graphics]]. Whether the platform
accepts glyph commands at all is tracked in the
[evidence page](evidence_and_acceptance.md#design-conflicts).
